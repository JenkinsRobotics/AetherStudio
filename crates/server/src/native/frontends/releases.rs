//! Immutable app generations. Loaded pages retain their original asset URLs.
use super::*;
use sha2::{Digest, Sha256};

impl Asset {
    fn digest(&self) -> [u8; 32] {
        *self
            .digest
            .get_or_init(|| Sha256::digest(&self.bytes).into())
    }
}

#[derive(Clone)]
pub(crate) struct AppBuild {
    files: BTreeMap<String, Asset>,
}
impl AppBuild {
    pub(crate) fn fingerprint(&self) -> String {
        let mut hash = Sha256::new();
        for (path, asset) in &self.files {
            hash.update(path.as_bytes());
            hash.update([0]);
            hash.update((asset.bytes.len() as u64).to_le_bytes());
            hash.update(&asset.bytes);
        }
        format!("{:x}", hash.finalize())
    }
}
impl Frontends {
    pub(super) fn register_initial(snapshot: &mut Snapshot) {
        for app in &snapshot.apps {
            let prefix = format!("/{app}/");
            let build = AppBuild {
                files: snapshot
                    .files
                    .iter()
                    .filter(|(path, _)| path.starts_with(&prefix))
                    .map(|(p, a)| (p.clone(), a.clone()))
                    .collect(),
            };
            let version = format!("bundled-{}", &build.fingerprint()[..16]);
            snapshot.active.insert(app.clone(), version.clone());
            snapshot
                .versions
                .insert((app.clone(), version), Arc::new(build));
        }
    }
    pub(crate) fn load_app(app: &str, root: &Path) -> Result<AppBuild, &'static str> {
        if !super::super::status::catalog()
            .iter()
            .any(|entry| entry.id == app)
        {
            return Err(INVALID);
        }
        let mut snapshot = Snapshot::default();
        snapshot.apps.push(app.to_owned());
        snapshot.tree(root, &format!("/{app}"), None)?;
        if !snapshot.files.contains_key(&format!("/{app}/index.html")) {
            return Err(INVALID);
        }
        inject(&mut snapshot)?;
        Ok(AppBuild {
            files: snapshot.files,
        })
    }
    pub(crate) fn versions(&self) -> BTreeMap<String, String> {
        self.0.active.clone()
    }
    pub(crate) fn replacing(
        &self,
        app: &str,
        release: &str,
        mut build: AppBuild,
    ) -> Result<Self, &'static str> {
        if !self.installed(app)
            || self
                .0
                .versions
                .contains_key(&(app.to_owned(), release.to_owned()))
        {
            return Err(INVALID);
        }
        // Identical assets across app releases share the same allocation.
        let mut shared = BTreeMap::new();
        for old in self
            .0
            .versions
            .values()
            .flat_map(|build| build.files.values())
        {
            shared
                .entry(old.digest())
                .or_insert_with(|| old.bytes.clone());
        }
        for asset in build.files.values_mut() {
            if let Some(bytes) = shared.get(&asset.digest()) {
                asset.bytes = bytes.clone();
            }
        }
        let mut next = (*self.0).clone();
        let prefix = format!("/{app}/");
        next.files.retain(|path, _| !path.starts_with(&prefix));
        next.files
            .extend(build.files.iter().map(|(p, a)| (p.clone(), a.clone())));
        next.total = next.files.values().map(|asset| asset.bytes.len()).sum();
        if next.total > MAX_TOTAL {
            return Err(INVALID);
        }
        next.versions
            .insert((app.to_owned(), release.to_owned()), Arc::new(build));
        // Never evict assets out from under an open client. Refuse an oversized
        // resident release set instead; immutable packages remain on disk.
        let mut allocations = std::collections::BTreeSet::new();
        let retained: usize = next
            .versions
            .values()
            .flat_map(|build| build.files.values())
            .filter(|asset| allocations.insert((asset.bytes.as_ptr() as usize, asset.bytes.len())))
            .map(|asset| asset.bytes.len())
            .sum();
        if retained > 2 * 1024 * 1024 * 1024 {
            return Err(INVALID);
        }
        next.active.insert(app.to_owned(), release.to_owned());
        Ok(Self(Arc::new(next)))
    }
    pub(crate) fn selecting(&self, app: &str, release: &str) -> Result<Self, &'static str> {
        let build = self
            .0
            .versions
            .get(&(app.to_owned(), release.to_owned()))
            .ok_or(INVALID)?;
        let mut next = (*self.0).clone();
        next.files
            .retain(|path, _| !path.starts_with(&format!("/{app}/")));
        next.files
            .extend(build.files.iter().map(|(p, a)| (p.clone(), a.clone())));
        next.active.insert(app.to_owned(), release.to_owned());
        next.total = next.files.values().map(|asset| asset.bytes.len()).sum();
        if next.total > MAX_TOTAL {
            return Err(INVALID);
        }
        Ok(Self(Arc::new(next)))
    }
    pub(super) fn release_path(&self, path: &str) -> Option<(String, String, String)> {
        let mut parts = path.strip_prefix('/')?.splitn(4, '/');
        let app = parts.next()?;
        if parts.next()? != "_releases" {
            return None;
        }
        let release = parts.next()?;
        let rest = parts.next()?;
        self.0
            .versions
            .contains_key(&(app.to_owned(), release.to_owned()))
            .then(|| (app.to_owned(), release.to_owned(), format!("/{app}/{rest}")))
    }
    pub(super) fn asset(&self, path: &str) -> Option<&Asset> {
        if let Some((app, release, original)) = self.release_path(path) {
            return self.0.versions.get(&(app, release))?.files.get(&original);
        }
        self.0.files.get(path)
    }
}
