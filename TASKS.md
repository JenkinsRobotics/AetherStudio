# Aether — consolidated task list

One list of open work across Studio and the app repositories (created 2026-10-19
from every briefing, mailbox, roadmap and release review). Each line links to the
document that holds the detail; update that document and tick or remove the line
here. Live file claims stay in the
[platform ledger](dev/briefings/2026-10-09-platform-integration.md); this file
does not replace it.

**Priority (Jonathan, 2026-10-19):** Studio framework, PDM and Drive first, then
CAD and Map. Animation, Sketch and IO are *coming soon*. Vector is retired as an
app (2026-11-12): it is Sketch's Vector workspace.
Claude's lane is continued development of Studio: server, PDM, Drive.

## 1. Repository and migration — now

- [x] App-owned homes deployed for CAD, Map, Animation, IO, Sketch and Vector
  (2026-10-28). Shared layout/storage adapters keep the homes consistent; Studio
  owns identity, centralized files and PDM. Hosted browser use neither installs
  clients nor requests a local folder. See [home ownership and runtime modes](dev/rebuild/app-owned-homes/README.md).
- [x] Seven existing macOS Studio clients now use the current HTTPS server,
  `(Studio)` labels and server badges. Server installation no longer installs
  application shortcuts automatically.
- [x] Eliminate repeated hashing of retained frontend bytes at startup. Verified
  the host with 106 retained releases and deployed it without changing selected
  apps or the database; live startup measured 169.13 seconds. Further reduction
  of package loading time remains a separate performance improvement.
- [ ] Finish the existing Safari CAD/Map client badge/address updates after
  restarting Codex to refresh macOS App Management permission. Retry was denied
  after permission was enabled; both bundles and their signatures are unchanged.
  Prepared updates and signing passed on disposable copies.
- [ ] Land `master` in all seven repositories — **only after the Alpha 0.1
  branch has cleared its pending tasks** (Jonathan, 2026-10-19). Then
  `codex/alpha-0.1` merges to `master` as the Alpha 0.1 release. Until then
  GitHub `master` stays the template and work continues toward Alpha 0.1.
- [x] Legacy monorepo history preserved locally, 2026-10-19:
  `Aether Local Archives/aether-studio-monorepo-2026-10-19.bundle` (all refs incl.
  34 unpushed commits, plus `refs/archive/working-tree-2026-10-19` with the
  uncommitted tree; verified by restore). Manifest/checksum in the README beside
  it. Nothing pushed.
- [x] Unique monorepo content rehomed (firmware → Aether-Animation, Dynamics →
  `rnd/`, its two status snapshots → `dev/docs/history/monorepo/`), 2026-10-19.
- [x] Stale monorepo servers stopped 2026-10-19 (engine bridges 8794/8795, old
  Python service 8791 + FreeCAD worker, static 8899/8901/5193, Vite 5179/5184/5199,
  headless Chrome 9222); native 8780 unaffected.
- [x] Legacy monorepo renamed to `~/GITHUB/Archived Aether Studio` (2026-10-19);
  the `AnimaStudio` symlink is intentionally broken. Files and git history kept.
- [x] Folder moved to `Aether Local Archives/Archived Aether Studio`; the disabled
  `studio.aether.host` plist moved out of `~/Library/LaunchAgents` to
  `Aether Local Archives/launch-agents/studio.aether.host.plist.disabled`
  (2026-10-19). The legacy monorepo is fully retired.
- [x] Repository guards ported to the split layout; monorepo-era checker removed (2026-10-19).
- [x] Studio verification restored: `suite.py check` and `dev/rebuild/check.py` pass except
  two CAD project-template tests (CAD owns; see STATUS 2026-10-19).
- [ ] Regenerate every `vendor-manifest.json` at the next release (all still list
  the Alpha assets, CAD's included).
- [ ] Close or check off stale coordination: ~35 unchecked July–October items in
  [codex.md](dev/briefings/codex.md), 4 in [claude.md](dev/briefings/claude.md),
  and the 2026-10-13 Claude showcase-reorganisation claim in the ledger.

## Alpha 0.1 server work — Claude, in order (Jonathan, 2026-10-20)

1. [x] Drive pagination (2026-10-20): server keyset pages (`paged`/`after`/`limit`,
   cursor = last returned entry, bounded batches) for every view; Drive client pages
   to completion and falls back on hosts without paging. Drive frontend live as
   `drive-paging-20261020-r1`; server side live with `host-upgrade-20261020-r1`.
2. [ ] Clean-machine install / update / backup / restore / rollback rehearsal.
   2026-10-20: rehearsed on a restored copy of live data: native backup (459 files),
   restore with the installed host, new host `migrate` 24→25 (idempotent), integrity
   unchanged (2 users, 33 documents, 613 revisions, 446 blobs, 6 uploads), launchd
   start + host and database crash/restart. Live upgrade done the same day (Jonathan
   approved): `host-upgrade-20261020-r1`, backup taken with the server stopped, access
   schema 24→25, 73 existing tables and all store counts unchanged, healthy. Drive
   paging, agent Drive commands and admin AI limits are now live server-side.
   Still open: a true clean-machine (fresh account/machine) install rehearsal.
3. [ ] Measured performance: hundreds of simulated users on the reference host;
   Drive 1k/10k-item folders.
   2026-10-20 first measurement on this machine (dev/rebuild/CAPACITY_RESULTS.md):
   admission refuses bursts above 20 document requests (429, no client retry); saves
   ~300 ms p95; Drive ~3.8 ms per entry (10k folder 35 s). Same day: configurable
   capacity (pool 16, 12 handlers, 128 queue), client 429 retry (session alpha.190),
   Drive reads overlapped: 0 failures at 100 simultaneous users, 0.45% at 200; Drive
   2.2× faster. Live as `host-capacity-20261020-r1`. Open: save cost, reference host.
4. [x] Blob garbage collection and organisation storage quotas (live 2026-10-23).
   Shipped by the Map session's aether-network-20261023-r1 (Jonathan chose to fold it in):
   backup, migrate 25→26, integrity unchanged, Studio home with the quota screen. Live GC
   report afterwards: 494/494 objects referenced, nothing to delete. Operator commands and
   limits are in dev/rebuild/NATIVE_INSTALLATION.md. Open: Map media and workspace files are not
   in quota usage; usage is recomputed per write when a quota is set.
5. [ ] PDM advisory editing leases and presence ("Jonathan is editing").
- [ ] Refresh the host's installed Map saved-file worker from Map's regenerated
   runtime/native-worker.json (map-visualizer r15 added map.show.clip.add and map.show.cue.add;
   until then they work only in the live editor). Do it with the next host release.
- [x] Map remote management (Map request, Jonathan 2026-10-29): player check-ins and
   the owner's command queue, access schema 27 (crates/server/MAP_DEVICES.md). Live
   2026-10-29 as map-remote-20261029-232446 (backup pre-map-remote-20261029T232453-stopped);
   the real Pi checks in. Owner commands not yet exercised on 8780 by a signed-in user.
   Map's Home already links Output device and Players.
- [ ] Only if Map adds several shows per document: a map_cast/map_devices show id (an
   access-schema migration). Not needed for one show per document (Map, 2026-10-22).
6. [ ] Agent Drive follow-ups (folders, restore from Recycle bin, sharing) and
   real AI-provider sign-in/inference qualification.
- [ ] Decide (Jonathan): Map's "Edit visuals" and "MIDI" buttons in the workspace
  pill row (demo/template show only the selector and display toggles).
- [ ] Decide (Jonathan): whether Map gets a right-side view-tools bar like CAD's
  (Map's view controls live in its canvas strip today).
- [ ] App template/gallery (Map session, 2026-10-21, Jonathan's standard): the file-footer
  aux toggle uses the folder icon (`parts-footer` in ModelStudioAppDemo leftTools is still
  mode-docked); document controls (hamburger) sit in the file footer's actions cluster,
  not the header. Align and re-release `ui` next time the gallery is touched.
  Also: Map retired the classic ribbon (Studio tool bar + command field; the
  `withClassicRibbon` default=false path is standard). `@aether/ui` alpha.202 (Map's pack,
  vendored, not in releases/) adds tool-bar density settings. core/ui has one failing test:
  OverlayContainers "standard floating window showcase" can't find "Select a sketch plane."
  after a FeatureWindow move. That is CAD's in-flight change, not Studio's.
  Jonathan: toolbar density on every toolbar. `@aether/ui` alpha.203 (in releases/) adds the
  right-click "Toolbar settings" to the classic WorkspaceRibbon too. Take 203 for the
  gallery/template and the other suite apps (Sketch, IO, Animation demos) next time.
  Since then alpha.205 (releases/): no double inset for inspectors in panel bodies (204);
  TreePanelSplit `collapsible`/`defaultCollapsed` (205). Take the latest release, not 203.
- [ ] Studio home (`studio/`) on UI 166 / session 183: move to current UI so it can take
  session 190 (busy retry) and the standard layout.
- [ ] Local commit of the 2026-10-19/20 work across sessions (nothing committed yet;
  no push until Alpha 0.1).

## 2. Studio framework — Claude

Order from [rebuild gates](dev/rebuild/README.md#remaining-framework-gates-in-order):

- [x] Studio command profile 2: typed compare / earlier-revision read / restore (2026-10-19).
- [x] Drive typed commands for agents (inspect/move/copy/recycle), profile 3 (2026-10-19).
- [x] Admin AI limits: disable agent commands or families organization-wide or
  per user; hidden from the catalog and refused at dispatch (2026-10-19).
- [ ] Agent Drive follow-ups: folders, restore from Recycle bin, sharing.
- [ ] Command contracts: typed results/errors, explicit units, read/preview/
  write/undo effects, capabilities, document/engine revisions; equivalence tests
  on old and new adapters ([agent coverage](dev/rebuild/AGENT_COVERAGE.md)).
- [ ] Storage: real S3, large assets, later schema migrations, legacy import;
  repeatable migrate/backup/restore/rollback on realistic workloads.
- [ ] Rust identity and host API: keep access/sharing/session/account tests;
  separate long jobs from interactive work.
- [ ] Live synchronization: durable events, bounded slow clients,
  reconnect/replay, product-defined conflicts.
- [ ] Ordinary local files: atomic recovery files, shared native/browser
  adapters, CLI/MCP on the same contracts; no local SQL/history service.
- [ ] Tauri shell reusing the React UI (offline must be verified, not inferred).
- [ ] Engine migrations and the Open CASCADE native/WASM spike.
- [ ] Full qualification: real multi-user load on the reference host, recovery
  drills, independently built packages, desktop distribution; complete the
  before/after migration comparison.
- [ ] Clean-machine install/update/backup/restore/rollback
  ([Map/CAD framework](dev/docs/reality/Map_CAD_Framework.md)).
- [ ] Company-network address and measured performance for hundreds of live
  connections ([company network](dev/rebuild/COMPANY_NETWORK.md)).
- [ ] Qualify real AI-provider sign-in and inference (Claude/Gemini/ChatGPT
  adapters are fixture-tested only; [cutover status](dev/rebuild/CUTOVER_STATUS.md)).

## 3. PDM — Claude

From [PDM versioning](dev/docs/roadmap/PDM_Versioning.md):

- [ ] Advisory editing leases / presence ("Jonathan is editing").
- [ ] Branch-per-editor sessions with explicit commit/merge.
- [ ] Live co-editing via engine-mediated operations.
- [ ] Geometric three-way merge (owning engine's job; host merge refuses today).
- [ ] Drive files share the revision/branch model: see the §4 Drive entry "History and branches for every Drive file".
- [ ] Project-package branching once the `.aether` workspace contract lands.
- [ ] Approvals: review/release workflows with audit history (README roadmap).
- [ ] Cross-application references, starting from one concrete Map/CAD workflow
  ([integration §3](dev/docs/roadmap/Aether_Architecture_Integration.md)).

## 4. Drive — Claude

Initial-release review 2026-10-19 (`dev/docs/reality/Drive_Release_Readiness_2026-10-19.md`):
- [x] Listing capacity cliff fixed (SQL structural filters + regression test).
- [x] Batch move/copy explicit outcomes, stable request IDs, retry-failed-only.
- [x] Built-frontend browser acceptance passes; harness updated for UI172 (2026-10-19).
- [x] Agents may move, copy and recycle Drive files (Jonathan, 2026-10-19).
- [ ] History and branches for every Drive file (history, compare, named versions, restore, whole-content merge; uploads can replace native documents and target a branch, schema 28 `aether_access.uploads.branch`). Server work done, not released. `postgres_check --documents-only` is red: branch 400 passed / 17 failed; base 15948bd in the same environment 383 passed / 24 failed; no failure appears only on this branch. The Drive history, uploads and branches suites pass. Still pending: a full harness run in a complete environment (FreeCAD, sibling repos, built frontends) and a host release with schema 28.
- [ ] Drive sync API for desktop clients (device grant with refresh rotation, the exact bearer route set, per-tenant change log, resumable `changes` feed, change stream, consent and device list in Studio; see [PDM Versioning, Sync API](dev/docs/roadmap/PDM_Versioning.md)). Server work done, not released. Final-review fixes: `/drive` grants need a loopback http redirect and accept `scope=drive`; the rotated-out refresh token works once more within 60 s; expired devices are off the 32 cap and listed inactive; change-log triggers are deferred so the seq counter is taken at commit; links reset only their visitors on revoke/change; `reset:true` only on the page that starts a resync; the final sweep pages at `limit` removals; the stream coalesces to one `changed` per 2 s and rechecks authority at the 25 s heartbeat. `postgres_check` flags `--drive-sync-only` (36 passed), `--uploads-only` (8 + 1), `--drive-listing-only` (12), `--change-stream-only` (7), `--drive-history-only` (10), `--library-branches-only` (14) and `--agent-access-only` (4) pass with 0 failed. Pending: the host release carrying identity schema 6 and documents schemas 28-29 (28 is merged but unreleased), and a browser-harness run of the consent and device-list UI (added, not run). The sync client itself is separate.
- [ ] Server pagination for search/shared/trash and very large folders.
- [ ] Split `DriveHome.tsx`; folder-upload batch recovery; 1k/10k measurements.

From [Aether Drive](dev/docs/roadmap/Aether_Drive.md):

- [ ] Simultaneous editing and presence for supported documents.
- [ ] Integrated desktop sync, offline, files on demand.
- [ ] Document-content search (today: name search).
- [ ] Workspace-wide point-in-time recovery.
- [ ] Blob garbage collection and organisation storage quotas.
- [ ] Header shows two search fields: shared `ApplicationHomeHeader` (studio design) always adds
  StudioDocumentBar's command search beside the home's search. Shared-UI fix requested
  from Codex 2026-10-19 (affects every studio-design home).
- [ ] Drive review/integration was deferred "circle back last" (claude.md IN, 2026-10-04).

## 5. Aether CAD — active (Codex leads)

- [ ] Release walkthroughs: author/edit/recompute/save/reopen/exchange per
  [FreeCAD parity acceptance](dev/docs/roadmap/FreeCAD_Parity_Acceptance.md).
- [ ] Broader agent feature creation and live editor selection/preview.
- [ ] Investigate the intermittent worker stall; verify STEP export
  ([CAD modeling review](dev/briefings/tasks/2026-09-12-cad-modeling-review.md)).
- [ ] Active Codex claims: ViewCube origin, spline mesh qualification, spline
  end tangents, fixed geometry (ledger).
- [ ] 3D workspace build-out: origin/planes, part transforms, ground/fix,
  connectors → mates, sub-assemblies ([brief](dev/briefings/tasks/3D_Workspace_Buildout.md)).
- [ ] Measured viewport/memory budgets for large models.

## 6. Aether Map — active

From the [Map release review](dev/docs/reality/Map_Release_Review_2026-10-12.md):

- [ ] P1 Restore trustworthy browser release acceptance; triage the 88 lint warnings.
- [ ] P1 Real Pi/projector acceptance: cold boot, provisioning, disconnected
  playback, reconnect, schedules, audio sync, update rollback, power loss.
- [ ] P1 Agent control beyond the eight registered tools.
- [ ] P1 Standalone/offline editor. The shared home now has an explicit local-folder
  adapter; complete offline editor/assets and native packaging qualification remain.
- [ ] P2 Split `src/App.tsx` (1,554 lines) and `SurfaceCanvas.tsx`.
- [ ] P2 Bundle/load profiling (1.49 MB main JS); add browser/player checks to CI.
- [ ] Shared parameter/effect architecture, automation lanes, MIDI/body coverage.
- [ ] Active Codex claim: offline export timing (ledger).

## 7. Shared UI

- [ ] Ribbon consolidation onto `WorkspaceRibbon` for Map, then CAD — waits for
  Jonathan's widget review ([brief](dev/briefings/tasks/Aether_UI_Consolidation.md)).
- [ ] Decide whether the other apps get CAD's disabled Notifications header icon.

## 8. Coming soon — keep building, no feature investment

- [ ] Animation: engine clip editing (timeline is read-only), Assets workspace
  import, Hardware/Show workspaces ([archived snapshot](dev/docs/history/monorepo/WHERE_WE_ARE.md)).
- [ ] IO: bottom Signals panel sits under the floating command/tool trays.
- [ ] Sketch: no open items beyond layout upkeep. Vector is its Vector workspace,
  not a separate app (retired 2026-11-12; `/vector/` redirects to `/sketch/?workspace=vector`).

## 9. R&D

- [ ] [Aether Dynamics](rnd/aether-dynamics/README.md) — concept only.
