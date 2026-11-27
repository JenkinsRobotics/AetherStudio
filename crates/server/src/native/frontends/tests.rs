use super::*;
use serde_json::json;
fn fixture() -> (tempfile::TempDir, PathBuf) {
    let temp = tempfile::tempdir().unwrap();
    let p = temp.path();
    for dir in ["studio", "map", "session", "icons", "branding"] {
        std::fs::create_dir(p.join(dir)).unwrap();
    }
    for app in ["studio", "map"] {
        std::fs::write(
            p.join(app).join("index.html"),
            "<html><head></head><body>APP</body></html>",
        )
        .unwrap();
    }
    std::fs::write(p.join("branding/map.png"), b"PNG fixture").unwrap();
    std::fs::write(p.join("session/account.js"), "export {};").unwrap();
    std::fs::write(p.join("session/account.css"), "body{}").unwrap();
    let path = p.join("frontends.json");
    std::fs::write(&path,serde_json::to_vec(&json!({"schema":1,"studio":"studio","session":"session","icons":"icons","branding":"branding","apps":{"map":"map"}})).unwrap()).unwrap();
    (temp, path)
}

#[test]
fn repeated_releases_reuse_digests_without_changing_retained_content() {
    let (temp, path) = fixture();
    let script = temp.path().join("map/main.js");
    std::fs::write(&script, b"export const value = 1;").unwrap();
    let web = Frontends::load(&path).unwrap();
    let original = web.0.files["/map/main.js"].clone();
    assert!(original.digest.get().is_none());

    let mut updated = web.clone();
    for number in 1..=20 {
        let build = Frontends::load_app("map", &temp.path().join("map")).unwrap();
        updated = updated
            .replacing("map", &format!("alpha-0.1.{number}"), build)
            .unwrap();
        assert_eq!(
            updated.0.files["/map/main.js"].bytes.as_ptr(),
            original.bytes.as_ptr()
        );
    }
    // The shared cell survives snapshot clones instead of rehashing retained
    // buffers for every release. Same bytes still share their allocation.
    assert!(original.digest.get().is_some());
    assert!(Arc::ptr_eq(
        &original.digest,
        &web.0.files["/map/main.js"].digest
    ));

    std::fs::write(&script, b"export const value = 2;").unwrap();
    let build = Frontends::load_app("map", &temp.path().join("map")).unwrap();
    let newest = updated.replacing("map", "alpha-0.1.21", build).unwrap();
    assert_ne!(
        newest.0.files["/map/main.js"].digest.get(),
        original.digest.get()
    );
    for number in 1..=20 {
        let retained = newest
            .asset(&format!("/map/_releases/alpha-0.1.{number}/main.js"))
            .unwrap();
        assert_eq!(&retained.bytes[..], b"export const value = 1;");
    }
    assert_eq!(
        &newest.0.files["/map/main.js"].bytes[..],
        b"export const value = 2;"
    );
    let rolled_back = newest.selecting("map", "alpha-0.1.1").unwrap();
    assert_eq!(
        &rolled_back.0.files["/map/main.js"].bytes[..],
        b"export const value = 1;"
    );
}

#[test]
fn snapshot_is_immutable_with_bounded_known_public_paths() {
    let (temp, path) = fixture();
    let p = temp.path();
    for (name, body) in [
        (".env", "secret"),
        ("source.ts", "secret"),
        ("bundle.js.map", "secret"),
        ("key.pem", "secret"),
        ("main.js", "export {}"),
        ("gallery.html", "<div id=\"root\"></div>"),
        ("some icon.svg", "<svg/>"),
    ] {
        std::fs::write(p.join("map").join(name), body).unwrap();
    }
    let web = Frontends::load(&path).unwrap();
    for path in [
        "/",
        "/map",
        "/map/",
        "/map/index.html",
        "/map/main.js",
        "/icons/map.png",
        "/map/some%20icon.svg",
    ] {
        assert!(web.accepts_path(path), "{path}");
    }
    for path in [
        "/api/status",
        "/map/.env",
        "/map/source.ts",
        "/map/bundle.js.map",
        "/map/key.pem",
        "/map/../index.html",
        "/map/%2e%2e/index.html",
        "/map/%00",
        "/map/%xx",
        "//map/",
        "/map/%5cindex.html",
    ] {
        assert!(!web.accepts_path(path), "{path}");
    }
    std::fs::write(p.join("map/main.js"), "changed").unwrap();
    assert_eq!(web.0.files["/map/main.js"].bytes, "export {}");
    assert!(
        std::str::from_utf8(&web.0.files["/map/index.html"].bytes)
            .unwrap()
            .contains("content=\"map\"")
    );
    assert!(
        web.0.files["/suite/account.js"]
            .mime
            .starts_with("text/javascript")
    );
    assert!(
        std::str::from_utf8(&web.0.files["/map/gallery.html"].bytes)
            .unwrap()
            .starts_with("<head><meta name=\"aether-app\"")
    );
    drop(temp);
    assert!(web.installed("map")); // no request-time filesystem dependency
}
#[test]
fn configuration_and_size_limits_fail_before_exposure() {
    let (temp, path) = fixture();
    let good = std::fs::read(&path).unwrap();
    for patch in [
        json!({"schema":2}),
        json!({"password":"secret"}),
        json!({"apps":{"unknown":"map"}}),
        json!({"apps":{"map":"absent"}}),
    ] {
        let mut value: serde_json::Value = serde_json::from_slice(&good).unwrap();
        for (key, value2) in patch.as_object().unwrap() {
            value[key] = value2.clone();
        }
        std::fs::write(&path, serde_json::to_vec(&value).unwrap()).unwrap();
        assert!(Frontends::load(&path).is_err());
    }
    std::fs::write(&path, vec![b' '; 16 * 1024 + 1]).unwrap();
    assert!(Frontends::load(&path).is_err());
    std::fs::write(&path, good).unwrap();
    let file = std::fs::File::create(temp.path().join("map/too-big.wasm")).unwrap();
    file.set_len(MAX_FILE as u64 + 1).unwrap();
    assert!(Frontends::load(&path).is_err());
    let mut snapshot = Snapshot {
        total: MAX_TOTAL,
        ..Snapshot::default()
    };
    assert!(
        snapshot
            .insert("/asset.js".into(), vec![0], "text/javascript")
            .is_err()
    );
}
#[cfg(unix)]
#[test]
fn snapshot_refuses_symlink_files_directories_and_special_files() {
    use std::os::unix::fs::symlink;
    let (temp, path) = fixture();
    let p = temp.path();
    symlink(p.join("session/account.js"), p.join("map/escape.js")).unwrap();
    assert!(Frontends::load(&path).is_err());
    std::fs::remove_file(p.join("map/escape.js")).unwrap();
    symlink(p.join("session"), p.join("map/escape")).unwrap();
    assert!(Frontends::load(&path).is_err());
    std::fs::remove_file(p.join("map/escape")).unwrap();
    let _socket = std::os::unix::net::UnixListener::bind(p.join("map/pipe.js")).unwrap();
    assert!(Frontends::load(&path).is_err());
}

#[test]
fn hosted_manifest_identifies_server_client_and_uses_product_home() {
    let (_temp, path) = fixture();
    let web = Frontends::load(&path).unwrap();
    assert_eq!(
        client_manifest::application(&web, "/map/manifest.webmanifest"),
        Some("map")
    );
    assert_eq!(
        client_manifest::application(&web, "/absent/manifest.webmanifest"),
        None
    );
    let value = client_manifest::manifest("map");
    assert_eq!(value["name"], "Aether Map (Studio)");
    assert_eq!(value["start_url"], "/map/");
    assert_eq!(value["icons"][0]["src"], "/icons/map-studio.png");
}
