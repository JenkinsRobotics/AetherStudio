use super::super::boundary::{self, Failure};
use super::*;
use axum::{
    Json,
    extract::{State, rejection::JsonRejection},
    http::HeaderMap,
};
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub(crate) struct Activation {
    app: String,
    release: String,
    expected_current: String,
    sha256: String,
}
async fn authorized(host: &NativeHost, headers: &HeaderMap) -> boundary::Result<Updates> {
    let user = host
        .identity
        .authenticate(&boundary::token(headers)?)
        .await?;
    if user.role != aether_identity::Role::Admin || user.must_change {
        return Err(aether_identity::Error::Forbidden.into());
    }
    host.app_updates.clone().ok_or_else(|| {
        Failure::new(
            axum::http::StatusCode::NOT_IMPLEMENTED,
            "unsupported",
            "App updates are not configured on this host.",
        )
    })
}
pub(crate) async fn available(
    State(host): State<NativeHost>,
    headers: HeaderMap,
) -> boundary::Result<Json<Value>> {
    let service = authorized(&host, &headers).await?;
    let value = tokio::task::spawn_blocking(move || service.status())
        .await
        .map_err(|_| Error::Unavailable)?
        .map_err(update_failure)?;
    Ok(Json(value))
}
pub(crate) async fn activate(
    State(host): State<NativeHost>,
    headers: HeaderMap,
    input: std::result::Result<Json<Activation>, JsonRejection>,
) -> boundary::Result<Json<Value>> {
    let service = authorized(&host, &headers).await?;
    let input = boundary::body(input)?;
    let value = tokio::task::spawn_blocking(move || {
        service.activate(
            &input.app,
            &input.release,
            &input.expected_current,
            &input.sha256,
            false,
        )
    })
    .await
    .map_err(|_| Error::Unavailable)?
    .map_err(update_failure)?;
    Ok(Json(value))
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub(crate) struct Rollback {
    app: String,
    release: String,
    expected_current: String,
}
pub(crate) async fn rollback(
    State(host): State<NativeHost>,
    headers: HeaderMap,
    input: std::result::Result<Json<Rollback>, JsonRejection>,
) -> boundary::Result<Json<Value>> {
    let service = authorized(&host, &headers).await?;
    let input = boundary::body(input)?;
    let value = tokio::task::spawn_blocking(move || {
        service.rollback(&input.app, &input.release, &input.expected_current)
    })
    .await
    .map_err(|_| Error::Unavailable)?
    .map_err(update_failure)?;
    Ok(Json(value))
}

fn update_failure(error: Error) -> Failure {
    use axum::http::StatusCode;
    match error {
        Error::Conflict => Failure::new(
            StatusCode::CONFLICT,
            "update_conflict",
            "The app or package changed since you checked. Refresh before applying this update.",
        ),
        Error::Incompatible => Failure::new(
            StatusCode::CONFLICT,
            "incompatible_release",
            "This release reuses an installed version or changes an existing client contract. Keep the current app and stage a compatible release.",
        ),
        Error::Invalid => Failure::new(
            StatusCode::BAD_REQUEST,
            "invalid_package",
            "The release package failed validation. The active app has not changed.",
        ),
        Error::TooLarge => Failure::new(
            StatusCode::PAYLOAD_TOO_LARGE,
            "release_limit",
            "The retained release set exceeds the supported bound. The active app has not changed.",
        ),
        _ => Failure::new(
            StatusCode::SERVICE_UNAVAILABLE,
            "update_unavailable",
            "The update could not be completed. Refresh to check the current app version.",
        ),
    }
}
