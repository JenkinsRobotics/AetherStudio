//! Organization storage quotas (access schema 26). Without a quota nothing is
//! measured on the write path. Usage counts distinct revision content of the
//! organization's documents across all history (history is kept), plus finished
//! uploads and the declared size of uploads in progress (a reservation).
use super::{Documents, Error, Result, commit, db, valid_id};
use serde_json::{Value, json};
use tokio_postgres::Transaction;

const USAGE: &str = "SELECT \
    coalesce((SELECT sum(size) FROM (SELECT DISTINCT rev.metadata->>'content_sha256', (rev.metadata->>'size_bytes')::bigint size \
        FROM aether_store.revisions rev JOIN aether_access.resources res ON res.tenant=rev.tenant AND res.id=rev.document_id \
        WHERE rev.tenant=$1 AND res.organization=$2) content),0)::bigint + \
    coalesce((SELECT sum(size) FROM (SELECT DISTINCT coalesce(digest,id), size FROM aether_access.uploads \
        WHERE tenant=$1 AND location->>'organization'=$2 AND state IN ('active','complete')) uploads),0)::bigint";

impl Documents {
    pub(super) async fn storage_usage_in(
        &self,
        tx: &Transaction<'_>,
        organization: &str,
    ) -> Result<i64> {
        Ok(tx
            .query_one(USAGE, &[&self.tenant(), &organization])
            .await
            .map_err(db)?
            .get(0))
    }
    /// Call inside a write transaction after the change, before commit: refuses
    /// (and so rolls back) a change that leaves the organization above its quota.
    // ponytail: recomputes usage per write when a quota is set; keep a running total if large orgs make it slow.
    pub(super) async fn enforce_quota_in(
        &self,
        tx: &Transaction<'_>,
        organization: &str,
    ) -> Result<()> {
        let quota: Option<i64> = tx
            .query_opt(
                "SELECT storage_quota_bytes FROM aether_access.organizations WHERE tenant=$1 AND id=$2",
                &[&self.tenant(), &organization],
            )
            .await
            .map_err(db)?
            .and_then(|row| row.get(0));
        if let Some(quota) = quota
            && self.storage_usage_in(tx, organization).await? > quota
        {
            return Err(Error::QuotaExceeded);
        }
        Ok(())
    }
    /// Administrators: every organization's usage and quota; optionally set one
    /// organization's quota first (`None` removes it).
    pub async fn storage_quotas(
        &self,
        token: &str,
        change: Option<(&str, Option<i64>)>,
    ) -> Result<Value> {
        let mut client = self.client().await?;
        let tx = client
            .build_transaction()
            .isolation_level(tokio_postgres::IsolationLevel::ReadCommitted)
            .start()
            .await
            .map_err(db)?;
        let user = self.begin(&tx, token, change.is_some()).await?;
        Self::admin(&user)?;
        if let Some((organization, bytes)) = change {
            if !valid_id(organization) || bytes.is_some_and(|b| b < 0) {
                return Err(Error::Invalid);
            }
            let updated = tx
                .execute(
                    "UPDATE aether_access.organizations SET storage_quota_bytes=$3 WHERE tenant=$1 AND id=$2",
                    &[&self.tenant(), &organization, &bytes],
                )
                .await
                .map_err(db)?;
            if updated != 1 {
                return Err(Error::Denied);
            }
            self.audit(&tx, &user, "storage_quota", organization)
                .await?;
        }
        let mut organizations = Vec::new();
        for row in tx
            .query(
                "SELECT id,storage_quota_bytes FROM aether_access.organizations WHERE tenant=$1 ORDER BY id LIMIT 1001",
                &[&self.tenant()],
            )
            .await
            .map_err(db)?
        {
            let id: String = row.get(0);
            let quota: Option<i64> = row.get(1);
            let used = self.storage_usage_in(&tx, &id).await?;
            organizations.push(json!({"id":id,"used_bytes":used,"quota_bytes":quota}));
        }
        commit(tx).await?;
        Ok(json!({"organizations": organizations}))
    }
}
