# Aether Drive sync folder — design

2026-11-26. Owner: Studio (Drive/PDM lane). Status: design, awaiting Jonathan's approval.

## Intent

Jonathan wants to keep working on Studio documents away from the Mac Studio,
including with no connection at all, and have every edit rejoin Studio cleanly
when he reconnects — "as good a PDM as Onshape and Fusion 360, git-like like
VS Code", and "a folder similar to OneDrive" where "any and all files are sync".

So: a folder on each laptop, **Aether Drive**, that mirrors the user's whole
Aether Drive (every file type, every app). Desktop apps (standalone Aether CAD
today, other apps later) open and save ordinary files in it, offline. When the
server is reachable again, changes flow both ways, and **no edit is ever
silently lost or overwritten**: a clash becomes a named branch in the file's
history, not a ".conflict" file nobody notices.

Remote access while online is already solved (Tailscale reaches the Mac Studio;
see the session notes in `dev/rebuild/COMPANY_NETWORK.md`). This design is for
being **disconnected**, and for having local copies at all.

## Goals

1. `~/Aether Drive/` (Windows: `%USERPROFILE%\Aether Drive\`) mirrors everything
   the user can see in Drive — My Drive, Shared with me, and each organization /
   workspace / team area, laid out as Drive shows them — all file types, full
   downloads. *(Claude's call from "any and all files"; a don't-sync list trims it.)*
2. Works offline indefinitely; edits made offline upload on reconnect.
3. Git-grade reconnect: each local file remembers the server revision it came
   from (its **base**). Upload is a fast-forward when the server still sits at
   the base; otherwise the local edit lands on a new branch named for the user,
   device and date, and the user is told.
4. Renames, moves, new files, new folders and deletions sync in both directions.
   Deletes go to Drive trash (recoverable), never permanent.
5. One sign-in through the browser, remembered securely; reconnect needs no action.
6. **Every Drive file has history and branches** (Jonathan, 2026-11-26: "A:
   every file"). Images, PDFs, STEP, spreadsheets — any type — get a revision
   history, can be branched, compared (metadata/bytes) and restored, and a
   clash on any file becomes a named branch. Native Aether documents stay native
   regardless of size: a `.aethercad` is never demoted to a plain Drive file at
   6 MiB.
7. Installs alongside standalone Aether CAD on Mac (Apple Silicon/Intel) and Windows.

## Non-goals (v1)

- Files on demand / Finder placeholders / File Provider extension (every file is
  downloaded; a per-folder "don't sync" list covers disk space).
- Live co-editing, presence or editing leases (TASKS §3 item 1, separate work).
- Automatic geometric merge of two CAD edit sets (engine work; the host refuses
  today and asks the user to choose a side).
- Browser offline mode for the hosted Studio pages.
- Syncing org-admin areas, other users' private files, or Drive trash itself.

## Anti-goals (a failure even if it "works")

- Any offline edit lost, or any server revision overwritten without a trace.
- A sync pass that permanently deletes server or local data.
- Standalone apps gaining a Studio dependency: the folder is ordinary files; apps
  never talk to the sync program.
- A local SQL database or revision service on the laptop (AGENTS.md "Database
  and revision ownership"): history stays on Studio; the client keeps only a
  small JSON state file.

## Constraints found in the code

- **Server already has the hard parts** (Rust host, `crates/store`):
  content-addressed revisions with `expected_revision` guards
  (`/api/v1/documents/mutate`), branches with a DAG and git-shaped merge
  (`crates/store/src/hosted_branches.rs`, exposed via
  `crates/server/src/documents/library_branches.rs` on `/api/library/{action}`):
  fast-forward when only one side moved, 409 `merge_conflict` (source and target
  heads, no base) when both did; resolving is a whole-content choice of a side,
  no three-way merge.
- **History and branches cover native Aether documents only.** Arbitrary
  uploads, and any upload over `MAX_FILE_BYTES` = 6 MiB (`documents/library.rs`)
  even if it is `.aethercad`, are stored as app `drive` files; branch, history,
  compare and read refuse app `drive` with `Unsupported`
  (`library_branches.rs:146`, `library_history.rs`, `library_compare.rs`). Native
  content is capped at 16 MiB in the store (`MAX_CONTENT_BYTES`). For Drive
  files the store's `content_sha256` hashes a `{"aether_drive_blob":digest}`
  descriptor, not the bytes: the client's base hash must be defined per kind.
- **Non-browser clients can't reach document routes yet.** `boundary.rs` rejects
  an `Authorization` header except for MCP, agent commands, service RPC and Map
  devices. OAuth authorization-code endpoints exist (`/oauth/register`,
  `/oauth/authorize`, `/oauth/token`) but issue only agent-connection grants: no
  refresh grant, at most 168 h lifetime (`identity/src/automation.rs`), and agent
  permission flags apply.
- **No whole-Drive change feed.** `/api/library/changes` is a per-document SSE
  invalidation stream; listing is per folder (`documents/list`, `browse`).
- **Upload size.** A resumable chunked upload already exists
  (`/api/drive/upload_begin|chunk|finish|status|cancel`, 1 MiB chunks, 512 MiB,
  sha256 check, replacement guarded by `expected_revision`), but replacement
  accepts only app `drive` files and has no branch target.
- **Prior art to replace, not port line by line:** `core/host/drive_sync.py`
  (Python, never ported to the Rust host): explicit folder, safe/portable path
  checks, conflicts kept as `.local-conflict-*` copies, remote revocation keeps
  the local copy, deletions via Drive trash, `.aether-drive-sync.json` state.
  Its path-safety rules (reserved Windows names, `..`, control characters,
  trailing dots/spaces) carry over unchanged.
- **Standalone CAD** (`Aether-CAD/desktop/`, Electron) already opens a chosen
  local folder and saves `.aethercad` files atomically with content-fingerprint
  guards — so it works on `~/Aether Drive/…` with no CAD change.
- Hundreds of live connections on the server (memory: server scale): the client
  must not poll the whole tree every few seconds.

## Approaches considered

### How offline works

1. **Sync folder, OneDrive-style (chosen by Jonathan).** A background program
   mirrors Drive to a local folder; apps edit plain files; reconnect
   fast-forwards or branches. Survives days offline, serves every app and the
   future Tauri shell, reuses server branches/merge.
2. Browser offline cache (service worker + IndexedDB queue in the hosted page).
   No install, but only already-open documents, storage the browser may evict,
   and the page may not load cold offline. Rejected for "keep working away".
3. Both layered. Deferred: 2 can be added later for Wi-Fi blips.

### What a clash on a non-Aether file does

- **A. Every file gets history and branches (chosen by Jonathan).** One rule for
  every file, Fusion-style versioning everywhere; costs server work (store, Drive
  routes) and a Versions UI for Drive files.
- B. Branches for Aether documents only; other files keep both copies side by
  side, OneDrive-style. Cheaper, but those files keep no history. Rejected.

## The design

### Parts

| Part | Where | What |
|---|---|---|
| Sync program `aether-drive-sync` | new crate `crates/drive-sync` in this repo (Rust, uses `aether-local-files` for atomic writes, `aether-protocol-core` types) | sign-in, watch folder, reconcile, upload/download, notifications |
| Server: client access | `boundary.rs` + `oauth.rs` | accept a Drive-scoped OAuth bearer token on the document, download, upload and branch routes the client needs, with the user's own permissions (agent parity) |
| Server: change cursor | `crates/store` + a new `/api/v1/documents/changes` | "everything visible to me that changed since cursor C" (ids, path, revision, sha256, trashed), paged; plus one account-level SSE "something changed" ping |
| Server: large upload | extend the existing chunked `/api/drive/upload_*` | replace native documents and target a branch, same `expected_revision` semantics |
| Server: sync credential | `crates/identity` | a per-device sync grant (below) |
| Server: history for every file | `crates/store`, `documents/library*.rs`, `uploads.rs` | lift the app-`drive` refusals on history, branches, compare, restore; Drive-file revisions are blob descriptors, so branching/restoring a Drive file moves the descriptor and keeps the blob; native documents above 6 MiB stay native (store content as blobs above an inline threshold instead of reclassifying, and raise the 16 MiB native cap to the 64 MiB `aether-local-files` limit or justify a lower one) |
| Studio UI: Versions for every file | Drive (`drive/`) and the shared Versions panel in `@aether/ui` | any file's history, its branches, compare (size/date/author, preview where Drive already previews), restore, and "keep this side" for offline branches |
| Installer | Mac pkg/dmg + Windows installer, bundled with standalone Aether CAD and also standalone | installs the program, a login item / startup entry, adds the folder to the Finder sidebar |

### Sign-in

First run opens the browser at Studio's `/oauth/authorize` (code + PKCE,
loopback redirect) and receives a **device sync grant** — new identity work,
*Claude's call*: it is the user acting, not an agent, so agent policy limits do
not apply, only the user's own permissions; it carries a refresh grant so a
laptop offline for weeks reconnects without action; each device is listed and
revocable in the user's account (admins can revoke too). Tokens go in macOS
Keychain / Windows Credential Manager, never in the folder or state file. Server address comes
from the user (default `https://aetherstudio.local:8780/`); it must trust the
Aether CA like a browser does. A revoked token stops syncing and notifies;
local files stay.

### Local state

`~/Aether Drive/.aether-drive-sync/state.json` (hidden, excluded from sync):
per synced item — Drive id, relative path, kind, **base revision**, base
sha256, size, local mtime at last sync, branch (normally Main), read-only flag;
plus the change cursor and device name. Written atomically; a corrupt state
file triggers a full re-scan that compares hashes, never a wipe.

### Reconcile rules (per file)

Local change = sha256 of the local bytes differs from the base's byte hash
(for Drive files, the blob digest, not the store's descriptor hash). Remote change = server revision
≠ base revision.

| Local | Remote | Action |
|---|---|---|
| same | same | nothing |
| same | changed | download head atomically; new base |
| changed | same | upload with `expected_revision = base` → next revision on its branch; new base |
| changed | changed, same content | adopt server revision as base |
| changed | changed | **offline branch**: create branch `"<user> offline <YYYY-MM-DD> <device>"` from the base revision, write the local content as its head; download Main's head into the file; notify "Your offline edit to Bracket.aethercad is on branch …; Main had changed. Compare and merge in Versions." |
| deleted | same | Drive trash |
| deleted | changed | don't trash; download head (someone else's edit wins over a delete) and notify |
| same | trashed / access removed | move local copy to the OS trash (recoverable); access removed keeps the copy in place with a notice, as drive_sync.py did |
| changed | trashed / access removed | keep local file, notify; never upload into trash |
| new local | — | create in the matching Drive folder |
| read-only shared file, changed locally | — | keep a copy `Name (my offline copy).ext` next to it, not uploaded; notify |

Renames and moves are matched by Drive id (remote) and by base sha256 + vanished
path (local). A file is uploaded only once it has been unchanged for ~2 s and is
not locked, so half-written saves never upload. Uploads and branch creation use
an operation id so a retry after a dropped connection is idempotent (the store
already keeps receipts for branch commands).

### Online / offline

The program watches the folder (FSEvents / ReadDirectoryChangesW) all the time
and records changes. When the server answers, it pulls the change cursor,
reconciles, then follows the account SSE ping (falling back to a slow poll,
e.g. 60 s). No connection = no errors, just a "paused, N changes waiting"
status. It works over the LAN or Tailscale identically.

### What the user sees

- Finder sidebar entry **Aether Drive**; menu-bar / tray icon with status
  (Up to date · Syncing N · Offline, N waiting · Needs attention), "Open folder",
  "Open in Studio", pause, sign out, and the don't-sync folder list.
- OS notifications only for things needing a decision (offline branch created,
  read-only copy, revoked access).
- In Studio, the branch shows in the file's Versions with the device and date.

### Testing (must exist before release)

Integration tests against a disposable native host (Postgres fixture), driving
the real client: every row of the reconcile table; rename/move both sides;
reconnect after a forced drop mid-upload (no duplicate revisions); two laptops
editing the same file offline (two branches, Main untouched); 10k-file Drive
initial sync time and steady-state server load; corrupt state file; Windows
path rules. Manual: install/uninstall on Mac ARM/Intel and Windows, CAD
offline edit → reconnect → Versions shows the result.

## Left to the builder

- Crate layout, HTTP client, file-watcher crate, notification crate.
- Exact cursor representation in the store (sequence column vs. revision log scan),
  as long as it is paged and scoped by permission.
- Large-upload mechanism (streamed body vs. chunks) and the threshold.
- Menu-bar/tray implementation (small native/Tauri window is fine).
- Retry/backoff numbers and the stable-file delay.

## Follow-ups (not this work)

- Presence/"has offline changes" badge in Studio (ties into editing leases).
- Files on demand (File Provider on Mac, Cloud Files API on Windows).
- Merge UI improvements once CAD can merge feature lists.
- Retire `core/host/drive_sync.py` once the Rust client ships.
