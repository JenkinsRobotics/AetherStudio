//! One live ping per sync device. The stream carries no data: the device calls
//! `POST /api/drive/changes` when it hears `changed`, and polls on its own when
//! this stream is unavailable. Signals coalesce to at most one `changed` per 2 s.
//! Authority is checked on connect and rechecked at every 25 s heartbeat, so a
//! revoked device is dropped within one heartbeat.
use super::{
    NativeHost,
    boundary::{Failure, Result, token},
    revision_signals::Subscription,
};
use axum::{
    extract::State,
    http::{HeaderMap, StatusCode},
    response::{IntoResponse, Response, Sse, sse::Event},
};
use futures_util::stream;
use std::{convert::Infallible, future::pending, time::Duration};
use tokio::{sync::OwnedSemaphorePermit, time::Instant};
use zeroize::Zeroizing;

/// Document key the `drive_next_seq` trigger signals (see schema 29).
pub const DRIVE_SIGNAL_DOCUMENT: &str = "*drive";
const HEARTBEAT: Duration = Duration::from_secs(25);
const COALESCE: Duration = Duration::from_secs(2);

struct Live {
    host: NativeHost,
    session: Zeroizing<String>,
    signals: Option<Subscription>,
    /// Lives in the state and drops with the stream, on end or disconnect.
    permit: Option<OwnedSemaphorePermit>,
    /// When the last `changed` went out; None before the connect ping.
    pinged: Option<Instant>,
    heartbeat: Instant,
    pending: bool,
}

impl Live {
    async fn next(&mut self) -> Option<Event> {
        self.permit.as_ref()?;
        let Some(pinged) = self.pinged else {
            self.pinged = Some(Instant::now());
            return Some(changed());
        };
        loop {
            let wake = if self.pending {
                self.heartbeat.min(pinged + COALESCE)
            } else {
                self.heartbeat
            };
            let pending_signal = self.pending;
            let signal = async {
                match self.signals.as_mut() {
                    Some(s) if !pending_signal => s.changed().await,
                    _ => pending::<()>().await,
                }
            };
            tokio::select! {
                () = tokio::time::sleep_until(wake) => break,
                () = signal => self.pending = true,
            }
        }
        let now = Instant::now();
        if now >= self.heartbeat {
            self.heartbeat = now + HEARTBEAT;
            let live = tokio::time::timeout(
                Duration::from_secs(5),
                self.host.identity.authenticate(&self.session),
            )
            .await
            .is_ok_and(|r| r.is_ok());
            if !live {
                self.permit.take();
                return Some(
                    Event::default()
                        .event("unavailable")
                        .data("{\"reconnect\":true}"),
                );
            }
            return Some(Event::default().comment("ok"));
        }
        // The coalescing window has passed: one ping covers every signal so far.
        if let Some(signals) = &mut self.signals {
            signals.mark_seen();
        }
        self.pending = false;
        self.pinged = Some(now);
        Some(changed())
    }
}

fn changed() -> Event {
    Event::default().event("changed").data("{}")
}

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
    let live = Live {
        host,
        session,
        signals,
        permit: Some(permit),
        pinged: None,
        heartbeat: Instant::now() + HEARTBEAT,
        pending: false,
    };
    let events = stream::unfold(live, |mut live| async move {
        let event = live.next().await?;
        Some((Ok::<_, Infallible>(event), live))
    });
    let mut response = Sse::new(events).into_response();
    response
        .headers_mut()
        .insert("x-accel-buffering", "no".parse().expect("static header"));
    Ok(response)
}
