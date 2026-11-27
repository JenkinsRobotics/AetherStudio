//! Desktop sync device grant: OAuth `/drive` resource, refreshing tokens, revocation.
use super::mcp_access::{CALLBACK, VERIFIER, consent, exchange, response_json};
use super::*;
use base64::{Engine, engine::general_purpose::URL_SAFE_NO_PAD};

const NAME: &str = "Aether Drive \u{2014} Alice MacBook";

async fn register(f: &Fixture, name: &str) -> String {
    register_with(f, name, CALLBACK).await
}
async fn register_with(f: &Fixture, name: &str, redirect: &str) -> String {
    response_json(f.client.post(format!("{}/oauth/register",f.url)).json(&json!({"client_name":name,"redirect_uris":[redirect],"token_endpoint_auth_method":"none","grant_types":["authorization_code","refresh_token"]})).send().await.unwrap(),201).await["client_id"].as_str().unwrap().into()
}
async fn begin(f: &Fixture, client: &str, resource: &str) -> reqwest::Response {
    begin_with(f, client, resource, CALLBACK, None).await
}
async fn begin_with(
    f: &Fixture,
    client: &str,
    resource: &str,
    redirect: &str,
    scope: Option<&str>,
) -> reqwest::Response {
    let http = reqwest::Client::builder()
        .no_proxy()
        .redirect(reqwest::redirect::Policy::none())
        .build()
        .unwrap();
    let challenge = URL_SAFE_NO_PAD.encode(Sha256::digest(VERIFIER));
    let mut query = vec![
        ("client_id", client),
        ("redirect_uri", redirect),
        ("response_type", "code"),
        ("resource", resource),
        ("state", "s"),
        ("code_challenge_method", "S256"),
        ("code_challenge", &challenge),
    ];
    if let Some(scope) = scope {
        query.push(("scope", scope));
    }
    http.get(format!("{}/oauth/authorize", f.url))
        .header("sec-fetch-site", "cross-site")
        .query(&query)
        .send()
        .await
        .unwrap()
}
async fn request(f: &Fixture, client: &str) -> String {
    let response = begin(f, client, &format!("{}/drive", f.url)).await;
    assert_eq!(response.status(), 303);
    let url = reqwest::Url::parse(response.headers()["location"].to_str().unwrap()).unwrap();
    url.query_pairs()
        .find(|(k, _)| k == "agent-connect")
        .unwrap()
        .1
        .into()
}
async fn approve(f: &Fixture, user: &str, request: &str) -> reqwest::Response {
    consent(f, user, "approve", request, None).await
}
fn code(approved: &Value) -> String {
    reqwest::Url::parse(approved["redirect"].as_str().unwrap())
        .unwrap()
        .query_pairs()
        .find(|(k, _)| k == "code")
        .unwrap()
        .1
        .into()
}
async fn grant(f: &Fixture, client: &str) -> Value {
    let request = request(f, client).await;
    let approved = response_json(approve(f, "alice", &request).await, 200).await;
    let body = json!({"grant_type":"authorization_code","client_id":client,"redirect_uri":CALLBACK,"resource":format!("{}/drive",f.url),"code":code(&approved),"code_verifier":VERIFIER});
    response_json(exchange(f, body).await, 200).await
}
async fn refresh(f: &Fixture, client: &str, token: &str) -> reqwest::Response {
    exchange(
        f,
        json!({"grant_type":"refresh_token","client_id":client,"refresh_token":token}),
    )
    .await
}
fn hex_after(value: &Value, key: &str, prefix: &str) -> bool {
    let s = value[key].as_str().unwrap();
    s.strip_prefix(prefix).is_some_and(|h| {
        h.len() == 64
            && h.bytes()
                .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
    })
}
async fn count(f: &Fixture, sql: &str) -> i64 {
    f.pool
        .get()
        .await
        .unwrap()
        .query_one(sql, &[])
        .await
        .unwrap()
        .get(0)
}

#[tokio::test]
#[ignore = "disposable PostgreSQL"]
async fn drive_sync_grant_issues_refreshing_device_tokens() {
    let f = Fixture::new().await;
    let client = register(&f, NAME).await;
    let request = request(&f, &client).await;
    let read = response_json(consent(&f, "alice", "read", &request, None).await, 200).await;
    assert_eq!(read["kind"], "drive_sync");
    let approved = response_json(approve(&f, "alice", &request).await, 200).await;
    let body = json!({"grant_type":"authorization_code","client_id":client,"redirect_uri":CALLBACK,"resource":format!("{}/drive",f.url),"code":code(&approved),"code_verifier":VERIFIER});
    let tokens = response_json(exchange(&f, body.clone()).await, 200).await;
    assert_eq!(tokens["token_type"], "Bearer");
    assert_eq!(tokens["expires_in"], 3600);
    assert_eq!(tokens["scope"], "drive");
    assert!(hex_after(&tokens, "access_token", "aether_sync_"));
    assert!(hex_after(&tokens, "refresh_token", "aether_sync_refresh_"));
    // The code is single use.
    assert_eq!(exchange(&f, body).await.status(), 400);
    let c = f.pool.get().await.unwrap();
    let row = c
        .query_one("SELECT name,id FROM aether_identity.sync_devices", &[])
        .await
        .unwrap();
    assert_eq!(row.get::<_, String>(0), NAME);
    assert!(row.get::<_, String>(1).starts_with("sync-"));
    assert_eq!(
        count(&f, "SELECT count(*) FROM aether_identity.agent_connections").await,
        0
    );
    // The access token authenticates as alice; the refresh token never does.
    let user = f
        .identity
        .authenticate(tokens["access_token"].as_str().unwrap())
        .await
        .unwrap();
    assert_eq!(user.username, "alice");
    assert!(
        f.identity
            .authenticate(tokens["refresh_token"].as_str().unwrap())
            .await
            .is_err()
    );
}

#[tokio::test]
#[ignore = "disposable PostgreSQL"]
async fn drive_sync_refresh_rotates_and_refuses_replay() {
    let f = Fixture::new().await;
    let client = register(&f, NAME).await;
    let other = register(&f, "Other client").await;
    let first = grant(&f, &client).await;
    let r1 = first["refresh_token"].as_str().unwrap();
    let second = response_json(refresh(&f, &client, r1).await, 200).await;
    let r2 = second["refresh_token"].as_str().unwrap();
    assert_ne!(r1, r2);
    assert!(hex_after(&second, "access_token", "aether_sync_"));
    // The rotated-out access token stops working, the new one works.
    assert!(
        f.identity
            .authenticate(first["access_token"].as_str().unwrap())
            .await
            .is_err()
    );
    f.identity
        .authenticate(second["access_token"].as_str().unwrap())
        .await
        .unwrap();
    // The response carrying R2 was lost: R1 stays good for one more rotation
    // within 60 s, and that rotation replaces R2.
    let third = response_json(refresh(&f, &client, r1).await, 200).await;
    let r3 = third["refresh_token"].as_str().unwrap();
    assert_ne!(r3, r2);
    assert!(
        f.identity
            .authenticate(second["access_token"].as_str().unwrap())
            .await
            .is_err()
    );
    // Used once: R1 is now refused, and so is the R2 it replaced.
    let replay = refresh(&f, &client, r1).await;
    assert_eq!(response_json(replay, 400).await["error"], "invalid_grant");
    assert_eq!(refresh(&f, &client, r2).await.status(), 400);
    let fourth = response_json(refresh(&f, &client, r3).await, 200).await;
    let r4 = fourth["refresh_token"].as_str().unwrap();
    // After the 60 s window the previous token is refused.
    f.sql("UPDATE aether_identity.sync_devices SET prev_refresh_until=clock_timestamp()-interval '1 second'")
        .await;
    assert_eq!(
        response_json(refresh(&f, &client, r3).await, 400).await["error"],
        "invalid_grant"
    );
    assert_eq!(refresh(&f, &other, r4).await.status(), 400);
    // A refused attempt did not rotate: R4 still works for its own client.
    assert_eq!(refresh(&f, &client, r4).await.status(), 200);
}

#[tokio::test]
#[ignore = "disposable PostgreSQL"]
async fn drive_sync_revoked_or_inactive_devices_cannot_refresh() {
    let f = Fixture::new().await;
    let first = register(&f, "First").await;
    let tokens = grant(&f, &first).await;
    f.sql("UPDATE aether_identity.sync_devices SET revoked=true")
        .await;
    assert_eq!(
        refresh(&f, &first, tokens["refresh_token"].as_str().unwrap())
            .await
            .status(),
        400
    );
    assert!(
        f.identity
            .authenticate(tokens["access_token"].as_str().unwrap())
            .await
            .is_err()
    );
    let second = register(&f, "Second").await;
    let tokens = grant(&f, &second).await;
    f.sql("UPDATE aether_identity.users SET active=false WHERE id='alice'")
        .await;
    assert_eq!(
        refresh(&f, &second, tokens["refresh_token"].as_str().unwrap())
            .await
            .status(),
        400
    );
    assert!(
        f.identity
            .authenticate(tokens["access_token"].as_str().unwrap())
            .await
            .is_err()
    );
}

#[tokio::test]
#[ignore = "disposable PostgreSQL"]
async fn drive_sync_devices_list_and_revoke_by_owner_or_admin() {
    let f = Fixture::new().await;
    let client = register(&f, NAME).await;
    let tokens = grant(&f, &client).await;
    let alice = f
        .identity
        .sync_devices(&token("alice"), false)
        .await
        .unwrap();
    assert_eq!(alice.len(), 1);
    assert_eq!(alice[0].name, NAME);
    assert!(alice[0].active);
    assert!(
        f.identity
            .sync_devices(&token("alice"), true)
            .await
            .is_err()
    );
    assert!(
        f.identity
            .sync_devices(&token("bob"), false)
            .await
            .unwrap()
            .is_empty()
    );
    let id = alice[0].id.clone();
    assert_eq!(
        f.identity
            .sync_devices(&token("admin"), true)
            .await
            .unwrap()
            .len(),
        1
    );
    assert!(
        f.identity
            .revoke_sync_device(&token("bob"), &id)
            .await
            .is_err()
    );
    f.identity
        .revoke_sync_device(&token("alice"), &id)
        .await
        .unwrap();
    assert!(
        f.identity
            .authenticate(tokens["access_token"].as_str().unwrap())
            .await
            .is_err()
    );
    assert_eq!(
        refresh(&f, &client, tokens["refresh_token"].as_str().unwrap())
            .await
            .status(),
        400
    );
    assert_eq!(
        count(
            &f,
            "SELECT count(*) FROM aether_identity.audit WHERE action='sync_device_revoked'"
        )
        .await,
        1
    );
}

#[tokio::test]
#[ignore = "disposable PostgreSQL"]
async fn drive_sync_device_cap_is_32() {
    let f = Fixture::new().await;
    let client = register(&f, NAME).await;
    for _ in 0..32 {
        let request = request(&f, &client).await;
        response_json(approve(&f, "alice", &request).await, 200).await;
    }
    let request = request(&f, &client).await;
    let refused = approve(&f, "alice", &request).await;
    assert!(
        (400..500).contains(&refused.status().as_u16()),
        "{}",
        refused.status()
    );
    assert_eq!(
        count(&f, "SELECT count(*) FROM aether_identity.sync_devices").await,
        32
    );
}

#[tokio::test]
#[ignore = "disposable PostgreSQL"]
async fn expired_devices_do_not_count_toward_the_cap() {
    let f = Fixture::new().await;
    let client = register(&f, NAME).await;
    grant(&f, &client).await;
    f.sql("UPDATE aether_identity.sync_devices SET refresh_expires=clock_timestamp()-interval '1 second'")
        .await;
    let listed = devices(&f, "alice", false).await;
    assert_eq!(listed.as_array().unwrap().len(), 1);
    assert_eq!(listed[0]["active"], false, "an expired device is inactive");
    for _ in 0..32 {
        let request = request(&f, &client).await;
        response_json(approve(&f, "alice", &request).await, 200).await;
    }
    assert_eq!(
        count(&f, "SELECT count(*) FROM aether_identity.sync_devices").await,
        33
    );
}

#[tokio::test]
#[ignore = "disposable PostgreSQL"]
async fn drive_grants_need_a_loopback_redirect_and_take_the_drive_scope() {
    let f = Fixture::new().await;
    let drive = format!("{}/drive", f.url);
    let mcp = format!("{}/mcp", f.url);
    let evil = "https://evil.example/cb";
    let client = register_with(&f, NAME, evil).await;
    // An https redirect may receive an agent code, never a refreshing Drive grant.
    assert_eq!(begin_with(&f, &client, &drive, evil, None).await.status(), 400);
    assert_eq!(begin_with(&f, &client, &mcp, evil, None).await.status(), 303);
    for loopback in ["http://localhost:8123/cb", "http://[::1]:8123/cb"] {
        let client = register_with(&f, NAME, loopback).await;
        assert_eq!(
            begin_with(&f, &client, &drive, loopback, None).await.status(),
            303,
            "{loopback}"
        );
    }
    let client = register(&f, NAME).await;
    assert_eq!(
        begin_with(&f, &client, &drive, CALLBACK, Some("drive"))
            .await
            .status(),
        303
    );
    assert_eq!(
        begin_with(&f, &client, &mcp, CALLBACK, Some("aether"))
            .await
            .status(),
        303
    );
    assert_eq!(
        begin_with(&f, &client, &mcp, CALLBACK, Some("drive"))
            .await
            .status(),
        400
    );
    let issuer = response_json(
        f.client
            .get(format!("{}/.well-known/oauth-authorization-server", f.url))
            .send()
            .await
            .unwrap(),
        200,
    )
    .await;
    let scopes = issuer["scopes_supported"].as_array().unwrap();
    assert!(scopes.contains(&json!("drive")), "{scopes:?}");
    assert!(scopes.contains(&json!("aether")), "{scopes:?}");
}

#[tokio::test]
#[ignore = "disposable PostgreSQL"]
async fn mcp_resource_still_issues_agent_grants() {
    use super::mcp_access as mcp;
    let f = Fixture::new().await;
    let client = mcp::register(&f).await;
    let request = mcp::begin(&f, &client).await;
    let read = response_json(consent(&f, "alice", "read", &request, None).await, 200).await;
    assert_eq!(read["kind"], "agent");
    let code = mcp::approve(&f, &request, false).await;
    let tokens = response_json(
        exchange(&f, mcp::exchange_body(&f, &client, &code)).await,
        200,
    )
    .await;
    assert!(tokens.get("refresh_token").is_none());
    assert_eq!(tokens["scope"], "aether");
    assert!(
        tokens["access_token"]
            .as_str()
            .unwrap()
            .starts_with("aether_mcp_")
    );
    assert_eq!(
        count(&f, "SELECT count(*) FROM aether_identity.sync_devices").await,
        0
    );
    assert_eq!(
        count(&f, "SELECT count(*) FROM aether_identity.agent_connections").await,
        1
    );
}

#[tokio::test]
#[ignore = "disposable PostgreSQL"]
async fn identity_upgrade_from_schema5_adds_sync_devices() {
    let f = Fixture::new().await;
    let client = register(&f, NAME).await;
    grant(&f, &client).await;
    f.sql("DROP TABLE aether_identity.sync_devices; ALTER TABLE aether_identity.oauth_requests DROP COLUMN device_id").await;
    let previous = format!(
        "{}{}{}{}{}",
        include_str!("../../../identity/src/schema.sql"),
        include_str!("../../../identity/src/schema2.sql"),
        include_str!("../../../identity/src/schema3.sql"),
        include_str!("../../../identity/src/schema4.sql"),
        include_str!("../../../identity/src/schema5.sql")
    );
    f.pool
        .get()
        .await
        .unwrap()
        .execute(
            "UPDATE aether_identity.schema_state SET version=5,checksum=$1",
            &[&format!("{:x}", Sha256::digest(previous))],
        )
        .await
        .unwrap();
    assert!(f.identity.check_schema().await.is_err());
    f.identity.migrate().await.unwrap();
    f.identity.migrate().await.unwrap();
    f.identity.check_schema().await.unwrap();
    assert_eq!(
        count(
            &f,
            "SELECT version::bigint FROM aether_identity.schema_state"
        )
        .await,
        6
    );
    assert_eq!(
        count(&f, "SELECT count(*) FROM aether_identity.sync_devices").await,
        0
    );
    f.identity.authenticate(&token("alice")).await.unwrap();
}

#[tokio::test]
#[ignore = "disposable PostgreSQL"]
async fn drive_sync_request_is_approved_once() {
    let f = Fixture::new().await;
    let client = register(&f, NAME).await;
    let request = request(&f, &client).await;
    response_json(approve(&f, "alice", &request).await, 200).await;
    assert_eq!(approve(&f, "alice", &request).await.status(), 403);
    assert_eq!(
        consent(&f, "alice", "deny", &request, None).await.status(),
        403
    );
    assert_eq!(
        count(&f, "SELECT count(*) FROM aether_identity.sync_devices").await,
        1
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
async fn sync_post(f: &Fixture, token: &str, path: &str, body: Value) -> reqwest::Response {
    bearer(f, reqwest::Method::POST, path, token)
        .json(&body)
        .send()
        .await
        .unwrap()
}
pub(super) async fn sync_token(f: &Fixture, name: &str) -> (String, Value) {
    let client = register(f, name).await;
    let tokens = grant(f, &client).await;
    (client, tokens)
}
pub(super) fn access(tokens: &Value) -> String {
    tokens["access_token"].as_str().unwrap().into()
}

#[tokio::test]
#[ignore = "disposable PostgreSQL runner"]
async fn sync_token_reaches_drive_library_and_documents_as_the_user() {
    let f = Fixture::new().await;
    f.docs
        .mutate(&token("alice"), &create("mine"))
        .await
        .unwrap();
    f.docs.mutate(&token("bob"), &create("bobs")).await.unwrap();
    let (_, tokens) = sync_token(&f, NAME).await;
    let t = access(&tokens);
    let list = sync_post(&f, &t, "/api/drive/list", json!({})).await;
    assert_eq!(list.status(), 200);
    let list: Value = list.json().await.unwrap();
    let ids: Vec<&str> = list["files"]
        .as_array()
        .unwrap()
        .iter()
        .map(|v| v["id"].as_str().unwrap())
        .collect();
    assert_eq!(ids, ["mine"]);
    let begin = sync_post(
        &f,
        &t,
        "/api/drive/upload_begin",
        json!({"operation_id":"sync-up","name":"note.bin","size":5}),
    )
    .await;
    assert_eq!(begin.status(), 200);
    let upload = begin.json::<Value>().await.unwrap()["id"]
        .as_str()
        .unwrap()
        .to_string();
    let chunk = sync_post(
        &f,
        &t,
        "/api/drive/upload_chunk",
        json!({"upload":upload,"offset":0,"data_base64":base64::engine::general_purpose::STANDARD.encode(b"hello")}),
    )
    .await;
    assert_eq!(chunk.status(), 200);
    let finish = sync_post(&f, &t, "/api/drive/upload_finish", json!({"upload":upload})).await;
    assert_eq!(finish.status(), 200);
    let file = finish.json::<Value>().await.unwrap()["id"]
        .as_str()
        .unwrap()
        .to_string();
    let download = bearer(
        &f,
        reqwest::Method::GET,
        &format!("/api/drive/download?id={file}"),
        &t,
    )
    .send()
    .await
    .unwrap();
    assert_eq!(download.status(), 200);
    assert_eq!(download.bytes().await.unwrap(), &b"hello"[..]);
    assert_eq!(
        sync_post(
            &f,
            &t,
            "/api/library/history",
            json!({"app":"map","id":"mine"})
        )
        .await
        .status(),
        200
    );
    assert_eq!(
        sync_post(&f, &t, "/api/v1/documents/read", json!({"id":"mine"}))
            .await
            .status(),
        200
    );
    // Only the user's own permissions apply.
    let theirs = json!({"app":"map","id":"bobs"});
    assert_eq!(
        sync_post(&f, &t, "/api/library/history", theirs.clone())
            .await
            .status(),
        404
    );
    assert_eq!(f.library("alice", "history", theirs).await.status(), 404);
}

#[tokio::test]
#[ignore = "disposable PostgreSQL runner"]
async fn sync_token_is_refused_off_the_drive_routes() {
    use reqwest::Method;
    let f = Fixture::new().await;
    let (_, tokens) = sync_token(&f, NAME).await;
    let t = access(&tokens);
    for (method, path) in [
        (Method::GET, "/api/v1/identity/session"),
        (Method::POST, "/api/automation/connections/list"),
        (Method::POST, "/api/admin/service"),
        (Method::POST, "/api/login"),
        (Method::GET, "/api/library/changes?app=drive&id=x"),
        (Method::POST, "/mcp"),
        (Method::GET, "/api/drive/list"),
        (Method::POST, "/api/drive/grant"),
        (Method::POST, "/api/drive/link_create"),
        (Method::POST, "/api/drive/administration"),
        (Method::POST, "/api/drive/sync_devices"),
        (Method::POST, "/api/drive/sync_device_revoke"),
        (Method::POST, "/api/library/save"),
        (Method::POST, "/api/v1/documents/mutate"),
        (Method::POST, "/api/v1/documents/grant"),
        (Method::POST, "/api/v1/documents/list"),
    ] {
        let r = bearer(&f, method.clone(), path, &t)
            .header("content-type", "application/json")
            .body("{}")
            .send()
            .await
            .unwrap();
        assert_eq!(r.status(), 401, "{method} {path}");
    }
    // Cookie and bearer together, a lapsed token, a refresh token as bearer.
    let both = bearer(&f, reqwest::Method::POST, "/api/drive/list", &t)
        .header("cookie", format!("{COOKIE}={}", token("alice")))
        .json(&json!({}))
        .send()
        .await
        .unwrap();
    assert_eq!(both.status(), 401);
    let refresh_token = tokens["refresh_token"].as_str().unwrap();
    assert_eq!(
        sync_post(&f, refresh_token, "/api/drive/list", json!({}))
            .await
            .status(),
        401
    );
    assert_eq!(
        sync_post(&f, &t, "/api/drive/list", json!({}))
            .await
            .status(),
        200
    );
    f.sql("UPDATE aether_identity.sync_devices SET access_expires=clock_timestamp()-interval '1 second'")
        .await;
    assert_eq!(
        sync_post(&f, &t, "/api/drive/list", json!({}))
            .await
            .status(),
        401
    );
}

#[tokio::test]
#[ignore = "disposable PostgreSQL runner"]
async fn sync_requests_need_no_origin_header() {
    let f = Fixture::new().await;
    let (_, tokens) = sync_token(&f, NAME).await;
    let t = access(&tokens);
    let r = sync_post(&f, &t, "/api/drive/list", json!({})).await;
    assert_eq!(r.status(), 200);
    let r = bearer(&f, reqwest::Method::POST, "/api/drive/list", &t)
        .header("sec-fetch-site", "none")
        .json(&json!({}))
        .send()
        .await
        .unwrap();
    assert_eq!(r.status(), 200);
    // A cookie session without Origin is still refused, and sync keeps JSON-only bodies.
    let r = f
        .client
        .post(format!("{}/api/drive/list", f.url))
        .header("cookie", format!("{COOKIE}={}", token("alice")))
        .json(&json!({}))
        .send()
        .await
        .unwrap();
    assert_eq!(r.status(), 403);
    let r = bearer(&f, reqwest::Method::POST, "/api/drive/list", &t)
        .header("content-type", "text/plain")
        .body("{}")
        .send()
        .await
        .unwrap();
    assert_eq!(r.status(), 415);
}

pub(super) async fn devices(f: &Fixture, user: &str, all: bool) -> Value {
    let r = f
        .client
        .post(format!("{}/api/drive/sync_devices", f.url))
        .header("origin", &f.url)
        .header("cookie", format!("{COOKIE}={}", token(user)))
        .json(&json!({"all":all}))
        .send()
        .await
        .unwrap();
    assert_eq!(r.status(), 200);
    r.json::<Value>().await.unwrap()["devices"].clone()
}
pub(super) async fn revoke(f: &Fixture, user: &str, id: &str) -> reqwest::Response {
    f.client
        .post(format!("{}/api/drive/sync_device_revoke", f.url))
        .header("origin", &f.url)
        .header("cookie", format!("{COOKIE}={}", token(user)))
        .json(&json!({"id":id}))
        .send()
        .await
        .unwrap()
}

#[tokio::test]
#[ignore = "disposable PostgreSQL runner"]
async fn devices_are_listed_and_revocable_by_owner_and_admin() {
    let f = Fixture::new().await;
    let (c1, t1) = sync_token(&f, "Laptop").await;
    let (_, t2) = sync_token(&f, "Desktop").await;
    // An approval that was never exchanged is not a device.
    let pending = request(&f, &register(&f, "Pending").await).await;
    response_json(approve(&f, "alice", &pending).await, 200).await;
    let mine = devices(&f, "alice", false).await;
    assert_eq!(mine.as_array().unwrap().len(), 2);
    let iso = |v: &Value| {
        let s = v.as_str().unwrap();
        s.len() == 20 && s.ends_with('Z') && s.as_bytes()[10] == b'T'
    };
    assert!(iso(&mine[0]["created"]) && iso(&mine[0]["last_seen"]));
    assert_eq!(mine[0]["active"], true);
    assert_eq!(mine[0]["username"], "alice");
    assert_eq!(devices(&f, "bob", false).await, json!([]));
    let laptop = mine
        .as_array()
        .unwrap()
        .iter()
        .find(|d| d["name"] == "Laptop")
        .unwrap()["id"]
        .as_str()
        .unwrap()
        .to_string();
    let desktop = mine
        .as_array()
        .unwrap()
        .iter()
        .find(|d| d["name"] == "Desktop")
        .unwrap()["id"]
        .as_str()
        .unwrap()
        .to_string();
    // Not yours and unknown are the same refusal (Identity Forbidden -> 403).
    assert_eq!(revoke(&f, "bob", &laptop).await.status(), 403);
    assert_eq!(revoke(&f, "alice", "sync-missing").await.status(), 403);
    assert_eq!(
        revoke(&f, "alice", &laptop)
            .await
            .json::<Value>()
            .await
            .unwrap(),
        json!({"ok":true})
    );
    assert_eq!(
        sync_post(&f, &access(&t1), "/api/drive/list", json!({}))
            .await
            .status(),
        401
    );
    assert_eq!(
        refresh(&f, &c1, t1["refresh_token"].as_str().unwrap())
            .await
            .status(),
        400
    );
    // Revoked devices stay listed, inactive.
    let after = devices(&f, "alice", false).await;
    assert_eq!(after.as_array().unwrap().len(), 2);
    let laptop_row = after
        .as_array()
        .unwrap()
        .iter()
        .find(|d| d["id"] == laptop.as_str())
        .unwrap();
    assert_eq!(laptop_row["active"], false);
    // Admin sees everyone's devices and can revoke; bob cannot ask for all.
    let all = devices(&f, "admin", true).await;
    assert!(
        all.as_array()
            .unwrap()
            .iter()
            .any(|d| d["id"] == desktop.as_str())
    );
    let bob_all = f
        .client
        .post(format!("{}/api/drive/sync_devices", f.url))
        .header("origin", &f.url)
        .header("cookie", format!("{COOKIE}={}", token("bob")))
        .json(&json!({"all":true}))
        .send()
        .await
        .unwrap();
    assert_eq!(bob_all.status(), 403);
    assert_eq!(revoke(&f, "admin", &desktop).await.status(), 200);
    assert_eq!(
        sync_post(&f, &access(&t2), "/api/drive/list", json!({}))
            .await
            .status(),
        401
    );
}
