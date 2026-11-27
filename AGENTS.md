## Aether Vector is retired — Jonathan, 2026-11-12

Aether Vector merged into Aether Sketch as its Vector workspace
(`/sketch/?workspace=vector`); the name stays "Aether Sketch". Vector is no longer
in `core/host/application-catalog.json`, the agent scopes, `projects.json` or the
installed frontends, and `/vector/` redirects to Sketch. Do not re-add it as an
app. Mentions of Vector as an app below are historical. `../Aether-Vector` and
the archived Vector artwork in `core/assets/branding/` stay as they are.

## Active network address — Jonathan, 2026-10-26

Studio now serves `https://aetherstudio.local:8780/` on the LAN with HTTPS and
Bonjour. Read `current-installation.json` for the current origin/configuration;
never replace it with a frozen localhost configuration during an app update.
The native binary, app releases and data authority are unchanged. Client trust
and hardware-test limits are in `dev/rebuild/COMPANY_NETWORK.md`.

## App source repositories — Jonathan, 2026-10-24

CAD, Map, Animation, Sketch, IO, Lab, Vector and UI each own their source in sibling
Aether-CAD, Aether-Map, Aether-Animation, Aether-Sketch, Aether-IO, Aether-Lab,
Aether-Vector and Aether-UI repositories. All develop on `alpha-0.1`. `core/ui` is a compatibility
symlink to Aether-UI, not a Studio-owned second copy; UI commits belong there.
Studio retains Drive, accounts, PDM, shared protocol/assets and runtime hosting.
Each app has a tracked aether-release.json and RELEASING.md. Studio runs immutable
selected app releases from its installation, never a mutable source checkout.
Use per-app alpha-0.1.N staging/activation; preserve other apps. Local commits only;
stable 0.1/master and remote publishing remain separate release steps.

## Active products and priorities — Jonathan, 2026-10-19

Actively developed: Aether Studio (server framework, PDM, Drive, accounts and
shared services), Aether CAD and Aether Map. Aether Animation, Sketch and IO are
**coming soon**: keep them building and laid out on current shared packages, but
do not invest in their features or treat them as release blockers. Vector stays
home-only. The current priority is completing the framework update and retiring
the legacy `Aether Studio` monorepo. App polish beyond CAD/Map waits.
Concepts for future apps without a repository live in `rnd/` here until they
are split out (Dynamics today). Device-side code belongs to the product that
drives it: the servo firmware is Aether Animation's; Map owns its Pi player.
Claude's ongoing lane is continued development of Studio itself: server
framework, PDM and Drive. The consolidated open-work list is `TASKS.md`.

## Releases never undo other agents' work — 2026-10-20

Several agents release to the same local install (localhost:8780). Every
promotion changes **only the app it is releasing** and carries every other app
over unchanged from the current marker (`current-installation.json`). Never
install a frozen frontend of another app (for example a `ui` gallery copy built
earlier); if your change truly needs another app rebuilt, rebuild it from current
source at stage time and record it in the ledger. Stage from the latest marker
immediately before promoting. (A CAD release on 2026-10-20 shipped a stale `ui`
and removed the app template until it was re-released.)

## Locked app shell — Jonathan, 2026-11-11 (supersedes the 2026-10-19 template)

Every Aether editor renders **`StandardAppShell`** from `@aether/ui` (alpha.285+)
and passes content only. A new app starts from Aether UI
`gallery/app-template/AppTemplateDemo.tsx` (`?demo=app-template`). Regions:
**Header** (document menu, command search, light/dark then the floating ↔ docked
switch); **Tool bar** (one glass ribbon at the top, workspace selector inside);
**Left side tray** (five icons at the bottom left: Comments, AI advisor, Version
control, Files, item-tree toggle) under the pinned tree; **Right side tray** (five
object tabs at the bottom right: Inspector, Properties, Materials and appearance,
Transform, Effects) under the inspector; **Center icon tray** (bottom centre: tools,
UI toggles, a pop-up of window commands) with the **environment stack** beside it
(view-cube switch, grid, fit, snapping); the **view cube** top right, collapsed to
its compass; **bottom editors** (timelines, tables) in a `BottomPanel`. Files lives
in the left Files panel (`FilesPanel` + shared `DriveBrowser`); documents never open
as bottom tabs. Do not re-compose `StudioAppFrame`/`StudioWorkspace` in an app;
change the standard in the shell. Aether UI WIDGETS.md "Locked-down app shell"
holds the detail.

## Standard application regions — Jonathan, 2026-10-16

The standard app layout is Header / Left / Center / Right / Footer. Header owns
app controls, workspace selection and user/share UI; Left owns document controls;
Center is the workspace; Right owns workspace/selection properties; Footer holds
workspace-adjacent content. Header and Footer always span full width. Header is
fixed height; Footer follows content within shared limits. Left/Right span the
full body between them. Optional top/bottom toolbars belong inside Center only.
Use shared `AppLayout`, `APP_LAYOUT_METRICS` and `core/ui/WIDGETS.md` for sizing,
padding, spans and overflow. Apps provide widgets inside the shared containers.

## Shared overlay containers — Jonathan, 2026-10-14

The Aether UI **Overlays** collection defines the shared container standards:
sidebars, toolbars, floating panels, editing popups, settings windows, dialogs and
popovers. Apps supply widgets, elements, data and actions inside those containers;
different content or tabs must not create a new frame or interaction design.
Reuse the shared implementation and approved variants. New container designs
require separate review and approval before app adoption; reference specimens do
not imply approval. Review contents independently under Elements/Widgets, then
compose them in Workspaces. See `core/ui/WIDGETS.md` for the ownership contract.

## Local native installation active — 2026-10-12

The qualified Rust host now owns `http://localhost:8780`, backed by private
PostgreSQL and content storage. Both legacy Python listeners (8780 and 8781) were
stopped after final captures; the original launch agent is disabled. The duplicate
account was merged under the original sign-in; the other user stays separate.
All 2 users, 31 files, 8 folders and 549 revisions are retained.
The old checkout and `.dev-data` are preserved migration sources, not writers.
Do not restart either legacy authority against those sources. After native writes,
recovery must preserve native data; no reverse migration to Python exists.

The private `~/Library/Application Support/Aether Studio Native/current-installation.json`
locates the active immutable executable/configuration. `dev_server.py` reports
that installation; it no longer starts Python. New web development still belongs
in these split repos. See `dev/rebuild/CUTOVER_STATUS.md` and `LOCAL_DEVELOPMENT.md`.
Desktop, physical hardware, company-network performance and the no-push release
gates remain separate. Earlier running-installation statements below are history.

## Local cutover direction — Jonathan, 2026-10-10

Continue the framework integration, then stop the old local server and start the
replacement once existing app/data compatibility and rollback are verified. This
authorizes that eventual local cutover, not an early replacement with incomplete
framework modules. Continue server-side web app development afterward. Desktop
variants reuse the web UI with local file/engine adapters; offline capability must
be verified rather than inferred from the wrapper. The no-push gate still applies.

## GitHub checkout handoff — 2026-10-10

Active development is now in `AetherStudio`. The existing app snapshot was
imported from `Temp Aether` into this GitHub-linked checkout. Jonathan then
authorized removal of Temp Aether and explicitly discarded its older Git histories
on 2026-10-10. Migration evidence is retained in `migration/import-verification-2026-10-10/`;
this checkout keeps its existing GitHub history and origin. No upload or running-installation cutover was performed.
Studio (server, Drive and shared packages) lives in `../AetherStudio`.
Earlier migration notes below describe historical folder names.

# Aether Studio contributor contract

## One repository per product — Jonathan, 2026-10-13

Each independent application owns its engine, document meaning, validated command
API, interactive UI, and product-specific MCP/CLI tools in its existing repository.
These are internal modules/packages, not separate CAD products or repositories.
Apply this ownership rule to CAD, Map, Animation, Sketch, IO and Vector. Browser,
desktop and headless execution are adapters for the same product; capability in
each environment must be qualified separately.

Studio owns PDM and Drive, accounts, permissions, centralized files, revisions,
releases and collaboration. Shared protocol/transport infrastructure may be reused;
product command catalogs and editing semantics stay in the owning app. UI and
agent access must converge on the same validated product operations. That coverage
is a development target, not a claim of completed agent or offline support.
Do not split engine/UI/MCP/PDM into additional repositories as part of this work.
See `dev/docs/roadmap/Aether_Architecture_Integration.md` for the agreed boundaries
and implementation gates. Existing FreeCAD and shared-package rules remain in force.

## Studio services and standalone apps — Jonathan, 2026-10-10

`AetherStudio` is the Aether Studio server repository, not a separate end-user
application. Server-dependent workspaces/services (Drive, accounts, permissions,
sharing, version history, collaboration, admin and job management) belong here
and ship with Studio. Drive's active frontend is `drive/`; its former sibling
repository was removed with Temp Aether after its source was verified in Studio.

Independently usable applications keep separate repositories: CAD, Map, IO,
Animation, Sketch, Lab and Vector. Lab (2026-11-22) is the first designed
standalone first: one build runs alone and on the Studio host, and the app
carries its own assets; its contract is `../Aether-Lab/AGENTS.md`. Their local operation must not require a Studio
account/server; collaboration and centralized storage are optional connections.
Shared UI and protocol packages remain reusable by offline applications without
a server dependency. This supersedes the earlier eight-repository split for Drive.

## Database and revision ownership — Jonathan, 2026-10-10

SQL databases, durable revision history, permissions, sharing and collaboration
belong to the full Aether Studio server installation. Standalone apps save ordinary
local document files and may retain editing undo/redo and crash recovery; they do
not ship a SQL database or the Studio revision-history service. This supersedes
standalone SQLite/history wording in the rebuild draft and earlier implementation
notes. `crates/store` is Studio-only. Its SQLite code is a developer reference
fixture behind `sqlite-reference`, excluded from the production/default build.

## First push gate — Jonathan, 2026-10-10

Complete and verify all framework updates before the first remote push. Keep
changes local until the remaining gates in `dev/rebuild/README.md` are satisfied.
Passing an incremental gate does not authorize publishing or installation cutover.

## Framework first — Jonathan, 2026-10-10

Complete the shared framework rebuild before returning to individual app
feature completion. This supersedes the parallel app-build-out sequencing in
the rebuild draft. Preserve existing applications, compatibility and data while
replacing infrastructure in verified slices. Map and CAD remain the first app
priorities when framework work is ready; no implicit deployment cutover.

## First full applications — Jonathan, 2026-10-09

Aether Map and Aether CAD are the first full Aether software releases. Prioritize
completing and verifying their end-to-end user workflows. Shared platform, UI,
agent and architecture work must support a concrete Map/CAD release need. Other
applications remain secondary; defer broad feature expansion unless it unblocks
these releases. This does not cancel another contributor's independently assigned
work. Existing product ownership and CAD engine boundaries remain in force.
See `dev/docs/roadmap/Aether_Architecture_Integration.md` for release gates.

This is the product's new local development home. The previous monorepo is
retained for historical reference and the currently running deployment. Make new
changes here; do not edit both copies. Local migration evidence and suite setup
are in `../AetherStudio/migration/` and `../AetherStudio/suite.py`.
Read `SOURCE_HISTORY.json` for preserved ancestry. The GitHub origin is configured; see SOURCE_HISTORY.json.

- This product owns its domain engine, document meaning, UI, and runtime adapters.
- Consume shared UI/artwork/session/sketch as versioned packages; do not import a
  sibling project's source or copy shared icon geometry.
- CAD's parked `@aether/core` belongs exclusively to CAD. New parametric features
  use the Aether engine (OpenCASCADE in-process); read `aether-engine/ATTRIBUTION.md` before changing it.
- Animation semantics belong to `aether_animation`, not the UI or renderer.
- Shared UI must not import a product engine or implement network transport.
- Keep original artwork and third-party attribution. Never overwrite branding/originals.
- Test changes in the owning project and record remaining limitations honestly.

Original architecture contracts are preserved in the original Aether Studio
checkout. Web frontends remain React/TypeScript. Native desktop packaging is
planned; this extraction does not add Tauri or replace engines with Rust.

**Runtime direction (Jonathan, 2026-10-10):** performance first. Engines and the
server move incrementally to Rust; the UI stays React/TypeScript in a Tauri shell.
Read `dev/docs/roadmap/Runtime_Language_Decision.md` and the plan in
`dev/docs/roadmap/Aether_Rebuild_Framework.md` before engine or server work.

## App-owned homes — 2026-10-28

Independent apps own their home, creation actions and destinations; Studio serves
the selected app release and supplies account/storage/PDM services. Shared home
layout/controller lives in `core/session/home` and uses Aether UI components.
Browser use installs nothing and never requests a local folder. Explicit Studio
clients are server-badged and labeled `(Studio)`; native offline apps remain a
separate distribution. See `dev/rebuild/app-owned-homes/README.md`.
