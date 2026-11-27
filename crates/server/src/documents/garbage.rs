//! Content garbage collection: remove content objects that nothing references.
//! Revision history is permanent, so every revision's content stays, and so do
//! the chunks of every upload, Map media and workspace file row. Garbage is
//! chunks of cancelled/expired uploads and objects written before a save that
//! then failed to commit.
use super::{Documents, Result, commit, db};
use serde_json::{Value, json};
use std::{
    collections::HashSet,
    time::{Duration, SystemTime, UNIX_EPOCH},
};

/// An object is written just before its revision commits; only objects older
/// than this are ever eligible, so an in-flight save is never collected.
pub const GRACE: Duration = Duration::from_secs(24 * 60 * 60);

impl Documents {
    /// Operator command (`aether-native-host collect-garbage[-apply]`). Holds the
    /// tenant's exclusive write lock, which every document and upload write takes
    /// shared from start to commit: no write can reuse an existing object between
    /// the reference check and its deletion. Without `apply` nothing is deleted.
    pub async fn collect_garbage(&self, grace: Duration, apply: bool) -> Result<Value> {
        let mut client = self.client().await?;
        let tx = client
            .build_transaction()
            .isolation_level(tokio_postgres::IsolationLevel::ReadCommitted)
            .start()
            .await
            .map_err(db)?;
        tx.execute(
            "SELECT pg_advisory_xact_lock(hashtextextended($1,1095062604))",
            &[&self.tenant()],
        )
        .await
        .map_err(db)?;
        let mut referenced: HashSet<(&'static str, String)> = HashSet::new();
        for row in tx
            .query(
                "SELECT DISTINCT metadata->>'content_sha256' FROM aether_store.revisions WHERE tenant=$1",
                &[&self.tenant()],
            )
            .await
            .map_err(db)?
        {
            referenced.insert(("revision", row.get(0)));
        }
        // The same owners the integrity check (`verify-store`) reads.
        for row in tx
            .query(
                &format!(
                    "SELECT DISTINCT jsonb_array_elements(chunks)->>'digest' FROM ({}) owners",
                    super::uploads::CHUNK_OWNERS
                ),
                &[&self.tenant()],
            )
            .await
            .map_err(db)?
        {
            referenced.insert(("upload_chunk", row.get(0)));
        }
        let now = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .map_or(0, |d| d.as_secs() as i64);
        let objects = self.store.content_objects(self.tenant()).await?;
        let (mut kept, mut recent, mut eligible, mut eligible_bytes, mut deleted) =
            (0usize, 0usize, 0usize, 0u64, 0usize);
        for object in &objects {
            if referenced.contains(&(object.area, object.digest.clone())) {
                kept += 1;
                continue;
            }
            if now - object.modified_unix < grace.as_secs() as i64 {
                recent += 1;
                continue;
            }
            eligible += 1;
            eligible_bytes += object.size;
            if apply {
                self.store.delete_content_object(object).await?;
                deleted += 1;
            }
        }
        commit(tx).await?;
        Ok(json!({
            "applied": apply,
            "grace_hours": grace.as_secs() / 3600,
            "objects": objects.len(),
            "referenced": kept,
            "unreferenced_recent": recent,
            "unreferenced_eligible": eligible,
            "eligible_bytes": eligible_bytes,
            "deleted": deleted,
        }))
    }
}
