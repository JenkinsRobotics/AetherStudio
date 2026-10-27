# Map save guards — 2026-10-27

A native-host/browser reproduction on an isolated database and object-store copy
confirmed that an expired sign-in stopped Map saves, left changes only in
sessionStorage, and continued blocking after sign-in. A new tab opened the older
server content. Existing expected-revision checks correctly reject stale writes;
they must remain in force.

The shared autosave extension keeps independent recovery backups per writer under
account/document/branch keys. Backups survive tab closure. A successful writer
clears only its own backup; consuming another backup removes it only if its exact
record is still unchanged. Storage failures remain visible and navigation warns
until the server confirms pending edits. This is browser recovery, not a server
revision or a substitute for backups of Studio.

Map checks the authenticated owner and freshly reads the server before resuming a
blocked save. A divergent newer server revision remains a conflict; it is never
adopted as the base of an older draft. Clean tabs refresh on focus or another tab's
save notification. A closed tab's draft requires an explicit recovery choice.
Conflicting drafts can be downloaded or saved as separate documents. Sign-in,
conflict and backup failures are visible outside the optional Files sidebar.

The package is derived from Map's exact session alpha.190 archive, replacing only
`autosave.ts`, adding `autosave-recovery.ts`, and updating the package export/version.
The local package/version and checksum are recorded with Map's dependency manifest.
`source-changes.patch` captures edits to the pre-existing, untracked session sources
without committing unrelated Studio migration work. New recovery code and tests
are ordinary source files in `core/session`.

Verification evidence (private, excluded from Git):
`.verification/map-save-reopen-2026-10-27/`. Database dumps, browser sessions and
user document bytes are never release artifacts. The actual demo is not edited by
the reproduction, qualification or app-release operations.

Qualification: all 1,213 Map tests passed, including 11 autosave-hook and two
save-guard UI tests. Shared-session tests cover independent writers, conditional
backup deletion, quota failure, sign-in recovery, stale revisions, newer edits
arriving during a save, and navigation warnings. The native-host browser fixture
passed six scenarios on a disposable production-data copy: the reported canvas
move/reopen, expired sign-in, recovery after closing the tab, stale duplicate-tab
rejection/download, separate-copy recovery, and a lost save acknowledgement.
The latter checks the raw accepted bytes before document normalization and must
not create a duplicate revision. Screenshots verify visible warning actions and
the recovery dialog. No production session is used in those tests.

The Map release uses a clean local clone of the qualified, locally committed
source and the checked build. Existing unrelated generated worker modifications
are preserved in the development checkout and excluded from the frontend-only
release. Studio's current worker, player downloads, other app releases, native
binary, LAN/TLS configuration and installation marker are preserved. No remote
push or original-demo write is part of this change.

Installed locally as Map `alpha-0.1.13`, source `00dafe85`, on 2026-10-27.
All 3,520 installed frontend files match the qualified build. HTTPS readiness,
sign-in boundaries, Map ping and player distribution checks passed. The demo's
head revision and content checksum are unchanged by the release. The source
and release checksums are in `release-record.json`.

Already-open tabs keep their previous JavaScript until reloaded. Preserve or
download any unsaved work before reloading. Existing same-tab recovery records
are compatible with the new release; vanished old tab-only drafts cannot be
reconstructed from revision history if they never reached Studio.
