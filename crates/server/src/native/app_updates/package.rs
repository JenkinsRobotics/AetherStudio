//! Packages come only from the operator's inbox, never a browser-supplied path.
use super::*;
use serde::{Deserialize, Serialize};
use std::io::{Read, Write};

#[derive(Clone, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Source {
    pub branch: String,
    pub commit: String,
}
#[derive(Clone, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct File {
    pub size: u64,
    pub sha256: String,
}
#[derive(Clone, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Manifest {
    pub schema: u32,
    pub host_api: u32,
    pub app: String,
    pub release: String,
    pub source: Source,
    pub backward_compatible: bool,
    pub worker: bool,
    pub downloads: bool,
    pub files: BTreeMap<String, File>,
}
pub struct Package {
    pub manifest: Manifest,
    pub hash: String,
    pub root: tempfile::TempDir,
}
pub fn index(release: &str) -> Option<u64> {
    let value = release.strip_prefix("alpha-0.1.")?;
    let number: u64 = value.parse().ok()?;
    (number > 0 && number.to_string() == value).then_some(number)
}
pub fn app_id(app: &str) -> bool {
    super::super::status::catalog()
        .iter()
        .any(|item| item.id == app)
}
fn relative(path: &str) -> bool {
    !path.is_empty()
        && path.len() < 2048
        && !path.contains('\\')
        && !path.chars().any(char::is_control)
        && path
            .split('/')
            .all(|part| !part.is_empty() && !part.starts_with('.'))
}
fn read(path: &Path, limit: u64) -> Result<Vec<u8>> {
    let meta = std::fs::symlink_metadata(path).map_err(|_| Error::Unavailable)?;
    if !meta.is_file() || meta.len() > limit {
        return Err(Error::Invalid);
    }
    let mut bytes = Vec::new();
    std::fs::File::open(path)
        .map_err(|_| Error::Unavailable)?
        .take(limit + 1)
        .read_to_end(&mut bytes)
        .map_err(|_| Error::Unavailable)?;
    if bytes.len() as u64 > limit {
        return Err(Error::Invalid);
    }
    Ok(bytes)
}
pub fn describe(root: &Path, app: &str, release: &str) -> Result<(Manifest, String)> {
    if !app_id(app) || index(release).is_none() {
        return Err(Error::Invalid);
    }
    let path = root.join("packages").join(app).join(release);
    for parent in [
        root.join("packages"),
        root.join("packages").join(app),
        path.clone(),
    ] {
        if !std::fs::symlink_metadata(parent)
            .map_err(|_| Error::Unavailable)?
            .is_dir()
        {
            return Err(Error::Invalid);
        }
    }
    let bytes = read(&path.join("release.json"), 16 * 1024 * 1024)?;
    let m: Manifest = serde_json::from_slice(&bytes).map_err(|_| Error::Invalid)?;
    if m.schema != 1
        || m.host_api != 1
        || m.app != app
        || m.release != release
        || !m.backward_compatible
        || m.source.branch != "alpha-0.1"
        || m.source.commit.len() != 40
        || !m.source.commit.bytes().all(|b| b.is_ascii_hexdigit())
        || (m.downloads && app != "map")
        || m.files.is_empty()
        || m.files.len() > 100_000
        || !m.files.contains_key("frontend/index.html")
    {
        return Err(Error::Invalid);
    }
    let mut total: u64 = 0;
    for (name, file) in &m.files {
        if !relative(name)
            || !["frontend/", "worker/", "downloads/"]
                .iter()
                .any(|prefix| name.starts_with(prefix))
            || (!m.worker && name.starts_with("worker/"))
            || (!m.downloads && name.starts_with("downloads/"))
            || file.size > 512 * 1024 * 1024
            || file.sha256.len() != 64
            || !file.sha256.bytes().all(|b| b.is_ascii_hexdigit())
        {
            return Err(Error::Invalid);
        }
        total = total.checked_add(file.size).ok_or(Error::Invalid)?;
    }
    if total > 1024 * 1024 * 1024 {
        return Err(Error::Invalid);
    }
    Ok((m, hash(&bytes)))
}
pub fn verify(root: &Path, app: &str, release: &str, expected: &str) -> Result<Package> {
    let (manifest, digest) = describe(root, app, release)?;
    if digest != expected {
        return Err(Error::Conflict);
    }
    let source = root.join("packages").join(app).join(release);
    let target = tempfile::tempdir().map_err(|_| Error::Unavailable)?;
    for (name, entry) in &manifest.files {
        let path = source.join(name);
        let mut parent = path.parent();
        while let Some(directory) = parent {
            if directory == source {
                break;
            }
            if !std::fs::symlink_metadata(directory)
                .map_err(|_| Error::Unavailable)?
                .is_dir()
            {
                return Err(Error::Invalid);
            }
            parent = directory.parent();
        }
        let data = read(&path, entry.size)?;
        if data.len() as u64 != entry.size || hash(&data) != entry.sha256 {
            return Err(Error::Invalid);
        }
        let destination = target.path().join(name);
        std::fs::create_dir_all(destination.parent().unwrap()).map_err(|_| Error::Unavailable)?;
        let mut file = std::fs::File::create(destination).map_err(|_| Error::Unavailable)?;
        file.write_all(&data).map_err(|_| Error::Unavailable)?;
    }
    Ok(Package {
        manifest,
        hash: digest,
        root: target,
    })
}
