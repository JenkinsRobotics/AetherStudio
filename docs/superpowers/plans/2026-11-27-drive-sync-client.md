# Aether Drive sync client Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A Rust program, `aether-drive-sync`, that mirrors the signed-in user's whole Aether Drive into `~/Aether Drive/`, works offline, and on reconnect fast-forwards or branches every edit so nothing is lost.

**Architecture:** New workspace crate `crates/drive-sync` (library plus binary). The heart is a **pure planner** (`reconcile.rs`): it takes the saved state, a local scan and the remote snapshot, and returns a list of `Action`s. The planner needs no server, so every row of the spec's reconcile table is a unit test. An executor (`apply.rs`) carries out the actions through a typed HTTP client (`api.rs`) that speaks plan 2's device-token API. An engine (`engine.rs`) loops over scan → drain changes → plan → apply. It wakes on folder events, the change stream, a 60 s poll and a daily resync. Integration tests drive the real library against the disposable native host in `crates/server/tests/native_documents/drive_sync_client.rs`.

**Tech Stack:** Rust 2024 workspace, tokio, reqwest 0.12 (`rustls-tls-native-roots`, so the Aether CA is trusted the way the OS trusts it), sha2, serde_json, tempfile, plus new crates `notify` (folder watching), `keyring` (macOS Keychain / Windows Credential Manager) and `trash` (OS recycle bin).

**Spec:** `docs/superpowers/specs/2026-11-26-drive-sync-folder-design.md`, sections "Sign-in", "Local state", "Reconcile rules", "Online / offline", "What the user sees" (status and notifications only) and "Testing". The server contract comes from plan 2: `dev/docs/roadmap/PDM_Versioning.md` § "Sync API".

## Global Constraints

- The folder is `~/Aether Drive/` (Windows: `%USERPROFILE%\Aether Drive\`). State lives in `<root>/.aether-drive-sync/` (hidden, never synced): `state.json`, `config.json`, `status.json`, `notices.jsonl`.
- Tokens are never in the folder or the state file. Production keeps them in the OS credential store under service `Aether Drive` with account = server origin. Tests use an in-memory store.
- Default server: `https://aetherstudio.local:8780/`. TLS trusts the OS root store, with no custom CA flag.
- No local SQL database and no revision service (AGENTS.md). The client keeps JSON only.
- Every delete is recoverable: remote deletes go to Drive `trash`, local deletes go to the OS trash. Nothing in this crate calls a permanent delete.
- No server revision is overwritten: every upload of an existing file carries `expected_revision`.
- Each upload, create, branch and trash carries an `operation_id`. The id is persisted in `state.json` before the request is sent, and a retry after a dropped connection or a `503 outcome_unknown` reuses it.
- Device token routes are exactly plan 2's list. If this client needs another route, add it to `sync_route` in `crates/server/src/native/boundary.rs` and say so in the task report.
- Offline branch name: `"<user> offline <YYYY-MM-DD> <device>"`. `<user>` is the account's `full_name`, or its `username` when `full_name` is empty. The date is the local date. `<device>` is the device name in state. On a name clash, append ` 2`, ` 3`, ….
- Read-only offline copy name: `"<stem> (my offline copy)<.ext>"`. A file with this suffix is never uploaded.
- Path safety rules come unchanged from `core/host/drive_sync.py` `safe_file`. These parts are refused: `""`, `.`, `..`, names starting `.aether-drive-`, names containing `\`, `:` or any char < 0x20, Windows reserved stems (`CON PRN AUX NUL COM1-9 LPT1-9`, case-insensitive, compared before the first `.`), and names ending in `.` or ` `. Symbolic links are never followed.
- Local-only names, never uploaded: `.DS_Store`, `Thumbs.db`, `desktop.ini`, and anything starting with `~$` or `.~lock.`, plus `.aether-drive-sync/`.
- Stable-file delay: a local file is uploaded only after size and mtime have stayed unchanged for 2 s. On Windows the file must also open with no sharing violation.
- Upload limits: native documents up to 64 MiB, other files up to 512 MiB (the server enforces these). A larger local file is skipped with a notice.
- Online pacing: follow `GET /api/drive/changes/stream`, poll every 60 s when there is no stream, run a full resync at least every 24 h, and back off 1, 2, 4 … 60 s while unreachable. Never poll the tree.
- Commits go to local `alpha-0.1` only. No push.

## Review Focus

1. **A save in progress while the client writes.** An app saves `Bracket.aethercad` while a download of that file is being written. Expected: the client's atomic replace checks that the local hash is still the expected one just before the rename, finds the change, abandons its write and reconciles on the next pass as "changed locally". Test: `download_never_replaces_a_file_edited_during_the_download` (Task 6).
2. **A dropped connection between the server committing and the client hearing back** (upload_finish, branch_create, trash). Expected: a retry with the persisted operation id replays and creates no second revision or branch. Test: `dropped_upload_resumes_without_a_duplicate_revision` (Task 7).
3. **Names that are legal on the server but not on the laptop** (`CON.txt`, `a:b`, a trailing dot, two shared roots with the same name). Expected: unsafe names are skipped with one notice and never break the pass; colliding roots get ` (2)`. Tests: `paths::refuses_non_portable_names` and `paths::colliding_roots_are_suffixed` (Task 1).
4. **A corrupt or missing `state.json` over an existing folder.** Expected: a rescan that adopts files whose hash matches the server and turns mismatches into offline branches. No file is wiped, re-downloaded over local edits, or duplicated in Drive. Test: `corrupt_state_rescans_without_loss` (Task 7).
5. **The token dies while offline for weeks, or the device is revoked.** Expected: syncing stops, the status becomes "Needs attention", one notice reads "Sign in again", and every local file stays. Test: `revoked_device_stops_and_keeps_files` (Task 7).

---

### Task 1: Crate scaffold and Drive-tree paths

**Files:**
- Create: `crates/drive-sync/Cargo.toml`, `crates/drive-sync/src/lib.rs`, `crates/drive-sync/src/paths.rs`
- Modify: `Cargo.toml` (workspace `members`), `Cargo.lock`

**Interfaces:**
- Produces:
  - `pub struct RemoteItem { id: String, kind: Kind, name: String, parent: Option<String>, parent_hidden: bool, app: String, revision: u32, structure_revision: u32, sha256: Option<String>, size: Option<u64>, writable: bool, owner: String, organization: String, workspace: Option<String>, trashed: bool }`, which deserializes from a plan 2 change item. Unknown fields are ignored.
  - `pub enum Kind { File, Folder }`, mapped from the wire `kind` `"document"`/`"folder"`.
  - `pub struct Roots { me: String, me_name: String /* context `user.name` */, organizations: HashMap<String,String>, workspaces: HashMap<String,(String,String)> }`, where workspaces maps id → (organization id, name). It is built from `POST /api/drive/context` plus Task 4's `user` field.
  - `pub fn layout(items: &HashMap<String, RemoteItem>, roots: &Roots) -> Layout`, with `pub struct Layout { pub paths: HashMap<String, RelPath>, pub skipped: Vec<(String, String)> }`, where skipped holds (id, reason).
  - `pub struct RelPath(String)`, `/`-separated and relative to the root. It provides `pub fn to_path(&self, root: &Path) -> PathBuf`.
  - `pub fn safe_part(name: &str) -> Result<(), &'static str>` and `pub fn local_only(name: &str) -> bool`.

Layout rules:
- Personal items owned by me go under `My Drive/`.
- Items owned by someone else whose `parent` is null or `parent_hidden` start a subtree under `Shared with me/`.
- Workspace items go under `<organization name>/<workspace name>/`.
- When two siblings map to the same name, compared ASCII case-insensitively (only possible at synthetic roots), the second one by id order gets ` (2)` before its extension, and so on.
- An item whose name fails `safe_part`, or whose ancestor is skipped, lands in `skipped`.

- [ ] **Step 1: Write failing tests in `paths.rs` (`#[cfg(test)]`)**: `my_drive_shared_and_workspace_roots` (one item of each kind maps to `My Drive/a.txt`, `Shared with me/b.txt`, `Acme/Design/c.txt`); `nested_folders_follow_parent_chain`; `refuses_non_portable_names` (every rule in Global Constraints, including `con.txt`, `LPT9`, `a.`, `a `, `a:b`, `a\b`, `\u{1}`); `colliding_roots_are_suffixed` (`Shared with me/Plan.pdf` and `Shared with me/Plan (2).pdf`); `children_of_skipped_items_are_skipped`; `local_only_names`.
- [ ] **Step 2: Run** `cargo test -p aether-drive-sync paths::`. Expected: it fails to compile because the crate does not exist yet.
- [ ] **Step 3: Implement.** Create the crate with `[lib]` plus `[[bin]] name = "aether-drive-sync"`, using the workspace `version`/`edition` keys like `crates/local-files/Cargo.toml`. Leave `main.rs` as a stub that prints usage. Add only the deps this task needs (serde, serde_json).
- [ ] **Step 4: Run** `cargo test -p aether-drive-sync paths::`. Expected: PASS.
- [ ] **Step 5: Commit** with the message "Drive sync client: crate and Drive-tree paths".

### Task 2: State file and local scan

**Files:**
- Create: `crates/drive-sync/src/state.rs`, `crates/drive-sync/src/scan.rs`

**Interfaces:**
- Consumes: `RelPath`, `RemoteItem`, `local_only`, `safe_part` (Task 1).
- Produces:
  - `pub struct State { pub version: u32 /* 1 */, pub device: String, pub cursor: Option<String>, pub last_full_resync: Option<i64> /* unix s */, pub remote: HashMap<String, RemoteItem>, pub entries: HashMap<String, Entry>, pub pending: Vec<Pending>, pub rescan: bool }`
  - `pub struct Entry { pub id: String, pub path: RelPath, pub kind: Kind, pub base_revision: u32, pub base_sha256: Option<String>, pub size: u64, pub mtime_ns: i128, pub branch: Option<String> /* None = Main */, pub read_only: bool, pub detached: bool }`
  - `pub struct Pending { pub operation_id: String, pub action: Action /* Task 3 */, pub upload: Option<String> /* server upload id once begun */ }`. Until Task 3 lands, `Action` may be a placeholder enum in `state.rs`; Task 3 moves it.
  - `pub fn load(root: &Path) -> State`. A missing file gives a fresh state with `rescan = true`. A file that is corrupt or has an unknown version is renamed to `state.json.corrupt-<unix>` and gives a fresh state with `rescan = true`. This function never returns an error.
  - `pub fn save(root: &Path, state: &State) -> io::Result<()>` writes a temp file in the same directory, fsyncs it, renames it and fsyncs the directory.
  - `pub struct LocalFile { pub path: RelPath, pub size: u64, pub mtime_ns: i128, pub sha256: String, pub stable: bool }` and `pub fn scan(root: &Path, state: &State, now_ns: i128) -> Scan`, with `pub struct Scan { pub files: HashMap<RelPath, LocalFile>, pub folders: HashSet<RelPath>, pub skipped: Vec<(RelPath, &'static str)> }`.
  - Hashing streams the file in 1 MiB reads. A file whose (size, mtime) equals its `Entry` reuses `base_sha256` without rehashing. `stable` means mtime is at least 2 s before `now_ns`, plus on Windows the file opens with no sharing violation. Symlinks are skipped with reason `"symbolic link"`.

- [ ] **Step 1: Write failing tests**:
  - `state_round_trips`.
  - `corrupt_state_is_kept_aside_and_rescans`: write garbage; `load` gives `rescan`; `state.json.corrupt-*` exists with the garbage.
  - `save_is_atomic_under_existing_file`.
  - `scan_reuses_hash_when_size_and_mtime_match`: change the content but restore the mtime; the old hash is reported. This documents the cheap check.
  - `scan_skips_local_only_symlinks_and_state_dir`.
  - `recent_files_are_not_stable`.
- [ ] **Step 2: Run** `cargo test -p aether-drive-sync state:: scan::`. Expected: FAIL (unresolved items).
- [ ] **Step 3: Implement** with `tempfile` for the atomic save.
- [ ] **Step 4: Run** the same command. Expected: PASS.
- [ ] **Step 5: Commit** with the message "Drive sync client: state file and local scan".

### Task 3: Reconcile planner (pure)

**Files:**
- Create: `crates/drive-sync/src/reconcile.rs`

**Interfaces:**
- Consumes: `State`, `Entry`, `Scan`, `Layout`, `RemoteItem`.
- Produces:
  - `pub fn plan(state: &State, scan: &Scan, layout: &Layout, config: &Config) -> Vec<Action>`. It is deterministic: actions are sorted folders-first by path depth, then by path.
  - `pub struct Config { pub exclude: Vec<RelPath> }` is loaded from `config.json` (missing means empty). An excluded subtree is neither downloaded nor uploaded, and entries already under it are left alone.
  - `pub enum Action`, with one variant per spec row:
    - `Download { id, path, expect_local: Option<String> }`: `expect_local` is the hash the local file must still have, or `None` for "must be missing".
    - `Upload { id: Option<String>, path, parent: Target, expected_revision: Option<u32>, branch: Option<String>, sha256 }`
    - `AdoptBase { id, revision }`
    - `OfflineBranch { id, path, from_revision: u32, sha256 }`: the executor creates the branch, uploads the local bytes to it, then downloads Main.
    - `TrashRemote { id, expected_structure_revision }`
    - `TrashLocal { path }` (OS trash)
    - `Detach { id, reason: DetachReason /* Trashed | AccessRemoved */ }`
    - `CreateFolder { path, parent: Target }`
    - `MoveLocal { from, to }`
    - `MoveRemote { id, to: Target, name: Option<String>, expected_structure_revision }`
    - `ReadOnlyCopy { id, path }`
    - `Notice(Notice)`
  - `pub enum Target { Folder(String) /* Drive id */, Root { organization: String, workspace: Option<String> } }`
  - `pub struct Notice { pub kind: &'static str, pub path: RelPath, pub text: String }`

Row rules, all from the spec table. "Local changed" means the scan hash differs from `base_sha256`. "Remote changed" means `remote.revision != base_revision`.
- Folder rename or move: a vanished folder whose files reappear with the same relative names and hashes under one new folder becomes one `MoveRemote` for the folder.
- File rename or move: a vanished path with the same hash as a new path becomes `MoveRemote`.
- Remote moves become `MoveLocal`.
- An existing local file with no entry at a remote path (a rescan, or both sides created it) is handled by hash: if equal, `AdoptBase`. If different, `OfflineBranch` from the remote revision.
- A new local file under `Shared with me/` top level, or in a folder that is not writable, gets a `Notice` and no upload.
- `detached` entries produce nothing.
- Only `stable` files are uploaded; unstable ones wait.

- [ ] **Step 1: Write failing tests.** Use one test per row, named after the row:
  - `same_same_does_nothing`
  - `remote_change_downloads_with_local_guard`
  - `local_change_fast_forwards_with_expected_revision`
  - `both_changed_same_content_adopts_base`: the local hash equals `remote.sha256`.
  - `both_changed_branches_offline`
  - `local_delete_trashes_remote`
  - `local_delete_loses_to_remote_edit`: download plus a notice.
  - `remote_trash_trashes_unchanged_local`
  - `access_removed_detaches_unchanged_local`
  - `changed_local_survives_remote_trash`: `Detach` plus a notice, no upload.
  - `new_local_file_creates_in_matching_folder`
  - `new_local_folder_creates_folder_first`
  - `read_only_edit_makes_offline_copy`
  - `unstable_file_waits`
  - `local_rename_and_move_by_hash`
  - `local_folder_rename_is_one_move`
  - `remote_move_moves_local`
  - `unknown_base_matching_hash_adopts`
  - `unknown_base_different_hash_branches`
  - `excluded_subtree_is_ignored`
  - `new_file_at_shared_root_is_refused`
  - `oversize_local_file_is_skipped_with_notice`
- [ ] **Step 2: Run** `cargo test -p aether-drive-sync reconcile::`. Expected: FAIL.
- [ ] **Step 3: Implement** `plan`, and move `Action` out of `state.rs`.
- [ ] **Step 4: Run** the same command. Expected: PASS.
- [ ] **Step 5: Commit** with the message "Drive sync client: reconcile planner".

### Task 4: Sign-in, tokens and the `user` on Drive context

**Files:**
- Create: `crates/drive-sync/src/signin.rs`, `crates/server/tests/native_documents/drive_sync_client.rs`
- Modify:
  - `crates/server/src/documents/drive_context.rs`: add `"user":{"id","name"}` to the response, where name is `full_name` or else `username`.
  - `crates/server/tests/native_documents.rs` (`mod drive_sync_client;`)
  - `crates/server/Cargo.toml`: dev-dependency `aether-drive-sync = { path = "../drive-sync" }`.
  - `dev/rebuild/postgres_check.py`: flag `--drive-sync-client-only`, filter `drive_sync_client::`, same shape as `--drive-sync-only`.
  - `crates/server/tests/native_documents/drive_sync_access.rs`: make the `approve`/`request` helpers `pub(crate)` if they are reused.

**Interfaces:**
- Produces:
  - `pub enum TokenStore { Keychain { origin: String }, Memory(Arc<Mutex<Option<Tokens>>>) }`, with `load`, `save` and `clear`.
  - `pub struct Tokens { pub access: String, pub access_expires: i64, pub refresh: String, pub previous_refresh: Option<(String, i64)> }`
  - `pub async fn sign_in(server: &Url, device: &str, store: &TokenStore, open: impl FnOnce(&str)) -> Result<(), SyncError>`:
    - binds `127.0.0.1:0`;
    - registers a client (`client_name` `"Aether Drive on <device>"`, `redirect_uris` `["http://127.0.0.1:<port>/callback"]`, `grant_types` `["authorization_code","refresh_token"]`);
    - calls `open(authorize_url)` with PKCE S256, `resource={origin}/drive`, `scope=drive` and a random `state`;
    - takes one callback request, checks `state`, exchanges the code, saves the tokens and answers the browser with a plain "You can close this tab" page.
  - Production `open` runs `open <url>` on macOS and `cmd /c start "" <url>` on Windows.
  - `pub struct Session` with `pub async fn access(&self) -> Result<String, SyncError>`. It refreshes when fewer than 300 s remain or after a 401. If a refresh response is lost (network error), it retries once with the same refresh token. `invalid_grant` gives `SyncError::SignedOut` and clears the store.
  - `pub enum SyncError { Offline, SignedOut, OutcomeUnknown, Conflict(Value), NotFound, Refused(u16, Value), Local(io::Error) }`

Wire field names: copy them from the plan 2 tests' helpers (`register_with`, `begin_with`, `grant`, `refresh` in `drive_sync_access.rs`). Do not invent new ones.

- [ ] **Step 1: Write failing integration tests** in `drive_sync_client.rs`:
  - `sign_in_through_loopback_saves_refreshing_tokens`: the `open` callback drives the fixture's approve step with the user's cookie, then follows the redirect to the client's loopback URL. Assert `TokenStore::Memory` holds `aether_sync_`/`aether_sync_refresh_` tokens.
  - `session_refreshes_when_near_expiry`: set `access_expires` to now + 10; `access()` returns a new token.
  - `invalid_refresh_signs_out_and_clears`.
  - `drive_context_names_the_user`.
- [ ] **Step 2: Run** `LC_ALL=en_US.UTF-8 python3 dev/rebuild/postgres_check.py --drive-sync-client-only`. Expected: FAIL.
- [ ] **Step 3: Implement.** Add deps `reqwest` (workspace, `rustls-tls-native-roots`), `tokio`, `sha2`, `base64`, `rand`/`getrandom` (as already in the lock), `url`, and `keyring` 3 with `apple-native` and `windows-native`. Keychain access is not exercised by tests; the report says so.
- [ ] **Step 4: Run** the same command. Expected: PASS. Then also run `--drive-sync-only` (the plan 2 suites stay green).
- [ ] **Step 5: Commit** with the message "Drive sync client: browser sign-in and refreshing device tokens".

### Task 5: Typed API client and change drain

**Files:**
- Create: `crates/drive-sync/src/api.rs`
- Modify: `crates/server/tests/native_documents/drive_sync_client.rs`

**Interfaces:**
- Consumes: `Session`, `SyncError`, `RemoteItem`, `State`.
- Produces: `pub struct Api { base: Url, session: Session, http: reqwest::Client }` with one method per route. The client defines its own serde mirrors (e.g. `api::Begin`); request fields are exactly the server structs: `uploads.rs` `Begin`/`Request`, `drive_create.rs` `Request`, `drive_edits.rs` `RenameRequest`, `native/drive.rs` `RecycleRequest`/`MoveRequest`, and `library_branches.rs` `BranchCreate`.
  - `context() -> (Roots)`
  - `drain(&mut State) -> Result<Drained, SyncError>`, with `pub struct Drained { pub reset: bool, pub gone: Vec<String> }`. It calls `changes {cursor, limit: 500}` until `has_more` is false and applies `items`/`removed` to `state.remote` (`removed` with reason `trashed` sets `trashed`; `gone` removes the item). On `reset:true` it starts a seen-set. When a resync completes, every held id that was neither seen nor `unavailable` is gone. It stores `cursor` after each page. A 400 on a cursor sets `cursor = None` and restarts once. A null cursor, or `last_full_resync` older than 24 h, starts a resync.
  - `download(id, revision: Option<u32>, to: &mut impl AsyncWrite) -> Result<String /*sha256*/, SyncError>` streams `GET /api/drive/download`.
  - `upload(op: &Pending, file: &Path, begin: Begin) -> Result<u32 /*revision*/, SyncError>` sends 1 MiB chunks and resumes from `upload_status` when `op.upload` is already set. A finish 404 on a branch upload gives `SyncError::NotFound` (meaning the branch is gone).
  - `create_folder`, `rename`, `move_to`, `trash`, `branch_create(id, app, from_revision, expected_revision, name) -> branch_id`.
  - Every POST maps 503 `outcome_unknown` to `OutcomeUnknown`, and a network error to `Offline`. The caller retries with the same op id.

- [ ] **Step 1: Write failing integration tests**:
  - `drain_resync_then_incremental`: create 3 files; drain gives 3 and `reset`; edit one; drain gives 1 and `!reset`.
  - `drain_completed_resync_marks_unseen_as_gone`: unshare a file between two resyncs.
  - `bad_cursor_resyncs_once`.
  - `download_hash_matches_item_sha256`: one native document and one Drive file. This pins whether `item.sha256` is the byte hash for each kind. If native fails, the planner's `AdoptBase`/`unknown_base` paths must download and compare for native kinds. Record the result in the report and in `reconcile.rs` as a `ponytail:` comment.
  - `upload_resumes_from_status`: begin, send 1 of 3 chunks, then call `upload` again with the same `Pending`; the result is one revision.
  - `outcome_unknown_is_retried_with_same_operation`: a `branch_create` retry with the same op id gives the same branch.
- [ ] **Step 2: Run** `--drive-sync-client-only`. Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** the same command. Expected: PASS.
- [ ] **Step 5: Commit** with the message "Drive sync client: typed API and change drain".

### Task 6: Executor

**Files:**
- Create: `crates/drive-sync/src/apply.rs`, `crates/drive-sync/src/notice.rs`
- Modify: `crates/server/tests/native_documents/drive_sync_client.rs`

**Interfaces:**
- Consumes: `Action`, `Api`, `State`, `save`.
- Produces:
  - `pub async fn apply(api: &Api, root: &Path, state: &mut State, actions: Vec<Action>, roots: &Roots) -> Result<Applied, SyncError>`, with `pub struct Applied { pub done: usize, pub waiting: usize, pub notices: Vec<Notice> }`.
  - For each action: push a `Pending` with a fresh `operation_id` (UUID-shaped random hex), `save` the state, perform the action, update `entries`, drop the pending entry and `save` again. On startup, leftover `pending` actions are replayed first with their own ids.
  - `Offline` stops the pass and keeps the pending entry. `SignedOut` stops the pass. `Conflict` on a fast-forward (Main moved since the plan) skips this action, so the next pass re-plans it as a branch.
  - `pub fn write_atomic(path: &Path, expect: Option<&str>, src: &Path) -> io::Result<bool>`: rename a fully written temp file from the same directory over `path` only if the current file's hash equals `expect` (`None` means it must be missing); return `false` when it changed. On Windows, a rename refused because the file is open returns `false`, and the action waits.
  - `pub fn notify(root: &Path, notice: &Notice)` appends JSON to `notices.jsonl` and, on macOS, runs `osascript -e 'display notification …'` with the text escaped. Windows toasts wait for plan 5's installer (they need an AppUserModelID); the report says so.

Ruling recorded here: large files (up to 512 MiB) do not fit `aether-local-files` (64 MiB, whole-file in memory), so the executor streams to a temp file and uses `write_atomic`. Native documents could use `LocalDocument`, but one path is simpler.

- [ ] **Step 1: Write failing integration tests**, each a scenario against the fixture, plus the Review Focus test:
  - `apply_downloads_new_remote_files`
  - `apply_fast_forwards_local_edit`
  - `apply_offline_branch_keeps_both`: branch exists with the local bytes, Main still has the online edit, and the local file now equals Main.
  - `apply_trashes_remote_on_local_delete`: the item is in Drive trash and restorable.
  - `apply_moves_local_file_to_os_trash_on_remote_trash`: on macOS, check `~/.Trash`, or skip with a printed reason when the OS trash is unavailable; never fake a pass.
  - `apply_read_only_copy`
  - `apply_renames_and_moves_both_ways`
  - `download_never_replaces_a_file_edited_during_the_download`
  - `pending_action_replays_with_its_operation_id`
- [ ] **Step 2: Run** `--drive-sync-client-only`. Expected: FAIL.
- [ ] **Step 3: Implement.** Add the `trash` crate for the OS trash.
- [ ] **Step 4: Run** the same command. Expected: PASS.
- [ ] **Step 5: Commit** with the message "Drive sync client: executor".

### Task 7: Engine, watcher, status and CLI

**Files:**
- Create: `crates/drive-sync/src/engine.rs`
- Modify: `crates/drive-sync/src/main.rs`, `crates/server/tests/native_documents/drive_sync_client.rs`

**Interfaces:**
- Consumes: everything above.
- Produces:
  - `pub struct Engine` with `pub fn new(config: EngineConfig) -> Self` and `pub async fn sync_once(&mut self) -> Result<Status, SyncError>`. One pass: load the state, replay pending actions, scan, `drain`, `layout`, `plan`, `apply`, then write `status.json`.
  - `pub async fn run(self, shutdown: impl Future)`: `sync_once` on start, then again on a debounced `notify` folder event (2 s quiet), a stream `changed` event, the 60 s poll when the stream is down, or the 24 h resync. While offline it backs off 1, 2, 4 … 60 s.
  - `pub struct EngineConfig { pub server: Url, pub root: PathBuf, pub tokens: TokenStore, pub device: String }`
  - `pub enum Status { UpToDate, Syncing(usize), Offline(usize), NeedsAttention(String) }`, written as `{"state":"up_to_date"|"syncing"|"offline"|"attention","waiting":n,"detail":…,"at":unix}`.
  - Device name: `scutil --get ComputerName` on macOS, `%COMPUTERNAME%` on Windows, otherwise `"this computer"`. It is stored in state on first run.
  - CLI: `aether-drive-sync sign-in [--server URL] [--folder PATH]`, `run`, `status`, `sign-out`, and `exclude add|remove <relative folder>`. Exit code 0, with plain-text output.

- [ ] **Step 1: Write failing integration tests**:
  - `offline_edits_rejoin_on_reconnect`: sync; edit locally while the server edits another file; one `sync_once`; both are in place.
  - `two_laptops_main_unchanged`: two engines with separate roots and devices for one user edit the same file. The first fast-forwards Main and the second gets a branch.
  - `two_laptops_and_main_all_changed`: two branches; Main is the online edit.
  - `dropped_upload_resumes_without_a_duplicate_revision`: a 6 MiB file; `tokio::time::timeout` cuts `sync_once` mid-upload; a new `Engine` on the same root finishes it; history shows one new revision.
  - `corrupt_state_rescans_without_loss`
  - `revoked_device_stops_and_keeps_files`: revoke through the cookie route; `sync_once` gives `NeedsAttention`, the files are untouched, and there is one "Sign in again" notice.
  - `stream_change_triggers_a_pass`: `run` with a short shutdown; a server edit appears locally within 5 s.
  - `cli_status_prints_status_json` (a unit test in `main.rs`).
- [ ] **Step 2: Run** `--drive-sync-client-only`. Expected: FAIL.
- [ ] **Step 3: Implement.** Add the `notify` crate (FSEvents/ReadDirectoryChangesW backends).
- [ ] **Step 4: Run** the same command plus `cargo test -p aether-drive-sync`. Expected: PASS.
- [ ] **Step 5: Commit** with the message "Drive sync client: engine, watcher, status and CLI".

### Task 8: Scale check and documentation

**Files:**
- Modify:
  - `crates/server/tests/native_documents/drive_sync_client.rs`
  - `dev/rebuild/postgres_check.py`: flag `--drive-sync-scale`, filter `drive_sync_client::scale_`. Exclude `scale_` tests from `--drive-sync-client-only` with `--skip`.
  - `dev/docs/roadmap/PDM_Versioning.md`: a new "Sync client" section with the folder layout, state files, reconcile rules as built, rulings and limits.
  - `TASKS.md` §4: a client entry stating what is verified and what is not, honestly.

**Interfaces:** none new.

- [ ] **Step 1: Write the test** `scale_initial_sync_of_10k_files`. Seed 10,000 small Drive files in 100 folders, using the fixture's API with up to 16 concurrent creates. Time the first `sync_once`. Then count server requests over 120 s idle with `run` following the stream. Expected: no requests other than the stream and at most two polls. The test prints both numbers; it asserts the idle bound and records the initial time without a threshold.
- [ ] **Step 2: Run** `--drive-sync-scale` in the background. Paste the printed numbers into the report and into `PDM_Versioning.md`.
- [ ] **Step 3: Write the docs.** Say what is not done yet: tray/menu bar, Finder sidebar, Windows toasts, installer and Windows testing (all plan 5), the Versions UI (plan 4), and that Keychain storage is checked by hand only.
- [ ] **Step 4: Run** `--drive-sync-client-only`, `--drive-sync-only`, `--uploads-only` and `--drive-history-only`. Expected: PASS.
- [ ] **Step 5: Commit** with the message "Drive sync client: scale check and documentation".
