//! One live ping per sync device. The stream carries no data: the device calls
//! `POST /api/drive/changes` when it hears `changed`, and polls on its own when
//! this stream is unavailable. Authority is rechecked at every ping/heartbeat.
use super::{
    NativeHost,
    boundary::{Failure, Result, token},
};
use axum::{
    extract::State,
    http::{HeaderMap, StatusCode},
    response::{IntoResponse, Response, Sse, sse::Event},
};
use futures_util::stream;
use std::{convert::Infallible, time::Duration};

/// Document key the `drive_next_seq` trigger signals (see schema 29).
pub const DRIVE_SIGNAL_DOCUMENT: &str = "*drive";
const HEARTBEAT: Duration = Duration::from_secs(25);

pub(super) async fn stream(State(host): State<NativeHost>, headers: HeaderMap) -> Result<Response> {
    let session = token(&headers)?;
    // Only a sync device token opens this stream; a cookie session is a person.
    if !session.starts_with("aether_sync_") {
        return Err(Failure::new(
            StatusCode::FORBIDDEN,
            "forbidden",
            "Only a sync device can open this stream.",
        ));
    }
    host.identity.authenticate(&session).await?;
    let permit = host
        .change_streams
        .clone()
        .try_acquire_owned()
        .map_err(|_| {
            Failure::new(
                StatusCode::TOO_MANY_REQUESTS,
                "stream_limit",
                "Too many document subscriptions.",
            )
        })?;
    // Subscribe before the first ping: a commit after it is never lost.
    let signals = host
        .revision_signals
        .as_ref()
        .map(|s| s.subscribe(host.identity.tenant(), DRIVE_SIGNAL_DOCUMENT));
    // The permit lives in the state and drops with the stream, on end or disconnect.
    let events = stream::unfold(
        (host, session, signals, Some(permit), true),
        |(host, session, mut signals, mut permit, first)| async move {
            permit.as_ref()?;
            let mut heartbeat = false;
            if !first {
                let sleep = tokio::time::sleep(HEARTBEAT);
                if let Some(signals) = &mut signals {
                    tokio::select! { _ = sleep => heartbeat = true, _ = signals.changed() => {} }
                } else {
                    sleep.await;
                    heartbeat = true;
                }
            }
            let live =
                tokio::time::timeout(Duration::from_secs(5), host.identity.authenticate(&session))
                    .await
                    .is_ok_and(|r| r.is_ok());
            let event = if !live {
                permit.take();
                Event::default()
                    .event("unavailable")
                    .data("{\"reconnect\":true}")
            } else if heartbeat {
                Event::default().comment("ok")
            } else {
                Event::default().event("changed").data("{}")
            };
            Some((
                Ok::<_, Infallible>(event),
                (host, session, signals, permit, false),
            ))
        },
    );
    let mut response = Sse::new(events).into_response();
    response
        .headers_mut()
        .insert("x-accel-buffering", "no".parse().expect("static header"));
    Ok(response)
}
