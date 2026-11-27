# Verification history

The latest phase passed its service, engine, library and eight browser checks.
The earlier Drive preview failure is fixed. See [PHASE2.md](PHASE2.md) and
`PHASE2.json` for current results and remaining gates.

## Initial extraction (retained historical record)

# Migration verification — 2026-10-09

Nine independent frontend builds pass using release 0.2.0-alpha.4 archives.
Map: 605 tests; Aether UI: 478 tests and type check; selected platform account,
file, sharing and history tests: 85; new project-manifest tests: 2; CAD migration
regressions: 11 passed, 1 native FreeCAD integration skipped; migration safety: 4.
Frontend package-boundary scan: zero relative crossings. No inventoried original
app source changed between extraction and verification.

Seven browser flows passed across runs 9392/9393: Map save/open/switch/close/reload,
Map navigation, Drive organizations, downloads, table controls, folder sorting,
and CAD home keyboard navigation. The carried-over Drive preview/edit/history
flow remains failing: nested preview/editor dialogs prevent the Edit text click.
Two stale selectors were corrected in the candidate tests; this remaining failure
requires investigation before cutover. Logs are retained in verification/.

The entire CAD and Animation test suites, hardware playback, native desktop shell,
production data migration, history filtering and remote publishing were not run.
These are candidates, not a certified production replacement.

Final-folder verification: clean Map install/build passed; the relocated platform
Python environment installed successfully; both Map file-tab save/reopen and
sidebar browser flows passed against the relocated server on isolated port 9394.
The final sibling-folder boundary scan also reports zero relative crossings.
