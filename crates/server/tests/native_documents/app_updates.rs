//! End-to-end hot app activation against the real HTTP/identity boundary.
use super::*;
use aether_server::native::{frontends::Frontends, map_distribution::Distribution};
use std::{fs, path::Path};
fn sha(data: &[u8]) -> String {
    format!("{:x}", Sha256::digest(data))
}
fn files(version: u32) -> Vec<(&'static str, String)> {
    vec![("index.html", "<html><head><script type=\"module\" src=\"/cad/main.js\"></script></head><body><button id=\"lazy\">Load deferred module</button><output id=\"version\"></output><output id=\"deferred\"></output><a href=\"#details\">Details</a></body></html>".into()),
    ("main.js", format!("document.querySelector('#version').textContent='{version}'; document.querySelector('#lazy').onclick=async()=>{{const m=await import('/cad/lazy.js'); document.querySelector('#deferred').textContent=m.version;}};")),
    ("lazy.js", format!("export const version='{version}';"))]
}
fn stage(root: &Path, number: u32) -> String {
    let folder = root.join(format!("packages/cad/alpha-0.1.{number}"));
    fs::create_dir_all(folder.join("frontend")).unwrap();
    let mut entries = serde_json::Map::new();
    for (name, text) in files(number + 1) {
        fs::write(folder.join("frontend").join(name), &text).unwrap();
        entries.insert(
            format!("frontend/{name}"),
            json!({"size":text.len(),"sha256":sha(text.as_bytes())}),
        );
    }
    let data=serde_json::to_vec(&json!({"schema":1,"host_api":1,"app":"cad","release":format!("alpha-0.1.{number}"),"source":{"branch":"alpha-0.1","commit":"a".repeat(40)},"backward_compatible":true,"worker":false,"downloads":false,"files":entries})).unwrap();
    fs::write(folder.join("release.json"), &data).unwrap();
    sha(&data)
}
async fn fixture() -> (Fixture, tempfile::TempDir, tempfile::TempDir) {
    let mut f = Fixture::new().await;
    f.docs
        .configure_app(&token("admin"), "cad", true, false)
        .await
        .unwrap();
    let source = tempfile::tempdir().unwrap();
    let root = source.path();
    for name in [
        "studio",
        "cad",
        "map",
        "session",
        "icons",
        "branding",
        "downloads",
    ] {
        fs::create_dir_all(root.join(name)).unwrap();
    }
    for app in ["studio", "map"] {
        fs::write(
            root.join(app).join("index.html"),
            format!("<html><head></head><body>{app} v1</body></html>"),
        )
        .unwrap();
    }
    for (name, text) in files(1) {
        fs::write(root.join("cad").join(name), text).unwrap();
    }
    fs::write(root.join("session/account.js"), "export {};").unwrap();
    fs::write(root.join("session/account.css"), "body{}").unwrap();
    let studio = std::env::var("AETHER_TEST_UPDATES_STUDIO")
        .unwrap_or_else(|_| root.join("studio").display().to_string());
    let assets: Value = std::env::var_os("AETHER_TEST_UPDATES_ASSETS")
        .map(|path| serde_json::from_slice(&fs::read(path).unwrap()).unwrap())
        .unwrap_or(json!({"session":"session","icons":"icons","branding":"branding"}));
    let config = root.join("frontends.json");
    fs::write(&config,serde_json::to_vec(&json!({"schema":1,"studio":studio,"session":assets["session"],"icons":assets["icons"],"branding":assets["branding"],"apps":{"cad":"cad","map":"map"}})).unwrap()).unwrap();
    let mut downloads = serde_json::Map::new();
    for name in [
        "install.sh",
        "aether_player.py",
        "aether_setup.py",
        "aether_receiver.py",
        "aether-projector-setup.sh",
        "app.zip",
    ] {
        let data = if name == "install.sh" {
            "#!/bin/sh\n# @@AETHER_SERVER_URL@@\n"
        } else {
            "unchanged Map player"
        };
        fs::write(root.join("downloads").join(name), data).unwrap();
        downloads.insert(
            name.into(),
            json!({"size":data.len(),"sha256":sha(data.as_bytes())}),
        );
    }
    let dist = root.join("downloads/map-downloads.json");
    fs::write(
        &dist,
        serde_json::to_vec(&json!({"schema":1,"app":"map","files":downloads})).unwrap(),
    )
    .unwrap();
    let updates = tempfile::Builder::new()
        .prefix("app-updates-")
        .tempdir_in("/tmp")
        .unwrap();
    {
        use std::os::unix::fs::PermissionsExt;
        fs::set_permissions(updates.path(), fs::Permissions::from_mode(0o700)).unwrap();
    }
    stage(updates.path(), 1);
    let listener = tokio::net::TcpListener::bind("127.0.0.1:0").await.unwrap();
    let url = format!("http://{}", listener.local_addr().unwrap());
    let settings = aether_server::settings::Settings::new(f.pool.clone(), f.identity.clone());
    settings.migrate(&Default::default()).await.unwrap();
    let host = NativeHost::new(f.identity.clone(), &url, 64, Duration::from_secs(30))
        .unwrap()
        .with_documents(f.docs.clone())
        .with_settings(settings)
        .with_frontends(Frontends::load(&config).unwrap())
        .with_map_distribution(Distribution::load(&dist).unwrap())
        .with_app_updates(updates.path())
        .unwrap();
    host.start_app_update_control().unwrap();
    f.task.abort();
    f.task = tokio::spawn(async move {
        axum::serve(
            listener,
            router(host).into_make_service_with_connect_info::<SocketAddr>(),
        )
        .await
        .unwrap();
    });
    f.url = url;
    f.client = reqwest::Client::builder()
        .no_proxy()
        .redirect(reqwest::redirect::Policy::none())
        .build()
        .unwrap();
    (f, source, updates)
}
fn get(f: &Fixture, path: &str, user: Option<&str>) -> reqwest::RequestBuilder {
    let r = f.client.get(format!("{}{path}", f.url));
    if let Some(user) = user {
        r.header("cookie", format!("{COOKIE}={}", token(user)))
    } else {
        r
    }
}
fn post(f: &Fixture, path: &str, user: &str, data: Value) -> reqwest::RequestBuilder {
    f.client
        .post(format!("{}{path}", f.url))
        .header("origin", &f.url)
        .header("cookie", format!("{COOKIE}={}", token(user)))
        .json(&data)
}
async fn catalog(f: &Fixture) -> Value {
    get(f, "/api/admin/app-updates", Some("admin"))
        .send()
        .await
        .unwrap()
        .json()
        .await
        .unwrap()
}
#[tokio::test]
#[ignore = "disposable PostgreSQL runner"]
async fn app_updates_auth_cas_assets_downloads_and_operator_control() {
    let (f, _source, updates) = fixture().await;
    for (user, status) in [(None, 401), (Some("alice"), 403)] {
        assert_eq!(
            get(&f, "/api/admin/app-updates", user)
                .send()
                .await
                .unwrap()
                .status(),
            status
        );
    }
    let before = catalog(&f).await;
    let cad = &before["apps"][0];
    let map = &before["apps"][1];
    let original = cad["current"].as_str().unwrap();
    let payload = json!({"app":"cad","release":"alpha-0.1.1","expected_current":original,"sha256":cad["available"][0]["sha256"]});
    assert_eq!(
        post(
            &f,
            "/api/admin/app-updates/activate",
            "alice",
            payload.clone()
        )
        .send()
        .await
        .unwrap()
        .status(),
        403
    );
    assert_eq!(
        post(
            &f,
            "/api/admin/app-updates/activate",
            "admin",
            payload.clone()
        )
        .header("origin", "https://untrusted.invalid")
        .send()
        .await
        .unwrap()
        .status(),
        403
    );
    let archive = get(&f, "/api/map/app.zip", Some("admin"))
        .send()
        .await
        .unwrap()
        .bytes()
        .await
        .unwrap();
    let old = get(&f, "/cad/index.html?document=test", Some("admin"))
        .send()
        .await
        .unwrap();
    assert_eq!(old.status(), 200);
    assert_eq!(old.headers()["cache-control"], "no-store");
    assert_eq!(old.headers()["x-aether-app-release"], original);
    let pinned = format!("/cad/_releases/{original}/main.js");
    let old_html = old.text().await.unwrap();
    assert!(old_html.contains(&format!("src=\"{pinned}\"")));
    assert!(old_html.contains(&format!("<base href=\"/cad/_releases/{original}/\">")));
    assert_eq!(
        post(
            &f,
            "/api/admin/app-updates/activate",
            "admin",
            payload.clone()
        )
        .send()
        .await
        .unwrap()
        .status(),
        200
    );
    assert_eq!(catalog(&f).await["apps"][1], *map);
    let old_asset = get(&f, "/cad/main.js", Some("admin"))
        .header("referer", format!("{}{pinned}", f.url))
        .send()
        .await
        .unwrap();
    assert_eq!(old_asset.status(), 302);
    let old_path = old_asset.headers()["location"].to_str().unwrap();
    assert!(old_path.contains(original));
    let response = get(&f, old_path, Some("admin")).send().await.unwrap();
    assert_eq!(response.headers()["referrer-policy"], "same-origin");
    assert!(response.text().await.unwrap().contains("textContent='1'"));
    assert!(
        get(&f, "/cad/_releases/alpha-0.1.1/main.js", Some("admin"))
            .send()
            .await
            .unwrap()
            .text()
            .await
            .unwrap()
            .contains("textContent='2'")
    );
    assert_eq!(get(&f, &pinned, None).send().await.unwrap().status(), 401);
    // A refresh at the same document URL gets the newly selected app shell.
    let latest = get(&f, "/cad/index.html?document=test", Some("admin"))
        .send()
        .await
        .unwrap();
    assert_eq!(latest.status(), 200);
    assert_eq!(latest.headers()["x-aether-app-release"], "alpha-0.1.1");
    assert!(
        latest
            .text()
            .await
            .unwrap()
            .contains("/cad/_releases/alpha-0.1.1/main.js")
    );
    // Old bookmarks normalize even when that historical release is not retained.
    for release in [original, "removed-release"] {
        let legacy =
            format!("/cad/_releases/{release}/index.html?document=test%20name&workspace=branch");
        let response = get(&f, &legacy, Some("admin")).send().await.unwrap();
        assert_eq!(response.status(), 302);
        assert_eq!(
            response.headers()["location"],
            "/cad/index.html?document=test%20name&workspace=branch"
        );
        assert_eq!(get(&f, &legacy, None).send().await.unwrap().status(), 302);
    }
    assert_eq!(
        get(&f, "/api/map/app.zip", Some("admin"))
            .send()
            .await
            .unwrap()
            .bytes()
            .await
            .unwrap(),
        archive
    );
    assert_eq!(
        post(&f, "/api/admin/app-updates/activate", "admin", payload)
            .send()
            .await
            .unwrap()
            .status(),
        200
    );
    let digest = stage(updates.path(), 2);
    let stale =
        json!({"app":"cad","release":"alpha-0.1.2","expected_current":original,"sha256":digest});
    assert_eq!(
        post(&f, "/api/admin/app-updates/activate", "admin", stale)
            .send()
            .await
            .unwrap()
            .status(),
        409
    );
    let script = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../dev/rebuild/app_update.py");
    let control = tokio::process::Command::new("python3")
        .arg(script)
        .args([
            "--updates-root",
            updates.path().to_str().unwrap(),
            "activate",
            "--app",
            "cad",
            "--release",
            "alpha-0.1.2",
            "--expected-current",
            "alpha-0.1.1",
            "--sha256",
            &digest,
        ])
        .output()
        .await
        .unwrap();
    assert!(
        control.status.success(),
        "{}",
        String::from_utf8_lossy(&control.stderr)
    );
    assert_eq!(catalog(&f).await["apps"][0]["current"], "alpha-0.1.2");
    let rollback = json!({"app":"cad","release":"alpha-0.1.1","expected_current":"alpha-0.1.2"});
    assert_eq!(
        post(&f, "/api/admin/app-updates/rollback", "admin", rollback)
            .send()
            .await
            .unwrap()
            .status(),
        200
    );
    assert_eq!(
        get(&f, "/api/status", Some("admin"))
            .send()
            .await
            .unwrap()
            .status(),
        200
    );
    assert_eq!(catalog(&f).await["apps"][1], *map);
}
#[tokio::test]
#[ignore = "disposable PostgreSQL, built Studio and Chromium"]
async fn app_updates_browser_old_editors_keep_their_lazy_modules() {
    assert!(
        std::env::var_os("AETHER_TEST_UPDATES_STUDIO").is_some(),
        "Supply the actual built Studio directory"
    );
    let (f, _source, _updates) = fixture().await;
    let script = Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("../../dev/rebuild/app-updates/browser-check.mjs");
    let result = tokio::process::Command::new(
        std::env::var("AETHER_TEST_NODE").unwrap_or("/usr/local/bin/node".into()),
    )
    .arg(script)
    .arg(&f.url)
    .arg(token("admin"))
    .output()
    .await
    .unwrap();
    assert!(
        result.status.success(),
        "{}\n{}",
        String::from_utf8_lossy(&result.stdout),
        String::from_utf8_lossy(&result.stderr)
    );
}
