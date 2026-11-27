//! Native-only capacity measurement: many distinct users, mixed real HTTP workload,
//! plus Drive listing of very large folders. Release build, disposable PostgreSQL.
//! Measures this machine; it is not the Mac Studio reference host or a network test.
use aether_identity::Identity;
use aether_server::{
    documents::Documents,
    native::{COOKIE, NativeHost, configuration::Capacity, router},
};
use aether_store::hosted::{ContentStore, HostedStore};
use base64::{Engine, engine::general_purpose::STANDARD};
use deadpool_postgres::{Manager, Pool, Runtime};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::{
    collections::BTreeMap,
    net::SocketAddr,
    time::{Duration, Instant},
};
use tokio_postgres::{Config, NoTls};

const USERS: usize = 200;
const REQUESTS_PER_USER: usize = 20;
const TENANT: &str = "capacity-fixture";

fn token(user: usize) -> String {
    format!("{:x}", Sha256::digest(format!("capacity-session-{user}")))
}
fn percentile(sorted: &[f64], p: f64) -> f64 {
    if sorted.is_empty() {
        return 0.0;
    }
    sorted[((sorted.len() - 1) as f64 * p).round() as usize]
}

#[tokio::test(flavor = "multi_thread", worker_threads = 8)]
#[ignore = "release build and private PostgreSQL (postgres_check.py --capacity)"]
#[allow(clippy::assertions_on_constants)]
async fn native_capacity_mixed_users_and_large_drive_folders() {
    assert!(
        !cfg!(debug_assertions),
        "Use --release for a capacity measurement"
    );
    let mut config: Config = std::env::var("AETHER_TEST_PG").unwrap().parse().unwrap();
    let pool = |c, size| {
        Pool::builder(Manager::new(c, NoTls))
            .max_size(size)
            .runtime(Runtime::Tokio1)
            .wait_timeout(Some(Duration::from_secs(10)))
            .create_timeout(Some(Duration::from_secs(5)))
            .recycle_timeout(Some(Duration::from_secs(5)))
            .build()
            .unwrap()
    };
    let admin = pool(config.clone(), 2);
    admin
        .get()
        .await
        .unwrap()
        .batch_execute("CREATE DATABASE aether_capacity")
        .await
        .unwrap();
    admin.close();
    config.dbname("aether_capacity");
    // The installed host's capacity (configuration::Capacity::LOCAL).
    let capacity = Capacity::LOCAL;
    let pool = pool(config, capacity.pool);
    let identity = Identity::new(pool.clone(), TENANT, 2).unwrap();
    identity.migrate().await.unwrap();
    let settings = aether_server::settings::Settings::new(pool.clone(), identity.clone());
    settings.migrate(&Default::default()).await.unwrap();
    {
        let c = pool.get().await.unwrap();
        for user in 0..USERS {
            let role = if user == 0 { "admin" } else { "member" };
            c.execute("INSERT INTO aether_identity.users(tenant,id,username,password,role,must_change) VALUES($1,$2,$2,'unused-fixture-password',$3,false)", &[&TENANT, &format!("user{user}"), &role]).await.unwrap();
            c.execute("INSERT INTO aether_identity.sessions(tenant,token_hash,user_id,expires) VALUES($1,$2,$3,clock_timestamp()+interval '2 hours')", &[&TENANT, &format!("{:x}", Sha256::digest(token(user))), &format!("user{user}")]).await.unwrap();
        }
    }
    let objects = tempfile::tempdir().unwrap();
    let docs = Documents::new(
        pool.clone(),
        identity.clone(),
        HostedStore::new(pool.clone(), ContentStore::local(objects.path()).unwrap()),
    );
    docs.migrate().await.unwrap();
    for app in ["map", "drive"] {
        docs.configure_app(&token(0), app, true, false)
            .await
            .unwrap();
    }
    let listener = tokio::net::TcpListener::bind("127.0.0.1:0").await.unwrap();
    let origin = format!("http://{}", listener.local_addr().unwrap());
    let host = NativeHost::new(identity, &origin, 64, Duration::from_secs(45))
        .unwrap()
        .with_capacity(capacity)
        .with_settings(settings)
        .with_documents(docs);
    let server = tokio::spawn(async move {
        axum::serve(
            listener,
            router(host).into_make_service_with_connect_info::<SocketAddr>(),
        )
        .await
        .unwrap();
    });
    let client = reqwest::Client::builder()
        .pool_max_idle_per_host(USERS)
        .build()
        .unwrap();
    let call = |user: usize, route: &str, body: Option<Value>| {
        let request = match &body {
            Some(body) => client.post(format!("{origin}{route}")).json(body),
            None => client.get(format!("{origin}{route}")),
        };
        request
            .header("origin", &origin)
            .header("cookie", format!("{COOKIE}={}", token(user)))
            .timeout(Duration::from_secs(60))
            .send()
    };
    // Each user owns one 64 KiB document, like the A/B fixture (synthetic, compressible).
    let payload = STANDARD.encode(vec![b'a'; 64 * 1024]);
    let mut owned = Vec::new();
    for user in 0..USERS {
        let r = call(user, "/api/library/create", Some(json!({"app":"map","scope":"personal","kind":"file","name":format!("Capacity {user}"),"operation_id":format!("capacity-create-{user}"),"data_base64":payload}))).await.unwrap();
        assert_eq!(r.status(), 200);
        let v: Value = r.json().await.unwrap();
        owned.push((
            v["id"].as_str().unwrap().to_owned(),
            v["revision"].as_u64().unwrap(),
        ));
    }

    // Mixed workload: 40% status, 30% read, 15% Drive list, 15% save. Every user works
    // only on their own document, so saves never conflict.
    let mut phases = Vec::new();
    for concurrency in [25usize, 50, 100, 200] {
        let started = Instant::now();
        let mut tasks = Vec::new();
        for (user, (id, revision)) in owned.iter().cloned().enumerate().take(concurrency) {
            let (client, origin, payload) = (client.clone(), origin.clone(), payload.clone());
            tasks.push(tokio::spawn(async move {
                let mut revision = revision;
                let mut samples: Vec<(&'static str, f64, u16)> = Vec::new();
                for step in 0..REQUESTS_PER_USER {
                    let (kind, route, body) = match step % 20 {
                        0..=7 => ("status", "/api/status", None),
                        8..=13 => ("read", "/api/library/read", Some(json!({"app":"map","id":id,"branch":"Main"}))),
                        14..=16 => ("drive_list", "/api/drive/list", Some(json!({"view":"personal","paged":true}))),
                        _ => ("save", "/api/library/save", Some(json!({"app":"map","id":id,"branch":"Main","expected_revision":revision,"operation_id":format!("capacity-save-{concurrency}-{user}-{step}"),"data_base64":payload}))),
                    };
                    let begin = Instant::now();
                    // Same bounded retry as the shared client (core/session fetchWithBusyRetry):
                    // a 429 never ran, so resend up to four times with jittered backoff.
                    let mut attempt = 0u32;
                    let response = loop {
                        let request = match &body {
                            Some(body) => client.post(format!("{origin}{route}")).json(body),
                            None => client.get(format!("{origin}{route}")),
                        };
                        let response = request.header("origin", &origin).header("cookie", format!("{COOKIE}={}", token(user))).timeout(Duration::from_secs(60)).send().await;
                        match response {
                            Ok(r) if r.status().as_u16() == 429 && attempt < 4 => {
                                let jitter = 0.5 + (((user * 31 + step * 7 + attempt as usize) % 50) as f64 / 100.0);
                                tokio::time::sleep(Duration::from_millis((250.0 * 2f64.powi(attempt as i32) * jitter) as u64)).await;
                                attempt += 1;
                            }
                            other => break other,
                        }
                    };
                    let code = match response {
                        Ok(r) => {
                            let code = r.status().as_u16();
                            let v: Value = r.json().await.unwrap_or(Value::Null);
                            if kind == "save" && let Some(next) = v["revision"].as_u64() {
                                revision = next;
                            }
                            code
                        }
                        Err(_) => 0,
                    };
                    samples.push((kind, begin.elapsed().as_secs_f64() * 1000.0, code));
                }
                (samples, revision)
            }));
        }
        let mut by_kind: BTreeMap<&str, Vec<f64>> = BTreeMap::new();
        let (mut total, mut errors) = (0usize, 0usize);
        let mut failures: BTreeMap<String, usize> = BTreeMap::new();
        for (user, task) in tasks.into_iter().enumerate() {
            let (samples, revision) = task.await.unwrap();
            owned[user].1 = revision;
            for (kind, ms, code) in samples {
                total += 1;
                if !(200..300).contains(&code) {
                    errors += 1;
                    *failures.entry(format!("{kind}:{code}")).or_default() += 1;
                }
                by_kind.entry(kind).or_default().push(ms);
            }
        }
        let elapsed = started.elapsed().as_secs_f64();
        let mut kinds = serde_json::Map::new();
        for (kind, mut values) in by_kind {
            values.sort_by(f64::total_cmp);
            kinds.insert(kind.into(), json!({"count":values.len(),"p50_ms":percentile(&values,0.5),"p95_ms":percentile(&values,0.95),"p99_ms":percentile(&values,0.99)}));
        }
        phases.push(json!({"concurrent_users":concurrency,"requests":total,"errors":errors,"failures":failures,"seconds":elapsed,"requests_per_second":total as f64/elapsed,"by_kind":kinds}));
    }

    // Drive: list a 1,000- and a 10,000-item folder completely through paged mode.
    let mut drive = Vec::new();
    {
        let c = pool.get().await.unwrap();
        for (folder, count) in [("folder-1k", 1000i32), ("folder-10k", 10000)] {
            c.execute("INSERT INTO aether_access.resources(tenant,id,organization,owner,kind,app,folder_name) VALUES($1,$2,'default','user0','folder','drive',$2)", &[&TENANT, &folder]).await.unwrap();
            c.execute("INSERT INTO aether_access.resources(tenant,id,organization,owner,kind,app,parent,folder_name) SELECT $1,$2||'-'||n,'default','user0','folder','drive',$2,'Item '||n FROM generate_series(1,$3)n", &[&TENANT, &folder, &count]).await.unwrap();
            c.execute("INSERT INTO aether_access.audit(tenant,actor,action,target) SELECT $1,'user0','create_folder',id FROM aether_access.resources WHERE tenant=$1 AND (id=$2 OR parent=$2)", &[&TENANT, &folder]).await.unwrap();
        }
    }
    for (folder, count) in [("folder-1k", 1000usize), ("folder-10k", 10000)] {
        let started = Instant::now();
        let (mut after, mut pages, mut seen) = (None::<String>, 0usize, 0usize);
        let mut page_ms = Vec::new();
        loop {
            let begin = Instant::now();
            let r = call(
                0,
                "/api/drive/list",
                Some(json!({"parent":folder,"paged":true,"limit":1000,"after":after})),
            )
            .await
            .unwrap();
            assert_eq!(r.status(), 200);
            let v: Value = r.json().await.unwrap();
            page_ms.push(begin.elapsed().as_secs_f64() * 1000.0);
            pages += 1;
            seen += v["files"].as_array().unwrap().len();
            match v["next"].as_str() {
                Some(next) => after = Some(next.to_owned()),
                None => break,
            }
        }
        assert_eq!(seen, count);
        page_ms.sort_by(f64::total_cmp);
        drive.push(json!({"folder_items":count,"pages":pages,"total_seconds":started.elapsed().as_secs_f64(),"page_p50_ms":percentile(&page_ms,0.5),"page_max_ms":page_ms.last()}));
    }
    server.abort();
    pool.close();
    let report = json!({"machine":"this development machine (not the reference host)","users":USERS,"requests_per_user_per_phase":REQUESTS_PER_USER,"capacity":{"pool":capacity.pool,"document_handlers":capacity.document_handlers,"document_queue":capacity.document_queue,"queue_wait_ms":capacity.queue_wait.as_millis() as u64,"in_flight":capacity.in_flight},"phases":phases,"drive_large_folders":drive});
    println!("{}", serde_json::to_string_pretty(&report).unwrap());
    if let Ok(path) = std::env::var("AETHER_CAPACITY_EVIDENCE") {
        std::fs::write(path, serde_json::to_string_pretty(&report).unwrap()).unwrap();
    }
}
