//! Explicitly installed web clients remain connected to Studio storage.
use super::Frontends;
pub(super) fn application<'a>(web: &Frontends, path: &'a str) -> Option<&'a str> {
    if path == "/manifest.webmanifest" {
        return Some("studio");
    }
    let app = path
        .strip_prefix('/')?
        .strip_suffix("/manifest.webmanifest")?;
    web.installed(app).then_some(app)
}
pub(super) fn manifest(app: &str) -> serde_json::Value {
    let name = super::super::status::catalog()
        .into_iter()
        .find(|a| a.id == app)
        .map(|a| a.name)
        .unwrap_or_else(|| "Aether Studio".into());
    let start = if app == "studio" {
        "/".to_owned()
    } else {
        format!("/{app}/")
    };
    serde_json::json!({"id":start,"start_url":start,"scope":"/","name":format!("{name} (Studio)"),
        "short_name":format!("{name} (Studio)"),"display":"standalone",
        "description":"Connects to this Aether Studio server. Files stay on the server; this is not the offline application.",
        "icons":[{"src":format!("/icons/{app}-studio.png"),"sizes":"1024x1024","type":"image/png","purpose":"any"}]})
}
