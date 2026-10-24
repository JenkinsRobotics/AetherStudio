# CAD r66 local release record

Installed 2026-10-24 after Jonathan's explicit one-time host/worker approval.
See `release-record.json` for the exact host hash and verification results.
The operator package bound is 32 MiB; the client limits remain 4/16/8 MiB.

`promote.py` stages only the gated CAD build and host, from Map r23/network r1.
It rejects a changed installation, preserves all other app trees and Map
player files, validates schemas/settings, and restores the prior executable,
configuration and launch agent on failure. It never migrates/restores PostgreSQL.
`database_checks.py` contains only read-only SQL helpers. `qualify-map.py` runs
`browser-check.mjs` against disposable PostgreSQL, never production credentials.
`preservation.py` checks live guest access, public Pi downloads and the CA without
writing production data. The protected archive's authenticated 200/body hash and
Map's library/editor/workspaces are checked in that disposable host.

Private build gates, source fingerprints and logs remain in
`.verification/cad-functional-audit-2026-10-23/`; the installed generation retains
its stage, qualification and deployment reports. Do not rerun this one-time
installer against a newer installation or weaken its parent/version/hash guards.

`host-package-limit.patch` captures the entire host production delta and its
boundary test. `LOCAL_DEVELOPMENT.patch` records the scoped installed-release
entry below the latest Map entries. Those original Studio files were already
untracked migration work; they remain intact rather than being bulk-committed.
This commit contains this release's own tooling and records only. No push.

The existing source/rendering/backend acceptance is documented in
`dev/docs/reality/CAD_Functional_Audit_2026-10-23.md`. New work on independent app
updates is separate from this immutable installed host.
