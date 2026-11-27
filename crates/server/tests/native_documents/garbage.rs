use super::*;
use base64::Engine;
use std::time::{Duration, SystemTime};

fn object(f: &Fixture, area: &str, digest: &str, age: Duration) -> std::path::PathBuf {
    let tenant = format!("{:x}", Sha256::digest("company"));
    let dir = f._objects.path().join(area).join(tenant);
    std::fs::create_dir_all(&dir).unwrap();
    let path = dir.join(digest);
    std::fs::write(&path, b"orphan").unwrap();
    std::fs::File::options()
        .write(true)
        .open(&path)
        .unwrap()
        .set_modified(SystemTime::now() - age)
        .unwrap();
    path
}

#[tokio::test]
#[ignore = "disposable PostgreSQL runner"]
async fn garbage_collection_removes_only_old_unreferenced_content() {
    let f = Fixture::new().await;
    let created = f.docs.mutate(&token("alice"), &mutation(json!({"operation_id":"gc-create","document_id":"kept","change":{"kind":"create","app":"map","name":"Kept","content_base64":"e30="}}))).await.unwrap();
    let day = Duration::from_secs(25 * 60 * 60);
    let old_revision = object(&f, "v1", &"a".repeat(64), day);
    let old_chunk = object(&f, "uploads-v1", &"b".repeat(64), day);
    let fresh = object(&f, "v1", &"c".repeat(64), Duration::from_secs(60));
    let ignored = object(&f, "v1", "not-a-digest", day);
    let scope = aether_store::hosted::AuthorizedScope::new("company", "gc-audit").unwrap();
    let store = HostedStore::new(
        f.pool.clone(),
        ContentStore::local(f._objects.path()).unwrap(),
    );
    let before = store.verify(&scope).await.unwrap();

    let dry = f
        .docs
        .collect_garbage(aether_server::documents::garbage::GRACE, false)
        .await
        .unwrap();
    assert_eq!(dry["unreferenced_eligible"], 2, "{dry}");
    assert_eq!(dry["unreferenced_recent"], 1);
    assert_eq!(dry["referenced"], 1);
    assert_eq!(dry["deleted"], 0);
    assert!(old_revision.exists() && old_chunk.exists());

    let applied = f
        .docs
        .collect_garbage(aether_server::documents::garbage::GRACE, true)
        .await
        .unwrap();
    assert_eq!(applied["deleted"], 2, "{applied}");
    assert!(!old_revision.exists() && !old_chunk.exists());
    assert!(
        fresh.exists(),
        "a recent object may belong to an in-flight save"
    );
    assert!(ignored.exists(), "non-digest names are never touched");
    // The document's own content and every integrity count are unchanged.
    let after = store.verify(&scope).await.unwrap();
    assert_eq!(
        (
            after.documents,
            after.revisions,
            after.blobs,
            after.operations
        ),
        (
            before.documents,
            before.revisions,
            before.blobs,
            before.operations
        )
    );
    let read = f.docs.read(&token("alice"), "kept", None).await.unwrap();
    assert_eq!(read.document.revision, created.document.revision);
}

async fn admin_post(f: &Fixture, user: &str, route: &str, body: Value) -> reqwest::Response {
    f.client
        .post(format!("{}{route}", f.url))
        .header("origin", &f.url)
        .header("cookie", format!("{COOKIE}={}", token(user)))
        .json(&body)
        .send()
        .await
        .unwrap()
}

#[tokio::test]
#[ignore = "disposable PostgreSQL runner"]
async fn storage_quota_refuses_new_bytes_over_the_limit_and_reports_usage() {
    let f = Fixture::new().await;
    let created = f.library("alice", "create", json!({"app":"map","operation_id":"quota-create","kind":"file","name":"Quota.aethermap","scope":"personal","data_base64":"e30="})).await;
    assert_eq!(created.status(), 200);
    let file: Value = created.json().await.unwrap();
    let id = file["id"].as_str().unwrap().to_owned();
    // Non-admins cannot change quotas.
    assert_ne!(
        admin_post(
            &f,
            "alice",
            "/api/admin/storage-quota",
            json!({"organization":"default","quota_bytes":0})
        )
        .await
        .status(),
        200
    );
    let set = admin_post(
        &f,
        "admin",
        "/api/admin/storage-quota",
        json!({"organization":"default","quota_bytes":1024}),
    )
    .await;
    assert_eq!(set.status(), 200);
    let report: Value = set.json().await.unwrap();
    let default = report["organizations"]
        .as_array()
        .unwrap()
        .iter()
        .find(|o| o["id"] == "default")
        .unwrap()
        .clone();
    assert_eq!(default["quota_bytes"], 1024);
    assert!(default["used_bytes"].as_i64().unwrap() > 0);

    let big = base64::engine::general_purpose::STANDARD.encode(vec![b'x'; 4096]);
    let refused = f.library("alice", "save", json!({"app":"map","id":id,"operation_id":"quota-save","expected_revision":1,"data_base64":big})).await;
    assert_eq!(refused.status(), 413);
    let body: Value = refused.json().await.unwrap();
    assert_eq!(body["code"], "quota_exceeded", "{body}");
    assert_eq!(body["execution"], "rejected");
    let read: Value = f
        .library("alice", "read", json!({"app":"map","id":id}))
        .await
        .json()
        .await
        .unwrap();
    assert_eq!(read["revision"], 1, "nothing was written");

    assert_eq!(
        admin_post(
            &f,
            "admin",
            "/api/admin/storage-quota",
            json!({"organization":"default","quota_bytes":null})
        )
        .await
        .status(),
        200
    );
    let saved = f.library("alice", "save", json!({"app":"map","id":id,"operation_id":"quota-save-2","expected_revision":1,"data_base64":big})).await;
    assert_eq!(saved.status(), 200);
}

#[tokio::test]
#[ignore = "disposable PostgreSQL runner"]
async fn garbage_collection_keeps_old_map_media_chunks() {
    let f = Fixture::new().await;
    let data = vec![7u8; 4096];
    let put = f
        .client
        .put(format!("{}/api/map/media/clip.mp4", f.url))
        .header("origin", &f.url)
        .header("cookie", format!("{COOKIE}={}", token("alice")))
        .header("content-length", data.len())
        .body(data.clone())
        .send()
        .await
        .unwrap();
    assert_eq!(put.status(), 200);
    // Age every stored chunk past the grace period: only references keep them.
    let dir = f
        ._objects
        .path()
        .join("uploads-v1")
        .join(format!("{:x}", Sha256::digest("company")));
    for entry in std::fs::read_dir(&dir).unwrap() {
        std::fs::File::options()
            .write(true)
            .open(entry.unwrap().path())
            .unwrap()
            .set_modified(SystemTime::now() - Duration::from_secs(25 * 60 * 60))
            .unwrap();
    }
    let applied = f
        .docs
        .collect_garbage(aether_server::documents::garbage::GRACE, true)
        .await
        .unwrap();
    assert_eq!(applied["deleted"], 0, "{applied}");
    assert_eq!(f.docs.verify_uploads().await.unwrap(), 1);
    let read = f
        .client
        .get(format!("{}/api/map/media/clip.mp4", f.url))
        .header("cookie", format!("{COOKIE}={}", token("alice")))
        .send()
        .await
        .unwrap();
    assert_eq!(read.bytes().await.unwrap().as_ref(), data);
}
