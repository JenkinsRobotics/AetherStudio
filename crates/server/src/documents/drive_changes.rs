//! Change feed for Drive sync devices: everything this user can see, since a cursor.
//! The device's sent-set (`drive_sync_items`) makes removal reports exact: an id the
//! device was never sent is never mentioned, whether or not the user can see it.
use super::{
    Documents, Error, Result, Role, commit, db, drive_listing::MAX_DESCRIPTOR_BYTES,
};
use aether_identity::User;
use serde::Deserialize;
use serde_json::{Value, json};
use std::{
    collections::{HashMap, HashSet},
    time::Duration,
};
use tokio_postgres::Transaction;

const MAX_SCAN: i64 = 2048;
const DEFAULT_LIMIT: usize = 250;
const MAX_LIMIT: usize = 500;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Input {
    cursor: Option<String>,
    limit: Option<u32>,
}
enum Cursor {
    Start,
    Resync(i64, i64),
    /// Internal: a resync starting now.
    Begin(i64),
    Incremental(i64),
}
fn number(text: &str) -> Result<i64> {
    if text.is_empty()
        || text.len() > 18
        || !text.bytes().all(|b| b.is_ascii_digit())
        || (text.len() > 1 && text.starts_with('0'))
    {
        return Err(Error::Invalid);
    }
    text.parse().map_err(|_| Error::Invalid)
}
fn parse(cursor: Option<&str>) -> Result<Cursor> {
    let Some(cursor) = cursor else {
        return Ok(Cursor::Start);
    };
    if let Some(seq) = cursor.strip_prefix("c.") {
        return Ok(Cursor::Incremental(number(seq)?));
    }
    // The scan position lives on the server; a cursor never carries a resource id.
    let (at, page) = cursor
        .strip_prefix("r.")
        .and_then(|rest| rest.split_once('.'))
        .ok_or(Error::Invalid)?;
    Ok(Cursor::Resync(number(at)?, number(page)?))
}

impl Documents {
    pub async fn drive_changes(&self, session: &str, input: Value) -> Result<Value> {
        let input: Input = serde_json::from_value(input).map_err(|_| Error::Invalid)?;
        let limit = input.limit.map_or(DEFAULT_LIMIT, |l| l as usize);
        if !(1..=MAX_LIMIT).contains(&limit) {
            return Err(Error::Invalid);
        }
        let cursor = parse(input.cursor.as_deref())?;
        tokio::time::timeout(
            Duration::from_secs(30),
            self.drive_changes_inner(session, cursor, limit),
        )
        .await
        .map_err(|_| Error::Unavailable)?
    }
    async fn drive_changes_inner(
        &self,
        session: &str,
        cursor: Cursor,
        limit: usize,
    ) -> Result<Value> {
        let mut c = self.client().await?;
        let tx = c
            .build_transaction()
            .isolation_level(tokio_postgres::IsolationLevel::ReadCommitted)
            .start()
            .await
            .map_err(db)?;
        // Only a sync device token may read the feed; a cookie session is refused.
        let Some((user, device)) = self.identity.sync_device_in(&*tx, session).await? else {
            return Err(aether_identity::Error::Forbidden.into());
        };
        tx.execute(
            "SELECT pg_advisory_xact_lock_shared(hashtextextended($1,1095062604))",
            &[&self.tenant()],
        )
        .await
        .map_err(db)?;
        self.app(&tx, &user, "drive").await?;
        let last: i64 = tx
            .query_opt(
                "SELECT last FROM aether_access.drive_change_cursors WHERE tenant=$1",
                &[&self.tenant()],
            )
            .await
            .map_err(db)?
            .map_or(0, |r| r.get(0));
        let cursor = match cursor {
            Cursor::Start => Cursor::Begin(last),
            Cursor::Incremental(seq) if seq > last => return Err(Error::Invalid),
            Cursor::Resync(at, _) if at > last => return Err(Error::Invalid),
            Cursor::Incremental(seq) => {
                let reset = tx
                    .query_opt(
                        "SELECT 1 FROM aether_access.drive_access_resets WHERE tenant=$1 AND user_id IN ($2,'*') AND seq>$3 LIMIT 1",
                        &[&self.tenant(), &user.id, &seq],
                    )
                    .await
                    .map_err(db)?;
                if reset.is_some() {
                    Cursor::Begin(last)
                } else {
                    Cursor::Incremental(seq)
                }
            }
            resync => resync,
        };
        let mut page = Page::default();
        let result = match cursor {
            Cursor::Begin(at) => {
                tx.execute(
                    "INSERT INTO aether_access.drive_sync_positions(tenant,device,at,page,after,prev_after) VALUES($1,$2,$3,0,'','') ON CONFLICT(tenant,device) DO UPDATE SET at=EXCLUDED.at,page=0,after='',prev_after=''",
                    &[&self.tenant(), &device, &at],
                )
                .await
                .map_err(db)?;
                // Only the page that starts a resync is a reset.
                Outcome {
                    reset: true,
                    ..self
                        .resync_page(&tx, &user, &device, at, 0, limit, &mut page)
                        .await?
                }
            }
            Cursor::Resync(at, n) => {
                self.resync_page(&tx, &user, &device, at, n, limit, &mut page)
                    .await?
            }
            Cursor::Incremental(seq) => {
                self.incremental_page(&tx, &user, &device, seq, limit, &mut page)
                    .await?
            }
            Cursor::Start => return Err(Error::Invalid),
        };
        commit(tx).await?;
        Ok(
            json!({"reset":result.reset,"items":page.items,"removed":page.removed,"unavailable":page.unavailable,"cursor":result.cursor,"has_more":result.more}),
        )
    }
    #[allow(clippy::too_many_arguments)]
    async fn resync_page(
        &self,
        tx: &Transaction<'_>,
        user: &User,
        device: &str,
        at: i64,
        n: i64,
        limit: usize,
        page: &mut Page,
    ) -> Result<Outcome> {
        // The row lock serialises this device's calls. A cursor naming another
        // resync (or none) is refused.
        let row = tx
            .query_opt(
                "SELECT page,after,prev_after FROM aether_access.drive_sync_positions WHERE tenant=$1 AND device=$2 AND at=$3 FOR UPDATE",
                &[&self.tenant(), &device, &at],
            )
            .await
            .map_err(db)?
            .ok_or(Error::Invalid)?;
        let current: i64 = row.get(0);
        // The current page, or the one before it when its response was lost.
        let after: String = if n == current {
            row.get(1)
        } else if n + 1 == current {
            row.get(2)
        } else {
            return Err(Error::Invalid);
        };
        let from = after.clone();
        // ponytail: resync scans every tenant resource and re-authorizes each row; add a per-user candidate index if a tenant grows past ~100k resources.
        let rows = tx
            .query(
                "SELECT id FROM aether_access.resources WHERE tenant=$1 AND id COLLATE \"C\" > $2 ORDER BY id COLLATE \"C\" LIMIT $3",
                &[&self.tenant(), &after, &MAX_SCAN],
            )
            .await
            .map_err(db)?;
        let mut done = after;
        let mut stopped = false;
        for row in &rows {
            let id: String = row.get(0);
            match self.visible(tx, user, &id, page, false).await? {
                Seen::No => (),
                Seen::Full => {
                    stopped = true;
                    break;
                }
                Seen::Broken => {
                    page.unavailable.push(id.clone());
                    // Still held by this device: do not sweep it as gone.
                    tx.execute(
                        "UPDATE aether_access.drive_sync_items SET seen=$4 WHERE tenant=$1 AND device=$2 AND resource=$3",
                        &[&self.tenant(), &device, &id, &at],
                    )
                    .await
                    .map_err(db)?;
                }
                Seen::Yes(entry) => {
                    page.items.push(entry);
                    tx.execute(
                    "INSERT INTO aether_access.drive_sync_items(tenant,device,resource,seen) VALUES($1,$2,$3,$4) ON CONFLICT(tenant,device,resource) DO UPDATE SET seen=EXCLUDED.seen",
                    &[&self.tenant(), &device, &id, &at],
                )
                .await
                .map_err(db)?;
                }
            }
            done = id;
            if page.items.len() >= limit {
                stopped = true;
                break;
            }
        }
        // The next page continues after `done`; `from` stays retryable.
        let next = async {
            let moved = tx
                .execute(
                    "UPDATE aether_access.drive_sync_positions SET prev_after=$4,after=$5,page=$6 WHERE tenant=$1 AND device=$2 AND at=$3",
                    &[&self.tenant(), &device, &at, &from, &done, &(n + 1)],
                )
                .await
                .map_err(db)?;
            if moved != 1 {
                return Err(Error::Invalid);
            }
            Ok(Outcome {
                reset: false,
                cursor: format!("r.{at}.{}", n + 1),
                more: true,
            })
        };
        if stopped || rows.len() as i64 >= MAX_SCAN {
            return next.await;
        }
        // The scan is complete: whatever this device was sent before and the scan
        // did not see again is no longer visible to the user. At most `limit`
        // removals per call; the position stays until none are left.
        let stale = tx
            .query(
                "SELECT resource FROM aether_access.drive_sync_items WHERE tenant=$1 AND device=$2 AND seen<>$3 ORDER BY resource LIMIT $4",
                &[&self.tenant(), &device, &at, &(limit as i64 + 1)],
            )
            .await
            .map_err(db)?;
        for row in stale.iter().take(limit) {
            let id: String = row.get(0);
            self.removal(tx, user, device, &id, page).await?;
        }
        if stale.len() > limit {
            return next.await;
        }
        drop(next);
        let finished = tx
            .execute(
                "DELETE FROM aether_access.drive_sync_positions WHERE tenant=$1 AND device=$2 AND at=$3",
                &[&self.tenant(), &device, &at],
            )
            .await
            .map_err(db)?;
        if finished != 1 {
            return Err(Error::Invalid);
        }
        Ok(Outcome {
            reset: false,
            cursor: format!("c.{at}"),
            more: false,
        })
    }
    async fn incremental_page(
        &self,
        tx: &Transaction<'_>,
        user: &User,
        device: &str,
        since: i64,
        limit: usize,
        page: &mut Page,
    ) -> Result<Outcome> {
        let rows = tx
            .query(
                "SELECT resource,seq FROM aether_access.drive_changes WHERE tenant=$1 AND seq>$2 ORDER BY seq LIMIT $3",
                &[&self.tenant(), &since, &(limit as i64)],
            )
            .await
            .map_err(db)?;
        let ids: Vec<String> = rows.iter().map(|r| r.get(0)).collect();
        let known: HashSet<String> = tx
            .query(
                "SELECT resource FROM aether_access.drive_sync_items WHERE tenant=$1 AND device=$2 AND resource=ANY($3)",
                &[&self.tenant(), &device, &ids],
            )
            .await
            .map_err(db)?
            .iter()
            .map(|r| r.get(0))
            .collect();
        let mut cursor = since;
        let mut stopped = false;
        for row in &rows {
            let id: String = row.get(0);
            match self.visible(tx, user, &id, page, false).await? {
                Seen::Yes(entry) => {
                    page.items.push(entry);
                    tx.execute(
                        "INSERT INTO aether_access.drive_sync_items(tenant,device,resource,seen) VALUES($1,$2,$3,0) ON CONFLICT DO NOTHING",
                        &[&self.tenant(), &device, &id],
                    )
                    .await
                    .map_err(db)?;
                }
                Seen::Full => {
                    stopped = true;
                    break;
                }
                Seen::Broken => page.unavailable.push(id.clone()),
                Seen::No if known.contains(&id) => {
                    self.removal(tx, user, device, &id, page).await?;
                }
                Seen::No => (),
            }
            cursor = row.get(1);
        }
        Ok(Outcome {
            reset: false,
            cursor: format!("c.{cursor}"),
            more: stopped || rows.len() == limit,
        })
    }
    /// Never leaks: every error other than "not visible" comes after `can_see`
    /// proved the user may see the id, so naming it in `unavailable` is safe.
    async fn visible(
        &self,
        tx: &Transaction<'_>,
        user: &User,
        id: &str,
        page: &mut Page,
        include_trash: bool,
    ) -> Result<Seen> {
        if !self
            .can_see(tx, user, id, &mut page.apps, include_trash)
            .await?
        {
            return Ok(Seen::No);
        }
        let mut bytes = 0usize;
        let entry = match self
            .drive_entry_visibility(tx, user, id, &mut bytes, include_trash)
            .await
        {
            Ok(entry) => entry,
            Err(Error::Denied) => return Ok(Seen::No),
            Err(e) if !deterministic(&e) => return Err(e),
            Err(_) => return Ok(Seen::Broken),
        };
        // Descriptor budget spent: the caller ends the page before this id.
        if page.bytes + bytes > MAX_DESCRIPTOR_BYTES && !page.items.is_empty() {
            return Ok(Seen::Full);
        }
        page.bytes += bytes;
        Ok(Seen::Yes(entry))
    }
    async fn can_see(
        &self,
        tx: &Transaction<'_>,
        user: &User,
        id: &str,
        apps: &mut HashMap<String, bool>,
        include_trash: bool,
    ) -> Result<bool> {
        let resource = match self
            .require_resource(tx, user, id, Role::Viewer, include_trash)
            .await
        {
            Ok(resource) => resource,
            Err(Error::Denied) => return Ok(false),
            Err(e) => return Err(e),
        };
        if let Some(allowed) = apps.get(&resource.app) {
            return Ok(*allowed);
        }
        let allowed = match self.app(tx, user, &resource.app).await {
            Ok(()) => true,
            Err(Error::Denied) => false,
            Err(e) => return Err(e),
        };
        apps.insert(resource.app, allowed);
        Ok(allowed)
    }
    /// Report an id this device was sent as no longer visible, then forget it.
    async fn removal(
        &self,
        tx: &Transaction<'_>,
        user: &User,
        device: &str,
        id: &str,
        page: &mut Page,
    ) -> Result<()> {
        let trashed = self.can_see(tx, user, id, &mut page.apps, true).await?;
        page.removed
            .push(json!({"id":id,"reason":if trashed {"trashed"} else {"gone"}}));
        tx.execute(
            "DELETE FROM aether_access.drive_sync_items WHERE tenant=$1 AND device=$2 AND resource=$3",
            &[&self.tenant(), &device, &id],
        )
        .await
        .map_err(db)?;
        Ok(())
    }
}
#[derive(Default)]
struct Page {
    items: Vec<Value>,
    removed: Vec<Value>,
    unavailable: Vec<String>,
    apps: HashMap<String, bool>,
    bytes: usize,
}
struct Outcome {
    reset: bool,
    cursor: String,
    more: bool,
}
enum Seen {
    No,
    Yes(Value),
    Full,
    Broken,
}

/// Faults of the item itself. Anything else (database, identity, timeouts) may have
/// aborted the transaction, so it must end the whole call, never reach a commit.
fn deterministic(e: &Error) -> bool {
    use aether_protocol_core::storage::StoreErrorCode as Code;
    match e {
        Error::Incompatible | Error::Unsupported => true,
        Error::Storage(s) => matches!(
            s.code,
            Code::CorruptStore | Code::IncompatibleStore | Code::NotFound
        ),
        _ => false,
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    use aether_protocol_core::storage::StoreErrorCode;
    fn store(code: StoreErrorCode) -> Error {
        Error::Storage(aether_store::StoreError {
            code,
            message: String::new(),
        })
    }
    #[test]
    fn only_content_faults_make_an_item_unavailable() {
        for e in [
            Error::Incompatible,
            Error::Unsupported,
            store(StoreErrorCode::CorruptStore),
            store(StoreErrorCode::NotFound),
        ] {
            assert!(deterministic(&e), "{e:?}");
        }
        for e in [
            store(StoreErrorCode::StorageFailure),
            store(StoreErrorCode::Busy),
            Error::Identity(aether_identity::Error::Unavailable),
            Error::Unavailable,
            Error::OutcomeUnknown,
        ] {
            assert!(!deterministic(&e), "{e:?}");
        }
    }
}
