//! The one-time conversion of stored CAD files to `.aethercad` documents.
use super::cad_products::installed;
use super::*;
use aether_store::aethercad::drawing_document_bytes;
use aether_store::hosted::{AuthorizedScope, ContentStore, HostedStore};
use base64::{Engine, engine::general_purpose::STANDARD};

async fn ok(r: reqwest::Response) -> Value {
    let status = r.status();
    let v = r.json::<Value>().await.unwrap();
    assert_eq!(status, 200, "{v}");
    v
}
fn manifest_kind(base64: &str) -> String {
    let bytes = STANDARD.decode(base64).unwrap();
    let mut archive = zip::ZipArchive::new(std::io::Cursor::new(bytes)).unwrap();
    let manifest: Value =
        serde_json::from_reader(archive.by_name("manifest.json").unwrap()).unwrap();
    manifest["kind"].as_str().unwrap().to_owned()
}

#[tokio::test]
#[ignore = "disposable PostgreSQL and installed CAD codec"]
async fn conversion_rewrites_every_revision_in_place_and_keeps_the_store_verifiable() {
    let f = Fixture::configured(512, Some(installed())).await;
    f.docs
        .configure_app(&token("admin"), "cad", true, false)
        .await
        .unwrap();
    // The installed CAD codec opens every converted document, as the operator command does.
    let codec = std::sync::Arc::new(installed());
    let validate = |bytes: Vec<u8>| {
        let codec = codec.clone();
        async move {
            codec
                .service(
                    "/api/cad/project-read",
                    &json!({"data_base64": STANDARD.encode(bytes)}),
                )
                .await
                .map(|_| ())
                .map_err(|e| format!("{e:?}"))
        }
    };
    let part = json!({"format":"aether-part","formatVersion":3,"documentId":"wheel","name":"Wheel","units":"millimeter","features":[]});
    // The CAD worker's drawing header: name, documentId, activeSheetId, 1..100 sheets and a source Part header.
    let drawing = json!({"format":"aether-drawing","formatVersion":2,"documentId":"sheet","name":"Sheet","activeSheetId":"s1","sheets":[{"id":"s1"}],"source":part});
    let part_file = ok(f.library("alice","create",json!({"app":"cad","operation_id":"part","name":"Wheel.acpart","data_base64":STANDARD.encode(serde_json::to_vec(&part).unwrap())})).await).await;
    let revised = json!({"format":"aether-part","formatVersion":3,"documentId":"wheel","name":"Wheel revised","units":"millimeter","features":[]});
    ok(f.library("alice","save",json!({"app":"cad","id":part_file["id"],"operation_id":"part-2","expected_revision":1,"data_base64":STANDARD.encode(serde_json::to_vec(&revised).unwrap())})).await).await;
    // A branch revision and a released version: both keep their ids and bytes change in place.
    let fork = ok(f.library("alice","branch_create",json!({"app":"cad","id":part_file["id"],"operation_id":"fork","expected_revision":2,"from_revision":2,"name":"Experiment"})).await).await;
    ok(f.library("alice","version",json!({"app":"cad","id":part_file["id"],"operation_id":"release","expected_revision":2,"name":"R1","branch":"Main"})).await).await;
    f.sql("UPDATE aether_access.named_versions SET status='released' WHERE name='R1'")
        .await;
    // Files other apps' saves left without ids or names still convert into documents the codec opens.
    let bare_part =
        json!({"format":"aether-part","formatVersion":3,"units":"millimeter","features":[]});
    let bare = ok(f.library("alice","create",json!({"app":"cad","operation_id":"bare","name":"Bare.acpart","data_base64":STANDARD.encode(serde_json::to_vec(&bare_part).unwrap())})).await).await;
    let unnamed_drawing = json!({"format":"aether-drawing","formatVersion":2,"activeSheetId":"s1","sheets":[{"id":"s1"}],"source":part});
    let drawing_file = ok(f.library("alice","create",json!({"app":"cad","operation_id":"drawing","name":"Sheet.acdrw","data_base64":STANDARD.encode(serde_json::to_vec(&unnamed_drawing).unwrap())})).await).await;
    let archive = drawing_document_bytes(&drawing);
    let design = ok(f.library("alice","create",json!({"app":"cad","operation_id":"design","name":"Design.acad","data_base64":STANDARD.encode(&archive)})).await).await;
    let done = ok(f.library("alice","create",json!({"app":"cad","operation_id":"done","name":"Done.aethercad","data_base64":STANDARD.encode(&archive)})).await).await;
    // A file the codec can never open blocks the apply and is named in the report.
    let broken = ok(f.library("alice","create",json!({"app":"cad","operation_id":"broken","name":"Broken.acpart","data_base64":STANDARD.encode(b"{\"format\":\"aether-part\",\"formatVersion\":99,\"features\":[]}")})).await).await;
    let store = HostedStore::new(
        f.pool.clone(),
        ContentStore::local(f._objects.path()).unwrap(),
    );
    let scope = AuthorizedScope::new("company", "cad-conversion").unwrap();

    let blocked = store
        .convert_cad_documents(&scope, true, &validate)
        .await
        .unwrap();
    assert!(!blocked.applied);
    assert_eq!(blocked.refused.len(), 1);
    assert_eq!(blocked.refused[0].document_id, broken["id"]);
    assert_eq!(
        ok(
            f.library("alice", "read", json!({"app":"cad","id":part_file["id"]}))
                .await
        )
        .await["name"],
        "Wheel.acpart"
    );
    // Once the operator sets that file aside (here: a name no conversion touches), the run is clean.
    let broken_id = broken["id"].as_str().unwrap();
    f.sql(&format!("UPDATE aether_store.revisions SET metadata=metadata||'{{\"name\":\"Broken.txt\"}}' WHERE document_id='{broken_id}'")).await;
    f.sql(&format!("UPDATE aether_store.operations SET receipt=receipt||'{{\"name\":\"Broken.txt\"}}' WHERE document_id='{broken_id}'")).await;

    let dry = store
        .convert_cad_documents(&scope, false, &validate)
        .await
        .unwrap();
    assert!(!dry.applied && dry.refused.is_empty());
    assert_eq!(
        (
            dry.documents,
            dry.revisions,
            dry.renamed,
            dry.wrapped_parts,
            dry.wrapped_drawings,
            dry.skipped_revisions
        ),
        (4, 5, 1, 3, 1, 2)
    );

    let applied = store
        .convert_cad_documents(&scope, true, &validate)
        .await
        .unwrap();
    assert!(applied.applied && applied.bytes_written > 0);
    store.verify(&scope).await.unwrap();

    let converted = ok(f
        .library("alice", "read", json!({"app":"cad","id":part_file["id"]}))
        .await)
    .await;
    assert_eq!(converted["name"], "Wheel.aethercad");
    assert_eq!(converted["revision"], 2);
    assert_eq!(
        manifest_kind(converted["data_base64"].as_str().unwrap()),
        "part"
    );
    let first = ok(f
        .library(
            "alice",
            "read_revision",
            json!({"app":"cad","id":part_file["id"],"revision":1}),
        )
        .await)
    .await;
    assert_eq!(first["name"], "Wheel.aethercad");
    assert_eq!(
        manifest_kind(first["data_base64"].as_str().unwrap()),
        "part"
    );
    let branch = ok(f
        .library(
            "alice",
            "read",
            json!({"app":"cad","id":part_file["id"],"branch":fork["branch_id"]}),
        )
        .await)
    .await;
    assert_eq!(branch["name"], "Wheel.aethercad");
    let history = ok(f
        .library(
            "alice",
            "history",
            json!({"app":"cad","id":part_file["id"]}),
        )
        .await)
    .await;
    assert!(
        history["versions"]
            .as_array()
            .into_iter()
            .flatten()
            .any(|v| v["name"] == "R1" && v["status"] == "released" && v["revision"] == 2)
    );
    assert_eq!(
        manifest_kind(
            ok(
                f.library("alice", "read", json!({"app":"cad","id":bare["id"]}))
                    .await
            )
            .await["data_base64"]
                .as_str()
                .unwrap()
        ),
        "part"
    );
    let sheet = ok(f
        .library(
            "alice",
            "read",
            json!({"app":"cad","id":drawing_file["id"]}),
        )
        .await)
    .await;
    assert_eq!(sheet["name"], "Sheet.aethercad");
    assert_eq!(
        manifest_kind(sheet["data_base64"].as_str().unwrap()),
        "drawing"
    );
    let renamed = ok(f
        .library("alice", "read", json!({"app":"cad","id":design["id"]}))
        .await)
    .await;
    assert_eq!(renamed["name"], "Design.aethercad");
    assert_eq!(
        STANDARD
            .decode(renamed["data_base64"].as_str().unwrap())
            .unwrap(),
        archive
    );
    assert_eq!(
        ok(
            f.library("alice", "read", json!({"app":"cad","id":done["id"]}))
                .await
        )
        .await["name"],
        "Done.aethercad"
    );
    // A second run finds nothing left to convert.
    let again = store
        .convert_cad_documents(&scope, false, &validate)
        .await
        .unwrap();
    assert_eq!((again.documents, again.revisions), (0, 0));
}
