//! Per-application release activation. No host restart or database migration.
mod control;
mod http;
mod package;
use super::{NativeHost, frontends::Frontends, map_distribution::Distribution};
use crate::{
    documents::{Error, Result},
    products::Products,
};
pub(super) use http::{activate, available, rollback};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::{
    collections::BTreeMap,
    path::{Path, PathBuf},
    sync::{Arc, Mutex, RwLock},
};

#[derive(Clone)]
pub struct Runtime {
    pub frontends: Frontends,
    pub products: Option<Products>,
    pub downloads: Option<Distribution>,
}
#[derive(Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Installed {
    app: String,
    release: String,
    sha256: String,
    // Effective component releases, including inheritance after a rollback.
    worker: Option<String>,
    downloads: Option<String>,
    // Operator-attested wire contract change; rollback cannot cross it.
    #[serde(default, skip_serializing_if = "std::ops::Not::not")]
    contract_change: bool,
}
#[derive(Default, Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Registry {
    schema: u32,
    baseline: BTreeMap<String, String>,
    baseline_products: Option<String>,
    baseline_downloads: Option<String>,
    active: BTreeMap<String, String>,
    installed: Vec<Installed>,
    sequence: u64,
}
struct State {
    runtime: Runtime,
    registry: Registry,
}
struct Inner {
    root: PathBuf,
    baseline: Runtime,
    state: RwLock<State>,
    activation: Mutex<()>,
    _lock: std::fs::File,
}
#[derive(Clone)]
pub struct Updates(Arc<Inner>);
pub fn hash(bytes: &[u8]) -> String {
    format!("{:x}", Sha256::digest(bytes))
}
impl Updates {
    pub fn open(root: &Path, baseline: Runtime) -> Result<Self> {
        let meta = std::fs::symlink_metadata(root).map_err(|_| Error::Unavailable)?;
        if !root.is_absolute() || !meta.is_dir() {
            return Err(Error::Invalid);
        }
        #[cfg(unix)]
        {
            use std::os::unix::fs::MetadataExt;
            if meta.uid() != rustix::process::geteuid().as_raw() || meta.mode() & 0o077 != 0 {
                return Err(Error::Invalid);
            }
        }
        let lock = std::fs::OpenOptions::new()
            .create(true)
            .truncate(false)
            .read(true)
            .write(true)
            .open(root.join(".host.lock"))
            .map_err(|_| Error::Unavailable)?;
        #[cfg(unix)]
        rustix::fs::flock(&lock, rustix::fs::FlockOperation::NonBlockingLockExclusive)
            .map_err(|_| Error::Conflict)?;
        let initial = baseline.clone();
        let versions = baseline.frontends.versions();
        let baseline_products = baseline
            .products
            .as_ref()
            .map(Products::fingerprint)
            .transpose()?;
        let baseline_downloads = baseline.downloads.as_ref().map(Distribution::fingerprint);
        let path = root.join("active.json");
        let mut runtime = baseline;
        let registry = if path.exists() {
            let data = std::fs::read(&path).map_err(|_| Error::Unavailable)?;
            if data.len() > 1024 * 1024 {
                return Err(Error::Invalid);
            }
            let registry: Registry = serde_json::from_slice(&data).map_err(|_| Error::Invalid)?;
            if registry.schema != 1
                || registry.baseline != versions
                || registry.baseline_products != baseline_products
                || registry.baseline_downloads != baseline_downloads
                || registry.installed.len() > 512
            {
                return Err(Error::Incompatible);
            }
            // Rebuild immutable asset versions before selecting the active entries.
            for item in &registry.installed {
                let p = package::verify(root, &item.app, &item.release, &item.sha256)?;
                let build = Frontends::load_app(&item.app, &p.root.path().join("frontend"))
                    .map_err(|_| Error::Invalid)?;
                runtime.frontends = runtime
                    .frontends
                    .replacing(&item.app, &item.release, build)
                    .map_err(|_| Error::Invalid)?;
            }
            for (app, release) in &registry.active {
                runtime.frontends = runtime
                    .frontends
                    .selecting(app, release)
                    .map_err(|_| Error::Invalid)?;
                // Packages are hash-verified; contracts were checked when each was activated.
                select_services(&mut runtime, &initial, root, &registry, app, release, false)?;
            }
            registry
        } else {
            Registry {
                schema: 1,
                baseline: versions,
                baseline_products,
                baseline_downloads,
                ..Default::default()
            }
        };
        Ok(Self(Arc::new(Inner {
            root: root.to_owned(),
            baseline: initial,
            _lock: lock,
            state: RwLock::new(State { runtime, registry }),
            activation: Mutex::new(()),
        })))
    }
    pub fn snapshot(&self) -> Runtime {
        self.0
            .state
            .read()
            .expect("app update state")
            .runtime
            .clone()
    }
    pub fn status(&self) -> Result<Value> {
        let state = self.0.state.read().map_err(|_| Error::Unavailable)?;
        let current = state.runtime.frontends.versions();
        let registry = state.registry.clone();
        drop(state);
        let mut apps = Vec::new();
        for (app, version) in &current {
            let mut available = Vec::new();
            let directory = self.0.root.join("packages").join(app);
            if directory.exists() {
                for entry in std::fs::read_dir(directory)
                    .map_err(|_| Error::Unavailable)?
                    .take(513)
                {
                    let name = entry
                        .map_err(|_| Error::Unavailable)?
                        .file_name()
                        .to_string_lossy()
                        .to_string();
                    if package::index(&name).is_none() {
                        continue;
                    }
                    if let Ok((manifest, digest)) = package::describe(&self.0.root, app, &name) {
                        available.push(json!({"release":name,"sha256":digest,"source":manifest.source,"worker":manifest.worker,"downloads":manifest.downloads,"active":name==*version}));
                    }
                }
            }
            available.sort_by_key(|value| package::index(value["release"].as_str().unwrap()));
            apps.push(json!({"app":app,"current":version,"available":available,"installed":registry.installed.iter().filter(|item| &item.app == app).map(|item| &item.release).collect::<Vec<_>>(),"baseline":registry.baseline.get(app)}));
        }
        Ok(json!({"enabled":true,"host_api":1,"sequence":registry.sequence,"apps":apps}))
    }
    pub fn activate(
        &self,
        app: &str,
        release: &str,
        expected: &str,
        expected_hash: &str,
        contract_change: bool,
    ) -> Result<Value> {
        // Disk verification/loading can be slow; serialize only publishers, never readers.
        let _activation = self.0.activation.lock().map_err(|_| Error::Unavailable)?;
        let before = self.0.state.read().map_err(|_| Error::Unavailable)?;
        if before
            .runtime
            .frontends
            .versions()
            .get(app)
            .map(String::as_str)
            == Some(release)
            && before.registry.installed.iter().any(|item| {
                item.app == app && item.release == release && item.sha256 == expected_hash
            })
        {
            return Ok(
                json!({"app":app,"current":release,"already_applied":true,"restart_required":false}),
            );
        }
        if before
            .runtime
            .frontends
            .versions()
            .get(app)
            .map(String::as_str)
            != Some(expected)
        {
            return Err(Error::Conflict);
        }
        if before
            .registry
            .installed
            .iter()
            .any(|item| item.app == app && package::index(&item.release) >= package::index(release))
        {
            return Err(Error::Incompatible);
        }
        let mut runtime = before.runtime.clone();
        let mut registry = before.registry.clone();
        drop(before);
        let p = package::verify(&self.0.root, app, release, expected_hash)?;
        let build = Frontends::load_app(app, &p.root.path().join("frontend"))
            .map_err(|_| Error::Invalid)?;
        runtime.frontends = runtime
            .frontends
            .replacing(app, release, build)
            .map_err(|_| Error::Invalid)?;
        apply_services(&mut runtime, &p, !contract_change)?;
        registry.active.insert(app.to_owned(), release.to_owned());
        let previous = registry
            .installed
            .iter()
            .find(|item| item.app == app && item.release == expected);
        let worker = if p.manifest.worker {
            Some(release.to_owned())
        } else {
            previous.and_then(|item| item.worker.clone())
        };
        let downloads = if p.manifest.downloads {
            Some(release.to_owned())
        } else {
            previous.and_then(|item| item.downloads.clone())
        };
        registry.installed.push(Installed {
            app: app.to_owned(),
            release: release.to_owned(),
            sha256: p.hash,
            worker,
            downloads,
            contract_change,
        });
        if registry.installed.len() > 512 {
            return Err(Error::TooLarge);
        }
        registry.sequence += 1;
        let durable = persist(&self.0.root, &registry)?;
        *self.0.state.write().map_err(|_| Error::Unavailable)? = State { runtime, registry };
        Ok(
            json!({"app":app,"previous":expected,"current":release,"restart_required":false,"durable":durable}),
        )
    }
    pub fn rollback(&self, app: &str, release: &str, expected: &str) -> Result<Value> {
        let _activation = self.0.activation.lock().map_err(|_| Error::Unavailable)?;
        let before = self.0.state.read().map_err(|_| Error::Unavailable)?;
        if before
            .runtime
            .frontends
            .versions()
            .get(app)
            .map(String::as_str)
            != Some(expected)
        {
            return Err(Error::Conflict);
        }
        let mut runtime = before.runtime.clone();
        let mut registry = before.registry.clone();
        drop(before);
        runtime.frontends = runtime
            .frontends
            .selecting(app, release)
            .map_err(|_| Error::Invalid)?;
        select_services(
            &mut runtime,
            &self.0.baseline,
            &self.0.root,
            &registry,
            app,
            release,
            true,
        )?;
        registry.active.insert(app.to_owned(), release.to_owned());
        registry.sequence += 1;
        let durable = persist(&self.0.root, &registry)?;
        *self.0.state.write().map_err(|_| Error::Unavailable)? = State { runtime, registry };
        Ok(
            json!({"app":app,"previous":expected,"current":release,"restart_required":false,"durable":durable}),
        )
    }
    pub fn apply_to(&self, mut host: NativeHost) -> NativeHost {
        let snapshot = self.snapshot();
        host.frontends = Some(snapshot.frontends);
        if let Some(products) = snapshot.products {
            host.documents = host
                .documents
                .map(|documents| documents.with_products(products));
        }
        host.map_distribution = snapshot.downloads;
        host
    }
    pub fn start_control(&self) -> Result<()> {
        control::start(self.clone())
    }
}
fn apply_services(runtime: &mut Runtime, p: &package::Package, checked: bool) -> Result<()> {
    if p.manifest.worker {
        runtime.products = Some(
            runtime
                .products
                .as_ref()
                .ok_or(Error::Unavailable)?
                .replacement(
                    &p.manifest.app,
                    &p.root.path().join("worker/native-worker.json"),
                    checked,
                )?,
        );
    }
    if p.manifest.downloads {
        runtime.downloads = Some(
            Distribution::load(&p.root.path().join("downloads/map-downloads.json"))
                .map_err(|_| Error::Invalid)?,
        );
    }
    Ok(())
}
fn select_services(
    runtime: &mut Runtime,
    baseline: &Runtime,
    root: &Path,
    registry: &Registry,
    app: &str,
    release: &str,
    // Rollback keeps the current client contract; startup replay trusts activation.
    checked: bool,
) -> Result<()> {
    let selected = registry
        .installed
        .iter()
        .find(|item| item.app == app && item.release == release);
    if selected.is_none() && registry.baseline.get(app).map(String::as_str) != Some(release) {
        return Err(Error::Invalid);
    }
    let component = |version: &str| -> Result<package::Package> {
        let item = registry
            .installed
            .iter()
            .find(|item| item.app == app && item.release == version)
            .ok_or(Error::Invalid)?;
        package::verify(root, app, version, &item.sha256)
    };
    let mut target = baseline.products.clone();
    if let Some(version) = selected.and_then(|item| item.worker.as_deref()) {
        let package = component(version)?;
        if !package.manifest.worker {
            return Err(Error::Invalid);
        }
        target = Some(target.as_ref().ok_or(Error::Unavailable)?.replacement(
            app,
            &package.root.path().join("worker/native-worker.json"),
            false,
        )?);
    }
    if let (Some(current), Some(target)) = (runtime.products.as_ref(), target.as_ref()) {
        if checked {
            current.compatible(app, target)?;
        }
        runtime.products = Some(current.selecting(app, target));
    }
    if app == "map" {
        runtime.downloads = baseline.downloads.clone();
        if let Some(version) = selected.and_then(|item| item.downloads.as_deref()) {
            let package = component(version)?;
            if !package.manifest.downloads {
                return Err(Error::Invalid);
            }
            runtime.downloads = Some(
                Distribution::load(&package.root.path().join("downloads/map-downloads.json"))
                    .map_err(|_| Error::Invalid)?,
            );
        }
    }
    Ok(())
}
fn persist(root: &Path, registry: &Registry) -> Result<bool> {
    use std::io::Write;
    let mut temp = tempfile::NamedTempFile::new_in(root).map_err(|_| Error::Unavailable)?;
    temp.write_all(&serde_json::to_vec_pretty(registry).map_err(|_| Error::Invalid)?)
        .map_err(|_| Error::Unavailable)?;
    temp.as_file().sync_all().map_err(|_| Error::Unavailable)?;
    temp.persist(root.join("active.json"))
        .map_err(|_| Error::Unavailable)?;
    // Rename is the commit point. Even if directory synchronization fails,
    // publish the same state in memory; reporting failure here would leave
    // disk and runtime disagreeing about the selected release.
    Ok(std::fs::File::open(root)
        .and_then(|directory| directory.sync_all())
        .is_ok())
}

#[cfg(test)]
mod tests;
