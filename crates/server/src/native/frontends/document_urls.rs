//! Stable document addresses, with one immutable asset base per loaded page.
use super::*;

// A release asset base must not turn fragment links into document navigations.
// Leave application-handled links and modified/new-window clicks to the browser.
pub(super) const NAVIGATION_SCRIPT: &str = r#"document.addEventListener('click', event => {
  if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
  const link = event.target.closest?.('a[href]');
  if (!link || link.hasAttribute('download') || (link.target && link.target !== '_self')) return;
  const href = link.getAttribute('href');
  if (!href.startsWith('#')) return;
  event.preventDefault();
  location.assign(new URL(href, location.href));
});"#;

impl Frontends {
    /// Old bookmarks should reopen the active release, preserving the document
    /// query. Only HTML navigations normalize; old asset URLs stay immutable.
    pub(super) fn canonical_document_path(&self, path: &str) -> Option<String> {
        let mut parts = path.strip_prefix('/')?.splitn(4, '/');
        let app = parts.next()?;
        if !self.installed(app) || parts.next()? != "_releases" || parts.next()?.is_empty() {
            return None;
        }
        let rest = parts.next()?;
        let rest = if rest.is_empty() { "index.html" } else { rest };
        let canonical = format!("/{app}/{rest}");
        (self.asset(&canonical)?.mime == "text/html; charset=utf-8").then_some(canonical)
    }

    pub(super) fn document_bytes(&self, app: &str, path: &str, asset: &Asset) -> Bytes {
        let Some(release) = self.0.active.get(app) else {
            return asset.bytes.clone();
        };
        let source = std::str::from_utf8(&asset.bytes).expect("validated HTML");
        let prefix = format!("/{app}/");
        let pinned = format!("/{app}/_releases/{release}/");
        let rest = path.strip_prefix(&prefix).expect("app document path");
        let directory = rest.rsplit_once('/').map_or("", |(directory, _)| directory);
        let base = if directory.is_empty() {
            pinned.clone()
        } else {
            format!("{pinned}{directory}/")
        };
        // Vite's relative assets and document.baseURI consumers use this base.
        // Root-absolute script/link assets need explicit pinning too. Do not
        // rewrite navigation anchors, shared /suite resources or remote URLs.
        let mut output = String::with_capacity(source.len() + base.len() + 64);
        for segment in source.split_inclusive('<') {
            let tag = segment
                .split_once('>')
                .map(|(tag, _)| tag)
                .unwrap_or(segment);
            let name = tag.split_whitespace().next().unwrap_or("");
            if matches!(name, "script" | "link") {
                let mut rewritten = tag.to_owned();
                for attr in ["src", "href"] {
                    for quote in ['\'', '"'] {
                        rewritten = rewritten.replace(
                            &format!("{attr}={quote}{prefix}"),
                            &format!("{attr}={quote}{pinned}"),
                        );
                    }
                }
                output.push_str(&rewritten);
                output.push_str(&segment[tag.len()..]);
            } else if name == "head" {
                output.push_str(tag);
                output.push('>');
                output.push_str(&format!("<base href=\"{base}\">"));
                output.push_str("<script defer src=\"/suite/document-navigation.js\"></script>");
                output.push_str(&segment[tag.len() + 1..]);
            } else {
                output.push_str(segment);
            }
        }
        Bytes::from(output)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn asset_base_is_pinned_while_navigation_and_shared_resources_stay_stable() {
        let source = "<html><head><script src='/map/main.js'></script><link rel=\"stylesheet\" href=\"/map/main.css\"><script src=\"./relative.js\"></script><script src=\"/suite/account.js\"></script><link href=\"https://example.com/style.css\"></head><body><a href=\"/map/index.html?document=other\">Other</a></body></html>";
        let asset = Asset {
            bytes: Bytes::from_static(source.as_bytes()),
            mime: "text/html; charset=utf-8",
            digest: Default::default(),
        };
        let mut snapshot = Snapshot::default();
        snapshot.apps.push("map".into());
        snapshot.active.insert("map".into(), "alpha-0.1.2".into());
        snapshot
            .files
            .insert("/map/index.html".into(), asset.clone());
        let web = Frontends(Arc::new(snapshot));
        let bytes = web.document_bytes("map", "/map/index.html", &asset);
        let html = std::str::from_utf8(&bytes).unwrap();
        assert!(html.contains("<head><base href=\"/map/_releases/alpha-0.1.2/\">"));
        assert!(html.contains("src='/map/_releases/alpha-0.1.2/main.js'"));
        assert!(html.contains("href=\"/map/_releases/alpha-0.1.2/main.css\""));
        for retained in [
            "src=\"./relative.js\"",
            "src=\"/suite/account.js\"",
            "href=\"https://example.com/style.css\"",
            "href=\"/map/index.html?document=other\"",
        ] {
            assert!(html.contains(retained), "{retained}");
        }
        let nested = web.document_bytes("map", "/map/tools/output.html", &asset);
        assert!(
            std::str::from_utf8(&nested)
                .unwrap()
                .contains("<base href=\"/map/_releases/alpha-0.1.2/tools/\">")
        );
        assert_eq!(
            web.canonical_document_path("/map/_releases/removed-version/index.html"),
            Some("/map/index.html".into())
        );
        assert_eq!(
            web.canonical_document_path("/map/_releases/alpha-0.1.2/main.js"),
            None
        );
        assert_eq!(
            web.canonical_document_path("/unknown/_releases/alpha-0.1.2/index.html"),
            None
        );
    }
}
