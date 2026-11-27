//! Desktop sync devices: the signed-in user's own refreshing credential.
//! Not an agent. Only the user's permissions apply, and only hashes are stored.
use super::*;
use oauth::{Exchange, Tokens};

pub(crate) const ACCESS_PREFIX: &str = "aether_sync_";
const REFRESH_PREFIX: &str = "aether_sync_refresh_";
const ACCESS_SECONDS: i64 = 3600;
const MAX_DEVICES: i64 = 32;
/// How long the rotated-out refresh token still works once, for a lost response.
const GRACE_SECONDS: f64 = 60.0;

#[derive(Debug, Clone, PartialEq, Eq, Serialize)]
pub struct SyncDevice {
    pub id: String,
    pub user_id: String,
    pub username: String,
    pub name: String,
    pub created: String,
    pub last_seen: Option<String>,
    pub active: bool,
}

impl Identity {
    /// `Some` only for a live access token of an active, unrestricted user.
    /// Refresh tokens never authenticate here.
    pub async fn sync_device_in<C: GenericClient + Sync>(
        &self,
        c: &C,
        token: &str,
    ) -> Result<Option<(User, String)>> {
        if token.len() != ACCESS_PREFIX.len() + 64
            || !token.starts_with(ACCESS_PREFIX)
            || token.starts_with(REFRESH_PREFIX)
        {
            return Ok(None);
        }
        let sql = format!(
            "SELECT {USER_COLUMNS},d.id FROM aether_identity.users u JOIN aether_identity.sync_devices d ON d.tenant=u.tenant AND d.user_id=u.id WHERE u.tenant=$1 AND d.access_hash=$2 AND d.access_expires>clock_timestamp() AND NOT d.revoked AND u.active AND NOT u.must_change"
        );
        let Some(row) = c
            .query_opt(&sql, &[&self.tenant, &sha256(token.as_bytes())])
            .await
            .map_err(pg)?
        else {
            return Ok(None);
        };
        Ok(Some((row_user(&row)?, row.get(8))))
    }

    /// Approve a `/drive` authorization: creates the device and the one-use code.
    pub async fn approve_sync_in(
        &self,
        tx: &Transaction<'_>,
        session: &str,
        id: &str,
        drive: &str,
    ) -> Result<String> {
        let consent = self.oauth_consent_in(tx, session, id, &[drive]).await?;
        let user = self.authorize_transaction(tx, session).await?;
        tx.execute(
            "SELECT pg_advisory_xact_lock(hashtextextended($1,1095062616))",
            &[&format!("{}:{}", self.tenant, user.id)],
        )
        .await
        .map_err(pg)?;
        // Approvals that were never exchanged expire with their code.
        tx.execute("DELETE FROM aether_identity.sync_devices WHERE tenant=$1 AND user_id=$2 AND refresh_hash IS NULL AND created<clock_timestamp()-interval '1 hour'", &[&self.tenant,&user.id]).await.map_err(pg)?;
        // Expired devices cannot refresh and do not count; unexchanged approvals do.
        let active: i64 = tx.query_one("SELECT count(*) FROM aether_identity.sync_devices WHERE tenant=$1 AND user_id=$2 AND NOT revoked AND (refresh_expires IS NULL OR refresh_expires>clock_timestamp())", &[&self.tenant,&user.id]).await.map_err(pg)?.get(0);
        if active >= MAX_DEVICES {
            return Err(Error::Throttled);
        }
        let hash = sha256(id.as_bytes());
        let row = tx.query_one("SELECT state,client_id FROM aether_identity.oauth_requests WHERE tenant=$1 AND id_hash=$2", &[&self.tenant,&hash]).await.map_err(pg)?;
        let (state, client): (String, String) = (row.get(0), row.get(1));
        let device = format!("sync-{}", random_hex::<8>()?);
        tx.execute("INSERT INTO aether_identity.sync_devices(tenant,id,user_id,client_id,name) VALUES($1,$2,$3,$4,$5)", &[&self.tenant,&device,&user.id,&client,&consent.client_name]).await.map_err(pg)?;
        let code = random_hex::<32>()?;
        tx.execute("UPDATE aether_identity.oauth_requests SET device_id=$3,code_hash=$4,code_expires=clock_timestamp()+interval '2 minutes' WHERE tenant=$1 AND id_hash=$2", &[&self.tenant,&hash,&device,&sha256(code.as_bytes())]).await.map_err(pg)?;
        self.audit(tx, &user.id, "sync_device_created", &device)
            .await?;
        oauth::callback(&consent.redirect_uri, &state, Some(&code))
    }

    /// Authorization-code exchange for a `/drive` request.
    pub(crate) async fn exchange_sync(&self, input: &Exchange, drive: &str) -> Result<Tokens> {
        let challenge = oauth::challenge(&input.code_verifier);
        let mut c = self.client().await?;
        let tx = c
            .build_transaction()
            .isolation_level(tokio_postgres::IsolationLevel::ReadCommitted)
            .start()
            .await
            .map_err(pg)?;
        self.lock(&tx).await?;
        let row = tx.query_opt("SELECT r.device_id FROM aether_identity.oauth_requests r JOIN aether_identity.sync_devices d ON d.tenant=r.tenant AND d.id=r.device_id JOIN aether_identity.users u ON u.tenant=d.tenant AND u.id=d.user_id WHERE r.tenant=$1 AND r.code_hash=$2 AND r.client_id=$3 AND r.redirect_uri=$4 AND r.resource=$5 AND r.challenge=$6 AND r.code_expires>clock_timestamp() AND NOT d.revoked AND u.active AND NOT u.must_change", &[&self.tenant,&sha256(input.code.as_bytes()),&input.client_id,&input.redirect_uri,&drive,&challenge]).await.map_err(pg)?.ok_or(Error::Unauthorized)?;
        let device: String = row.get(0);
        let tokens = self.rotate(&tx, &device, false).await?;
        tx.execute(
            "DELETE FROM aether_identity.oauth_requests WHERE tenant=$1 AND device_id=$2",
            &[&self.tenant, &device],
        )
        .await
        .map_err(pg)?;
        commit(tx).await?;
        Ok(tokens)
    }

    /// Refresh-token grant. Each use rotates both tokens; every failure is the same.
    /// The token just rotated out works once more within 60 s, so a lost response
    /// does not strand the device; that use clears it and replaces its successor.
    pub(crate) async fn refresh_sync(&self, input: &Exchange) -> Result<Tokens> {
        let token = &input.refresh_token;
        if !super::oauth::valid_id(&input.client_id)
            || token.len() != REFRESH_PREFIX.len() + 64
            || !token.starts_with(REFRESH_PREFIX)
        {
            return Err(Error::Unauthorized);
        }
        let mut c = self.client().await?;
        let tx = c
            .build_transaction()
            .isolation_level(tokio_postgres::IsolationLevel::ReadCommitted)
            .start()
            .await
            .map_err(pg)?;
        self.lock(&tx).await?;
        let row = tx.query_opt("SELECT d.id,d.refresh_hash=$3 FROM aether_identity.sync_devices d JOIN aether_identity.users u ON u.tenant=d.tenant AND u.id=d.user_id WHERE d.tenant=$1 AND d.client_id=$2 AND (d.refresh_hash=$3 OR d.prev_refresh_hash=$3 AND d.prev_refresh_until>clock_timestamp()) AND d.refresh_expires>clock_timestamp() AND NOT d.revoked AND u.active AND NOT u.must_change", &[&self.tenant,&input.client_id,&sha256(token.as_bytes())]).await.map_err(pg)?.ok_or(Error::Unauthorized)?;
        let tokens = self.rotate(&tx, row.get(0), row.get(1)).await?;
        commit(tx).await?;
        Ok(tokens)
    }

    /// `keep` holds the outgoing refresh token for the grace window; otherwise
    /// no previous token survives.
    async fn rotate(&self, tx: &Transaction<'_>, device: &str, keep: bool) -> Result<Tokens> {
        let access = Secret(Zeroizing::new(format!(
            "{ACCESS_PREFIX}{}",
            random_hex::<32>()?
        )));
        let refresh = Secret(Zeroizing::new(format!(
            "{REFRESH_PREFIX}{}",
            random_hex::<32>()?
        )));
        tx.execute("UPDATE aether_identity.sync_devices SET access_hash=$3,access_expires=clock_timestamp()+$4*interval '1 second',prev_refresh_hash=CASE WHEN $6 THEN refresh_hash END,prev_refresh_until=CASE WHEN $6 THEN clock_timestamp()+$7*interval '1 second' END,refresh_hash=$5,refresh_expires=clock_timestamp()+interval '180 days',last_seen=clock_timestamp() WHERE tenant=$1 AND id=$2", &[&self.tenant,&device,&sha256(access.expose().as_bytes()),&(ACCESS_SECONDS as f64),&sha256(refresh.expose().as_bytes()),&keep,&GRACE_SECONDS]).await.map_err(pg)?;
        Ok(Tokens {
            access,
            refresh: Some(refresh),
            expires_in: ACCESS_SECONDS,
            scope: "drive",
        })
    }

    /// The caller's own devices; `all` lists every device in the tenant (admin only).
    pub async fn sync_devices(&self, session: &str, all: bool) -> Result<Vec<SyncDevice>> {
        let mut c = self.client().await?;
        let tx = c
            .build_transaction()
            .isolation_level(tokio_postgres::IsolationLevel::ReadCommitted)
            .start()
            .await
            .map_err(pg)?;
        let user = self.authorize_transaction(&tx, session).await?;
        if all && user.role != Role::Admin {
            return Err(Error::Forbidden);
        }
        // Approvals never exchanged have no refresh token and are not devices yet.
        let iso =
            |c: &str| format!("to_char(d.{c} AT TIME ZONE 'UTC','YYYY-MM-DD\"T\"HH24:MI:SS\"Z\"')");
        let sql = format!(
            "SELECT d.id,d.user_id,u.username,d.name,{},{},NOT d.revoked AND d.refresh_expires>clock_timestamp() FROM aether_identity.sync_devices d JOIN aether_identity.users u ON u.tenant=d.tenant AND u.id=d.user_id WHERE d.tenant=$1 AND ($3 OR d.user_id=$2) AND d.refresh_hash IS NOT NULL ORDER BY d.created DESC,d.id LIMIT 1000",
            iso("created"),
            iso("last_seen")
        );
        let rows = tx
            .query(&sql, &[&self.tenant, &user.id, &all])
            .await
            .map_err(pg)?;
        Ok(rows
            .iter()
            .map(|r| SyncDevice {
                id: r.get(0),
                user_id: r.get(1),
                username: r.get(2),
                name: r.get(3),
                created: r.get(4),
                last_seen: r.get(5),
                active: r.get(6),
            })
            .collect())
    }

    /// Owner or admin. Ends access and refresh at once.
    pub async fn revoke_sync_device(&self, session: &str, id: &str) -> Result<()> {
        if id.is_empty() || id.len() > 64 {
            return Err(Error::InvalidInput);
        }
        let mut c = self.client().await?;
        let tx = c
            .build_transaction()
            .isolation_level(tokio_postgres::IsolationLevel::ReadCommitted)
            .start()
            .await
            .map_err(pg)?;
        self.lock(&tx).await?;
        let user = self.user(&*tx, session).await?;
        if user.must_change {
            return Err(Error::Forbidden);
        }
        let admin = user.role == Role::Admin;
        if tx.execute("UPDATE aether_identity.sync_devices SET revoked=true WHERE tenant=$1 AND id=$2 AND NOT revoked AND ($3 OR user_id=$4)", &[&self.tenant,&id,&admin,&user.id]).await.map_err(pg)?!=1 {
            return Err(Error::Forbidden);
        }
        self.audit(&tx, &user.id, "sync_device_revoked", id).await?;
        commit(tx).await
    }
}
