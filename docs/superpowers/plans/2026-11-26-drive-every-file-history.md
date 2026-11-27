# Drive: History and Branches for Every File — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Every Drive file (any type) gets revision history, named versions, restore, compare and branches on the Rust host, and native Aether documents stay native at any size up to 64 MiB.

**Architecture:** The store already keeps a revision per Drive upload (content is a `{"aether_drive_blob":digest,"size":n}` descriptor; chunks are never collected) and its branch/merge/restore commands are content-agnostic. The work is lifting the `app == "drive"` refusals in the library routes, giving Drive files a byte-free history projection (download links, blob digests), letting the verified chunked upload replace native documents and target a branch, and raising the store's native content cap.

**Tech Stack:** Rust (axum, tokio-postgres, `aether_store`), PostgreSQL acceptance tests run by `dev/rebuild/postgres_check.py`.

**Spec:** `docs/superpowers/specs/2026-11-26-drive-sync-folder-design.md` (goal 6, "Server: history for every file" row). This is plan 1 of 5; the sync API, `crates/drive-sync` client, Versions UI and installer are separate plans.

## Global Constraints

- Forged blob descriptors stay impossible: `download::validate_public_change` must still reject any `aether_drive_blob` content that does not come from the verified upload path, on Main **and** on branches.
- Native content cap: `aether_store::MAX_CONTENT_BYTES` = `64 * 1024 * 1024` (equal to `aether_local_files::MAX_DOCUMENT_BYTES`). `library::MAX_FILE_BYTES` (6 MiB, JSON create/save bodies) is unchanged: larger native files arrive only through `/api/drive/upload_*`.
- Permissions are unchanged: Viewer may list history, read revisions, compare and download any revision; Editor is required for restore, named versions, branch commands and uploads.
- `library` Save and Read for app `drive` stay refused (Drive content moves only through upload/download); library Rename for `drive` stays refused (Drive has its own rename).
- Schema changes are explicit migrations (`crates/server/src/documents/schema.rs`, "serving never upgrades a database"); this plan adds version 28.
- Existing `.aethercad` etc. already stored as app `drive` because they were over 6 MiB are **not** migrated; they keep working as Drive files.
- Local commits only (no push); commit only files this plan touches (`git commit -- <paths>`), the tree has other contributors' changes.
- Acceptance tests are `#[tokio::test] #[ignore = "disposable PostgreSQL runner"]` in `crates/server/tests/native_documents/`, using `Fixture`, `token(user)`, `f.library(user, action, json)`.

## Review Focus

1. **Forged descriptor on a branch** — a library `save` with `{"aether_drive_blob":…}` content targeting a Drive file's branch must be refused like on Main (Task 4 test `branch_save_cannot_forge_a_drive_descriptor`).
2. **Branch moved during an upload** — a branch upload whose `expected_revision` is stale at `upload_finish` returns 409 and adds no revision (Task 4 test `stale_branch_upload_conflicts_without_a_revision`).
3. **Restore really brings the old bytes back** — after restoring revision 1 of a Drive file, downloading the new head yields revision 1's bytes, and revision 2 is still downloadable (Task 3 test).
4. **Size edges** — a 7 MiB `.aethercad` upload stays app `cad`; a `.aethercad` of `MAX_CONTENT_BYTES + 1` is refused at `upload_begin` with 413; a 600 MiB anything is still refused by `MAX_UPLOAD` (Task 2 tests).
5. **Read-only share** — a Viewer can list history, compare and download old revisions of a Drive file but gets 403 on restore, version labels and branch commands (Task 3 test `viewer_reads_drive_history_but_cannot_change_it`).

---

### Task 1: Raise the store's native content cap to 64 MiB

**Files:**
- Modify: `crates/store/src/lib.rs:21`
- Test: `crates/store/src/tests.rs` (near line 347)

**Interfaces:**
- Produces: `aether_store::MAX_CONTENT_BYTES == 64 * 1024 * 1024`, used by Task 2.

- [ ] **Step 1: Write the failing test** in `crates/store/src/tests.rs`

```rust
#[test]
fn native_content_cap_matches_local_documents() {
    assert_eq!(MAX_CONTENT_BYTES, 64 * 1024 * 1024);
    assert!(decode(&STANDARD.encode(vec![0u8; MAX_CONTENT_BYTES])).is_ok());
    assert!(decode(&STANDARD.encode(vec![0u8; MAX_CONTENT_BYTES + 1])).is_err());
}
```

- [ ] **Step 2: Run it to see it fail** — `cargo test --locked -p aether-store native_content_cap_matches_local_documents` → FAIL (`left: 16777216`).
- [ ] **Step 3: Set** `pub const MAX_CONTENT_BYTES: usize = 64 * 1024 * 1024;` in `crates/store/src/lib.rs`. Run `grep -rn "16 \* 1024 \* 1024\|16777216" crates` and update any test/fixture that hard-codes the old cap.
- [ ] **Step 4: Run** `cargo test --locked -p aether-store` → PASS, then `python3 dev/rebuild/postgres_check.py --store-only` → PASS.
- [ ] **Step 5: Commit** — `git commit -m "Store: native content cap 64 MiB, matching local documents" -- crates/store/src/lib.rs crates/store/src/tests.rs` (plus any fixture you changed).

### Task 2: Native uploads stay native at any size

**Files:**
- Modify: `crates/server/src/documents/uploads.rs:58-76` (`native_app`), `upload_begin` (~line 130-150)
- Test: `crates/server/tests/native_documents/uploads.rs`

**Interfaces:**
- Consumes: `aether_store::MAX_CONTENT_BYTES` (Task 1).
- Produces: `fn native_app(name: &str) -> &'static str` (size parameter removed); `upload_begin` returns `Error::TooLarge` (HTTP 413) when the chosen app is not `"drive"` and `input.size > MAX_CONTENT_BYTES`.

- [ ] **Step 1: Write the failing tests** in `native_documents/uploads.rs`, reusing its `begin`/`chunk`/`ok`/`call` helpers (add a `begin_named(f, op, name, size)` variant):

```rust
#[tokio::test]
#[ignore = "disposable PostgreSQL runner"]
async fn large_native_upload_stays_native() {
    // 7 MiB .aethercad: over the old 6 MiB reclassification.
    // finish → entry["app"] == "cad"; library read {"app":"cad","id":…}
    // returns data_base64 that decodes to the uploaded bytes.
}
#[tokio::test]
#[ignore = "disposable PostgreSQL runner"]
async fn native_upload_over_the_content_cap_is_refused() {
    // upload_begin name "big.aethercad", size MAX_CONTENT_BYTES + 1 → status 413.
    // upload_begin name "big.bin" with the same size → 200 (Drive files go to 512 MiB).
}
```

- [ ] **Step 2: Run** `python3 dev/rebuild/postgres_check.py --uploads-only` → the two new tests FAIL (app is `"drive"`; 200 instead of 413).
- [ ] **Step 3: Implement** — drop the size branch from `native_app`; in `upload_begin`, after choosing `app`, `if app != "drive" && input.size > aether_store::MAX_CONTENT_BYTES as u64 { return Err(Error::TooLarge) }`. `upload_finish` already accumulates native bytes in memory (`// ponytail: whole native document buffered, ≤ 64 MiB; stream into the store if the cap rises`).
- [ ] **Step 4: Run** `python3 dev/rebuild/postgres_check.py --uploads-only` → all PASS (the 512 MiB release-build test included).
- [ ] **Step 5: Commit** — `git commit -m "Drive: native documents stay native above 6 MiB" -- crates/server/src/documents/uploads.rs crates/server/tests/native_documents/uploads.rs`

### Task 3: History, revisions, compare, named versions and restore for Drive files

**Files:**
- Modify: `crates/server/src/documents/library_history.rs:33`, `library_compare.rs:46` and its result building (~line 110), `library_versions.rs:238`, `library.rs:249`
- Create: `crates/server/tests/native_documents/drive_history.rs`
- Modify: `crates/server/tests/native_documents.rs` (add `#[path = "native_documents/drive_history.rs"] mod drive_history;`), `dev/rebuild/postgres_check.py` (add `--drive-history-only` → `targets = targets[-1:]; filters = ["drive_history::"]`, and to the usage string)

**Interfaces:**
- Produces (Drive responses, used by the Versions UI plan and the sync client plan):
  - `history` for app `drive`: the same rows as other apps (`revision`, `saved`, `event`, `note`, `branch`, `author`, parents).
  - `read_revision` for app `drive`: `{"id","name","revision","writable":false,"size":u64,"sha256":"<blob digest>","download":"/api/drive/download?id=<id>&revision=<n>"}` — **no** `data_base64`.
  - `compare` for app `drive`: existing keys `from,to,base,same_content,from_only,to_only` plus `"from_blob":{"sha256","size"}`, `"to_blob":{"sha256","size"}`; `content_diff` and `features` are `null`.
  - `restore` and the named-version actions (`version`, `version_update`, `version_delete`, `version_status`) behave as for native apps.
- Shared helper: `fn drive_blob(content: &[u8]) -> Result<(String, u64)>` in `download.rs`, parsing a descriptor (digest validated with `valid_digest`), used by history and compare.

- [ ] **Step 1: Write the failing tests** in `drive_history.rs` (upload helpers copied from `uploads.rs` or moved to a shared `mod` if both files need them):

```rust
#[tokio::test]
#[ignore = "disposable PostgreSQL runner"]
async fn drive_file_history_revisions_compare_versions_and_restore() {
    // upload "photo.png" v1 = b"one", replace (id + expected_revision 1) v2 = b"two".
    // history {"app":"drive","id"} → revisions [1,2].
    // read_revision 1 → no "data_base64"; sha256 == sha256(b"one"); size == 3;
    //   GET r["download"] → body b"one".
    // compare 1→2 → same_content false, from_blob.sha256 == sha256(b"one"),
    //   to_blob.sha256 == sha256(b"two"), features null.
    // library "version" {"app":"drive","id","operation_id","expected_revision":2,"name":"Before edit"} → 200;
    //   history shows the version name.
    // restore revision 1 (expected_revision 2) → revision 3;
    //   GET /api/drive/download?id=… → b"one"; revision 2 still downloads b"two".
}
#[tokio::test]
#[ignore = "disposable PostgreSQL runner"]
async fn viewer_reads_drive_history_but_cannot_change_it() {
    // share the file to bob as Viewer; bob: history, read_revision, compare,
    // download revision 1 → 200; restore, label, branch_create → 403.
}
#[tokio::test]
#[ignore = "disposable PostgreSQL runner"]
async fn library_save_and_read_stay_refused_for_drive_files() {
    // library save with data_base64 = base64(r#"{"aether_drive_blob":"<sha>","size":3}"#) → refused
    //   (status as today for Unsupported); library read {"app":"drive"} → refused.
}
```

- [ ] **Step 2: Run** `python3 dev/rebuild/postgres_check.py --drive-history-only` → FAIL (Unsupported on history).
- [ ] **Step 3: Implement**
  - `library_history.rs`: remove the refusal; in the `ReadRevision` branch, when `app == "drive"`, return the shape above via `drive_blob` instead of `data_base64`.
  - `library_compare.rs`: remove the refusal; when `app == "drive"`, add `from_blob`/`to_blob` and set `content_diff`/`features` to `null`; `same_content` compares the descriptors.
  - `library_versions.rs`: remove the refusal.
  - `library.rs:249`: refuse only when `app == "drive" && !matches!(input, Request::Restore { .. })`. Restore is a store `DocumentChange::Restore` (copies an existing descriptor), so no forged content can enter.
- [ ] **Step 4: Run** `--drive-history-only`, `--history-only`, `--versions-only`, `--restore-only`, `--downloads-only` → all PASS.
- [ ] **Step 5: Commit** — `git commit -m "Drive: history, compare, named versions and restore for every file" -- <the files above>`

### Task 4: Branches for Drive files and uploads onto a branch

**Files:**
- Create: `crates/server/src/documents/028-upload-branch.sql`
- Modify: `crates/server/src/documents/schema.rs` (V28: const, checksum, `1..=28`, upgrade step, final version 28)
- Modify: `crates/server/src/documents/mod.rs:124` (`ContentAuthority`), `mutate_target_authorized_in` (~line 302)
- Modify: `crates/server/src/documents/library_branches.rs:146`
- Modify: `crates/server/src/documents/uploads.rs` (`Begin`, `upload_begin` replacement branch, `upload_finish` replacement check and mutation)
- Test: `crates/server/tests/native_documents/drive_history.rs`

**Interfaces:**
- Consumes: Task 3's Drive history/compare shapes for assertions.
- Produces:
  - Migration 28: `ALTER TABLE aether_access.uploads ADD COLUMN branch TEXT;`
  - `Begin.branch: Option<String>` (`#[serde(default)]`, validated with `library::branch_target`); only allowed with `id` (replacement). `expected_revision` is checked against **that branch's** head (`store.branch_snapshot_in`), not Main.
  - Replacement accepts any document app the user can use (not only `drive`); `app` comes from the resource. Native replacement keeps the Task 2 cap.
  - `ContentAuthority::VerifiedBranchUpload(&'a str)`: like `Branch` (allowed changes Save/SaveNamed/Restore, routed to `store.mutate_branch_in`) but exempt from `validate_public_change`, like `VerifiedUpload`. `upload_finish` uses it when `branch` is set and not `"Main"`.
  - `library_branches`: Drive files get `branch_create`, `branch_rename`, `branch_delete`, `merge` (whole-content `resolution: "source" | "target"`) unchanged.

- [ ] **Step 1: Write the failing tests** in `drive_history.rs`:

```rust
#[tokio::test]
#[ignore = "disposable PostgreSQL runner"]
async fn drive_file_branches_upload_merge_and_conflict() {
    // upload "plan.pdf" v1 = b"base".
    // branch_create {"app":"drive","from_revision":1,"expected_revision":1,"name":"Jonathan offline 2026-11-26 laptop"} → branch id B.
    // upload_begin {id, expected_revision:1, branch:B} … finish with b"offline" → 200.
    // read_revision of B's head → sha256(b"offline"); Main download still b"base".
    // merge B → Main (expected_source_revision B head, expected_revision 1) → fast-forward;
    //   Main download == b"offline".
    // second branch C from Main; replace Main (b"main-edit") and C (b"c-edit");
    //   merge C → Main → 409 merge_conflict; merge with resolution "source" → Main == b"c-edit".
}
#[tokio::test]
#[ignore = "disposable PostgreSQL runner"]
async fn stale_branch_upload_conflicts_without_a_revision() {
    // two uploads begun on branch B at the same expected_revision; finish first → 200,
    // finish second → 409; history of B has exactly one new revision.
    // upload begun on B, then branch_delete B, finish → refused, no revision.
}
#[tokio::test]
#[ignore = "disposable PostgreSQL runner"]
async fn native_document_replaced_on_a_branch_by_upload() {
    // create "part.aethercad" (app cad) via upload; branch_create; upload replacement with branch
    // → branch head bytes equal upload; app stays "cad"; Main unchanged.
}
#[tokio::test]
#[ignore = "disposable PostgreSQL runner"]
async fn branch_save_cannot_forge_a_drive_descriptor() {
    // library save {"app":"drive","branch":B,"data_base64":base64(descriptor of another file's digest)} → refused;
    // B head unchanged.
}
```

- [ ] **Step 2: Run** `python3 dev/rebuild/postgres_check.py --drive-history-only` → new tests FAIL (Unsupported on `branch_create`; `branch` unknown field).
- [ ] **Step 3: Write migration 28** and wire it in `schema.rs` exactly like V27 (const, checksum include, accepted range `1..=28`, upgrade step setting `version=28`, final check `!= 28`). Run `python3 dev/rebuild/postgres_check.py --documents-only` far enough to see schema tests (or the schema-upgrade test file) PASS.
- [ ] **Step 4: Implement** `ContentAuthority::VerifiedBranchUpload`, `Begin.branch`, the replacement changes and the `library_branches.rs` refusal removal as described in Interfaces.
- [ ] **Step 5: Run** `--drive-history-only`, `--library-branches-only`, `--branches-only`, `--uploads-only` → all PASS.
- [ ] **Step 6: Commit** — `git commit -m "Drive: branches for every file; uploads can replace native documents and target a branch" -- <the files above>`

### Task 5: Full qualification and record

**Files:**
- Modify: `TASKS.md` (§3 PDM / §4 Drive: note history and branches for every file landed; host release with schema 28 pending), `dev/docs/roadmap/PDM_Versioning.md` (one paragraph: Drive files share the revision/branch model; merge is whole-content)

- [ ] **Step 1: Run** `cargo test --locked --workspace` → PASS.
- [ ] **Step 2: Run** `python3 dev/rebuild/postgres_check.py` (full, in the background; long) → PASS. Report any failure verbatim; do not mark the plan done on a red run.
- [ ] **Step 3: Update** TASKS.md and PDM_Versioning.md as above.
- [ ] **Step 4: Commit** — `git commit -m "Record Drive every-file history and branches" -- TASKS.md dev/docs/roadmap/PDM_Versioning.md`
- [ ] **Step 5: Host release** is a separate step through the normal host release process (schema 28 needs the explicit upgrade, host startup ~10 min); do not restart the live host from this plan.
