# PDM: commits, branches, and the path to simultaneous editing

Direction (Jonathan, 2026-09-10): Onshape/Git-grade product data management is
critical. Continuous saving replaces the manual save button; **commits** are
explicit, named, annotated checkpoints; designs can **branch**; simultaneous
editing arrives on top of this model, not instead of it.

## The model (host `core/host/history.py` + `library.py`)

Already Git-like at the storage layer: content-addressed SHA-256 blobs
(`library_blobs`), an immutable per-document revision log
(`library_history`), named checkpoints (`library_versions`), and optimistic
`expected_revision` guards on every mutation.

- **Autosave revision** — every continuous save records a revision (the
  Git "working history"). Cheap: blobs dedupe by hash.
- **Commit** — an annotated marker on a revision: name + message + author
  (`library_versions.message`). The CAD Save action becomes Commit.
- **Branch** — a named lineage in `library_branches` with a moving
  `head_revision`; revisions carry `branch` and `parent_revision`, forming a
  DAG. `Main` is implicit (head = the library row's revision). v1 supports
  create/list/read/edit for standalone documents; project-package branching
  follows once the `.aether` workspace contract lands.
- **Merge** — shipped 2026-10-02 at the host, git-shaped: a merge is always a
  new revision on the target with two parents (`parent_revision`,
  `merge_parent_revision`), never a moved pointer, so it is an event in the
  log on every branch. When the source descends from the target's head the
  host fast-forwards the content; when both sides moved it refuses with a 409
  carrying `detail` — the base, both heads and the feature-level diff — and the
  caller resolves by choosing a side, exactly as git does for a file it cannot
  merge line by line. A *geometric* three-way merge, reconciling two feature
  lists against their base, is the engine's job and still waits on it.
- **Compare** — shipped 2026-10-02: the base, the revisions unique to each
  side, whether the blobs match, and for native parts the features added,
  removed and changed by id. Read-only, so any reader of the file may call it.
- **Branch rename and delete, version rename/describe and delete** — shipped
  2026-10-02. Delete refuses a branch whose head is not reachable from Main
  unless `force`, as git does. Main cannot be renamed or deleted.
- **One revision counter per file.** Main used to bump its own while branch
  saves took MAX+1 across the file, so a Main save after a branch save
  collided; every bump now asks history for the next free number.
- **Restore is branch-aware.** It advances the branch being viewed. Before
  2026-10-02 it rewrote Main regardless of the branch in the URL.

## Simultaneous editing path

1. (shipped) Optimistic revisions — no silent overwrites, 409 on stale saves.
2. (next) Advisory editing leases — presence: "Jonathan is editing".
3. Branch-per-editor sessions: concurrent editors autosave to private
   lineages and commit/merge explicitly — safe multi-user without live merge.
4. Live co-editing: engine-mediated operation streaming with feature-level
   merge (Onshape-grade; a roadmap program gated on the engine contract).

## Client behavior

- Continuous saving: the existing `markHostedDirty` hook debounces into a
  background save; failures surface loudly, success is quiet. The tray
  status shows save state.
- Commit: flushes pending autosave, then prompts for name + message and
  records the annotated version. Ribbon "Save Part" is relabeled Commit.

## Drive files

Drive files share the same revision and branch model as native documents:
history, compare, named versions, restore and branches work for every file, and an
upload can replace a native document or target a branch. Merge is a whole-content
choice (`resolution: "source" | "target"`); there is no three-way merge. Inline
Drive files report the sha256 of their raw bytes. Requires schema 28.

## Sync API (Drive devices)

A desktop sync client reaches Drive with a per-device grant, not a browser session.
Requires identity schema 6 and documents schemas 28-29.

- **Grant.** OAuth authorization code + PKCE with `resource={origin}/drive`
  (`scope` absent, empty or `drive`). The client registers one OAuth client per
  sign-in with its loopback port (`grant_types: ["authorization_code","refresh_token"]`;
  redirects match exactly). A `/drive` request is refused (400) unless its
  redirect is `http://127.0.0.1`, `http://[::1]` or `http://localhost`: a
  refreshing grant never goes to a remote https endpoint (`/mcp` still accepts
  https). The consent screen warns that the client supplied its own name.
  Access token `aether_sync_` + 64 hex, valid 3600 s. Refresh token
  `aether_sync_refresh_` + 64 hex, valid 180 days; it rotates on every use. The
  token just rotated out stays good for one more rotation within 60 s, so a lost
  refresh response does not strand the device; that use replaces the token the
  lost response carried, and any further replay is `invalid_grant`. At most 32
  devices per user; devices whose refresh token has expired do not count and are
  listed `active:false`. The owner or an admin can revoke a device (its sent-set
  and resync position go with it); revoking a user's sessions or resetting their
  password also revokes their devices.
- **Routes the device token may call** (nothing else; cookie + bearer is 401):
  `POST /api/drive/{context,list,details,read,open,create,rename,move,trash,restore,upload_begin,upload_status,upload_chunk,upload_finish,upload_cancel,changes}`,
  `POST /api/library/{read,history,compare,read_revision,branch_create}`,
  `POST /api/v1/documents/{read,history}`, `GET /api/drive/download`,
  `GET /api/drive/changes/stream`. Sharing, links, administration and device
  management are cookie-only.
- **Change log.** Per-tenant, gap-free `seq` written by deferred constraint
  triggers (documents schema 29), so the seq counter is taken at commit, after
  content IO and after the store's `event_cursors` row. It records main-head
  moves, resource changes (the whole subtree on a folder move, trash or restore),
  per-user access resets on sharing, membership and link visits, resets for a
  link's visitors when the link is revoked or changed (creating a link resets no
  one), and `*` resets on teams, apps, workspaces and organizations.
- **`POST /api/drive/changes`** (device token only). Request `{cursor, limit}`,
  limit 1..=500. Response `{reset, items, removed:[{id, reason}], unavailable:[id], cursor, has_more}`.
  `reason` is `"trashed"` or `"gone"`. `unavailable` lists visible items the
  server cannot describe (deterministic content faults); any other error fails
  the call. Cursors are `c.<seq>` (incremental) and `r.<S>.<n>` (resync, S the
  seq the resync started at, n the page number). The resync scan position is
  held on the server per device, so the cursor carries no id. A resync page may
  be retried once (n == page-1). A null cursor starts a resync. `reset:true`
  marks the page that starts a resync (the client starts over from it); later
  `r.` pages are `reset:false`. The final sweep reports at most `limit` removals
  per call: while stale ids remain, the response is `has_more:true` with the
  next `r.<S>.<n>` cursor.
- **Change stream.** `GET /api/drive/changes/stream` sends `event: changed` at
  once on connect, then on drive signals, coalesced to at most one `changed` per
  2 s, and a `: ok` heartbeat every 25 s. Authority is checked on connect and at
  each heartbeat only, so a revoked device or expired token is dropped within
  25 s with `event: unavailable {"reconnect":true}` (token expiry is hourly:
  refresh, then reconnect); a database error ends it the same way. It shares the
  512-stream cap.
- **Client contract.** After each completed resync, treat held ids that were
  neither delivered in `items` nor listed in `unavailable` as gone. A 400 on any
  cursor means drop it and resync from a null cursor. Run a full resync at least
  daily: a lost response on a sweep or incremental page forgets that page's
  removals, and visibility lost with no row change (a link expiring, an admin
  demotion) is only seen by a resync. For an upload to a branch,
  `upload_begin` returns 409 for a missing branch but `upload_finish` returns
  404: treat a finish-404 as "branch gone", not "file gone".
