//! Existing Drive file browser over native resources; no second metadata store.
use super::{Documents, Error, Result, Role, commit, db, valid_id};
use aether_identity::User;
use aether_store::hosted::AuthorizedScope;
use base64::{Engine, engine::general_purpose::STANDARD};
use futures_util::StreamExt;
use serde::Deserialize;
use serde_json::{Value, json};
use std::{
    collections::{HashMap, HashSet},
    time::Duration,
};
use tokio_postgres::Transaction;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Request {
    pub organization: Option<String>,
    pub view: Option<String>,
    pub workspace: Option<String>,
    pub parent: Option<String>,
    pub app: Option<String>,
    pub query: Option<String>,
    pub shared_scope: Option<String>,
    /// Paged mode: return at most `limit` visible entries and a `next` cursor.
    /// Without it the listing stays complete-or-fail (existing clients).
    pub paged: Option<bool>,
    /// Cursor from a previous page: always the id of an entry that page returned.
    pub after: Option<String>,
    pub limit: Option<u32>,
}
const MAX_SCAN: usize = 2048;
const MAX_RESULTS: usize = 1000;
const DEFAULT_PAGE: usize = 250;
/// A paged request reads at most this many scan batches before answering, so one
/// request's work stays bounded even when most rows are not visible to the caller.
// ponytail: fixed batch budget; a server-side cursor table if huge mostly-hidden orgs appear.
const MAX_PAGE_BATCHES: usize = 8;
pub(super) const MAX_DESCRIPTOR_BYTES: usize = 16 * 1024 * 1024;
impl Documents {
    pub async fn drive_list(&self, token: &str, input: &Request) -> Result<Value> {
        let organization = input.organization.as_deref().unwrap_or("default");
        let view = input.view.as_deref().unwrap_or("personal");
        if !valid_id(organization)
            || [&input.workspace, &input.parent, &input.app, &input.after]
                .into_iter()
                .flatten()
                .any(|id| !valid_id(id))
            || input
                .query
                .as_ref()
                .is_some_and(|q| q.len() > 1024 || q.chars().any(char::is_control))
            || input
                .shared_scope
                .as_deref()
                .is_some_and(|s| !matches!(s, "with" | "by"))
            || !matches!(
                view,
                "personal" | "workspace" | "recent" | "search" | "favorites" | "shared" | "trash"
            )
            || (view == "workspace" && (organization == "all" || input.workspace.is_none()))
            || input
                .limit
                .is_some_and(|l| l == 0 || l as usize > MAX_RESULTS)
            || (input.paged != Some(true) && (input.after.is_some() || input.limit.is_some()))
        {
            return Err(Error::Invalid);
        }
        tokio::time::timeout(
            Duration::from_secs(10),
            self.drive_list_inner(token, input, organization, view),
        )
        .await
        .map_err(|_| Error::Unavailable)?
    }
    async fn drive_list_inner(
        &self,
        token: &str,
        input: &Request,
        organization: &str,
        view: &str,
    ) -> Result<Value> {
        let mut c = self.client().await?;
        let tx = c
            .build_transaction()
            .isolation_level(tokio_postgres::IsolationLevel::ReadCommitted)
            .start()
            .await
            .map_err(db)?;
        let user = self.identity.authorize_transaction(&tx, token).await?;
        tx.execute(
            "SELECT pg_advisory_xact_lock_shared(hashtextextended($1,1095062604))",
            &[&self.tenant()],
        )
        .await
        .map_err(db)?;
        self.app(&tx, &user, "drive").await?;
        if organization != "all" && self.member(&tx, &user.id, organization).await?.is_none() {
            return Err(Error::Denied);
        }
        // Directly shared nested folders can be opened without revealing private
        // ancestor names. Root workspace navigation still needs workspace access.
        let mut path = Vec::new();
        if let Some(parent) = &input.parent {
            let mut next = Some(parent.clone());
            let mut seen = HashSet::new();
            while let Some(id) = next {
                if !seen.insert(id.clone()) || seen.len() > 128 {
                    return Err(Error::Incompatible);
                }
                let resource = match self
                    .require_resource(&tx, &user, &id, Role::Viewer, view == "trash")
                    .await
                {
                    Ok(r) => r,
                    Err(Error::Denied) if !path.is_empty() => break,
                    Err(e) => return Err(e),
                };
                match self.app(&tx, &user, &resource.app).await {
                    Ok(()) => (),
                    Err(Error::Denied) if !path.is_empty() => break,
                    Err(e) => return Err(e),
                }
                if resource.kind != "folder"
                    || (organization != "all" && resource.location.organization != organization)
                    || (view == "workspace" && resource.location.workspace != input.workspace)
                {
                    return Err(Error::Denied);
                }
                let name:String=tx.query_one("SELECT coalesce(folder_name,id) FROM aether_access.resources WHERE tenant=$1 AND id=$2",&[&self.tenant(),&id]).await.map_err(db)?.get(0);
                path.push(json!({"id":id,"name":name}));
                next = resource.location.parent;
            }
            path.reverse();
        } else if view == "workspace"
            && self
                .workspace_role(
                    &tx,
                    &user.id,
                    organization,
                    input.workspace.as_deref().ok_or(Error::Invalid)?,
                )
                .await?
                .is_none()
        {
            return Err(Error::Denied);
        }
        let query = input.query.as_deref().unwrap_or("").trim().to_lowercase();
        // Bound work before any file reads. Unauthorized rows cannot become names,
        // counts or pagination cursors. The legacy API promises a complete result.
        // Structural filters run in SQL so the scan bound applies to the folder or
        // root being listed, not the whole organization (2026-10-19 capacity fix).
        // They only drop rows the per-row checks below would also skip; search,
        // shared and trash still scan the organization and keep that bound.
        let unfiltered = query.is_empty();
        let folder: Option<&str> = if unfiltered {
            input.parent.as_deref()
        } else {
            None
        };
        let root: &str = if unfiltered && input.parent.is_none() {
            view
        } else {
            ""
        };
        let paged = input.paged == Some(true);
        let limit = input.limit.map_or(DEFAULT_PAGE, |l| l as usize);
        let mut files = Vec::new();
        let mut apps = HashMap::new();
        let mut descriptor_bytes = 0usize;
        // The scan position is internal; only visible entry ids ever leave as cursors.
        let mut scan_after = input.after.clone();
        let mut next: Option<String> = None;
        let mut batches = 0usize;
        'batches: loop {
            batches += 1;
            let rows=tx.query("SELECT r.id,r.kind,r.app,r.owner,r.workspace,r.parent,EXTRACT(EPOCH FROM v.opened)::double precision,coalesce(f.favorite,false) FROM aether_access.resources r JOIN aether_access.members m ON m.tenant=r.tenant AND m.organization=r.organization AND m.user_id=$2 LEFT JOIN aether_access.library_recents v ON v.tenant=r.tenant AND v.resource=r.id AND v.user_id=$2 LEFT JOIN aether_access.file_favorites f ON f.tenant=r.tenant AND f.resource=r.id AND f.user_id=$2 WHERE r.tenant=$1 AND r.trashed=$5 AND ($3='all' OR r.organization=$3) AND ($6::text IS NULL OR r.parent=$6) AND ($7::text<>'personal' OR (r.workspace IS NULL AND r.owner=$2 AND r.parent IS NULL)) AND ($7::text<>'workspace' OR (r.workspace=$8 AND r.parent IS NULL)) AND ($7::text<>'recent' OR v.opened IS NOT NULL) AND ($7::text<>'favorites' OR coalesce(f.favorite,false)) AND ($9::text IS NULL OR r.id COLLATE \"C\" > $9) ORDER BY r.id COLLATE \"C\" LIMIT $4",&[&self.tenant(),&user.id,&organization,&((MAX_SCAN+1) as i64), &(view == "trash"), &folder, &root, &input.workspace, &scan_after]).await.map_err(db)?;
            let more = rows.len() > MAX_SCAN;
            if more && !paged {
                return Err(Error::Unsupported);
            }
            scan_after = rows
                .get(MAX_SCAN.min(rows.len()).wrapping_sub(1))
                .map(|row| row.get(0));
            // Per-app access depends only on the app: decide it once per batch.
            for row in rows.iter().take(MAX_SCAN) {
                let app: String = row.get(2);
                if let std::collections::hash_map::Entry::Vacant(slot) = apps.entry(app) {
                    let value = match self.app(&tx, &user, slot.key()).await {
                        Ok(()) => true,
                        Err(Error::Denied) => false,
                        Err(e) => return Err(e),
                    };
                    slot.insert(value);
                }
            }
            // Each entry's permission and metadata reads overlap on the connection
            // (tokio-postgres pipelines concurrent queries); results are consumed in
            // scan order, so paging, cursors and limits behave exactly as before.
            // ponytail: 16-wide window; batched SQL for entry metadata if lists grow further.
            let (tx_ref, user_ref, apps_ref, query_ref) = (&tx, &user, &apps, query.as_str());
            let mut evaluated = futures_util::stream::iter(rows.into_iter().take(MAX_SCAN))
                .map(|row| async move {
                    self.drive_list_entry(tx_ref, user_ref, input, view, query_ref, apps_ref, row)
                        .await
                })
                .buffered(16);
            while let Some(result) = evaluated.next().await {
                let Some((id, entry, bytes)) = result? else {
                    continue;
                };
                descriptor_bytes += bytes;
                if descriptor_bytes > MAX_DESCRIPTOR_BYTES {
                    return Err(Error::Unsupported);
                }
                files.push(entry);
                if paged && files.len() >= limit {
                    next = Some(id);
                    break 'batches;
                }
                if files.len() > MAX_RESULTS {
                    return Err(Error::Unsupported);
                }
            }
            if !more {
                break;
            }
            if batches >= MAX_PAGE_BATCHES {
                // Resume after the last returned entry; never expose a hidden row's id.
                next = Some(
                    files
                        .last()
                        .and_then(|entry| entry["id"].as_str())
                        .ok_or(Error::Unsupported)?
                        .to_owned(),
                );
                break;
            }
        }
        files.sort_by(|a, b| {
            (b["kind"] == "folder")
                .cmp(&(a["kind"] == "folder"))
                .then_with(|| {
                    if view == "recent" {
                        b["opened"]
                            .as_f64()
                            .unwrap_or(0.0)
                            .total_cmp(&a["opened"].as_f64().unwrap_or(0.0))
                    } else {
                        a["name"]
                            .as_str()
                            .unwrap_or("")
                            .to_lowercase()
                            .cmp(&b["name"].as_str().unwrap_or("").to_lowercase())
                    }
                })
                .then_with(|| a["id"].as_str().cmp(&b["id"].as_str()))
        });
        let mut result = json!({"files":files,"path":path,"capabilities":{"favorites":true,"shared":true,"trash":true,"activity":true}});
        if paged {
            result["next"] = json!(next);
        }
        if serde_json::to_vec(&result)
            .map_err(|_| Error::Incompatible)?
            .len()
            > 8 * 1024 * 1024
        {
            return Err(Error::Unsupported);
        }
        commit(tx).await?;
        Ok(result)
    }
    /// One scanned row: `None` when the caller may not see it or it does not match.
    #[allow(clippy::too_many_arguments)]
    async fn drive_list_entry(
        &self,
        tx: &Transaction<'_>,
        user: &User,
        input: &Request,
        view: &str,
        query: &str,
        apps: &HashMap<String, bool>,
        row: tokio_postgres::Row,
    ) -> Result<Option<(String, Value, usize)>> {
        let id: String = row.get(0);
        let kind: &str = row.get(1);
        let app: String = row.get(2);
        if kind != "folder" && input.app.as_ref().is_some_and(|v| v != &app) {
            return Ok(None);
        }
        if !apps.get(&app).copied().unwrap_or(false) {
            return Ok(None);
        }
        match self
            .require_resource(tx, user, &id, Role::Viewer, view == "trash")
            .await
        {
            Ok(_) => (),
            Err(Error::Denied) => return Ok(None),
            Err(e) => return Err(e),
        }
        let owner: String = row.get(3);
        let workspace: Option<String> = row.get(4);
        let parent: Option<String> = row.get(5);
        let opened: Option<f64> = row.get(6);
        if view == "favorites"
            && query.is_empty()
            && input.parent.is_none()
            && !row.get::<_, bool>(7)
        {
            return Ok(None);
        }
        if query.is_empty() {
            if let Some(wanted) = &input.parent {
                if parent.as_ref() != Some(wanted) {
                    return Ok(None);
                }
            } else {
                match view {
                    "personal" if workspace.is_some() || owner != user.id || parent.is_some() => {
                        return Ok(None);
                    }
                    "workspace" if workspace != input.workspace || parent.is_some() => {
                        return Ok(None);
                    }
                    "recent" if opened.is_none() => return Ok(None),
                    _ => (),
                }
            }
        }
        if view == "trash" && query.is_empty() && input.parent.is_none() {
            let mut next = parent.clone();
            while let Some(ancestor_id) = next {
                let ancestor = self
                    .resource(tx, &ancestor_id)
                    .await?
                    .ok_or(Error::Incompatible)?;
                if ancestor.trashed {
                    return Ok(None);
                }
                next = ancestor.location.parent;
            }
        }
        let sharing = if view == "shared" {
            let Some(sharing) = self
                .drive_shared_metadata(
                    tx,
                    user,
                    &id,
                    input.shared_scope.as_deref().unwrap_or("with"),
                )
                .await?
            else {
                return Ok(None);
            };
            Some(sharing)
        } else {
            None
        };
        let mut bytes = 0usize;
        let mut entry = self
            .drive_entry_visibility(tx, user, &id, &mut bytes, view == "trash")
            .await?;
        if let Some(sharing) = sharing {
            entry
                .as_object_mut()
                .ok_or(Error::Incompatible)?
                .extend(sharing);
        }
        if !entry["name"]
            .as_str()
            .ok_or(Error::Incompatible)?
            .to_lowercase()
            .contains(query)
        {
            return Ok(None);
        }
        entry["opened"] = json!(opened);
        Ok(Some((id, entry, bytes)))
    }
    pub(super) async fn drive_entry(
        &self,
        tx: &Transaction<'_>,
        user: &User,
        id: &str,
        descriptor_bytes: &mut usize,
    ) -> Result<Value> {
        self.drive_entry_visibility(tx, user, id, descriptor_bytes, false)
            .await
    }
    pub(super) async fn drive_entry_visibility(
        &self,
        tx: &Transaction<'_>,
        user: &User,
        id: &str,
        descriptor_bytes: &mut usize,
        include_trash: bool,
    ) -> Result<Value> {
        let resource = self
            .require_resource(tx, user, id, Role::Viewer, include_trash)
            .await?;
        let scope = AuthorizedScope::new(self.tenant(), &user.id)?;
        let mut entry = if resource.kind == "folder" {
            self.library_folder_metadata_visibility(tx, user, id, include_trash)
                .await?
        } else if resource.kind == "document" {
            let doc = self.store.metadata_in(tx, &scope, id).await?;
            if doc.app != resource.app {
                return Err(Error::Incompatible);
            }
            let mut entry = self
                .library_metadata_visibility(tx, user, &doc, include_trash)
                .await?;
            entry["sha256"] = json!(doc.content_sha256);
            if doc.app == "drive" {
                *descriptor_bytes = descriptor_bytes
                    .checked_add(doc.size_bytes as usize)
                    .ok_or(Error::Unsupported)?;
                if *descriptor_bytes > MAX_DESCRIPTOR_BYTES {
                    return Err(Error::Unsupported);
                }
                // Read the captured revision, never a later head while composing
                // descriptor size/hash metadata. Attachment bytes are not read.
                let saved = self
                    .store
                    .read_in(tx, &scope, id, Some(doc.revision))
                    .await?;
                let bytes = STANDARD
                    .decode(saved.content_base64)
                    .map_err(|_| Error::Incompatible)?;
                if let Ok(value) = serde_json::from_slice::<Value>(&bytes)
                    && value.get("aether_drive_blob").is_some()
                {
                    let sha = value["aether_drive_blob"]
                        .as_str()
                        .filter(|v| crate::attachments::valid_digest(v))
                        .ok_or(Error::Incompatible)?;
                    let size = value["size"].as_u64().ok_or(Error::Incompatible)?;
                    entry["sha256"] = json!(sha);
                    entry["size"] = json!(size);
                }
            }
            entry
        } else {
            return Err(Error::Incompatible);
        };
        let role = match self
            .require_resource(tx, user, id, Role::Owner, include_trash)
            .await
        {
            Ok(_) => "owner",
            Err(Error::Denied) => {
                if entry["writable"] == true {
                    "editor"
                } else {
                    "viewer"
                }
            }
            Err(e) => return Err(e),
        };
        let versions:i64=tx.query_one("SELECT count(*) FROM aether_access.named_versions WHERE tenant=$1 AND document_id=$2",&[&self.tenant(),&id]).await.map_err(db)?.get(0);
        let structure: i64 = tx
            .query_one(
                "SELECT structure_revision FROM aether_access.resources WHERE tenant=$1 AND id=$2",
                &[&self.tenant(), &id],
            )
            .await
            .map_err(db)?
            .get(0);
        entry["structure_revision"] =
            json!(u32::try_from(structure).map_err(|_| Error::Incompatible)?);
        entry["owner_id"] = json!(resource.owner);
        entry["role"] = json!(role);
        entry["manageable"] = json!(role == "owner");
        entry["trashed"] = json!(resource.trashed);
        entry["versions"] = json!(versions);
        let favorite:bool=tx.query_one("SELECT coalesce((SELECT favorite FROM aether_access.file_favorites WHERE tenant=$1 AND user_id=$2 AND resource=$3),false)",&[&self.tenant(),&user.id,&id]).await.map_err(db)?.get(0);
        entry["favorite"] = json!(favorite);
        entry["mime"] = json!(drive_mime(
            entry["name"].as_str().ok_or(Error::Incompatible)?
        ));
        if include_trash {
            entry
                .as_object_mut()
                .ok_or(Error::Incompatible)?
                .extend(self.drive_recycle_metadata(tx, user, id).await?);
        }
        // Provenance/activity remains unknown until that journal is migrated.
        // Omit those optional fields instead of inventing an author/date/count.
        Ok(entry)
    }
}
fn drive_mime(name: &str) -> &'static str {
    match name
        .rsplit('.')
        .next()
        .unwrap_or("")
        .to_ascii_lowercase()
        .as_str()
    {
        "png" => "image/png",
        "jpg" | "jpeg" => "image/jpeg",
        "gif" => "image/gif",
        "webp" => "image/webp",
        "svg" => "image/svg+xml",
        "pdf" => "application/pdf",
        "txt" => "text/plain",
        "json" => "application/json",
        "mp4" => "video/mp4",
        "webm" => "video/webm",
        "mp3" => "audio/mpeg",
        "wav" => "audio/wav",
        "csv" => "text/csv",
        _ => "application/octet-stream",
    }
}
