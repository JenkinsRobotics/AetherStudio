//! Local qualification configuration. Remote PostgreSQL/TLS deployment belongs to
//! a later operator configuration; never silently downgrade a remote connection.
use aether_identity::Identity;
use deadpool_postgres::{Manager, Pool, Runtime};
use std::time::Duration;
use tokio_postgres::{Config, NoTls, config::Host};

/// Request capacity of a native host. `LOCAL` is the installed default (sized
/// from the 2026-10-20 capacity measurement, dev/rebuild/CAPACITY_RESULTS.md);
/// `AETHER_NATIVE_*` variables override each value within safe bounds.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Capacity {
    /// PostgreSQL connections.
    pub pool: usize,
    /// Document requests executing at once.
    pub document_handlers: usize,
    /// Document requests admitted (executing plus waiting) before refusing with 429.
    pub document_queue: usize,
    /// Longest a document request waits for a handler before refusing.
    pub queue_wait: Duration,
    /// Other (account/status/control) requests in flight.
    pub in_flight: usize,
}
impl Capacity {
    pub const LOCAL: Self = Self {
        pool: 16,
        document_handlers: 12,
        document_queue: 128,
        queue_wait: Duration::from_secs(5),
        in_flight: 256,
    };
    pub fn from_environment() -> Result<Self, String> {
        let read = |name: &str,
                    default: usize,
                    range: std::ops::RangeInclusive<usize>|
         -> Result<usize, String> {
            match std::env::var(name) {
                Err(_) => Ok(default),
                Ok(value) => value
                    .parse::<usize>()
                    .ok()
                    .filter(|v| range.contains(v))
                    .ok_or(format!(
                        "{name} must be a number between {} and {}.",
                        range.start(),
                        range.end()
                    )),
            }
        };
        let base = Self::LOCAL;
        let pool = read("AETHER_NATIVE_POOL_SIZE", base.pool, 4..=128)?;
        let document_handlers = read(
            "AETHER_NATIVE_DOCUMENT_HANDLERS",
            base.document_handlers.min(pool),
            1..=pool,
        )?;
        let document_queue = read(
            "AETHER_NATIVE_DOCUMENT_QUEUE",
            base.document_queue,
            document_handlers..=4096,
        )?;
        let queue_wait = Duration::from_millis(read(
            "AETHER_NATIVE_QUEUE_WAIT_MS",
            base.queue_wait.as_millis() as usize,
            250..=30_000,
        )? as u64);
        let in_flight = read("AETHER_NATIVE_MAX_IN_FLIGHT", base.in_flight, 16..=4096)?;
        Ok(Self {
            pool,
            document_handlers,
            document_queue,
            queue_wait,
            in_flight,
        })
    }
}

pub fn local_identity(dsn: &str, tenant: &str) -> Result<Identity, String> {
    Identity::new(local_pool(dsn)?, tenant, 2).map_err(|e| e.to_string())
}
pub fn local_pool(dsn: &str) -> Result<Pool, String> {
    local_pool_sized(dsn, 8)
}
pub fn local_pool_sized(dsn: &str, size: usize) -> Result<Pool, String> {
    let config = local_config(dsn)?;
    let pool = Pool::builder(Manager::new(config, NoTls))
        .max_size(size)
        .runtime(Runtime::Tokio1)
        .wait_timeout(Some(Duration::from_secs(5)))
        .create_timeout(Some(Duration::from_secs(5)))
        .recycle_timeout(Some(Duration::from_secs(5)))
        .build()
        .map_err(|_| "Could not configure identity pool.")?;
    Ok(pool)
}

pub fn local_config(dsn: &str) -> Result<Config, String> {
    let config = dsn
        .parse()
        .map_err(|_| "Invalid PostgreSQL configuration.")?;
    validate_local(&config)?;
    Ok(config)
}

pub(super) fn validate_local(config: &Config) -> Result<(), String> {
    // NoTls is safe here only because this helper accepts an explicit local
    // Unix socket. The general Identity library accepts a TLS-configured pool.
    if config.get_hosts().len() != 1 || !config.get_hostaddrs().is_empty() {
        return Err("Native development requires one explicit PostgreSQL Unix socket.".into());
    }
    #[cfg(unix)]
    let local = matches!(&config.get_hosts()[0], Host::Unix(path) if path.is_absolute());
    #[cfg(not(unix))]
    let local = false;
    if !local {
        return Err("Native development requires an absolute PostgreSQL Unix socket path.".into());
    }
    Ok(())
}
