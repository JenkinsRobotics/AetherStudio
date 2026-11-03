use super::*;
use std::fs;
fn private_root() -> tempfile::TempDir {
    let root = tempfile::tempdir().unwrap();
    #[cfg(unix)]
    {
        use std::os::unix::fs::PermissionsExt;
        fs::set_permissions(root.path(), fs::Permissions::from_mode(0o700)).unwrap();
    }
    root
}
fn runtime(root: &Path) -> Runtime {
    for name in ["studio", "cad", "map", "session", "icons", "branding"] {
        fs::create_dir_all(root.join(name)).unwrap();
    }
    for app in ["studio", "cad", "map"] {
        fs::write(
            root.join(app).join("index.html"),
            format!("<html><head></head><body>{app} original</body></html>"),
        )
        .unwrap();
    }
    fs::write(root.join("session/account.js"), "export {};").unwrap();
    fs::write(root.join("session/account.css"), "body{}").unwrap();
    let path = root.join("frontends.json");
    fs::write(&path, serde_json::to_vec(&json!({"schema":1,"studio":"studio","session":"session","icons":"icons","branding":"branding","apps":{"cad":"cad","map":"map"}})).unwrap()).unwrap();
    Runtime {
        frontends: Frontends::load(&path).unwrap(),
        products: None,
        downloads: None,
    }
}
fn stage(root: &Path, app: &str, number: u64) -> String {
    let release = format!("alpha-0.1.{number}");
    let folder = root.join("packages").join(app).join(&release);
    fs::create_dir_all(folder.join("frontend")).unwrap();
    let bytes = format!("<html><head></head><body>{app} {release}</body></html>");
    fs::write(folder.join("frontend/index.html"), &bytes).unwrap();
    let value = json!({"schema":1,"host_api":1,"app":app,"release":release,"source":{"branch":"alpha-0.1","commit":"a".repeat(40)},"backward_compatible":true,"worker":false,"downloads":false,"files":{"frontend/index.html":{"size":bytes.len(),"sha256":hash(bytes.as_bytes())}}});
    let data = serde_json::to_vec(&value).unwrap();
    fs::write(folder.join("release.json"), &data).unwrap();
    hash(&data)
}
#[test]
fn independent_activation_cas_retention_restart_and_rollback() {
    let files = tempfile::tempdir().unwrap();
    let root = private_root();
    let base = runtime(files.path());
    let versions = base.frontends.versions();
    let service = Updates::open(root.path(), base.clone()).unwrap();
    assert!(matches!(
        Updates::open(root.path(), base.clone()),
        Err(Error::Conflict)
    ));
    let cad = stage(root.path(), "cad", 1);
    let map = stage(root.path(), "map", 1);
    std::thread::scope(|scope| {
        let one = scope.spawn(|| {
            service
                .activate("cad", "alpha-0.1.1", &versions["cad"], &cad, false)
                .unwrap()
        });
        let two = scope.spawn(|| {
            service
                .activate("map", "alpha-0.1.1", &versions["map"], &map, false)
                .unwrap()
        });
        one.join().unwrap();
        two.join().unwrap();
    });
    assert_eq!(
        service.snapshot().frontends.versions(),
        BTreeMap::from([
            ("cad".into(), "alpha-0.1.1".into()),
            ("map".into(), "alpha-0.1.1".into())
        ])
    );
    assert!(
        service
            .snapshot()
            .frontends
            .accepts_path(&format!("/cad/_releases/{}/index.html", versions["cad"]))
    );
    assert_eq!(
        service
            .activate("cad", "alpha-0.1.1", &versions["cad"], &cad, false)
            .unwrap()["already_applied"],
        true
    );
    let cad2 = stage(root.path(), "cad", 2);
    assert!(matches!(
        service.activate("cad", "alpha-0.1.2", &versions["cad"], &cad2, false),
        Err(Error::Conflict)
    ));
    service
        .activate("cad", "alpha-0.1.2", "alpha-0.1.1", &cad2, false)
        .unwrap();
    service
        .rollback("cad", "alpha-0.1.1", "alpha-0.1.2")
        .unwrap();
    let status = service.status().unwrap();
    drop(service);
    let restored = Updates::open(root.path(), base).unwrap();
    assert_eq!(restored.status().unwrap(), status);
    assert_eq!(
        restored.snapshot().frontends.versions()["map"],
        "alpha-0.1.1"
    );
    assert!(matches!(
        restored.activate("cad", "alpha-0.1.2", "alpha-0.1.1", &cad2, false),
        Err(Error::Incompatible)
    ));
    // Forward restore is explicit, not a reuse of an immutable release ID.
    restored
        .rollback("cad", "alpha-0.1.2", "alpha-0.1.1")
        .unwrap();
    restored
        .rollback("map", &versions["map"], "alpha-0.1.1")
        .unwrap();
    assert_eq!(
        restored.snapshot().frontends.versions()["cad"],
        "alpha-0.1.2"
    );
}
#[test]
fn invalid_or_changed_package_never_changes_current_state() {
    let files = tempfile::tempdir().unwrap();
    let root = private_root();
    let base = runtime(files.path());
    let current = base.frontends.versions()["cad"].clone();
    let service = Updates::open(root.path(), base).unwrap();
    let digest = stage(root.path(), "cad", 1);
    let path = root.path().join("packages/cad/alpha-0.1.1/release.json");
    let good = fs::read(&path).unwrap();
    for (key, bad) in [
        ("schema", json!(2)),
        ("host_api", json!(2)),
        ("app", json!("map")),
        ("release", json!("alpha-0.1.01")),
        ("backward_compatible", json!(false)),
        ("downloads", json!(true)),
        ("source", json!({"branch":"master","commit":"a".repeat(40)})),
    ] {
        let mut value: Value = serde_json::from_slice(&good).unwrap();
        value[key] = bad;
        let bytes = serde_json::to_vec(&value).unwrap();
        fs::write(&path, &bytes).unwrap();
        assert!(
            service
                .activate("cad", "alpha-0.1.1", &current, &hash(&bytes), false)
                .is_err(),
            "{key}"
        );
        assert_eq!(service.snapshot().frontends.versions()["cad"], current);
        assert!(!root.path().join("active.json").exists());
    }
    fs::write(&path, &good).unwrap();
    assert!(matches!(
        service.activate("cad", "alpha-0.1.1", &current, &"0".repeat(64), false),
        Err(Error::Conflict)
    ));
    fs::write(
        root.path()
            .join("packages/cad/alpha-0.1.1/frontend/index.html"),
        "tampered",
    )
    .unwrap();
    assert!(
        service
            .activate("cad", "alpha-0.1.1", &current, &digest, false)
            .is_err()
    );
    assert_eq!(service.snapshot().frontends.versions()["cad"], current);
}
#[test]
fn version_and_path_validation() {
    for bad in [
        "alpha-0.1.0",
        "alpha-0.1.01",
        "alpha-0.1.+1",
        "../1",
        "0.1",
        "alpha-0.1.18446744073709551616",
    ] {
        assert!(package::index(bad).is_none(), "{bad}");
    }
    assert_eq!(package::index("alpha-0.1.42"), Some(42));
    let files = tempfile::tempdir().unwrap();
    let root = private_root();
    let service = Updates::open(root.path(), runtime(files.path())).unwrap();
    stage(root.path(), "cad", 1);
    let path = root.path().join("packages/cad/alpha-0.1.1/release.json");
    let original: Value = serde_json::from_slice(&fs::read(&path).unwrap()).unwrap();
    for bad in [
        "frontend/../secret",
        "frontend/.env",
        "/etc/secret",
        "frontend//index.html",
        "frontend/\\secret",
    ] {
        let mut value = original.clone();
        value["files"][bad] = json!({"size":0,"sha256":hash(b"")});
        fs::write(&path, serde_json::to_vec(&value).unwrap()).unwrap();
        assert!(package::describe(root.path(), "cad", "alpha-0.1.1").is_err());
    }
    assert_eq!(service.status().unwrap()["apps"][0]["available"], json!([]));
}
#[cfg(unix)]
#[test]
fn symlinks_and_changed_host_baseline_are_rejected() {
    let files = tempfile::tempdir().unwrap();
    let root = private_root();
    let base = runtime(files.path());
    let current = base.frontends.versions()["cad"].clone();
    let service = Updates::open(root.path(), base.clone()).unwrap();
    let digest = stage(root.path(), "cad", 1);
    let path = root
        .path()
        .join("packages/cad/alpha-0.1.1/frontend/index.html");
    let original = fs::read(&path).unwrap();
    fs::remove_file(&path).unwrap();
    std::os::unix::fs::symlink(files.path().join("cad/index.html"), &path).unwrap();
    assert!(
        service
            .activate("cad", "alpha-0.1.1", &current, &digest, false)
            .is_err()
    );
    fs::remove_file(&path).unwrap();
    fs::write(&path, original).unwrap();
    service
        .activate("cad", "alpha-0.1.1", &current, &digest, false)
        .unwrap();
    drop(service);
    fs::write(files.path().join("map/index.html"), "different baseline").unwrap();
    let changed = Runtime {
        frontends: Frontends::load(&files.path().join("frontends.json")).unwrap(),
        ..base
    };
    assert!(matches!(
        Updates::open(root.path(), changed),
        Err(Error::Incompatible)
    ));
}

fn worker(root: &Path, version: u32, breaking: bool) -> PathBuf {
    fs::create_dir_all(root).unwrap();
    let script = format!(
        "for await (const c of process.stdin) {{}}; console.log(JSON.stringify({{result:{{version:{version}}}}}));"
    );
    fs::write(root.join("runner.mjs"), &script).unwrap();
    let mut command = json!({"id":"cad.inspect","title":"Inspect","description":"Fixture","writes":false,"annotations":{"readOnlyHint":true,"openWorldHint":false},"inputSchema":{"type":"object","properties":{"app":{"type":"string","enum":["cad"]},"id":{"type":"string"}},"required":["app","id"],"additionalProperties":false}});
    if breaking {
        command["inputSchema"]["properties"]["part_id"] = json!({"type":"string"});
    }
    let path = root.join("native-worker.json");
    fs::write(&path,serde_json::to_vec(&json!({"schema":1,"app":"cad","entry":"runner.mjs","sha256":hash(script.as_bytes()),"commands":[command],"services":["/api/cad/ping"]})).unwrap()).unwrap();
    path
}
fn products(files: &Path) -> Products {
    let manifest = worker(&files.join("worker"), 0, false);
    let config = files.join("products.json");
    fs::write(&config,serde_json::to_vec(&json!({"schema":1,"node":std::env::var("AETHER_TEST_NODE").unwrap_or("/usr/local/bin/node".into()),"manifests":[manifest]})).unwrap()).unwrap();
    Products::load(&config).unwrap()
}
/// Stage cad alpha-0.1.{number} with its own worker reporting `version: number`.
fn stage_worker(root: &Path, number: u64, breaking: bool) -> String {
    stage(root, "cad", number);
    let directory = root.join(format!("packages/cad/alpha-0.1.{number}"));
    worker(&directory.join("worker"), number as u32, breaking);
    let path = directory.join("release.json");
    let mut release: Value = serde_json::from_slice(&fs::read(&path).unwrap()).unwrap();
    release["worker"] = json!(true);
    for name in ["runner.mjs", "native-worker.json"] {
        let data = fs::read(directory.join("worker").join(name)).unwrap();
        release["files"][format!("worker/{name}")] =
            json!({"size":data.len(),"sha256":hash(&data)});
    }
    let data = serde_json::to_vec(&release).unwrap();
    fs::write(path, &data).unwrap();
    hash(&data)
}
async fn version(updates: &Updates) -> Value {
    updates
        .snapshot()
        .products
        .unwrap()
        .service("/api/cad/ping", &json!({}))
        .await
        .unwrap()["version"]
        .clone()
}
#[tokio::test]
async fn attested_contract_change_survives_restart_and_blocks_rollback_across_it() {
    let files = tempfile::tempdir().unwrap();
    let root = private_root();
    let mut base = runtime(files.path());
    base.products = Some(products(files.path()));
    let bundled = base.frontends.versions()["cad"].clone();
    let breaking = stage_worker(root.path(), 1, true);
    let updates = Updates::open(root.path(), base.clone()).unwrap();
    assert!(matches!(
        updates.activate("cad", "alpha-0.1.1", &bundled, &breaking, false),
        Err(Error::Incompatible)
    ));
    assert_eq!(version(&updates).await, 0);
    updates
        .activate("cad", "alpha-0.1.1", &bundled, &breaking, true)
        .unwrap();
    assert_eq!(version(&updates).await, 1);
    // Later compatible releases compare against the active worker, not the baseline.
    let next = stage(root.path(), "cad", 2);
    updates
        .activate("cad", "alpha-0.1.2", "alpha-0.1.1", &next, false)
        .unwrap();
    let registry = fs::read_to_string(root.path().join("active.json")).unwrap();
    assert!(registry.contains("\"contract_change\": true"));
    drop(updates);
    let restored = Updates::open(root.path(), base).unwrap();
    assert_eq!(version(&restored).await, 1);
    assert!(matches!(
        restored.rollback("cad", &bundled, "alpha-0.1.2"),
        Err(Error::Incompatible)
    ));
    restored
        .rollback("cad", "alpha-0.1.1", "alpha-0.1.2")
        .unwrap();
    assert_eq!(version(&restored).await, 1);
}
#[tokio::test]
async fn frontend_only_release_inherits_exact_worker_after_rollback_and_restart() {
    let files = tempfile::tempdir().unwrap();
    let root = private_root();
    let mut base = runtime(files.path());
    base.products = Some(products(files.path()));
    let bundled = base.frontends.versions()["cad"].clone();
    let data = stage_worker(root.path(), 1, false);
    let updates = Updates::open(root.path(), base.clone()).unwrap();
    updates
        .activate("cad", "alpha-0.1.1", &bundled, &data, false)
        .unwrap();
    let second = stage(root.path(), "cad", 2);
    updates
        .activate("cad", "alpha-0.1.2", "alpha-0.1.1", &second, false)
        .unwrap();
    assert_eq!(
        updates
            .snapshot()
            .products
            .unwrap()
            .service("/api/cad/ping", &json!({}))
            .await
            .unwrap()["version"],
        1
    );
    updates.rollback("cad", &bundled, "alpha-0.1.2").unwrap();
    let third = stage(root.path(), "cad", 3);
    updates
        .activate("cad", "alpha-0.1.3", &bundled, &third, false)
        .unwrap();
    assert_eq!(
        updates
            .snapshot()
            .products
            .unwrap()
            .service("/api/cad/ping", &json!({}))
            .await
            .unwrap()["version"],
        0
    );
    drop(updates);
    let restored = Updates::open(root.path(), base).unwrap();
    assert_eq!(
        restored
            .snapshot()
            .products
            .unwrap()
            .service("/api/cad/ping", &json!({}))
            .await
            .unwrap()["version"],
        0
    );
    restored
        .rollback("cad", "alpha-0.1.2", "alpha-0.1.3")
        .unwrap();
    assert_eq!(
        restored
            .snapshot()
            .products
            .unwrap()
            .service("/api/cad/ping", &json!({}))
            .await
            .unwrap()["version"],
        1
    );
}
