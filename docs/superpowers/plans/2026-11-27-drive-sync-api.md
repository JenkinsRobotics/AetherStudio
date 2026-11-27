# Drive Sync API Implementation Plan (plan 2 of 5)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A desktop sync client can sign in once through the browser and keep a per-device grant that refreshes itself. With it, the client can call the Drive, library and document routes as the user, pull "everything visible to me that changed since cursor C", and hold one live "something changed" stream.

**Architecture:**
- **Sign-in.** The device sync grant reuses the existing OAuth code+PKCE flow. `resource = {origin}/drive` selects a new `aether_identity.sync_devices` row instead of an agent connection. It issues a 1 h `aether_sync_` access token and a rotating 180-day refresh token.
- **Calling routes.** `Identity::user()` resolves those access tokens to the user, so every existing `Documents::*(&session, …)` call works unchanged with the user's own permissions. `boundary.rs` admits the bearer only on the Drive, library and document routes.
- **Change log.** The change cursor is a per-tenant, gap-free sequence written by database triggers:
  - Every Main-head move and every resource insert/update/delete is logged, and a folder move, trash or restore also logs its whole subtree.
  - A per-user "access reset" is logged whenever sharing, membership or app access changes.
  - The server keeps the set of ids it has sent to each device, so access removal can be reported for exactly those ids without leaking others.
- **Live notice.** The trigger that advances the cursor also NOTIFYs the existing revision listener, which drives one SSE stream per device.

**Tech Stack:** Rust (axum, tokio-postgres), PostgreSQL triggers, React/TypeScript (`studio/`).

**Spec:** `docs/superpowers/specs/2026-11-26-drive-sync-folder-design.md` (sections "Parts", "Sign-in", "Online / offline"). Plan 1 (`2026-11-26-drive-every-file-history.md`, merged at ddd52e9) already delivered the chunked upload that replaces native documents and targets a branch. This plan does not touch uploads.

## Global Constraints

- Local commits only; never push (push gate is Alpha 0.1). Commit only files you changed.
- The sync grant is the **user acting**, not an agent: agent policy limits (`agent_limits`, app lists, `can_write` flags) do not apply; only the user's own permissions do. Users who are inactive or must change their password are refused, as agents are.
- **Tokens:**

  | Token | Format | Lifetime |
  |---|---|---|
  | Access | `aether_sync_` + 64 lowercase hex | 3600 s |
  | Refresh | `aether_sync_refresh_` + 64 hex | 180 days from issue; each use rotates it, and the old one stops working |

  Only sha256 hashes are stored. Tokens are never logged or returned twice.
- OAuth `resource` for sync is exactly `{origin}/drive`. Token response: `{"access_token","token_type":"Bearer","expires_in":3600,"refresh_token","scope":"drive"}`.
- At most 32 active (not revoked) sync devices per user. The device name is the OAuth `client_name` (≤ 80 chars, already enforced by registration).
- A device is revocable by its owner and by any tenant admin. Revoking it ends access and refresh at once.
- Identity schema goes 5 → **6** (`crates/identity/src/schema6.sql`). Documents schema goes 28 → **29** (`crates/server/src/documents/029-drive-changes.sql`). Migrations are frozen files: never edit an older one.
- The sync bearer is accepted only on:
  - `POST /api/drive/{action}`
  - `GET /api/drive/download`
  - `GET /api/drive/changes/stream`
  - `POST /api/library/{action}`
  - `POST /api/v1/documents/{…}`

  Every other route keeps rejecting `Authorization`. A request carrying both a cookie and a sync bearer is 401.
- Drive actions added: `changes`, `sync_devices`, `sync_device_revoke`. Route added: `GET /api/drive/changes/stream`.
- Cursor strings are opaque to clients: `c.<seq>` (incremental) and `r.<seq>.<after_id>` (resync in progress; `after_id` may be empty). A `null` cursor starts a resync.
- `changes` page limit: 1..=500, default 250. Resync scans at most 2048 resource rows per call.
- Signal: the trigger NOTIFYs channel `aether_revision_v1` with payload `revision_signal_key(tenant, "*drive")`. In SQL that is `encode(sha256(convert_to(octet_length(tenant)::text || ':' || tenant || '*drive','UTF8')),'hex')`. The Rust constant is `DRIVE_SIGNAL_DOCUMENT = "*drive"`.
- SSE heartbeat: the comment `: ok` every 25 s. On connect, one `event: changed` is sent immediately.
- Tests use the disposable-PostgreSQL pattern (`#[ignore = "disposable PostgreSQL runner"]`) and run through `LC_ALL=en_US.UTF-8 python3 dev/rebuild/postgres_check.py --drive-sync-only` (added in Task 1). Never fake a result.

## Review Focus

1. **A sync access token sent to an account, admin or identity route** (`/api/v1/identity/session`, `/api/automation/connections/list`, `/api/admin/service`) is 401. The device must never reach password, session or agent-key management. Pinned in Task 2.
2. **A share revoked while the laptop was offline:** the next `changes` call reports each id this device had received as `removed` with reason `gone`. It never reports ids the device was never sent. Pinned in Task 4.
3. **A folder restored from trash (or moved into view):** its whole subtree reappears in `changes`, not just the empty folder. Pinned in Tasks 3 and 4.
4. **A refresh token replayed after rotation** is refused, and the device's current tokens keep working. A revoked device's refresh and access tokens both fail. Pinned in Task 1.
5. **Edits committed while a resync is paging** are not lost: they show up in the incremental pages after the resync finishes. Pinned in Task 4.

---

### Task 1: Device sync grant (identity schema 6, OAuth `/drive` resource, refresh)

**Files:**
- Create: `crates/identity/src/schema6.sql`, `crates/identity/src/sync_devices.rs`
- Modify: `crates/identity/src/lib.rs` (`SCHEMA6`, `schema_checksum`, `migrate` 1..=6, `check_schema` == 6, `user()`), `crates/identity/src/oauth.rs` (`begin_oauth`, consent/complete, `exchange_oauth`, registration grant types), `crates/server/src/native/oauth.rs` (metadata `grant_types_supported`, token response), `crates/server/src/documents/automation.rs` (`automation_authorization` approve/read for the drive resource)
- Test: create `crates/server/tests/native_documents/drive_sync_access.rs`; register it in `crates/server/tests/native_documents.rs`; make the OAuth helpers in `native_documents/mcp_access.rs` (`register`, `begin`, `consent`, `approve`, `exchange`) `pub(super)` and reuse them; add `--drive-sync-only` (filters `drive_sync_access::` and `drive_changes::`) to `dev/rebuild/postgres_check.py` and its Usage string.

**Interfaces:**
- Produces:
  - `aether_identity.sync_devices(tenant, id, user_id, client_id, name, access_hash, access_expires, refresh_hash, refresh_expires, created, last_seen, revoked)`.
  - `oauth_requests` gains `device_id TEXT`.
  - `Identity::sync_device_in(&self, c, token:&str) -> Result<Option<(User, String /*device id*/)>>`: `Some` only for a live `aether_sync_` access token.
  - `Identity::sync_devices(&self, session:&str, all:bool) -> Result<Vec<SyncDevice>>`. `all` is admin only.
  - `Identity::revoke_sync_device(&self, session:&str, id:&str) -> Result<()>`: allowed for the owner or an admin; audited as `sync_device_revoked`.
  - `SyncDevice{id, user_id, username, name, created, last_seen, active}`, serialized with those field names.
  - `Identity::user()` resolves `aether_sync_` access tokens exactly as it resolves sessions. That makes `authenticate` and `authorize_transaction` accept them.

- [ ] **Step 1: Write the failing tests** in `drive_sync_access.rs`.
  - `drive_sync_grant_issues_refreshing_device_tokens`:
    1. Register the client with `grant_types:["authorization_code","refresh_token"]`, redirect `http://127.0.0.1:54321/callback`, `client_name:"Aether Drive — Alice MacBook"`.
    2. Begin with `resource = {origin}/drive`.
    3. Consent `read` as alice: the response has `"kind":"drive_sync"`. Approve with no `access` body.
    4. Exchange. Assert `token_type=="Bearer"`, `expires_in==3600`, `scope=="drive"`, `access_token` matches `^aether_sync_[0-9a-f]{64}$`, and `refresh_token` matches `^aether_sync_refresh_[0-9a-f]{64}$`.
    5. SQL: `sync_devices` has one row for alice named "Aether Drive — Alice MacBook". No `agent_connections` row was created.
  - `drive_sync_refresh_rotates_and_refuses_replay`:
    1. POST `/oauth/token` form `grant_type=refresh_token&client_id&refresh_token=R1`. Expect 200 with a new access token and `R2 != R1`.
    2. Replay R1: 400 `{"error":"invalid_grant"}`.
    3. R2 still works and gives R3.
    4. Using another client's `client_id` with R3: 400.
  - `drive_sync_revoked_or_inactive_devices_cannot_refresh`:
    1. Revoke via SQL `UPDATE aether_identity.sync_devices SET revoked=true` (the route arrives in Task 2). Refresh: 400.
    2. Second device: `UPDATE users SET active=false` for its user. Refresh: 400.
  - `drive_sync_device_cap_is_32`: 32 approvals succeed. The 33rd approve is refused (4xx) and creates no row.
  - `mcp_resource_still_issues_agent_grants`: the existing `/mcp` flow is unchanged. There is no `refresh_token` in its response, and registering with only `["authorization_code"]` still works.
  - `identity_upgrade_from_schema5_adds_sync_devices`:
    1. Follow `identity_upgrade_preserves_existing_users_sessions_and_agent_grants`: drop `sync_devices` and `oauth_requests.device_id`, then set `schema_state` back to version 5 with the v5 checksum.
    2. Re-run migrate. Assert version 6, the table exists, and existing sessions still authenticate.
- [ ] **Step 2: Run `LC_ALL=en_US.UTF-8 python3 dev/rebuild/postgres_check.py --drive-sync-only`.** Expected: FAIL (resource `/drive` rejected by `begin_oauth`).
- [ ] **Step 3: Write `schema6.sql` and wire migration 6** in `lib.rs`, following the existing SCHEMA5 block exactly: const, checksum chain, `1..=6`, `if version <= 5 {…}`, `!= 6`. Also extend the existing identity downgrade fixture(s) that rewind to v5 so they drop the v6 objects.
- [ ] **Step 4: Implement the grant.**
  - `begin_oauth` accepts `{origin}/mcp` or `{origin}/drive`.
  - Registration accepts grant types `["authorization_code"]` or `["authorization_code","refresh_token"]`.
  - Consent `read` returns `kind: "drive_sync"|"agent"`.
  - Approve on a `/drive` request:
    - creates the `sync_devices` row (id `sync-` + 16 hex, name = client name) and stores it in `oauth_requests.device_id`;
    - inserts no `agent_connections`/`oauth_grants` row;
    - refuses the 33rd active device.
  - `exchange_oauth` for a `/drive` code sets `access_hash`, `access_expires` = now+3600 s, `refresh_hash`, `refresh_expires` = now+180 days and `last_seen`, and returns both secrets.
  - Add the `refresh_token` grant: match `client_id` and `refresh_hash`, unexpired, not revoked, user active and not `must_change`; rotate both tokens and update `last_seen`. Every failure is `invalid_grant`.
  - `user()`: when `token` starts with `aether_sync_` and is not a refresh token, look up `sync_devices.access_hash` (unexpired, not revoked) joined to an active user who is not `must_change`.
- [ ] **Step 5: Run `--drive-sync-only` and `--mcp-access-only`** (if that flag doesn't exist, use the filter that runs `mcp_access::`). Expected: PASS.
- [ ] **Step 6: Commit** "Identity: device sync grant with refreshing tokens (schema 6)".

---

### Task 2: Sync bearer on Drive routes; device list and revoke

**Files:**
- Modify: `crates/server/src/native/boundary.rs` (`check()`, `token()`/`optional_token()`, new `sync_token()`), `crates/server/src/native/drive.rs` (actions `sync_devices`, `sync_device_revoke`), and a Documents wrapper for those actions (place it beside `drive_context.rs`; it calls the Task 1 identity functions)
- Test: `crates/server/tests/native_documents/drive_sync_access.rs`; extend `crates/server/tests/native_boundary.rs` if its cases enumerate Authorization handling.

**Interfaces:**
- Consumes: the Task 1 token formats, `Identity::sync_devices`, `Identity::revoke_sync_device`.
- Produces:
  - `boundary::sync_token(headers) -> Result<Option<Zeroizing<String>>>`: a single `Authorization: Bearer aether_sync_<64 hex>` with no cookie.
  - `boundary::token()` returns the sync bearer when one is present, so every handler that calls `token()` works unchanged.
  - Drive action `sync_devices` takes `{"all"?:bool}` and returns `{"devices":[SyncDevice]}`.
  - Drive action `sync_device_revoke` takes `{"id"}` and returns `{"ok":true}`. It also deletes that device's rows in `aether_access.drive_sync_items` once that table exists (Task 3 adds the delete).

- [ ] **Step 1: Write the failing tests.**
  - `sync_token_reaches_drive_library_and_documents_as_the_user`, as alice with a sync token from the Task 1 flow:
    - `POST /api/drive/list` (personal view) returns her files;
    - `upload_begin`/`chunk`/`finish` of a small file succeeds;
    - `GET /api/drive/download?id=` returns the bytes;
    - `POST /api/library/history` on her document works;
    - `POST /api/v1/documents/list` works;
    - a document shared only with bob is 404 for alice's token, the same as for her cookie.
  - `sync_token_is_refused_off_the_drive_routes`: 401 on `GET /api/v1/identity/session`, `POST /api/automation/connections/list`, `POST /api/admin/service`, `POST /api/login`, `GET /api/library/changes?app=drive&id=x`, and `/mcp`. Also 401 with cookie + sync bearer together, with an expired access token (set `access_expires` in the past via SQL), and with a refresh token used as a bearer.
  - `sync_requests_need_no_origin_header`: POSTs with the bearer, no `Origin` and no `sec-fetch-site` succeed. The same POST with a cookie and no Origin is still refused.
  - `devices_are_listed_and_revocable_by_owner_and_admin`:
    1. Alice lists her devices with her cookie session; bob lists his and doesn't see alice's.
    2. Bob revoking alice's device fails (404).
    3. Alice revokes one device: its access token is 401 at once, and its refresh fails.
    4. Admin lists with `all:true`, sees alice's other device, and revokes it.
    5. Bob gets 403 with `all:true`.
- [ ] **Step 2: Run `--drive-sync-only`.** Expected: the new tests FAIL with 401 on the Drive routes.
- [ ] **Step 3: Implement.**
  - Add `sync_route` to `check()`: exact matches for the five route shapes in Global Constraints; Drive, library and document paths matched by prefix.
  - When the header is present on a `sync_route`, call `sync_token()` instead of `agent_token()`.
  - Add `sync_route && has_authorization` to `delegated`, so the Origin requirement is skipped.
  - Keep the existing content-type rules.
  - `optional_token()` returns the sync bearer when there is no cookie.
  - Add the two Drive actions to the allow-list and dispatch them.
- [ ] **Step 4: Run `--drive-sync-only`, `--uploads-only` and `--drive-listing-only`, then `cargo test -p aether-server --test native_boundary`** (or its runner flag). Expected: PASS.
- [ ] **Step 5: Commit** "Drive: sync devices reach Drive, library and document routes with their own token".

---

### Task 3: Drive change log (documents schema 29, triggers)

**Files:**
- Create: `crates/server/src/documents/029-drive-changes.sql`
- Modify: `crates/server/src/documents/schema.rs` (V29: const, checksum, `1..=29`, upgrade block after `current <= 27`, `check_schema` 29). Every test downgrade fixture that rewinds the documents schema (the sites that `DROP COLUMN branch`: `native_documents.rs`, `products.rs`, `live_editors.rs`, `map_devices.rs`, `map_media.rs`, `collaboration.rs`) must also drop the V29 objects. Task 2's `sync_device_revoke` also deletes the device's `drive_sync_items` rows.
- Test: create `crates/server/tests/native_documents/drive_changes.rs` and register it.

**Interfaces:**
- Produces these SQL objects, all in schema `aether_access`:

  | Object | Definition |
  |---|---|
  | `drive_change_cursors` | `(tenant PRIMARY KEY, last bigint NOT NULL)` |
  | `drive_changes` | `(tenant, resource, seq)`, PK `(tenant, resource)`, index `(tenant, seq)`. One row per resource, holding the latest seq. |
  | `drive_access_resets` | `(tenant, user_id, seq)`, PK `(tenant, user_id)`. `user_id = '*'` means everyone. |
  | `drive_sync_items` | `(tenant, device, resource, seen bigint)`, PK `(tenant, device, resource)`. Written by Task 4. |
  | `drive_next_seq(tenant text) RETURNS bigint` | Upsert-increments `drive_change_cursors.last` (row lock = per-tenant commit order, as `aether_store.event_cursors` does) and NOTIFYs the drive signal. |
  | `drive_log(tenant, resource)` | Upserts one row with a new seq. |

- Triggers:

  | Table | When | Logs |
  |---|---|---|
  | `aether_store.documents` | INSERT, UPDATE OF `head_revision` | the document id (Main head moved) |
  | `aether_access.resources` | INSERT, UPDATE, DELETE | the resource |
  | `aether_access.resources` | UPDATE of a folder that changes `parent`, `organization`, `workspace` or `trashed` | also every descendant (recursive CTE over `parent`, depth ≤ 128) |
  | `grants`, `link_visits`, `members`, `workspace_members`, `team_members` | any row change | a reset for `NEW.user_id`/`OLD.user_id` |
  | `links`, `teams`, `team_apps`, `applications`, `workspaces`, `organizations` | statement level | a `'*'` reset (org/workspace names are folder names on disk) |

  Check each table's user column name in its CREATE statement before writing the trigger.

- [ ] **Step 1: Write the failing tests** in `drive_changes.rs`, reading `drive_changes`/`drive_access_resets` via `Fixture::sql`. Each test notes `seq` before the action and asserts a greater one after:
  - `saves_uploads_and_renames_log_the_document`: a Drive upload finish, a library save of a native doc, and a file rename each log that id with a new, larger seq. A branch save does **not** log (Main head unchanged).
  - `folder_trash_restore_and_move_log_the_subtree`: in folder A ⊃ B ⊃ file f, trashing A logs A, B and f; restoring logs all three again; moving B logs B and f.
  - `sharing_and_membership_changes_reset_the_affected_user`: granting bob a file → reset row for bob; adding a workspace member → reset for that user; revoking a link → `'*'` reset; renaming a workspace → `'*'` reset.
  - `seq_is_per_tenant_and_strictly_increasing`: 20 interleaved saves and folder creates produce 20 distinct increasing seqs, and `drive_change_cursors.last` equals the max.
  - `documents_upgrade_from_28_adds_drive_change_log`: downgrade to 28 (drop the V29 objects, `schema_state` version 28 with its checksum), then migrate. Assert version 29 and the triggers fire.
- [ ] **Step 2: Run `--drive-sync-only`.** Expected: FAIL (tables missing).
- [ ] **Step 3: Write `029-drive-changes.sql` and wire V29.**
- [ ] **Step 4: Run `--drive-sync-only`, `--uploads-only`, `--drive-history-only` and `--library-branches-only`, plus every test module whose downgrade fixture you edited** (`--documents-only` is too broad; run each edited module's filter). Expected: PASS.
- [ ] **Step 5: Commit** "Drive: per-tenant change log with access resets (schema 29)".

---

### Task 4: `changes` — everything visible to this device since a cursor

**Files:**
- Create: `crates/server/src/documents/drive_changes.rs` (one `impl Documents` block)
- Modify: `crates/server/src/documents/mod.rs` (module), `crates/server/src/native/drive.rs` (action `changes`)
- Test: `crates/server/tests/native_documents/drive_changes.rs`

**Interfaces:**
- Consumes:
  - `Identity::sync_device_in` (Task 1);
  - the V29 tables (Task 3);
  - `drive_entry_visibility(tx, user, id, &mut descriptor_bytes, include_trash) -> Result<Value>`, which returns `Err(Error::Denied)` (or not-found) when the item is not visible;
  - `require_resource`.
- Produces:
  - `Documents::drive_changes(&self, session:&str, input: Value) -> Result<Value>`.
  - Request: `{"cursor": string|null, "limit"?: 1..=500}`.
  - Response:
    - `{"reset": bool, "items": [entry], "removed": [{"id","reason":"trashed"|"gone"}], "cursor": string, "has_more": bool}`;
    - `entry` is exactly the Drive listing entry (same fields, including the blob `sha256`/`size` override).
  - Only a sync-device token may call it; a cookie session gets 403 (`Error::Forbidden`).

- [ ] **Step 1: Write the failing tests.**
  - `first_call_resyncs_everything_visible_then_goes_incremental`. Alice has My Drive files, a workspace file, and a file bob shared with her. The device calls with `cursor:null` and loops while `has_more`.
    - All visible files and folders arrive with `reset:true`, and nothing of bob's private files.
    - The final cursor starts `c.`, and a following call returns no items with `has_more:false`.
  - `incremental_reports_new_changed_and_trashed_items`. After a sync:
    - bob saves the shared file → it arrives with the new `revision` and `sha256`;
    - alice renames a folder → the folder arrives;
    - alice trashes a file → it is in `removed` with reason `trashed`, not in `items`.
  - `revoked_share_reports_gone_only_for_ids_this_device_had`:
    - bob unshares the file → the next call returns `reset:true`, and once it completes, that id is in `removed` with reason `gone`;
    - a file bob never shared, changed in the same interval, never appears anywhere in the responses.
  - `restored_folder_returns_with_its_contents`: trash folder A (with B and f) → sync → restore → the next incremental contains A, B and f in `items`.
  - `edits_during_a_resync_arrive_afterwards`: start a resync with `limit:1`; between pages, bob saves the shared file. Finish the resync, then make one incremental call: the shared file arrives with the post-edit revision.
  - `bad_cursors_are_rejected`: `"x"`, `"c.-1"`, and `c.<last+1000>` → 400; a cookie session → 403.
  - `two_devices_track_their_own_sets`: device 1 has synced and device 2 has not. Bob unshares → device 1 gets `gone` for the id, and device 2's first resync never mentions it.
- [ ] **Step 2: Run `--drive-sync-only`.** Expected: FAIL (`changes` → 4xx Unsupported).
- [ ] **Step 3: Implement `drive_changes`.**

  The rules the tests don't fully determine:
  - **Null cursor, or a reset for this user (or `'*'`) with seq > the cursor's seq:** start a resync at `S = drive_change_cursors.last` (0 if absent). Respond `reset:true` and cursor `r.S.`.
  - **Resync page (`r.S.after`):**
    - scan `resources WHERE tenant AND id > after ORDER BY id COLLATE "C" LIMIT 2048`;
    - deliver each row visible with `include_trash=false` (stop at `limit` items) and upsert it into `drive_sync_items` with `seen=S`;
    - next cursor `r.S.<last scanned id>`, `has_more:true`.
  - **When the scan is exhausted:** for every `drive_sync_items` row of this device with `seen < S`:
    - reason `trashed` if `require_resource(…, include_trash=true)` succeeds, else `gone`;
    - put it in `removed` and delete the row.
    - Then return cursor `c.S`.
  - **Incremental (`c.C`):**
    - read `drive_changes WHERE seq > C ORDER BY seq LIMIT limit`;
    - deliver each id visible with `include_trash=false` (upsert into the known set);
    - an id visible only with trash goes to `removed:trashed` if it is in the known set (delete the row);
    - an invisible id in the known set goes to `removed:gone` (delete the row);
    - an invisible id not in the known set is skipped;
    - cursor `c.<max seq read>`, `has_more` = page full.
  - Run under ReadCommitted, with the same shared advisory lock as `drive_list`.

  `// ponytail: resync scans every tenant resource and re-authorizes each row; add a per-user candidate index if a tenant grows past ~100k resources.`
- [ ] **Step 4: Run `--drive-sync-only` and `--drive-listing-only`.** Expected: PASS.
- [ ] **Step 5: Commit** "Drive: change feed for sync devices with exact removal reports".

---

### Task 5: `GET /api/drive/changes/stream` — one live ping per device

**Files:**
- Create: `crates/server/src/native/drive_changes_stream.rs`
- Modify: `crates/server/src/native/mod.rs` (route), `crates/server/src/native/revision_signals.rs` (only if `subscribe(tenant, document)` is not reachable from the new module), `crates/server/src/native/boundary.rs` (the path is already in the sync allow-list from Task 2; confirm)
- Test: `crates/server/tests/native_documents/drive_changes.rs` (follow the SSE helpers in `native_documents/change_stream.rs`)

**Interfaces:**
- Consumes:
  - `RevisionSignals::subscribe(tenant, DRIVE_SIGNAL_DOCUMENT)`;
  - the `drive_next_seq` NOTIFY (Task 3);
  - `host.change_streams` (semaphore of 512; 429 `stream_limit` when exhausted);
  - `Identity::sync_device_in`.
- Produces: an SSE stream that sends `event: changed` + `data: {}` immediately and after every drive signal (bursts coalesced), sends `: ok` every 25 s, and ends with `event: unavailable` + `{"reconnect":true}` once the token stops authenticating. It re-checks the token at each heartbeat and after each signal.

- [ ] **Step 1: Write the failing tests.**
  - `drive_stream_pings_on_change_and_heartbeats`: connect with alice's device token and read the first `changed`. Bob saves a file shared with alice → `changed` arrives within 5 s.
  - `drive_stream_ends_when_the_device_is_revoked`: revoke the device → the stream emits `unavailable` and closes within 30 s (one heartbeat).
  - `drive_stream_needs_a_device_token`: a cookie session → 403; no auth → 401.
- [ ] **Step 2: Run `--drive-sync-only`.** Expected: FAIL (404).
- [ ] **Step 3: Implement.** Model it on `native/changes.rs` (`stream::unfold`, `x-accel-buffering: no`). Wait on `select!{ sleep(25 s), subscription.changed() }`. Without `revision_signals` configured, only heartbeats are sent; the client's 60 s poll covers that case.
- [ ] **Step 4: Run `--drive-sync-only` and `--change-stream-only`.** Expected: PASS.
- [ ] **Step 5: Commit** "Drive: live change stream for sync devices".

---

### Task 6: Studio UI: sync consent and the device list

**Files:**
- Modify: `studio/src/AgentConsent.tsx` (a `kind === "drive_sync"` branch), `studio/src/main.tsx` (mount the device list on the `account` page)
- Create: `studio/src/SyncDevices.tsx` (reuse `AgentConnections.css` and the shared `@aether/ui` widgets AgentConnections uses: `Button`, list rows; no new frame design, per AGENTS.md "Shared overlay containers")

**Interfaces:**
- Consumes:
  - consent `read` → `{kind, request:{client_name, redirect_uri}}`;
  - consent `approve` with no `access` body;
  - Drive actions `sync_devices` and `sync_device_revoke` (Task 2).

- [ ] **Step 1: Consent branch.** When `kind === "drive_sync"`, show "**{client_name}** wants to keep a synced copy of your Aether Drive on this computer. It can read, change and add any file you can, with your permissions." There is no app picker, permission level or lifetime. Buttons are Cancel / Allow sync. Approve sends no `access`.
- [ ] **Step 2: `SyncDevices`** lists name, created, last seen and Active/Revoked, with a Revoke button per active row (confirm inline, no `window.confirm`). For admins, an "All users" toggle passes `all:true` and adds a user column.
- [ ] **Step 3: Verify.**
  1. Run the Studio frontend type-check/build (`npm run build` in `studio/`, or the repo's frontend build script that `dev/rebuild/postgres_check.py` uses for built frontends). Expected: no errors.
  2. Then extend `dev/rebuild/agent_access_browser.mjs` with one drive-sync consent pass (register with resource `/drive`, consent page shows the sync text, Allow, callback receives a code) and run it through its `postgres_check.py --agent-access-browser` flag. Expected: PASS.
- [ ] **Step 4: Commit** "Studio: Aether Drive sync consent and device list".

---

### Task 7: Record

**Files:**
- Modify: `TASKS.md` (the Drive §4 sync entry), `dev/docs/roadmap/PDM_Versioning.md` or the Drive doc that holds the API notes (add a short "Sync API" section: token formats and lifetimes, routes, cursor semantics, the `removed` reasons, the stream). Also record the plan 1 carry-forward items this plan touches: upload begin returns 409 but finish returns 404 for a missing branch (the client must treat finish-404 as "branch gone", not "file gone").

- [ ] **Step 1: Run every flag this plan touched once more:** `--drive-sync-only`, `--uploads-only`, `--drive-listing-only`, `--change-stream-only`, `--drive-history-only` and `--library-branches-only`. Record the counts.
- [ ] **Step 2: Write the entries.** State qualification honestly: which suites pass, and that the host release (identity schema 6, documents schema 29, plus plan 1's schema 28) is still pending. No `[x]` until it is released.
- [ ] **Step 3: Commit** "Record the Drive sync API".

---

## Notes for the executor

- **Loopback redirects match exactly.** The sync client registers one OAuth client per sign-in with its chosen loopback port (registration is idempotent and allows 100/hour). That is why this plan makes no change to redirect matching.
- **Host release is a separate step after this plan.** It goes through the normal native-host release, carrying identity schema 6 and documents schemas 28–29 together. Do not restart the live host from plan work.
