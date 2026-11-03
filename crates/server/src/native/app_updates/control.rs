//! Same-account local operator control; the inbox and socket directory are private.
use super::*;
#[derive(Deserialize)]
#[serde(tag = "action", rename_all = "snake_case", deny_unknown_fields)]
enum Command {
    Status,
    Rollback {
        app: String,
        release: String,
        expected_current: String,
    },
    Activate {
        app: String,
        release: String,
        expected_current: String,
        sha256: String,
        // Operator-only: this release intentionally changes the app's wire contract.
        #[serde(default)]
        contract_change: bool,
    },
}
#[cfg(unix)]
pub(super) fn start(service: Updates) -> Result<()> {
    use std::os::unix::{
        fs::{FileTypeExt, PermissionsExt},
        net::UnixStream,
    };
    use tokio::io::{AsyncBufReadExt, AsyncWriteExt, BufReader};
    let path = service.0.root.join("control.sock");
    if path.exists() {
        if UnixStream::connect(&path).is_ok()
            || !std::fs::symlink_metadata(&path)
                .map_err(|_| Error::Unavailable)?
                .file_type()
                .is_socket()
        {
            return Err(Error::Conflict);
        }
        std::fs::remove_file(&path).map_err(|_| Error::Unavailable)?;
    }
    let listener = tokio::net::UnixListener::bind(&path).map_err(|_| Error::Unavailable)?;
    std::fs::set_permissions(&path, std::fs::Permissions::from_mode(0o600))
        .map_err(|_| Error::Unavailable)?;
    tokio::spawn(async move {
        while let Ok((stream, _)) = listener.accept().await {
            let service = service.clone();
            // Control requests are deliberately serial and bounded; normal app
            // requests use immutable snapshots and never wait for this listener.
            let (reader, mut writer) = stream.into_split();
            let mut reader = BufReader::new(reader);
            let mut bytes = Vec::new();
            let command = tokio::time::timeout(std::time::Duration::from_secs(5), async {
                use tokio::io::AsyncReadExt;
                (&mut reader).take(8193).read_until(b'\n', &mut bytes).await
            })
            .await;
            let response = if matches!(command, Ok(Ok(_)))
                && bytes.len() <= 8192
                && bytes.last() == Some(&b'\n')
            {
                match serde_json::from_slice::<Command>(&bytes) {
                    Ok(command) => tokio::task::spawn_blocking(move || match command {
                        Command::Status => service.status(),
                        Command::Rollback {
                            app,
                            release,
                            expected_current,
                        } => service.rollback(&app, &release, &expected_current),
                        Command::Activate {
                            app,
                            release,
                            expected_current,
                            sha256,
                            contract_change,
                        } => service.activate(
                            &app,
                            &release,
                            &expected_current,
                            &sha256,
                            contract_change,
                        ),
                    })
                    .await
                    .unwrap_or(Err(Error::Unavailable)),
                    Err(_) => Err(Error::Invalid),
                }
            } else {
                Err(Error::Invalid)
            };
            let result = match response {
                Ok(value) => json!({"ok":true,"result":value}),
                Err(error) => json!({"ok":false,"error":match error {
                    Error::Conflict => "The app changed or the package hash no longer matches. Refresh before applying.",
                    Error::Incompatible => "This package is incompatible or its version is not newer than the installed app.",
                    Error::Invalid => "The app package or control request is invalid.",
                    Error::TooLarge => "The retained app release set exceeds the supported bound.",
                    _ => "The app update could not be completed.",
                }}),
            };
            let mut encoded = serde_json::to_vec(&result).expect("control JSON");
            encoded.push(b'\n');
            let _ = tokio::time::timeout(
                std::time::Duration::from_secs(5),
                writer.write_all(&encoded),
            )
            .await;
        }
    });
    Ok(())
}
#[cfg(not(unix))]
pub(super) fn start(_: Updates) -> Result<()> {
    Err(Error::Unsupported)
}
