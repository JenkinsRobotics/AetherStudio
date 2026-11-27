//! Drive change log: per-tenant commit-ordered seq, subtree logging, access resets.
use super::*;
use base64::{Engine, engine::general_purpose::STANDARD};

async fn seq(f: &Fixture, id: &str) -> i64 {
    f.pool
        .get()
        .await
        .unwrap()
        .query_opt(
            "SELECT seq FROM aether_access.drive_changes WHERE tenant='company' AND resource=$1",
            &[&id],
        )
        .await
        .unwrap()
        .map_or(0, |r| r.get(0))
}
async fn reset(f: &Fixture, user: &str) -> i64 {
    f.pool.get().await.unwrap().query_opt("SELECT seq FROM aether_access.drive_access_resets WHERE tenant='company' AND user_id=$1",&[&user]).await.unwrap().map_or(0, |r| r.get(0))
}
async fn last(f: &Fixture) -> i64 {
    f.pool
        .get()
        .await
        .unwrap()
        .query_opt(
            "SELECT last FROM aether_access.drive_change_cursors WHERE tenant='company'",
            &[],
        )
        .await
        .unwrap()
        .map_or(0, |r| r.get(0))
}
async fn drive(f: &Fixture, action: &str, input: Value) -> Value {
    drive_as(f, "alice", action, input).await
}
async fn drive_as(f: &Fixture, user: &str, action: &str, input: Value) -> Value {
    let r = f
        .client
        .post(format!("{}/api/drive/{action}", f.url))
        .header("origin", &f.url)
        .header("cookie", format!("{COOKIE}={}", token(user)))
        .json(&input)
        .send()
        .await
        .unwrap();
    let status = r.status();
    let body: Value = r.json().await.unwrap();
    assert_eq!(status, 200, "{body}");
    body
}
async fn library(f: &Fixture, action: &str, input: Value) -> Value {
    let r = f.library("alice", action, input).await;
    let status = r.status();
    let body: Value = r.json().await.unwrap();
    assert_eq!(status, 200, "{body}");
    body
}
fn place(parent: Option<&str>) -> Location {
    Location {
        parent: parent.map(str::to_owned),
        ..Location::default()
    }
}
async fn folder(f: &Fixture, id: &str, parent: Option<&str>) {
    f.docs
        .create_named_folder(&token("alice"), id, &place(parent), id)
        .await
        .unwrap();
}
async fn file(f: &Fixture, id: &str, parent: Option<&str>) {
    let mut input = create(id);
    input.location = Some(place(parent));
    f.docs.mutate(&token("alice"), &input).await.unwrap();
}
async fn snap(f: &Fixture) -> [i64; 3] {
    [seq(f, "a").await, seq(f, "b").await, seq(f, "f").await]
}
async fn change(f: &Fixture, id: &str, revision: u32, op: &str, change: Value) {
    let value =
        json!({"operation_id":op,"id":id,"expected_structure_revision":revision,"change":change});
    let r = f.post("alice", "resource-change", value).await;
    let status = r.status();
    assert_eq!(status, 200, "{}", r.text().await.unwrap());
}

#[tokio::test]
#[ignore = "disposable PostgreSQL runner"]
async fn saves_uploads_and_renames_log_the_document() {
    let f = Fixture::new().await;
    let mut last_seen = last(&f).await;
    let begun = drive(
        &f,
        "upload_begin",
        json!({"operation_id":"up","name":"up.bin","size":3}),
    )
    .await;
    let upload = begun["id"].as_str().unwrap();
    drive(
        &f,
        "upload_chunk",
        json!({"upload":upload,"offset":0,"data_base64":STANDARD.encode(b"abc")}),
    )
    .await;
    let done = drive(&f, "upload_finish", json!({"upload":upload})).await;
    let uploaded = done["id"].as_str().unwrap();
    let after_upload = seq(&f, uploaded).await;
    assert!(after_upload > last_seen);
    last_seen = after_upload;
    f.docs
        .mutate(&token("alice"), &create("saved"))
        .await
        .unwrap();
    let created = seq(&f, "saved").await;
    assert!(created > last_seen);
    let saved = library(&f, "save", json!({"app":"map","id":"saved","operation_id":"s1","expected_revision":1,"branch":"Main","data_base64":"eyJuIjoyfQ=="})).await;
    assert_eq!(saved["revision"], 2);
    let after_save = seq(&f, "saved").await;
    assert!(after_save > created);
    let renamed = drive(&f, "rename", json!({"id":"saved","kind":"file","name":"Renamed","expected_revision":2,"operation_id":"rn"})).await;
    assert!(renamed.is_object());
    let after_rename = seq(&f, "saved").await;
    assert!(after_rename > after_save);
    // A branch save leaves Main's head alone, so Drive sees no change.
    let forked = library(&f, "branch_create", json!({"app":"map","id":"saved","operation_id":"fork","expected_revision":3,"from_revision":3,"name":"Experiment"})).await;
    let branch = forked["branch_id"].as_str().unwrap();
    let before = (seq(&f, "saved").await, last(&f).await);
    library(&f, "save", json!({"app":"map","id":"saved","operation_id":"bs","branch":branch,"expected_revision":3,"data_base64":"eyJhIjoxfQ=="})).await;
    assert_eq!((seq(&f, "saved").await, last(&f).await), before);
}

#[tokio::test]
#[ignore = "disposable PostgreSQL runner"]
async fn folder_trash_restore_and_move_log_the_subtree() {
    let f = Fixture::new().await;
    folder(&f, "a", None).await;
    folder(&f, "b", Some("a")).await;
    file(&f, "f", Some("b")).await;
    folder(&f, "dest", None).await;
    let base = snap(&f).await;
    change(&f, "a", 1, "trash-a", json!({"kind":"trash"})).await;
    let trashed = snap(&f).await;
    assert!(
        trashed.iter().zip(base).all(|(n, o)| *n > o),
        "{trashed:?} {base:?}"
    );
    change(&f, "a", 2, "restore-a", json!({"kind":"restore"})).await;
    let restored = snap(&f).await;
    assert!(
        restored.iter().zip(trashed).all(|(n, o)| *n > o),
        "{restored:?} {trashed:?}"
    );
    let a_before = seq(&f, "a").await;
    change(
        &f,
        "b",
        1,
        "move-b",
        json!({"kind":"move","destination":place(Some("dest"))}),
    )
    .await;
    let moved = snap(&f).await;
    assert_eq!(moved[0], a_before, "the old parent is not logged");
    assert!(moved[1] > restored[1] && moved[2] > restored[2]);
    assert!(
        seq(&f, "dest").await < moved[1],
        "the destination is not logged"
    );
}

#[tokio::test]
#[ignore = "disposable PostgreSQL runner"]
async fn sharing_and_membership_changes_reset_the_affected_user() {
    let f = Fixture::new().await;
    file(&f, "shared", None).await;
    assert_eq!(reset(&f, "bob").await, 0);
    f.docs
        .grant(&token("alice"), "shared", "bob", Some(Role::Viewer))
        .await
        .unwrap();
    let granted = reset(&f, "bob").await;
    assert!(granted > 0);
    assert_eq!(reset(&f, "eve").await, 0);
    f.docs
        .grant(&token("alice"), "shared", "bob", None)
        .await
        .unwrap();
    assert!(reset(&f, "bob").await > granted);
    assert_eq!(f.post("admin","directory",json!({"action":"create_organization","id":"design","name":"Design","default_workspace_id":"design-ws"})).await.status(),200);
    f.docs
        .set_organization_member(&token("admin"), "design", "eve", Some("member"))
        .await
        .unwrap();
    let star = reset(&f, "*").await;
    assert!(star > 0, "creating an organization resets everyone");
    assert_eq!(f.post("admin","directory",json!({"action":"workspace_member","organization":"design","workspace":"design-ws","user":"eve","role":"viewer"})).await.status(),200);
    assert!(reset(&f, "eve").await > 0);
    assert_eq!(
        reset(&f, "*").await,
        star,
        "a membership change resets only that user"
    );
    let before = last(&f).await;
    f.sql("UPDATE aether_access.workspaces SET name='Renamed' WHERE id='design-ws'")
        .await;
    let renamed = reset(&f, "*").await;
    assert!(renamed > before);
    // An unvisited link grants nothing; the visit resets the visitor.
    let link = drive(&f, "link_create", json!({"id":"shared","role":"viewer","days":7,"token":"A".repeat(43),"operation_id":"issue"})).await;
    assert_eq!(reset(&f, "*").await, renamed, "issuing a link resets no one");
    let bob_before = reset(&f, "bob").await;
    drive_as(&f, "bob", "redeem", json!({"token":"A".repeat(43)})).await;
    let visited = reset(&f, "bob").await;
    assert!(visited > bob_before);
    let eve_before = reset(&f, "eve").await;
    drive(
        &f,
        "link_revoke",
        json!({"id":"shared","link":link["id"],"operation_id":"revoke"}),
    )
    .await;
    assert!(reset(&f, "bob").await > visited, "revoking resets its visitors");
    assert_eq!(reset(&f, "eve").await, eve_before);
    assert_eq!(reset(&f, "*").await, renamed, "and no one else");
}

#[tokio::test]
#[ignore = "disposable PostgreSQL runner"]
async fn drive_seq_is_allocated_at_commit_after_content_io() {
    let f = Fixture::new().await;
    file(&f, "x", None).await;
    let before = last(&f).await;
    assert!(before > 0);
    let mut writer = f.pool.get().await.unwrap();
    let tx = writer.transaction().await.unwrap();
    // insert_resource runs before the store writes content.
    tx.execute("INSERT INTO aether_access.resources(tenant,id,organization,owner,kind,app) SELECT tenant,'probe',organization,owner,kind,app FROM aether_access.resources WHERE tenant='company' AND id='x'", &[]).await.unwrap();
    // While that content IO would run, another writer can still take the drive cursor.
    let mut other = f.pool.get().await.unwrap();
    let probe = other.transaction().await.unwrap();
    probe
        .batch_execute("SET LOCAL lock_timeout='500ms'; UPDATE aether_access.drive_change_cursors SET last=last WHERE tenant='company'")
        .await
        .expect("the drive cursor row is not held before commit");
    probe.rollback().await.unwrap();
    tx.commit().await.unwrap();
    assert!(seq(&f, "probe").await > before);
    let c = f.pool.get().await.unwrap();
    let triggers: Vec<(String, bool)> = c
        .query("SELECT tgname::text, tgdeferrable AND tginitdeferred FROM pg_trigger WHERE tgname::text LIKE 'drive\\_%' ORDER BY 1", &[])
        .await
        .unwrap()
        .iter()
        .map(|r| (r.get(0), r.get(1)))
        .collect();
    assert!(triggers.len() >= 10, "{triggers:?}");
    assert!(
        triggers.iter().all(|(_, deferred)| *deferred),
        "every drive trigger fires at commit: {triggers:?}"
    );
}

#[tokio::test]
#[ignore = "disposable PostgreSQL runner"]
async fn seq_is_per_tenant_and_strictly_increasing() {
    let f = Fixture::new().await;
    let start = last(&f).await;
    let mut seqs = Vec::new();
    for n in 0..10 {
        let id = format!("doc{n}");
        f.docs.mutate(&token("alice"), &create(&id)).await.unwrap();
        seqs.push(seq(&f, &id).await);
        let folder_id = format!("fold{n}");
        folder(&f, &folder_id, None).await;
        seqs.push(seq(&f, &folder_id).await);
    }
    assert_eq!(seqs.len(), 20);
    assert!(seqs.windows(2).all(|w| w[0] < w[1]), "{seqs:?}");
    assert!(seqs[0] > start);
    assert_eq!(last(&f).await, *seqs.iter().max().unwrap());
    let rows: i64 = f
        .pool
        .get()
        .await
        .unwrap()
        .query_one(
            "SELECT count(DISTINCT seq) FROM aether_access.drive_changes WHERE tenant='company'",
            &[],
        )
        .await
        .unwrap()
        .get(0);
    assert_eq!(
        rows,
        i64::try_from(
            f.pool
                .get()
                .await
                .unwrap()
                .query_one("SELECT count(*) FROM aether_access.drive_changes", &[])
                .await
                .unwrap()
                .get::<_, i64>(0)
        )
        .unwrap()
    );
}

#[tokio::test]
#[ignore = "disposable PostgreSQL runner"]
async fn documents_upgrade_from_28_adds_drive_change_log() {
    let f = Fixture::new().await;
    f.docs
        .mutate(&token("alice"), &create("before"))
        .await
        .unwrap();
    let source = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("src/documents");
    let mut files: Vec<_> = std::fs::read_dir(&source)
        .unwrap()
        .map(|v| v.unwrap().path())
        .filter(|p| {
            let name = p.file_name().unwrap().to_str().unwrap();
            name.get(..3)
                .and_then(|v| v.parse::<u32>().ok())
                .is_some_and(|v| v <= 28)
                && name.ends_with(".sql")
        })
        .collect();
    files.sort();
    files.insert(0, source.join("schema.sql"));
    let mut hash = Sha256::new();
    for file in files {
        hash.update(std::fs::read(file).unwrap());
    }
    f.sql(DROP_DRIVE_CHANGES).await;
    f.sql(&format!(
        "UPDATE aether_access.schema_state SET version=28,checksum='{:x}'",
        hash.finalize()
    ))
    .await;
    assert!(f.docs.check_schema().await.is_err());
    f.docs.migrate().await.unwrap();
    f.docs.check_schema().await.unwrap();
    let version: i32 = f
        .pool
        .get()
        .await
        .unwrap()
        .query_one("SELECT version FROM aether_access.schema_state", &[])
        .await
        .unwrap()
        .get(0);
    assert_eq!(version, 29);
    f.docs
        .mutate(&token("alice"), &create("after"))
        .await
        .unwrap();
    assert!(seq(&f, "after").await > 0);
    assert_eq!(
        seq(&f, "before").await,
        0,
        "history before the upgrade is not backfilled"
    );
    f.docs
        .grant(&token("alice"), "after", "bob", Some(Role::Viewer))
        .await
        .unwrap();
    assert!(reset(&f, "bob").await > 0);
}

// --- `changes`: the feed a sync device reads ---
use super::drive_sync_access::{access, sync_token};
use std::collections::BTreeSet;

async fn device(f: &Fixture, name: &str) -> String {
    access(&sync_token(f, name).await.1)
}
async fn changes_raw(
    f: &Fixture,
    token: &str,
    cursor: Option<&str>,
    limit: Option<u32>,
) -> reqwest::Response {
    let mut body = json!({"cursor":cursor});
    if let Some(limit) = limit {
        body["limit"] = json!(limit);
    }
    f.client
        .post(format!("{}/api/drive/changes", f.url))
        .header("authorization", format!("Bearer {token}"))
        .json(&body)
        .send()
        .await
        .unwrap()
}
#[derive(Default)]
struct Pulled {
    first_reset: bool,
    resets: Vec<bool>,
    items: Vec<Value>,
    removed: Vec<(String, String)>,
    unavailable: Vec<String>,
    cursor: String,
    raw: String,
}
impl Pulled {
    fn ids(&self) -> BTreeSet<String> {
        self.items
            .iter()
            .map(|i| i["id"].as_str().unwrap().to_owned())
            .collect()
    }
    fn item(&self, id: &str) -> &Value {
        self.items.iter().find(|i| i["id"] == id).unwrap()
    }
    fn removed(&self, id: &str) -> Option<&str> {
        self.removed
            .iter()
            .find(|(i, _)| i == id)
            .map(|(_, r)| r.as_str())
    }
}
/// One page.
async fn page(f: &Fixture, token: &str, cursor: Option<&str>, limit: u32) -> Value {
    let r = changes_raw(f, token, cursor, Some(limit)).await;
    let status = r.status();
    let body: Value = r.json().await.unwrap();
    assert_eq!(status, 200, "{body}");
    body
}
/// Follow `has_more` to the end.
async fn pull(f: &Fixture, token: &str, cursor: Option<&str>, limit: u32) -> Pulled {
    let mut out = Pulled::default();
    let mut cursor = cursor.map(str::to_owned);
    for n in 0..1000 {
        let body = page(f, token, cursor.as_deref(), limit).await;
        if n == 0 {
            out.first_reset = body["reset"] == true;
        }
        out.resets.push(body["reset"] == true);
        out.raw.push_str(&body.to_string());
        out.items.extend(body["items"].as_array().unwrap().clone());
        for u in body["unavailable"].as_array().unwrap() {
            out.unavailable.push(u.as_str().unwrap().into());
        }
        for r in body["removed"].as_array().unwrap() {
            out.removed.push((
                r["id"].as_str().unwrap().into(),
                r["reason"].as_str().unwrap().into(),
            ));
        }
        out.cursor = body["cursor"].as_str().unwrap().into();
        cursor = Some(out.cursor.clone());
        if body["has_more"] != true {
            return out;
        }
    }
    panic!("has_more never ended");
}
fn set(ids: &[&str]) -> BTreeSet<String> {
    ids.iter().map(|s| (*s).to_owned()).collect()
}
async fn bob_file(f: &Fixture, id: &str, shared: bool) {
    f.docs.mutate(&token("bob"), &create(id)).await.unwrap();
    if shared {
        f.docs
            .grant(&token("bob"), id, "alice", Some(Role::Viewer))
            .await
            .unwrap();
    }
}
async fn bob_saves(f: &Fixture, id: &str, op: &str, revision: u32, data: &str) {
    let r = f.library("bob", "save", json!({"app":"map","id":id,"operation_id":op,"expected_revision":revision,"branch":"Main","data_base64":data})).await;
    let status = r.status();
    assert_eq!(status, 200, "{}", r.text().await.unwrap());
}
/// Alice: folder `fold` holding `inf`, root file `mine`, workspace file `wf`.
/// Bob: `bobs` (shared with alice, rev 1) and `bobprivate`.
async fn seeded() -> (Fixture, String) {
    let f = Fixture::new().await;
    folder(&f, "fold", None).await;
    file(&f, "inf", Some("fold")).await;
    file(&f, "mine", None).await;
    let mut input = create("wf");
    input.location = Some(Location {
        workspace: Some("shared".into()),
        ..Location::default()
    });
    f.docs.mutate(&token("alice"), &input).await.unwrap();
    bob_file(&f, "bobs", true).await;
    bob_file(&f, "bobprivate", false).await;
    let d = device(&f, "Laptop").await;
    (f, d)
}

#[tokio::test]
#[ignore = "disposable PostgreSQL runner"]
async fn first_call_resyncs_everything_visible_then_goes_incremental() {
    let (f, d) = seeded().await;
    let all = pull(&f, &d, None, 2).await;
    assert!(all.first_reset);
    assert!(all.resets.len() >= 3, "{:?}", all.resets);
    assert!(
        all.resets[1..].iter().all(|r| !r),
        "only the page that starts a resync is a reset: {:?}",
        all.resets
    );
    assert_eq!(all.ids(), set(&["fold", "inf", "mine", "wf", "bobs"]));
    assert_eq!(all.items.len(), 5, "no id twice");
    assert!(!all.raw.contains("bobprivate"));
    assert!(all.removed.is_empty());
    assert!(all.cursor.starts_with("c."), "{}", all.cursor);
    assert_eq!(all.item("fold")["kind"], "folder");
    assert_eq!(all.item("bobs")["revision"], 1);
    assert!(all.item("bobs")["sha256"].is_string());
    let next = page(&f, &d, Some(&all.cursor), 50).await;
    assert_eq!(next["reset"], false);
    assert_eq!(next["items"], json!([]));
    assert_eq!(next["removed"], json!([]));
    assert_eq!(next["has_more"], false);
}

#[tokio::test]
#[ignore = "disposable PostgreSQL runner"]
async fn incremental_reports_new_changed_and_trashed_items() {
    let (f, d) = seeded().await;
    let synced = pull(&f, &d, None, 100).await;
    let before = synced.item("bobs")["sha256"].clone();
    bob_saves(&f, "bobs", "s1", 1, "eyJuIjoyfQ==").await;
    drive(&f, "rename", json!({"id":"fold","kind":"folder","name":"Renamed","expected_revision":1,"operation_id":"rn"})).await;
    change(&f, "mine", 1, "trash-mine", json!({"kind":"trash"})).await;
    let inc = pull(&f, &d, Some(&synced.cursor), 100).await;
    assert!(!inc.first_reset);
    assert_eq!(inc.item("bobs")["revision"], 2);
    assert_ne!(inc.item("bobs")["sha256"], before);
    assert_eq!(inc.item("fold")["name"], "Renamed");
    assert!(!inc.ids().contains("mine"));
    assert_eq!(inc.removed("mine"), Some("trashed"));
    assert!(!inc.raw.contains("bobprivate"));
}

#[tokio::test]
#[ignore = "disposable PostgreSQL runner"]
async fn revoked_share_reports_gone_only_for_ids_this_device_had() {
    let (f, d) = seeded().await;
    let synced = pull(&f, &d, None, 100).await;
    f.docs
        .grant(&token("bob"), "bobs", "alice", None)
        .await
        .unwrap();
    bob_saves(&f, "bobprivate", "p1", 1, "eyJuIjoyfQ==").await;
    let after = pull(&f, &d, Some(&synced.cursor), 2).await;
    assert!(after.first_reset);
    assert_eq!(after.removed("bobs"), Some("gone"));
    assert_eq!(after.removed.len(), 1);
    assert!(!after.ids().contains("bobs"));
    assert!(!after.raw.contains("bobprivate"));
    assert!(after.cursor.starts_with("c."));
    let again = page(&f, &d, Some(&after.cursor), 50).await;
    assert_eq!(again["removed"], json!([]), "reported once");
    assert_eq!(again["reset"], false);
}

#[tokio::test]
#[ignore = "disposable PostgreSQL runner"]
async fn restored_folder_returns_with_its_contents() {
    let f = Fixture::new().await;
    folder(&f, "a", None).await;
    folder(&f, "b", Some("a")).await;
    file(&f, "f", Some("b")).await;
    let d = device(&f, "Laptop").await;
    let synced = pull(&f, &d, None, 100).await;
    assert_eq!(synced.ids(), set(&["a", "b", "f"]));
    change(&f, "a", 1, "trash-a", json!({"kind":"trash"})).await;
    let trashed = pull(&f, &d, Some(&synced.cursor), 100).await;
    assert!(trashed.items.is_empty());
    for id in ["a", "b", "f"] {
        assert_eq!(trashed.removed(id), Some("trashed"), "{id}");
    }
    change(&f, "a", 2, "restore-a", json!({"kind":"restore"})).await;
    let restored = pull(&f, &d, Some(&trashed.cursor), 100).await;
    assert_eq!(restored.ids(), set(&["a", "b", "f"]));
    assert!(restored.removed.is_empty());
}

#[tokio::test]
#[ignore = "disposable PostgreSQL runner"]
async fn edits_during_a_resync_arrive_afterwards() {
    let (f, d) = seeded().await;
    let first = page(&f, &d, None, 1).await;
    assert_eq!(first["has_more"], true);
    assert!(first["cursor"].as_str().unwrap().starts_with("r."));
    bob_saves(&f, "bobs", "s1", 1, "eyJuIjoyfQ==").await;
    let rest = pull(&f, &d, first["cursor"].as_str(), 1).await;
    assert!(rest.cursor.starts_with("c."));
    let inc = page(&f, &d, Some(&rest.cursor), 50).await;
    let bobs = inc["items"]
        .as_array()
        .unwrap()
        .iter()
        .find(|i| i["id"] == "bobs")
        .expect("the edit arrives after the resync");
    assert_eq!(bobs["revision"], 2);
}

#[tokio::test]
#[ignore = "disposable PostgreSQL runner"]
async fn bad_cursors_are_rejected() {
    let (f, d) = seeded().await;
    let last = last(&f).await;
    let too_far = format!("c.{}", last + 1000);
    for bad in [
        "x",
        "",
        "c.-1",
        "c.",
        "c.01",
        "c.1.2",
        "c.+1",
        "r.1",
        "r.x",
        "r.1.",
        "r.1.mine",
        "r.99999999",
        too_far.as_str(),
    ] {
        assert_eq!(
            changes_raw(&f, &d, Some(bad), None).await.status(),
            400,
            "{bad:?}"
        );
    }
    for limit in [0, 501] {
        assert_eq!(changes_raw(&f, &d, None, Some(limit)).await.status(), 400);
    }
    let cookie = f
        .client
        .post(format!("{}/api/drive/changes", f.url))
        .header("origin", &f.url)
        .header("cookie", format!("{COOKIE}={}", token("alice")))
        .json(&json!({"cursor":null}))
        .send()
        .await
        .unwrap();
    assert_eq!(cookie.status(), 403);
}

#[tokio::test]
#[ignore = "disposable PostgreSQL runner"]
async fn two_devices_track_their_own_sets() {
    let (f, one) = seeded().await;
    let two = device(&f, "Desktop").await;
    let synced = pull(&f, &one, None, 100).await;
    f.docs
        .grant(&token("bob"), "bobs", "alice", None)
        .await
        .unwrap();
    let after = pull(&f, &one, Some(&synced.cursor), 100).await;
    assert_eq!(after.removed("bobs"), Some("gone"));
    let fresh = pull(&f, &two, None, 100).await;
    assert!(!fresh.raw.contains("bobs"));
    assert!(fresh.removed.is_empty());
    assert_eq!(fresh.ids(), set(&["fold", "inf", "mine", "wf"]));
}

#[tokio::test]
#[ignore = "disposable PostgreSQL runner"]
async fn resync_cursor_never_names_an_invisible_id() {
    let (f, d) = seeded().await;
    for n in 0..2100 {
        f.docs
            .mutate(&token("bob"), &create(&format!("bobpriv-{n}")))
            .await
            .unwrap();
    }
    let all = pull(&f, &d, None, 1).await;
    assert!(
        !all.raw.contains("bobpriv-"),
        "a private id left the server"
    );
    assert_eq!(all.ids(), set(&["fold", "inf", "mine", "wf", "bobs"]));
    // A cursor that carries an id is not a cursor.
    let first = page(&f, &d, None, 1).await;
    let cursor = first["cursor"].as_str().unwrap().to_owned();
    assert!(cursor.starts_with("r."));
    for forged in [
        format!("{cursor}.bobpriv-5"),
        format!("{cursor}."),
        "r.1.7".to_owned(),
        format!("r.{}.9", cursor.split('.').nth(1).unwrap()),
    ] {
        assert_eq!(
            changes_raw(&f, &d, Some(&forged), Some(1)).await.status(),
            400,
            "{forged}"
        );
    }
}

#[tokio::test]
#[ignore = "disposable PostgreSQL runner"]
async fn a_resync_page_can_be_retried_after_a_lost_response() {
    let (f, d) = seeded().await;
    let p0 = page(&f, &d, None, 1).await;
    let c0 = p0["cursor"].as_str().unwrap().to_owned();
    let p1 = page(&f, &d, Some(&c0), 1).await;
    // The response was lost: the client sends the same cursor again.
    let again = page(&f, &d, Some(&c0), 1).await;
    assert_eq!(again["items"], p1["items"]);
    assert_eq!(again["cursor"], p1["cursor"]);
    let mut ids = BTreeSet::new();
    for p in [&p0, &again] {
        for i in p["items"].as_array().unwrap() {
            ids.insert(i["id"].as_str().unwrap().to_owned());
        }
    }
    let rest = pull(&f, &d, again["cursor"].as_str(), 1).await;
    ids.extend(rest.ids());
    assert_eq!(ids, set(&["fold", "inf", "mine", "wf", "bobs"]));
    assert!(rest.removed.is_empty(), "{:?}", rest.removed);
    // Two pages back is neither the current page nor a retry of it.
    let old = page(&f, &d, None, 1).await;
    let c = old["cursor"].as_str().unwrap().to_owned();
    page(&f, &d, Some(&c), 1).await;
    let c2 = page(&f, &d, Some(&c), 1).await["cursor"]
        .as_str()
        .unwrap()
        .to_owned();
    page(&f, &d, Some(&c2), 1).await;
    assert_eq!(changes_raw(&f, &d, Some(&c), Some(1)).await.status(), 400);
}

#[tokio::test]
#[ignore = "disposable PostgreSQL runner"]
async fn an_unreadable_item_is_listed_and_does_not_stop_the_feed() {
    let (f, d) = seeded().await;
    let begun = drive(
        &f,
        "upload_begin",
        json!({"operation_id":"up","name":"up.bin","size":3}),
    )
    .await;
    let upload = begun["id"].as_str().unwrap();
    drive(
        &f,
        "upload_chunk",
        json!({"upload":upload,"offset":0,"data_base64":STANDARD.encode(b"abc")}),
    )
    .await;
    let done = drive(&f, "upload_finish", json!({"upload":upload})).await;
    let bad = done["id"].as_str().unwrap().to_owned();
    f.sql(&format!(
        "UPDATE aether_access.resources SET app='map' WHERE id='{bad}'"
    ))
    .await;
    let all = pull(&f, &d, None, 2).await;
    assert_eq!(all.unavailable, [bad.clone()]);
    assert_eq!(all.ids(), set(&["fold", "inf", "mine", "wf", "bobs"]));
    assert!(all.cursor.starts_with("c."));
    bob_saves(&f, "bobs", "s1", 1, "eyJuIjoyfQ==").await;
    f.sql(&format!(
        "UPDATE aether_access.resources SET structure_revision=structure_revision+1 WHERE id='{bad}'"
    ))
    .await;
    let inc = pull(&f, &d, Some(&all.cursor), 50).await;
    assert_eq!(inc.unavailable, [bad]);
    assert_eq!(inc.item("bobs")["revision"], 2);
    assert!(inc.cursor.starts_with("c."));
}

#[tokio::test]
#[ignore = "disposable PostgreSQL runner"]
async fn the_final_sweep_is_paged_by_limit() {
    let (f, d) = seeded().await;
    let mut shared = vec!["bobs".to_owned()];
    for n in 0..4 {
        let id = format!("bobshare{n}");
        bob_file(&f, &id, true).await;
        shared.push(id);
    }
    let synced = pull(&f, &d, None, 100).await;
    for id in &shared {
        assert!(synced.ids().contains(id));
        f.docs
            .grant(&token("bob"), id, "alice", None)
            .await
            .unwrap();
    }
    let mut cursor = synced.cursor.clone();
    let mut removed = BTreeSet::new();
    let mut sweeping = 0;
    for _ in 0..100 {
        let body = page(&f, &d, Some(&cursor), 2).await;
        let gone = body["removed"].as_array().unwrap();
        assert!(gone.len() <= 2, "{body}");
        if !gone.is_empty() {
            sweeping += 1;
        }
        for r in gone {
            assert_eq!(r["reason"], "gone");
            assert!(removed.insert(r["id"].as_str().unwrap().to_owned()), "{r}");
        }
        cursor = body["cursor"].as_str().unwrap().to_owned();
        if body["has_more"] != true {
            break;
        }
        assert!(cursor.starts_with("r."), "{cursor}");
    }
    assert!(cursor.starts_with("c."), "{cursor}");
    assert_eq!(removed, shared.iter().cloned().collect::<BTreeSet<_>>());
    assert!(sweeping >= 3, "{sweeping}");
    let rows: i64 = f
        .pool
        .get()
        .await
        .unwrap()
        .query_one("SELECT count(*) FROM aether_access.drive_sync_positions", &[])
        .await
        .unwrap()
        .get(0);
    assert_eq!(rows, 0, "the position goes once the stale set is empty");
}

#[tokio::test]
#[ignore = "disposable PostgreSQL runner"]
async fn revoking_a_device_drops_its_resync_position() {
    use super::drive_sync_access::{devices, revoke};
    let (f, d) = seeded().await;
    let first = page(&f, &d, None, 1).await;
    assert_eq!(first["has_more"], true);
    let count = |sql: &'static str| {
        let pool = f.pool.clone();
        async move {
            pool.get()
                .await
                .unwrap()
                .query_one(sql, &[])
                .await
                .unwrap()
                .get::<_, i64>(0)
        }
    };
    assert_eq!(
        count("SELECT count(*) FROM aether_access.drive_sync_positions").await,
        1
    );
    let id = devices(&f, "alice", false).await[0]["id"]
        .as_str()
        .unwrap()
        .to_owned();
    assert_eq!(revoke(&f, "alice", &id).await.status(), 200);
    assert_eq!(
        count("SELECT count(*) FROM aether_access.drive_sync_positions").await,
        0
    );
    assert_eq!(
        count("SELECT count(*) FROM aether_access.drive_sync_items").await,
        0
    );
}

fn bearer(
    f: &Fixture,
    method: reqwest::Method,
    path: &str,
    token: &str,
) -> reqwest::RequestBuilder {
    f.client
        .request(method, format!("{}{path}", f.url))
        .header("authorization", format!("Bearer {token}"))
}

struct Live {
    response: reqwest::Response,
    buffer: String,
}
impl Live {
    async fn open(f: &Fixture, token: &str) -> Self {
        // The fixture client has a 15 s total timeout; a stream outlives it.
        let client = reqwest::Client::builder().no_proxy().build().unwrap();
        let response = client
            .get(format!("{}/api/drive/changes/stream", f.url))
            .header("authorization", format!("Bearer {token}"))
            .send()
            .await
            .unwrap();
        assert_eq!(response.status(), 200);
        assert!(
            response.headers()["content-type"]
                .to_str()
                .unwrap()
                .starts_with("text/event-stream")
        );
        assert_eq!(response.headers()["x-accel-buffering"], "no");
        Self {
            response,
            buffer: String::new(),
        }
    }
    /// The next frame (comments included), or None once the stream closed.
    async fn frame(&mut self, within: Duration) -> Option<String> {
        tokio::time::timeout(within, async {
            loop {
                if let Some(end) = self.buffer.find("\n\n") {
                    return Some(self.buffer.drain(..end + 2).collect());
                }
                let bytes = self.response.chunk().await.unwrap()?;
                self.buffer.push_str(std::str::from_utf8(&bytes).unwrap());
            }
        })
        .await
        .expect("a frame or a close in time")
    }
    async fn changed(&mut self, within: Duration) {
        let frame = self.frame(within).await.expect("stream stays open");
        assert_eq!(frame, "event: changed\ndata: {}\n\n");
    }
}

#[tokio::test]
#[ignore = "disposable PostgreSQL runner"]
async fn drive_stream_pings_on_change_and_heartbeats() {
    let (f, d) = seeded().await;
    let mut live = Live::open(&f, &d).await;
    // Connect pings at once; nothing else is pending.
    live.changed(Duration::from_secs(5)).await;
    let mut at = std::time::Instant::now();
    // Received pings are at least 2 s apart (less a little delivery jitter).
    let spaced = |at: std::time::Instant| {
        let gap = at.elapsed();
        assert!(gap >= Duration::from_millis(1800), "pinged again after {gap:?}");
    };
    // The real LISTEN path: the SQL NOTIFY payload must equal the Rust key.
    bob_saves(&f, "bobs", "s1", 1, "eyJuIjoyfQ==").await;
    live.changed(Duration::from_secs(5)).await;
    spaced(at);
    at = std::time::Instant::now();
    // A burst coalesces into one ping per 2 s.
    for (n, rev) in [(2, 2), (3, 3), (4, 4)] {
        bob_saves(&f, "bobs", &format!("s{n}"), rev, "eyJuIjoyfQ==").await;
    }
    live.changed(Duration::from_secs(5)).await;
    spaced(at);
    at = std::time::Instant::now();
    // Idle: a heartbeat comment within one interval (after any pending coalesced ping).
    loop {
        let frame = live.frame(Duration::from_secs(30)).await.unwrap();
        if frame == ": ok\n\n" {
            break;
        }
        assert_eq!(frame, "event: changed\ndata: {}\n\n");
        spaced(at);
        at = std::time::Instant::now();
    }
}

#[tokio::test]
#[ignore = "disposable PostgreSQL runner"]
async fn drive_stream_ends_when_the_device_is_revoked() {
    let f = Fixture::new().await;
    let d = device(&f, "Laptop").await;
    let mut live = Live::open(&f, &d).await;
    live.changed(Duration::from_secs(5)).await;
    f.sql("UPDATE aether_identity.sync_devices SET revoked=true")
        .await;
    let frame = live.frame(Duration::from_secs(30)).await.unwrap();
    assert_eq!(frame, "event: unavailable\ndata: {\"reconnect\":true}\n\n");
    assert!(live.frame(Duration::from_secs(5)).await.is_none());
}

#[tokio::test]
#[ignore = "disposable PostgreSQL runner"]
async fn drive_stream_needs_a_device_token() {
    let f = Fixture::new().await;
    let url = format!("{}/api/drive/changes/stream", f.url);
    let cookie = f
        .client
        .get(&url)
        .header("cookie", format!("{COOKIE}={}", token("alice")))
        .send()
        .await
        .unwrap();
    assert_eq!(cookie.status(), 403);
    assert_eq!(f.client.get(&url).send().await.unwrap().status(), 401);
}

#[tokio::test]
#[ignore = "disposable PostgreSQL runner"]
async fn drive_stream_capacity_is_bounded_and_released_on_disconnect() {
    let f = Fixture::with_stream_capacity(1).await;
    let d = device(&f, "Laptop").await;
    let mut first = Live::open(&f, &d).await;
    first.changed(Duration::from_secs(5)).await;
    let second = bearer(&f, reqwest::Method::GET, "/api/drive/changes/stream", &d)
        .send()
        .await
        .unwrap();
    assert_eq!(second.status(), 429);
    drop(first);
    for _ in 0..50 {
        let again = bearer(&f, reqwest::Method::GET, "/api/drive/changes/stream", &d)
            .send()
            .await
            .unwrap();
        if again.status() == 200 {
            return;
        }
        tokio::time::sleep(Duration::from_millis(100)).await;
    }
    panic!("the permit was never released");
}
