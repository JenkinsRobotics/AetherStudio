use super::*;
use base64::{Engine, engine::general_purpose::STANDARD};

async fn drive(f: &Fixture, action: &str, input: Value) -> Value {
    let r = f
        .client
        .post(format!("{}/api/drive/{action}", f.url))
        .header("origin", &f.url)
        .header("cookie", format!("{COOKIE}={}", token("alice")))
        .json(&input)
        .send()
        .await
        .unwrap();
    let status = r.status();
    let body: Value = r.json().await.unwrap();
    assert_eq!(status, 200, "{body}");
    body
}
/// Upload `bytes` as a new file (no `id`) or as a replacement revision.
async fn upload(f: &Fixture, op: &str, bytes: &[u8], replace: Option<(&str, u32)>) -> Value {
    let mut begin = json!({"operation_id":op,"name":"photo.png","size":bytes.len()});
    if let Some((id, revision)) = replace {
        begin["id"] = json!(id);
        begin["expected_revision"] = json!(revision);
    }
    let upload = drive(f, "upload_begin", begin).await["id"]
        .as_str()
        .unwrap()
        .to_string();
    drive(
        f,
        "upload_chunk",
        json!({"upload":upload,"offset":0,"data_base64":STANDARD.encode(bytes)}),
    )
    .await;
    drive(f, "upload_finish", json!({"upload":upload})).await
}
async fn fetch(f: &Fixture, user: &str, path: &str) -> reqwest::Response {
    f.client
        .get(format!("{}{path}", f.url))
        .header("cookie", format!("{COOKIE}={}", token(user)))
        .send()
        .await
        .unwrap()
}
async fn lib(f: &Fixture, user: &str, action: &str, input: Value) -> Value {
    let r = f.library(user, action, input).await;
    let status = r.status();
    let body: Value = r.json().await.unwrap();
    assert_eq!(status, 200, "{action}: {body}");
    body
}
fn sha(bytes: &[u8]) -> String {
    format!("{:x}", Sha256::digest(bytes))
}

#[tokio::test]
#[ignore = "disposable PostgreSQL runner"]
async fn drive_file_history_revisions_compare_versions_and_restore() {
    let f = Fixture::new().await;
    let file = upload(&f, "one", b"one", None).await;
    let id = file["id"].as_str().unwrap();
    upload(&f, "two", b"two", Some((id, 1))).await;

    let history = lib(&f, "alice", "history", json!({"app":"drive","id":id})).await;
    let revisions: Vec<u64> = history["revisions"]
        .as_array()
        .unwrap()
        .iter()
        .map(|r| r["revision"].as_u64().unwrap())
        .collect();
    assert_eq!(revisions, [2, 1]);

    let old = lib(
        &f,
        "alice",
        "read_revision",
        json!({"app":"drive","id":id,"revision":1}),
    )
    .await;
    assert!(old.get("data_base64").is_none());
    assert_eq!(old["sha256"], sha(b"one"));
    assert_eq!(old["size"], 3);
    assert_eq!(old["writable"], false);
    let download = old["download"].as_str().unwrap();
    assert_eq!(download, format!("/api/drive/download?id={id}&revision=1"));
    assert_eq!(
        fetch(&f, "alice", download).await.bytes().await.unwrap(),
        &b"one"[..]
    );

    let compare = lib(
        &f,
        "alice",
        "compare",
        json!({"app":"drive","id":id,"from":1,"to":2}),
    )
    .await;
    assert_eq!(compare["same_content"], false);
    assert_eq!(compare["from_blob"]["sha256"], sha(b"one"));
    assert_eq!(compare["to_blob"]["sha256"], sha(b"two"));
    assert_eq!(compare["to_blob"]["size"], 3);
    assert_eq!(compare["content_diff"], Value::Null);
    assert_eq!(compare["features"], Value::Null);

    lib(
        &f,
        "alice",
        "version",
        json!({"app":"drive","id":id,"operation_id":"named","expected_revision":2,"name":"Before edit"}),
    )
    .await;
    let history = lib(&f, "alice", "history", json!({"app":"drive","id":id})).await;
    assert_eq!(history["versions"][0]["name"], "Before edit");

    let restored = lib(
        &f,
        "alice",
        "restore",
        json!({"app":"drive","id":id,"operation_id":"restore","expected_revision":2,"revision":1}),
    )
    .await;
    assert_eq!(restored["revision"], 3);
    let current = format!("/api/drive/download?id={id}");
    assert_eq!(
        fetch(&f, "alice", &current).await.bytes().await.unwrap(),
        &b"one"[..]
    );
    assert_eq!(
        fetch(&f, "alice", &format!("{current}&revision=2"))
            .await
            .bytes()
            .await
            .unwrap(),
        &b"two"[..]
    );
}

#[tokio::test]
#[ignore = "disposable PostgreSQL runner"]
async fn viewer_reads_drive_history_but_cannot_change_it() {
    let f = Fixture::new().await;
    let file = upload(&f, "one", b"one", None).await;
    let id = file["id"].as_str().unwrap();
    upload(&f, "two", b"two", Some((id, 1))).await;
    f.docs
        .grant(&token("alice"), id, "bob", Some(Role::Viewer))
        .await
        .unwrap();
    lib(&f, "bob", "history", json!({"app":"drive","id":id})).await;
    lib(
        &f,
        "bob",
        "read_revision",
        json!({"app":"drive","id":id,"revision":1}),
    )
    .await;
    lib(
        &f,
        "bob",
        "compare",
        json!({"app":"drive","id":id,"from":1,"to":2}),
    )
    .await;
    assert_eq!(
        fetch(
            &f,
            "bob",
            &format!("/api/drive/download?id={id}&revision=1")
        )
        .await
        .status(),
        200
    );
    for (action, body) in [
        (
            "restore",
            json!({"app":"drive","id":id,"operation_id":"r","expected_revision":2,"revision":1}),
        ),
        (
            "version",
            json!({"app":"drive","id":id,"operation_id":"v","expected_revision":2,"name":"Nope"}),
        ),
        (
            "branch_create",
            json!({"app":"drive","id":id,"operation_id":"b","expected_revision":2,"from_revision":2,"name":"Fork"}),
        ),
    ] {
        // Denied edits read as not found, as for every native app.
        assert_eq!(
            f.library("bob", action, body).await.status(),
            404,
            "{action}"
        );
    }
}

#[tokio::test]
#[ignore = "disposable PostgreSQL runner"]
async fn library_save_and_read_stay_refused_for_drive_files() {
    let f = Fixture::new().await;
    let file = upload(&f, "one", b"one", None).await;
    let id = file["id"].as_str().unwrap();
    let forged = STANDARD.encode(format!(
        r#"{{"aether_drive_blob":"{}","size":3}}"#,
        sha(b"one")
    ));
    let save = f
        .library(
            "alice",
            "save",
            json!({"app":"drive","id":id,"operation_id":"forge","expected_revision":1,"data_base64":forged}),
        )
        .await;
    assert!(!save.status().is_success(), "{}", save.status());
    let read = f
        .library("alice", "read", json!({"app":"drive","id":id}))
        .await;
    assert!(!read.status().is_success(), "{}", read.status());
}

#[tokio::test]
#[ignore = "disposable PostgreSQL runner"]
async fn inline_drive_files_report_the_digest_of_their_raw_bytes() {
    let f = Fixture::new().await;
    // Enrolling a native document first, as the Drive create tests do.
    f.docs
        .mutate(&token("alice"), &mutation(json!({"operation_id":"enroll","document_id":"existing","change":{"kind":"create","app":"map","name":"Existing","content_base64":"e30="}})))
        .await
        .unwrap();
    let id = drive(
        &f,
        "create",
        json!({"operation_id":"text","kind":"file","app":"drive","name":"Text.txt","data_base64":STANDARD.encode(b"Hello")}),
    )
    .await["id"]
        .as_str()
        .unwrap()
        .to_string();
    f.docs
        .mutate(&token("alice"), &mutation(json!({"operation_id":"edit","document_id":id,"change":{"kind":"save","expected_revision":1,"content_base64":STANDARD.encode(b"Hello!")}})))
        .await
        .unwrap();
    let old = lib(
        &f,
        "alice",
        "read_revision",
        json!({"app":"drive","id":id,"revision":1}),
    )
    .await;
    assert_eq!(old["sha256"], sha(b"Hello"));
    assert_eq!(old["size"], 5);
    assert_eq!(
        fetch(&f, "alice", old["download"].as_str().unwrap())
            .await
            .bytes()
            .await
            .unwrap(),
        &b"Hello"[..]
    );
    let compare = lib(
        &f,
        "alice",
        "compare",
        json!({"app":"drive","id":id,"from":1,"to":2}),
    )
    .await;
    assert_eq!(
        compare["from_blob"],
        json!({"sha256":sha(b"Hello"),"size":5})
    );
    assert_eq!(
        compare["to_blob"],
        json!({"sha256":sha(b"Hello!"),"size":6})
    );
    assert_eq!(compare["same_content"], false);
}
