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
    assert_eq!(save.status(), 501);
    let read = f
        .library("alice", "read", json!({"app":"drive","id":id}))
        .await;
    assert_eq!(read.status(), 501);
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

async fn drive_call(f: &Fixture, action: &str, input: Value) -> reqwest::Response {
    f.client
        .post(format!("{}/api/drive/{action}", f.url))
        .header("origin", &f.url)
        .header("cookie", format!("{COOKIE}={}", token("alice")))
        .json(&input)
        .send()
        .await
        .unwrap()
}
/// Begin an upload and send its single chunk; finishing is left to the test.
async fn staged(f: &Fixture, mut begin: Value, bytes: &[u8]) -> String {
    begin["size"] = json!(bytes.len());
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
    upload
}
async fn finish(f: &Fixture, upload: &str) -> reqwest::Response {
    drive_call(f, "upload_finish", json!({"upload":upload})).await
}
async fn branch_head(f: &Fixture, app: &str, id: &str, branch: &str) -> u64 {
    lib(f, "alice", "history", json!({"app":app,"id":id})).await["branches"]
        .as_array()
        .unwrap()
        .iter()
        .find(|b| b["id"] == branch)
        .unwrap()["head_revision"]
        .as_u64()
        .unwrap()
}
async fn fork(f: &Fixture, app: &str, id: &str, op: &str, revision: u64, name: &str) -> String {
    lib(
        f,
        "alice",
        "branch_create",
        json!({"app":app,"id":id,"operation_id":op,"from_revision":revision,"expected_revision":revision,"name":name}),
    )
    .await["branch_id"]
        .as_str()
        .unwrap()
        .to_string()
}
async fn current(f: &Fixture, id: &str) -> Vec<u8> {
    fetch(f, "alice", &format!("/api/drive/download?id={id}"))
        .await
        .bytes()
        .await
        .unwrap()
        .to_vec()
}
async fn revision_count(f: &Fixture, app: &str, id: &str) -> usize {
    lib(f, "alice", "history", json!({"app":app,"id":id})).await["revisions"]
        .as_array()
        .unwrap()
        .len()
}

#[tokio::test]
#[ignore = "disposable PostgreSQL runner"]
async fn drive_file_branches_upload_merge_and_conflict() {
    let f = Fixture::new().await;
    let upload_id = staged(
        &f,
        json!({"operation_id":"base","name":"plan.pdf"}),
        b"base",
    )
    .await;
    let file: Value = finish(&f, &upload_id).await.json().await.unwrap();
    let id = file["id"].as_str().unwrap();
    let b = fork(
        &f,
        "drive",
        id,
        "fork-b",
        1,
        "Jonathan offline 2026-11-26 laptop",
    )
    .await;

    let offline = staged(
        &f,
        json!({"operation_id":"offline","name":"plan.pdf","id":id,"expected_revision":1,"branch":b}),
        b"offline",
    )
    .await;
    let r = finish(&f, &offline).await;
    assert_eq!(r.status(), 200, "{}", r.text().await.unwrap());
    let head = branch_head(&f, "drive", id, &b).await;
    assert_eq!(head, 2);
    let read = lib(
        &f,
        "alice",
        "read_revision",
        json!({"app":"drive","id":id,"revision":head}),
    )
    .await;
    assert_eq!(read["sha256"], sha(b"offline"));
    assert_eq!(current(&f, id).await, b"base");

    let merged = lib(
        &f,
        "alice",
        "merge",
        json!({"app":"drive","id":id,"operation_id":"merge-b","source":b,"target":"Main","expected_source_revision":head,"expected_revision":1}),
    )
    .await;
    assert_eq!(merged["fast_forward"], true);
    assert_eq!(current(&f, id).await, b"offline");
    let main = merged["revision"].as_u64().unwrap();

    let c = fork(&f, "drive", id, "fork-c", main, "Second laptop").await;
    let c_edit = staged(
        &f,
        json!({"operation_id":"c-edit","name":"plan.pdf","id":id,"expected_revision":main,"branch":c}),
        b"c-edit",
    )
    .await;
    // Main moving while a branch upload is open does not stale the branch upload.
    upload(&f, "main-edit", b"main-edit", Some((id, main as u32))).await;
    let main = lib(&f, "alice", "history", json!({"app":"drive","id":id})).await["branches"]
        .as_array()
        .unwrap()
        .iter()
        .find(|b| b["name"] == "Main")
        .unwrap()["head_revision"]
        .as_u64()
        .unwrap();
    assert_eq!(finish(&f, &c_edit).await.status(), 200);
    let c_head = branch_head(&f, "drive", id, &c).await;
    let mut request = json!({"app":"drive","id":id,"operation_id":"merge-c","source":c,"target":"Main","expected_source_revision":c_head,"expected_revision":main});
    let conflict = f.library("alice", "merge", request.clone()).await;
    assert_eq!(conflict.status(), 409);
    assert_eq!(
        conflict.json::<Value>().await.unwrap()["code"],
        "merge_conflict"
    );
    assert_eq!(current(&f, id).await, b"main-edit");
    request["operation_id"] = json!("merge-c-source");
    request["resolution"] = json!("source");
    lib(&f, "alice", "merge", request).await;
    assert_eq!(current(&f, id).await, b"c-edit");
}

#[tokio::test]
#[ignore = "disposable PostgreSQL runner"]
async fn stale_branch_upload_conflicts_without_a_revision() {
    let f = Fixture::new().await;
    let file = upload(&f, "base", b"base", None).await;
    let id = file["id"].as_str().unwrap();
    let b = fork(&f, "drive", id, "fork-b", 1, "Offline").await;
    // A branch is only a target for a replacement.
    assert_eq!(
        drive_call(
            &f,
            "upload_begin",
            json!({"operation_id":"orphan","name":"x.bin","size":1,"branch":b})
        )
        .await
        .status(),
        400
    );
    let begin = |op: &str| json!({"operation_id":op,"name":"photo.png","id":id,"expected_revision":1,"branch":b});
    let first = staged(&f, begin("first"), b"first").await;
    let second = staged(&f, begin("second"), b"second").await;
    assert_eq!(finish(&f, &first).await.status(), 200);
    assert_eq!(finish(&f, &second).await.status(), 409);
    assert_eq!(revision_count(&f, "drive", id).await, 2);
    assert_eq!(branch_head(&f, "drive", id, &b).await, 2);
    // A begin against a stale branch head is refused up front.
    assert_eq!(
        drive_call(&f, "upload_begin", {
            let mut v = begin("stale");
            v["size"] = json!(5);
            v
        })
        .await
        .status(),
        409
    );

    let mut late = begin("late");
    late["expected_revision"] = json!(2);
    let late = staged(&f, late, b"late").await;
    lib(
        &f,
        "alice",
        "branch_delete",
        json!({"app":"drive","id":id,"operation_id":"delete-b","branch":b,"expected_revision":2,"expected_main_revision":1,"force":true}),
    )
    .await;
    assert_eq!(finish(&f, &late).await.status(), 404);
    assert_eq!(revision_count(&f, "drive", id).await, 2);
    assert_eq!(current(&f, id).await, b"base");
}

#[tokio::test]
#[ignore = "disposable PostgreSQL runner"]
async fn native_document_replaced_on_a_branch_by_upload() {
    let f = Fixture::new().await;
    f.docs
        .configure_app(&token("admin"), "cad", true, false)
        .await
        .unwrap();
    let created = staged(
        &f,
        json!({"operation_id":"part","name":"part.aethercad"}),
        br#"{"v":1}"#,
    )
    .await;
    let entry: Value = finish(&f, &created).await.json().await.unwrap();
    assert_eq!(entry["app"], "cad");
    let id = entry["id"].as_str().unwrap();
    let b = fork(&f, "cad", id, "fork", 1, "Rework").await;
    let replaced = staged(
        &f,
        json!({"operation_id":"rework","name":"part.aethercad","id":id,"expected_revision":1,"branch":b}),
        br#"{"v":2}"#,
    )
    .await;
    let r = finish(&f, &replaced).await;
    assert_eq!(r.status(), 200, "{}", r.text().await.unwrap());
    let head = branch_head(&f, "cad", id, &b).await;
    let read = f
        .docs
        .read(&token("alice"), id, Some(head as u32))
        .await
        .unwrap();
    assert_eq!(read.document.app, "cad");
    assert_eq!(STANDARD.decode(read.content_base64).unwrap(), br#"{"v":2}"#);
    let main = f.docs.read(&token("alice"), id, None).await.unwrap();
    assert_eq!(main.document.revision, 1);
    assert_eq!(STANDARD.decode(main.content_base64).unwrap(), br#"{"v":1}"#);
    // The same upload path replaces a native document on Main.
    let on_main = staged(
        &f,
        json!({"operation_id":"main","name":"part.aethercad","id":id,"expected_revision":1}),
        br#"{"v":3}"#,
    )
    .await;
    assert_eq!(finish(&f, &on_main).await.status(), 200);
    let main = f.docs.read(&token("alice"), id, None).await.unwrap();
    assert_eq!(main.document.app, "cad");
    assert_eq!(STANDARD.decode(main.content_base64).unwrap(), br#"{"v":3}"#);
}

#[tokio::test]
#[ignore = "disposable PostgreSQL runner"]
async fn branch_save_cannot_forge_a_drive_descriptor() {
    let f = Fixture::new().await;
    let file = upload(&f, "base", b"base", None).await;
    let id = file["id"].as_str().unwrap();
    let secret = staged(
        &f,
        json!({"operation_id":"secret","name":"secret.bin"}),
        b"secret",
    )
    .await;
    assert_eq!(finish(&f, &secret).await.status(), 200);
    let b = fork(&f, "drive", id, "fork", 1, "Forge").await;
    let forged = STANDARD.encode(format!(
        r#"{{"aether_drive_blob":"{}","size":6}}"#,
        sha(b"secret")
    ));
    let save = f
        .library(
            "alice",
            "save",
            json!({"app":"drive","id":id,"operation_id":"forge","branch":b,"expected_revision":1,"data_base64":forged}),
        )
        .await;
    assert_eq!(save.status(), 501);
    assert_eq!(branch_head(&f, "drive", id, &b).await, 1);
    assert_eq!(revision_count(&f, "drive", id).await, 1);
}

#[tokio::test]
#[ignore = "disposable PostgreSQL runner"]
async fn uploaded_revisions_list_the_file_digest_not_the_descriptor_hash() {
    let f = Fixture::new().await;
    let id = upload(&f, "one", b"one", None).await["id"]
        .as_str()
        .unwrap()
        .to_string();
    upload(&f, "two", b"two!", Some((&id, 1))).await;
    let history = lib(&f, "alice", "history", json!({"app":"drive","id":id})).await;
    for (revision, bytes) in [(1u64, &b"one"[..]), (2, &b"two!"[..])] {
        let row = history["revisions"]
            .as_array()
            .unwrap()
            .iter()
            .find(|r| r["revision"] == revision)
            .unwrap();
        assert_eq!(row["blob_hash"], sha(bytes));
        let read = lib(
            &f,
            "alice",
            "read_revision",
            json!({"app":"drive","id":id,"revision":revision}),
        )
        .await;
        assert_eq!(row["blob_hash"], read["sha256"]);
    }
}

#[tokio::test]
#[ignore = "disposable PostgreSQL runner"]
async fn compare_is_the_same_content_when_the_file_bytes_match() {
    let f = Fixture::new().await;
    f.docs
        .mutate(&token("alice"), &mutation(json!({"operation_id":"enroll","document_id":"existing","change":{"kind":"create","app":"map","name":"Existing","content_base64":"e30="}})))
        .await
        .unwrap();
    let id = drive(
        &f,
        "create",
        json!({"operation_id":"text","kind":"file","app":"drive","name":"Text.txt","data_base64":STANDARD.encode(b"Same")}),
    )
    .await["id"]
        .as_str()
        .unwrap()
        .to_string();
    // Inline revision 1 and uploaded revision 2 hold the same file bytes.
    upload(&f, "same", b"Same", Some((&id, 1))).await;
    upload(&f, "same-again", b"Same", Some((&id, 2))).await;
    for (from, to) in [(1, 2), (2, 3)] {
        let compare = lib(
            &f,
            "alice",
            "compare",
            json!({"app":"drive","id":id,"from":from,"to":to}),
        )
        .await;
        assert_eq!(compare["from_blob"], compare["to_blob"]);
        assert_eq!(compare["same_content"], true, "{from}->{to}");
    }
}
