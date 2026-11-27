# Product services and shared library — 2026-10-09

The sibling projects remain local migration candidates. The original installation
is still active; this phase does not switch production data or publish repositories.

## Implemented

- Platform discovers operator-installed `aether.products` Python entry points.
  It owns accounts, entitlements, file access, revisions and generic storage.
  CAD, Map and Animation own their registered runtime adapters.
- CAD owns FreeCAD endpoints, CAD document settings and project operations in
  `service/aether_cad_service`. FreeCAD is still the default geometry engine.
- Map owns media/provisioning/cast routes, project export and the device table's
  migration and behavior in `service/aether_map_service`. Existing URLs, database
  columns, device credentials and show assignments are retained.
- Animation owns engine session dispatch and starter-workspace seeding. The
  platform no longer directly imports an Animation engine implementation.
- Studio and Drive use one hosted-library client and membership component from
  `@aether/session/library/*`. Studio no longer carries a second Drive app.
  Session alpha.5 ships compiled library JavaScript and declarations; both apps
  pin that local archive. UI/assets/sketch remain on alpha.4.
- Drive now opens one preview appropriate to the file type. Text editing,
  history, sharing, folders and recovery pass the browser regression.

## Verified

- Platform: 236 passed, 10 optional environment checks skipped.
- Animation plus CAD capability contract: 1,208 passed, 3 skipped.
- Studio: 10 tests; Drive: 4 tests; session: 6 tests and typecheck.
- Studio and Drive production builds; shared library declaration/JS build.
- Eight browser workflows against disposable host 9396: Drive text edit/history/
  recovery, organizations, streamed downloads, tables, folder sorting, CAD home
  navigation, Map file tabs/save/reopen and Map global sidebar.
- Platform starts with no product runtime available on its Python import path.
- Inventoried original application sources have no drift from extraction.

Success logs are in `verification/phase2/`. The earlier delivery inventory is
retained as the original snapshot; `phase2-changes.json` records this phase's delta.

## Remaining boundaries and acceptance

CAD's legacy workspace serializer/RPC still depends on Animation's package.
That compatibility dependency is explicit in CAD's Python manifest; replacing it
requires a format/protocol migration, not a second implementation. Host integration
tests remain in the platform and run with all product services installed.

These are source-installed service adapters. They are not standalone release
wheels: product assets, frontend builds and the FreeCAD engine are still located
in the configured project folders. No production database was migrated and no
real Raspberry Pi playback was tested. Native FreeCAD integration checks remain
environment-dependent. Frontend builds still report existing bundle-size warnings.

Next gates: audit shared UI feature ownership; reconcile history and approve the
source-of-truth switch; define desktop host/command boundaries using existing
commands; implement and test one thin desktop shell with local services; validate
browser, desktop and headless devices before signed releases or remote publishing.
Tauri, Rust engine work and WebGPU migration are not implemented by this phase.
