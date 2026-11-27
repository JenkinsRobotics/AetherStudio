# Local project structure complete — 2026-10-09

The eight sibling folders are now the development homes, each with local Git
history and an integration checkpoint. No remote is configured. The original
monorepo retains its complete history and working changes and still serves the
current deployment. Original inventoried product sources have no drift.

## Completed acceptance

- Each product owns its code, service adapters and independent dependency locks.
- Local package archives eliminate cross-project frontend source imports.
- Platform owns authentication, documents, sharing, session client and shared UI.
- Full setup/build from final folder paths succeeded; all nine frontend builds,
  UI package build and shared session library build pass.
- 4,378 tests passed, 21 optional checks skipped, including CAD browser engine743,
  CAD app863, native FreeCAD137, Animation1203, platform236, Map605, player46,
  UI478, shared sketch24, session6, Studio10, Sketch12, IO3, Drive4, CAD service5
  and boundary enforcement3.
- Eight browser workflows passed against the final builds: Drive previews/text
  editing/history/recovery, organizations, downloads, file controls and sorting,
  CAD home navigation, Map file tabs/save/reopen, and Map global navigation.
- Local development host starts with a separate database; real Studio and Map
  Vite API proxies were verified and stopped. Each app has a unique dev port.
- The boundary guard rejects deliberate static/dynamic cross-project imports.
- Shared UI ownership audit is in `core/ui/OWNERSHIP.md`. Engines/API semantics
  remain outside UI; gallery specimens are explicitly presentation examples.
- Original artwork, licenses and attributions are retained. Reference checkouts
  stay local and ignored rather than being published as application source.

## How to use it

Open `../Aether.code-workspace`, or any one app folder. Follow
`../LOCAL_DEVELOPMENT.md` for setup, verification, development ports and startup.
`projects.json` and `AETHER_PROJECTS_FILE` control local project locations.

Filtered current-branch history is preserved per repository. `SOURCE_HISTORY.json`
records its origin and path mapping; Drive keeps Studio ancestry. All other old
branches/tags remain available in the untouched original repository. Source files
that were uncommitted in the monorepo are included in the new integration commits.

## Separate release/product work

No production data/launch agent was changed, and no remote was published.
Desktop Tauri packaging, signed releases, a future Rust/WebGPU change, remaining
product features and physical Pi/hardware qualification are separate work.
CAD's explicit legacy Animation workspace-protocol dependency is retained rather
than duplicating document semantics. The local folder split is complete without
claiming those features are implemented.

Evidence: `verification/structure/` and `LOCAL_STRUCTURE_COMPLETE.json`. Earlier
PHASE2/VERIFICATION files retain the history of previous migration stages.
