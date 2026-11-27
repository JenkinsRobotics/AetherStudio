use super::*;
#[tokio::test]
#[ignore = "disposable PostgreSQL and compiled review widget"]
async fn collaboration_browser_two_users_and_ai() {
    let f = Fixture::new().await;
    f.docs
        .mutate(&token("alice"), &create("discussion"))
        .await
        .unwrap();
    f.docs
        .grant(&token("alice"), "discussion", "bob", Some(Role::Viewer))
        .await
        .unwrap();
    let script = std::path::Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("../../dev/rebuild/review_browser.mjs");
    let result = tokio::time::timeout(
        Duration::from_secs(150),
        tokio::process::Command::new("node")
            .arg(script)
            .env("AETHER_REVIEW_ORIGIN", &f.url)
            .env("AETHER_REVIEW_ALICE", token("alice"))
            .env("AETHER_REVIEW_BOB", token("bob"))
            .kill_on_drop(true)
            .output(),
    )
    .await
    .unwrap()
    .unwrap();
    println!("{}", String::from_utf8_lossy(&result.stdout));
    assert!(
        result.status.success(),
        "{}",
        String::from_utf8_lossy(&result.stderr)
    );
}
