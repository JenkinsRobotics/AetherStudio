# Native capacity measurement — 2026-10-20

`postgres_check.py --capacity` (`crates/server/tests/native_capacity.rs`), release build,
disposable PostgreSQL, real HTTP. This development machine (Apple M1 Max, 32 GiB),
not the Mac Studio reference host, and loopback rather than a company network.
200 distinct users, each with one 64 KiB document. Each wave runs N users at once,
20 requests each: 40% status, 30% document read, 15% Drive list (paged), 15% save of
the user's own document. Same pool (8 connections) and admission as the local host.

| Users at once | Requests | Refused/failed | status p95 ms | read p95 ms | Drive list p95 ms | save p95 ms |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 25 | 500 | 60 (12%) | 15 | 34 | 32 | 357 |
| 50 | 1000 | 385 (38%) | 20 | 34 | 29 | 294 |
| 100 | 2000 | 1265 (63%) | 32 | 83 | 51 | 273 |
| 200 | 4000 | 3255 (81%) | 24 | 25 | 25 | 265 |

p95 includes refused requests, which return quickly; it is not a served-latency figure
above 25 users. Failures are almost all **429 throttled** (a few connection resets at
200). Raw data: `.verification/capacity-2026-10-20/capacity.json`.

## Findings

1. **Admission refuses bursts.** Document requests (`/api/library`, `/api/drive`,
   `/api/map`, `/api/cad`, …) are admitted 20 at a time: 4 execute and 16 wait up to
   2 s; the 21st is refused with 429 before any work. Other requests are limited to 64
   in flight. With 25+ users acting at the same moment some requests are refused, and
   the shared clients do not retry 429. This is deliberate overload protection sized
   for a single local host, not a crash; for hundreds of live users it needs sizing.
2. **Durable saves cost ~250–330 ms p95** (each save flushes content and commits with
   `fsync`), consistent with the 2026-10-11 A/B result. Saves dominate handler time.
3. **Drive listing costs ~3.8 ms per entry**: a 1,000-item page takes ~3.8 s, and a
   10,000-item folder lists completely in ~35 s over 11 pages (paging works; per-row
   permission/metadata queries are the cost).

## After sizing, retry and Drive speed-up (same day)

Changes: `configuration::Capacity::LOCAL` (installed default; each value overridable
with `AETHER_NATIVE_POOL_SIZE`, `AETHER_NATIVE_DOCUMENT_HANDLERS`,
`AETHER_NATIVE_DOCUMENT_QUEUE`, `AETHER_NATIVE_QUEUE_WAIT_MS`,
`AETHER_NATIVE_MAX_IN_FLIGHT`): pool 16, 12 document handlers, 128-request queue,
5 s queue wait, 256 other requests in flight. Shared client (`@aether/session`
0.2.0-alpha.190) resends a 429 up to four times with jittered backoff; the test
does the same. Drive listing overlaps each entry's reads (16-wide ordered window).

| Users at once | Requests | Failed after retry | Requests/s | status p95 ms | read p95 ms | Drive list p95 ms | save p95 ms |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 25 | 500 | 0 (0.00%) | 420 | 14 | 28 | 34 | 394 |
| 50 | 1000 | 0 (0.00%) | 480 | 22 | 47 | 53 | 578 |
| 100 | 2000 | 0 (0.00%) | 494 | 37 | 90 | 100 | 1094 |
| 200 | 4000 | 18 (0.45%) | 525 | 47 | 2038 | 799 | 1006 |

Drive large folders (paged, 1,000 per page): 1,000 items in 2.2 s,
10,000 items in 24.4 s (≈2.4 s per 1,000-item page; before the
speed-up, under the same load, 5.2 s and 50 s). Raw: `.verification/capacity-2026-10-20/capacity-final.json`.

Reading: 100 users acting at the same moment are served with no failures; the
200-user burst (each firing 20 requests back to back) loses 0.45% after retries.
Saves remain the bottleneck (~1 s p95 when 100 save together) because each save
waits for its durable flush. Released as host `host-capacity-20261020-r1`.

## Next

- Batch Drive entry metadata into set queries (today ≈2.4 ms per entry).
- Reduce durable save cost (group commit / fewer fsyncs per save) without weakening durability.
- Re-measure on the Mac Studio over the company network (TASKS §2).
