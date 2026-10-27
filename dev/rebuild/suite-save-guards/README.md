# Shared save safeguards, 2026-10-27

Map's existing guarded save/recovery contract now has shared session and Aether UI implementations used by CAD, Sketch, IO and Animation. Product serializers and server revision checks remain authoritative. No live documents are used for destructive testing.

## Behavior

- Each editor writes a separate persistent browser recovery slot before attempting a save. Closing a tab no longer loses its only recovery copy.
- Fresh account/access checks gate recovery, saving, copies and retries. After sign-in expires, the editor retains changes and offers sign-in in another tab, verified retry and download.
- A clean old tab is also refused when the server advances. Advancing just its revision would let unchanged old geometry overwrite the newer file on its next edit.
- Recovery never chooses a winner by timestamp. Cross-tab drafts are explicit choices opened in a separate tab. Existing edits and other writers' changed backup slots are retained.
- A lost save reply is confirmed against accepted content before retry; it does not blindly create another revision. Later pending edits are not cleared by an earlier response.
- Explicit Save and document navigation cannot report success while the queue remains dirty. Unconfirmed changes retain the unload warning even when a browser backup exists.
- Animation downloads the full engine DTO as an `.animation-recovery.json` without any server request. Document controls / Restore recovery file validates it with the product engine before adopting it. This is a recovery transport, not another `.anima` serializer.

## Scope and ownership

The active document editors are Map, CAD, Sketch, IO and Animation. Map alpha-0.1.14 already carries the same safeguards and is regression tested as installed; concurrent Map player development is excluded from this release. Vector is currently home-only, with no editable document/save path. Drive's existing file operations retain their server revision and idempotency checks; this change does not replace Drive's explicit text-preview editor or its manual save flow.

`@aether/session` owns transport, recovery and revision verification. `@aether/ui` owns the presentation-only DocumentSaveGuard; its App header bars gallery includes all warning/recovery states. Products retain document format and engine semantics.

Studio's pre-existing migration sources `core/session/autosave.ts`, `useHostedDocument.ts` and `package.json` were untracked before this task. `source-changes.patch` records only these edits; the new focused controller/panel/tests are committed directly. Package 192 is derived from the exact previous package 191, replacing only the listed session modules and export metadata; all other archive members are verified unchanged.

## Packages

- session 0.2.0-alpha.192: SHA-256 `1b3fb44f7485988a097e6f53dabd4716ac38039130474fb93193b70241914609`
- UI 0.2.0-alpha.241: SHA-256 `e8b1ad3a9c21f40723903ffd803e7decd9a6fcbc758c8c6381277546267cb04a`

Archives are retained in the standard SHA-256 package cache. Product manifests and package locks pin these bytes; installed dependency trees are compared to the archives before build/release.

## Qualification

Private evidence: `.verification/suite-save-guards-2026-10-27/`. Browser qualification runs against a disposable PostgreSQL/content clone and synthetic account session, using the installed native host and product engine adapters. Live document heads are not mutated. All 22 browser workflows pass. The browser performs real circuit, layer, extrusion and mate edits, tests save/reopen, expired-session refusal/resume, closed-tab recovery, stale-tab refusal and recovery downloads. Map additionally checks the reported surface move between canvases and lost acknowledgements.

- Shared session: 114 tests across 13 files; final focused recovery/hook suite 22/22; TypeScript passes.
- UI: 955/962 tests passed in the initial heavily concurrent run; all four timeout-affected files passed on isolated rerun (39/39). TypeScript, package and gallery builds pass.
- CAD: 329 app suites passed initially; all four affected host/navigation/shell suites passed after fixes (36/36). Engine 1,189 tests pass; headless kernel and saved sketch-region qualification pass. All 319 native release tests pass. The earlier run lost runner.pyz during a concurrent rebuild; the final complete run used stable packaged outputs.
- IO: 3 tests; Sketch: 17 tests; Animation: 6 tests including offline recovery transport. Production builds pass.

## Release

Frontend-only immutable per-app updates; preserve current host, LAN/TLS config, database, other apps, workers and player downloads. Local source commits only; no remote push. Installed and verified: UI alpha-0.1.19, CAD alpha-0.1.35, IO alpha-0.1.8, Sketch and Animation alpha-0.1.6. Map alpha-0.1.14 stays installed. All frontend file hashes match the qualified builds. Document heads, host/LAN/TLS configuration, other apps, workers and downloads are unchanged. See release.json for checks and versions.

## Limits

Browser backups are bounded by available local storage. Storage failure is visible and retains the unload warning/download action; it is not reported as a Studio save. Deleted browser data or a different device cannot supply a local recovery copy. Concurrent edits are never merged automatically. Animation still requires its engine to validate/restore a downloaded recovery file.
