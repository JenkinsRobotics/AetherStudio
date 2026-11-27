//! Local-network setup from the admin portal. An administrator can create a
//! local certificate authority and a server certificate in the operator's TLS
//! directory, devices can download that authority's public certificate to trust
//! it, and a `.local` public address is announced over Bonjour/mDNS so the
//! server is reachable by that name without renaming the computer.
use super::{
    NativeHost,
    boundary::{Result, body, token},
};
use crate::documents::Error;
use axum::{
    Json,
    extract::{State, rejection::JsonRejection},
    http::{HeaderMap, header},
    response::IntoResponse,
};
use serde::Deserialize;
use serde_json::{Value, json};
use std::{
    net::{IpAddr, UdpSocket},
    path::{Path, PathBuf},
    process::{Command, Stdio},
    time::Duration,
};

/// The authority's public certificate, served to devices; its key never leaves
/// the operator's TLS directory.
pub const CA_FILE: &str = "aether-ca.pem";
const CA_KEY: &str = "aether-ca.key";

/// A DNS name of letters, digits and hyphens in dot-separated labels.
pub fn valid_host(host: &str) -> bool {
    host.len() <= 253
        && host.contains('.')
        && host.split('.').all(|label| {
            !label.is_empty()
                && label.len() <= 63
                && !label.starts_with('-')
                && !label.ends_with('-')
                && label
                    .bytes()
                    .all(|b| b.is_ascii_lowercase() || b.is_ascii_digit() || b == b'-')
        })
}

fn openssl(args: &[&str]) -> std::result::Result<(), Error> {
    let ok = Command::new("openssl")
        .args(args)
        .stdin(Stdio::null())
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .status()
        .map_err(|_| Error::Unavailable)?
        .success();
    ok.then_some(()).ok_or(Error::Unavailable)
}

fn owner_only(path: &Path) -> std::result::Result<(), Error> {
    #[cfg(unix)]
    {
        use std::os::unix::fs::PermissionsExt;
        std::fs::set_permissions(path, std::fs::Permissions::from_mode(0o600))
            .map_err(|_| Error::Unavailable)?;
    }
    Ok(())
}

/// Creates (or reuses) the local authority and issues a certificate for
/// `host` in `root`. Returns the certificate and key paths for the network
/// settings. Uses the system `openssl`; no key material leaves `root`.
pub fn create_certificate(
    root: &Path,
    host: &str,
) -> std::result::Result<(PathBuf, PathBuf), Error> {
    if !valid_host(host) {
        return Err(Error::Invalid);
    }
    let path = |name: &str| root.join(name);
    let text = |p: &Path| p.to_str().map(str::to_owned).ok_or(Error::Invalid);
    let (ca, ca_key) = (path(CA_FILE), path(CA_KEY));
    let scratch = |name: &str, contents: &str| -> std::result::Result<PathBuf, Error> {
        let p = path(name);
        std::fs::write(&p, contents).map_err(|_| Error::Unavailable)?;
        owner_only(&p)?;
        Ok(p)
    };
    if !ca.is_file() || !ca_key.is_file() {
        let ext = scratch(
            ".aether-ca.ext",
            "basicConstraints=critical,CA:TRUE,pathlen:0\nkeyUsage=critical,keyCertSign,cRLSign\n",
        )?;
        let csr = path(".aether-ca.csr");
        openssl(&["genrsa", "-out", &text(&ca_key)?, "3072"])?;
        owner_only(&ca_key)?;
        openssl(&[
            "req",
            "-new",
            "-key",
            &text(&ca_key)?,
            "-subj",
            "/CN=Aether Studio Local CA",
            "-out",
            &text(&csr)?,
        ])?;
        openssl(&[
            "x509",
            "-req",
            "-in",
            &text(&csr)?,
            "-signkey",
            &text(&ca_key)?,
            "-days",
            "3650",
            "-sha256",
            "-extfile",
            &text(&ext)?,
            "-out",
            &text(&ca)?,
        ])?;
        let _ = std::fs::remove_file(csr);
        let _ = std::fs::remove_file(ext);
    }
    let (cert, key, csr) = (
        path(&format!("{host}.pem")),
        path(&format!("{host}.key")),
        path(&format!(".{host}.csr")),
    );
    let ext = scratch(
        &format!(".{host}.ext"),
        &format!(
            "subjectAltName=DNS:{host}\nbasicConstraints=CA:FALSE\nkeyUsage=critical,digitalSignature,keyEncipherment\nextendedKeyUsage=serverAuth\n"
        ),
    )?;
    openssl(&["genrsa", "-out", &text(&key)?, "2048"])?;
    owner_only(&key)?;
    openssl(&[
        "req",
        "-new",
        "-key",
        &text(&key)?,
        "-subj",
        &format!("/CN={host}"),
        "-out",
        &text(&csr)?,
    ])?;
    // 825 days: the longest validity Apple platforms accept for a private CA.
    let serial = path(".aether-ca.srl");
    openssl(&[
        "x509",
        "-req",
        "-in",
        &text(&csr)?,
        "-CA",
        &text(&ca)?,
        "-CAkey",
        &text(&ca_key)?,
        "-CAserial",
        &text(&serial)?,
        "-CAcreateserial",
        "-days",
        "825",
        "-sha256",
        "-extfile",
        &text(&ext)?,
        "-out",
        &text(&cert)?,
    ])?;
    let _ = std::fs::remove_file(csr);
    let _ = std::fs::remove_file(ext);
    Ok((cert, key))
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct CertificateRequest {
    host: String,
}

/// Admin only: issue a local certificate for the given host name.
pub(super) async fn certificate(
    State(host): State<NativeHost>,
    headers: HeaderMap,
    input: std::result::Result<Json<CertificateRequest>, JsonRejection>,
) -> Result<Json<Value>> {
    let session = token(&headers)?;
    let input = body(input)?;
    let network = host.network.as_ref().ok_or(Error::Unavailable)?;
    let (cert, key) = network
        .create_certificate(&session, input.host.trim().to_ascii_lowercase())
        .await?;
    Ok(Json(
        json!({"ok": true, "tls_cert": cert, "tls_key": key, "ca_url": "/api/network/ca.pem"}),
    ))
}

/// Public: the local authority's certificate, so devices can trust this server.
pub(super) async fn ca(State(host): State<NativeHost>) -> Result<impl IntoResponse> {
    let root = host
        .network
        .as_ref()
        .and_then(|n| n.tls_root())
        .ok_or(Error::Unavailable)?;
    let bytes = tokio::fs::read(root.join(CA_FILE))
        .await
        .map_err(|_| Error::Unavailable)?;
    Ok((
        [
            (header::CONTENT_TYPE, "application/x-pem-file"),
            (
                header::CONTENT_DISPOSITION,
                "attachment; filename=\"aether-studio-ca.pem\"",
            ),
        ],
        bytes,
    ))
}

/// This computer's address on its current network (no packets are sent).
fn local_address() -> Option<IpAddr> {
    let socket = UdpSocket::bind("0.0.0.0:0").ok()?;
    socket.connect("192.0.2.1:9").ok()?;
    socket
        .local_addr()
        .ok()
        .map(|a| a.ip())
        .filter(|ip| !ip.is_loopback() && !ip.is_unspecified())
}

/// The `.local` name to announce for a public URL, if it needs announcing.
pub fn announced_name(public_url: &str) -> Option<(String, u16)> {
    let url = reqwest::Url::parse(public_url).ok()?;
    let host = url.host_str()?.to_ascii_lowercase();
    (host.ends_with(".local") && valid_host(&host))
        .then(|| (host, url.port_or_known_default().unwrap_or(443)))
}

/// Keeps a `.local` public address announced over Bonjour (macOS `dns-sd`,
/// Linux `avahi-publish`), following listener restarts and address changes.
/// ponytail: polls every 15 s; no announcement when the tool is missing.
pub async fn announce(network: super::network::Network) {
    let mut current: Option<(String, u16, IpAddr)> = None;
    let mut child: Option<tokio::process::Child> = None;
    loop {
        let wanted = announced_name(&network.running_public_url().await)
            .and_then(|(name, port)| local_address().map(|ip| (name, port, ip)));
        if wanted != current {
            if let Some(mut old) = child.take() {
                let _ = old.kill().await;
            }
            child = wanted.as_ref().and_then(|(name, port, ip)| {
                let mut command = if cfg!(target_os = "macos") {
                    let mut c = tokio::process::Command::new("dns-sd");
                    c.args([
                        "-P",
                        "Aether Studio",
                        "_https._tcp",
                        "local",
                        &port.to_string(),
                        name,
                        &ip.to_string(),
                    ]);
                    c
                } else {
                    let mut c = tokio::process::Command::new("avahi-publish");
                    c.args(["-a", "-R", name, &ip.to_string()]);
                    c
                };
                command
                    .stdin(Stdio::null())
                    .stdout(Stdio::null())
                    .stderr(Stdio::null())
                    .kill_on_drop(true)
                    .spawn()
                    .ok()
            });
            current = wanted;
        }
        tokio::time::sleep(Duration::from_secs(15)).await;
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn validates_host_names_and_picks_local_names_to_announce() {
        assert!(valid_host("aetherstudio.local"));
        assert!(
            !valid_host("Aether Studio.local")
                && !valid_host("local")
                && !valid_host("-bad.local")
                && !valid_host("a..local")
        );
        assert_eq!(
            announced_name("https://aetherstudio.local:8443/"),
            Some(("aetherstudio.local".into(), 8443))
        );
        assert_eq!(announced_name("https://studio.example.com/"), None);
    }
    #[test]
    fn issues_a_certificate_signed_by_a_reused_local_authority() {
        if Command::new("openssl").arg("version").output().is_err() {
            return;
        }
        let root = tempfile::tempdir().unwrap();
        let (cert, key) = create_certificate(root.path(), "aetherstudio.local").unwrap();
        let first_ca = std::fs::read(root.path().join(CA_FILE)).unwrap();
        assert!(cert.is_file() && key.is_file());
        #[cfg(unix)]
        {
            use std::os::unix::fs::PermissionsExt;
            assert_eq!(
                std::fs::metadata(&key).unwrap().permissions().mode() & 0o077,
                0
            );
        }
        assert!(
            Command::new("openssl")
                .args(["verify", "-CAfile"])
                .arg(root.path().join(CA_FILE))
                .arg(&cert)
                .output()
                .unwrap()
                .status
                .success()
        );
        create_certificate(root.path(), "studio2.local").unwrap();
        assert_eq!(
            std::fs::read(root.path().join(CA_FILE)).unwrap(),
            first_ca,
            "the authority is reused"
        );
        assert!(matches!(
            create_certificate(root.path(), "bad host"),
            Err(Error::Invalid)
        ));
    }
}
