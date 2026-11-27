## Company directory reconciliation — 2026-10-27

Installed `company-directory-20261027-r2` at `https://aetherstudio.local:8780`.
Drive is `bundled-e0f4f55494ac4aff`; UI is `alpha-0.1.17` / `76df3ca`. Other
selected editors, workers, network/TLS and PostgreSQL remain unchanged. Jenkins
Robotics is one company with Company files, Engineering, Video Production, Admin
and Imported shared files underneath it. Dev Admin retains its imported content
access only. All 35 documents, 8 folders, content revisions, file IDs, sharing and
history are preserved; 20 location events record the imported organization change.

Evidence: `.verification/company-directory-2026-10-27/`; operator and recovery
instructions: `dev/rebuild/company-directory/README.md`. Four native, 22 Studio,
20 Drive, 960 UI tests; 12 company browser flows, nine app sidebar comparisons,
86 native permission comparisons and live structural/content checks passed.
Refresh existing home-page tabs to load the new directory. No remote push.

**Studio LAN activation, 2026-10-26:** the native host now uses
`https://aetherstudio.local:8780/`, announced through Bonjour at the Mac's LAN
address. Always read the current installation marker and preserve its origin/TLS
configuration during updates. Apps, workers, database and native binary are
unchanged. See `dev/rebuild/COMPANY_NETWORK.md` for client certificates, Pi
connection details and verification limits. Earlier localhost-only notes are
history.

## Aether Map r23: nested scenes on surfaces — 2026-10-23

Map-only promotion `map-visualizer-20261023-r23` (Map session), staged from
`map-visualizer-20261023-r22`. It swaps the Map frontend and the player
downloads.
- **Behaviour:** a scene nested in another scene and applied to chosen
  surfaces now projects its whole picture onto each surface, like a generator
  (canvas → surface homography, clipped to the surface outline). On Entire
  scene it keeps its own assignments. The surface row now accepts nested
  scenes.
- **Limits:** only the outermost surface-hosting nest applies. A nested layer
  with its own outline is not intersected with the host's outline.
- **Gate:** 1,131 Map tests, the navigation and show browser specs, the frozen
  acceptance, and the full --frontend-browser suite (exit 0, `test result: ok`).
- **Install:** 3,520 files and `app.zip` byte-verified; server ready.

## Aether Map r22: Scene render view and placement handles — 2026-10-23

Map-only promotion `map-visualizer-20261023-r22` (Map session), staged from
`map-visualizer-20261023-r21`. It swaps the Map frontend and the player
downloads.
- **Render view:** a picker beside the editor switch shows the whole scene, or
  one surface straight-on (un-warped).
- **Handles:** in either view, the selected visual has on-canvas handles.
  Drag to move; drag a corner to resize about the centre (Shift keeps
  proportions). Handles write the same placement values as Transform.
- **Gate:** 1,130 Map tests, the navigation and show browser specs, the frozen
  acceptance, and the full --frontend-browser suite (exit 0, `test result: ok`).
- **Install:** 3,520 files and `app.zip` byte-verified; server ready.

## Aether Map r21: Scene tool bar and surface row — 2026-10-23

Map-only promotion `map-visualizer-20261023-r21` (Map session), staged from
`map-visualizer-20261023-r20`. It swaps the Map frontend and the player
downloads.
- **Tool bar:** Scene's Image/Video/Camera/Colour/Text/Drawing/Generator are
  ordinary tool bar commands (the same component as Mapping's).
- **Surface row:** Apply to surfaces is an independent panel above the tool
  bar, toggled from the view tools (Surface row).
- **Gate:** 1,129 Map tests, the navigation browser spec, the frozen
  acceptance, and the full --frontend-browser suite (exit 0, `test result: ok`).
- **Install:** 3,520 files and `app.zip` byte-verified; server ready.

## Aether Map r20: artboard tree and drawing feedback — 2026-10-23

Map-only promotion `map-visualizer-20261023-r20` (Map session), staged from
`map-visualizer-20261023-r19`. It swaps the Map frontend and the player
downloads; everything else is unchanged.
- **Sidebars:**
  - Mapping's sidebar is one artboard tree: canvases hold their layers, with
    Outputs below. Canvases leave the file row.
  - Tree headers show a name and "+"; the rest is right-click (one menu per
    row).
- **Drawing:**
  - Pen/drawing tools snap to vertices, canvas corners and the grid, with a
    marker.
  - The pen previews closing on its first node.
  - Pen-drawn placeholders edge their own outline (no white slivers).
- **Also:**
  - Show has the backdrop toggle.
  - The Scene tool row uses the standard tool markup.
  - Transports keep their time layout; clicking the end time edits the length.
- **Gate:** 1,129 Map tests, the show and navigation browser specs, the frozen
  acceptance, and the full --frontend-browser suite (exit 0, `test result: ok`).
- **Install:** 3,520 files and `app.zip` byte-verified; server ready.

## Aether Map r19: Scene workspace fixes — 2026-10-23

Map-only promotion `map-visualizer-20261023-r19` (Map session), staged from
`cad-aether-engine-20261020-r65`. It swaps the Map frontend and the player
downloads; everything else is unchanged.
- **What changed:**
  - The Scene render shows the backdrop, toggled from the aux bar.
  - The Scene tool row (Image, Video, Camera, Colour, Text, Drawing, Generator)
    sits above Apply to surfaces.
  - Scene visuals fill surfaces without distortion by default. Content
    placement is in Media controls. Mapping's own media keeps its stretch.
  - The media picker accepts several files, and the gallery gains "Add to project".
  - The Scene and Show transport end times are editable lengths.
- **Gate:**
  - 1,127 Map tests, the show and navigation browser specs, and the frozen
    acceptance passed.
  - The first --frontend-browser run **failed** at
    `frontend_live_changes.mjs:29`: "Remote milestone" did not appear within
    8 s after a remote version write (live-update timing).
  - The unchanged rerun passed (exit 0, `test result: ok`). The failed log is
    kept as `suite-run1-failed.log`. That check is timing-sensitive.
- **Install:** 3,520 files and `app.zip` byte-verified; server ready.

## Aether Map r18: players run show cues on their own — 2026-10-23

Map-only promotion `map-visualizer-20261023-r18` (Map session), staged from
`aether-network-20261023-r1`. It swaps the Map frontend and the Map player
downloads. The host binary, other apps and schema 26 are unchanged.
- **What changed:** the deployed renderer (`src/output.tsx`) previously ignored
  show cues, which only ran in the editor. It now advances the show clock through
  `advanceShow`, so timeline jumps with repeat counts, pause, stop and blackout
  run on an unattended Pi. GO cues never fire on a player (there is no operator).
- **Gate:** 1,124 Map tests, the show-to-real-player browser test, the frozen
  acceptance, and the full --frontend-browser suite (exit 0, `test result: ok`).
- **Install:** 3,520 frontend files and `app.zip` byte-verified; server ready.

Evidence: `.verification/map-visualizer-2026-10-23-r18/`.

## App source repositories established — 2026-10-24

CAD, Map, Animation, Sketch, IO, Vector and UI each own a local Git repository
on `alpha-0.1`. Sketch/IO/Vector's already-imported application sources are now
committed over their preserved starter history. UI moved intact into sibling
`Aether-UI`; `core/ui` is a compatibility symlink to the same source, with prior
history retained in Studio and an import inventory committed in UI. The six
existing product remotes are retained. UI is local only; no remote was created
and nothing was pushed.

Every app now has `aether-release.json`, `RELEASING.md` and exact dependency
archive hashes matching its actual package pins. Unpublished archives are
available in the local checksum cache; clean app checkouts restore those bytes
without another product's source. Studio's stage tool validates the owning Git
root, app ID, alpha branch and frontend/worker/player paths. Per-app release IDs
remain `alpha-0.1.N`; source commits do not activate a release.

The live `studio-alpha-0.1.1` installation is unchanged. All installed app files,
shared assets and adapter manifests were rechecked against the installed stage;
Map r23 and its Pi downloads are preserved. Map's three in-progress generated
worker files were neither changed nor included in our commits. Source/installed
path audit and release/dependency guard tests pass. Qualification details and
local source commits: `dev/rebuild/app-repositories/verification.json`.

Clean archived source builds pass for Sketch, IO, Vector and UI with exact
dependency restoration and offline npm installation. UI passes all 913 tests,
typecheck, library and gallery builds; Sketch passes 16 tests and IO passes 3.
Eight operator/dependency guards, thirteen release-suite tests and nine import
boundary tests pass; the actual twelve-root boundary audit is clean. The one
pre-existing UI portal assertion was corrected in UI commit 80d2fcc; no widget
behavior changed. No application was activated and the host was not restarted.

Workflow: `dev/rebuild/app-repositories/README.md`. Existing prototype limitations
remain; this establishes ownership and release inputs, not new product features.

## Aether CAD r66 installed — 2026-10-24

Generation `cad-aether-engine-20261020-r66` was freshly staged from
`map-visualizer-20261023-r23`, retaining the network-r1 host capabilities.
Jonathan approved this one release's matching CAD frontend/worker and the
operator-package limit change from 8 to 32 MiB. The stale r19-based stage was
archived; the installation-change guard was retained and tested.

- Host SHA-256: `cf73339a4ec95fe6840fac694587a8afa2cc462a544ac3f2d14d7e2dc876445f`.
- CAD: 3,517 frontend files; matching full-kernel worker and codec19. Exact sketch
  regions, face cut/add, depth edits and save/reopen are qualified in the CAD audit.
- Map r23: all 3,520 frontend files, six player distribution files and
  `AETHER_NATIVE_MAP_DOWNLOADS` are byte-for-byte unchanged. Other apps/workers
  and the existing certificates are preserved too.
- Live post-install checks: server ready, Map sign-in/access boundaries, Map
  distribution ping, five public Pi installer/player files and CA endpoint pass.
  Authenticated Map library/editor/Scene/Show/Mapping and the 47,510,918-byte
  protected `app.zip` also pass against the same production-profile host code and
  staged packages on a disposable database; no live fixture login or data writes.
- Schemas remain access 26, identity 5, store 3, settings 4. All 74 tables were
  unchanged across the stopped-host swap; portal settings and PostgreSQL process
  are unchanged. No migration, database rollback or system/security change.
- Client document/request/response bounds remain 4/16/8 MiB. HTTPS/local CA and
  the `0.0.0.0` binding option remain available; the existing HTTP origin is retained.
- Studio and CAD are on `alpha-0.1`. Jonathan is correcting Map's branch separately.
  Local commits only; nothing pushed. Release tooling/record: `dev/rebuild/cad-r66/`.

Independent app activation without a Studio restart is now requested development:
`dev/docs/roadmap/Independent_App_Updates.md`; it is not part of r66.

## Studio independent app updates — installed alpha-0.1.1, 2026-10-24

Studio `alpha-0.1.1` is installed as `studio-alpha-0.1.1` and ready.
Host SHA-256: `37f530ba22e4c933c2f6b9965e126d4875043cdab0948ed1ae96571f117d3378`.
Jonathan explicitly approved the one-time Studio host restart. The current
installation still matched the qualified r66 parent immediately before the swap;
the stale-installation guard was retained and exercised. Compatible app releases
can now be discovered and activated without restarting Studio or PostgreSQL.

Map's latest installed release remains `map-visualizer-20261023-r23`: all 3,520
frontend files, six player download files, its worker and
`AETHER_NATIVE_MAP_DOWNLOADS` are unchanged. Live Map ping, access boundaries,
five public Pi download responses, protected archive hash/auth boundary and the
local CA endpoint pass. All other apps, workers and shared assets are retained.
The update control socket is ready with eight bundled app versions and no app
activations (sequence 0). All 74 table projections matched across the stopped-host
swap; access/identity/store/settings remain 26/5/3/4. Portal/network settings and
certificates are unchanged; PostgreSQL was neither restarted nor migrated.
Release record: `dev/rebuild/app-updates/release-record.json`; private deployment
evidence: `.verification/app-updates-2026-10-24/installation-report.json`.

Each app reserves its own increasing `alpha-0.1.N` ID, built from its `alpha-0.1`
branch. Staging checks a clean, stable local source commit and immutable artifact
hashes. Activation compares the expected current version for that app, preserves
other app pointers, and records the exact effective worker/player pairing.
Existing editor URLs retain their frontend assets, including lazy imports;
in-flight workers retain their executable and shared concurrency bounds. Restore
never rewinds the version counter or the database. Stable `0.1` on `master` and
remote pushes remain separate approval gates.

Qualification: 69 host tests pass (one pre-existing optional Android artifact
check ignored); 22 Studio tests and its build; two staging tests; two real HTTP/
browser update tests; three existing frontend/auth regressions. The installed
CAD's seven mouse-driven sketch/region/extrude/cut/add/edit/reopen stages pass
under versioned URLs with zero errors. Installed Map r23 Scene/Show/Mapping and
Pi app.zip hash pass; actual Animation client regression passes. Every other
app/frontend/shared asset/worker/player manifest was verified again at installation.
Only the approved Studio host/frontend and app-update inbox configuration changed.

Workflow and limits: `dev/rebuild/app-updates/README.md`.
Agent CLI: `dev/rebuild/app_update.py`; use it for ordinary app releases after
this host enablement instead of rebuilding a full Studio generation. Local operator
inbox/discovery and compatible activation are implemented; signed remote feeds,
automatic activation and release garbage collection remain future work.

## Local-network host and access schema 26 — 2026-10-23

Host release `aether-network-20261023-r1` (Map session, Jonathan's approval),
staged from `cad-aether-engine-20261020-r64`. It prepares Studio to serve a
Raspberry Pi projector over the LAN; the network itself is **not** switched yet.
- **Host:** the admin portal's Server & network page gains "Local name &
  certificate". "Create local certificate" (POST `/api/admin/network/certificate`)
  creates or reuses a local CA and issues a cert for the host name in
  `AETHER_NATIVE_TLS_ROOT` (`BASE/tls`, 0700). GET `/api/network/ca.pem` is
  public so devices can trust it. A `.local` public URL is announced over Bonjour
  (`dns-sd -P`, or `avahi-publish` on Linux), so the Mac needs no rename.
- **Pi:** the Map player installers embed the CA (base64) when the origin is
  HTTPS and install it into the Pi's trust store. The Players panel shows a
  one-liner that pins the CA's SHA-256. Player downloads are rebuilt from current
  Map (the previous ones dated from Oct 14).
- **Also shipped:** the current Map frontend (r17 content plus `@aether/sketch`
  alpha.5), the Map native worker (show commands for agents), and the Studio
  session's migration 026 (storage quotas, finished and tested by that session;
  Jonathan approved the live 25→26 upgrade). The first promote refused at
  verify-store before any swap; the migrate step was then added.
- **Gate:** the full --frontend-browser suite (exit 0, `test result: ok`), the
  frozen Map acceptance, server lib tests (61), and 1,123 Map tests all passed.
- **Install:** backup taken (499 files), store integrity unchanged (34 documents,
  698 revisions, 486 blobs), all 74 existing tables unchanged, server ready,
  `/api/network/ca.pem` 200.
- **Rollback:** restore `backups/pre-aether-network-20261023T203240-stopped`; the
  previous host cannot open schema 26.
- **Promote scripts must now assert `26|{audit.access_checksum(26)}`.** After the
  portal switch to `https://aetherstudio.local:8443`, readiness checks must use
  that origin and trust `tls/aether-ca.pem`.

Evidence: `.verification/aether-network-2026-10-23/`.

## Aether Map r17: r16 re-gated, shared submenu clamp — 2026-10-23

Map-only promotion `map-visualizer-20261023-r17` (Map session), staged from
`cad-aether-engine-20261020-r57`.
- **Contents:** r16's features (several shows, show audio, cue loops and
  conditions, sequences), plus Map pinned to `@aether/ui` alpha.207.
- **alpha.207:** `Menu.tsx` clamps open submenus to the window. A submenu that
  would run past the bottom slides up, one past the right edge opens left, and
  only one taller than the window scrolls. This is the shared fix for the CAD
  "Cone" failure; CAD reordered its Create tools at da05597.
- **Gate:** 1,122 Map tests and the frozen acceptance passed, and the full
  --frontend-browser suite passed (exit 0, `test result: ok`, 272 s, including
  Map's agent-fixture section that r16's run skipped). This closes r16's
  incomplete gate.
- **Install:** 3,520 installed files byte-verified; server ready.

Evidence: `.verification/map-visualizer-2026-10-23-r17/`.

## Aether Map shows, audio, cue logic, sequences — 2026-10-23

Map-only promotion `map-visualizer-20261023-r16` (Map session), staged from
`cad-aether-engine-20261020-r56`. What's new:
- **Several shows per document:** `shows[]`, `activeShowID` and
  `playerShowID`. The r15 `showTimeline` migrates to "Show 1". The file row
  lists each show, and "+" creates one.
- **Show audio:** a soundtrack row on the show clock, played by the existing
  timeline audio engine in the editor and on players.
- **Cue loops and conditions:** `times` and MIDI `when`.
- **Sequences:** a clip can reference another show (`showID`), depth-limited.

**Gate (recorded honestly):**
- Map: 1,122 tests and the frozen acceptance (now with show audio and show
  settings) passed.
- The full --frontend-browser suite FAILED in CAD's step
  (`editor_agents_browser.mjs:89`, the "Cone" menuitem is outside the
  viewport). That step is not Map code.
- Map's browser flows before it passed. Map's own agent-fixture section after
  it did not run.
- The promotion ran despite the failed gate because of a command-chaining error
  in the Map session (a `;` after the check). It is reported to Jonathan; the
  suite will be rerun once CAD fixes the menu.

3,520 installed files byte-verified; server ready.
Evidence: `.verification/map-visualizer-2026-10-23-r16/`.

## Aether Map Show / Scene / Mapping (build steps 1–7) — 2026-10-22

Map-only promotion `map-visualizer-20261022-r15` (Map session), staged from
`cad-aether-engine-20261020-r48`; `@aether/ui` alpha.206 unchanged. Implements
`dev/docs/roadmap/Aether_Map_Document_Tabs.md` steps 1–7:
1. **Vocabulary.** Visualization → Scene workspace; scene → Canvas; timeline →
   Scene; visual → Layer; surface cues → surface keys. Labels and defaults
   only; stored field names are unchanged.
2. **Outputs in Mapping.** New Output is a Mapping tool; the Show stops owning
   outputs.
3. **One file row.** Lists the document's typed entries (Show, Canvas, Scene)
   after its file tab. Picking one opens its workspace. "+" opens the shared
   `NewDesignDialog` (Scene, Canvas, Map document).
4. **Show workspace.**
   - Every canvas renders live with a "Live · scene" badge and output routes.
   - Show transport with GO.
   - Show timeline in the footer: a track per canvas, draggable scene clips.
   - Cues and Players lists; Properties, Program and Export tabs.
   - New `showTimeline` model, normalized into every document and parsed and
     saved.
5. **Cues.** Timeline (playhead crossing), GO (in order) and MIDI CC triggers;
   actions are play, pause, stop, jump and blackout on/off.
6. **Scene reuse.** Surfaces get a `role` (defaulting to their name). A scene
   clip retargets its layers to the canvas by role, with per-clip overrides.
7. **Players and agents.**
   - Deployed outputs follow their canvas's show track and are dark between
     clips.
   - New `map.show.clip.add` / `map.show.cue.add` commands and a `show`
     inspect section. The catalog is regenerated into
     `service/aether_map_service/runtime/native-worker.json`.
   - With one show per document, `map_cast`/`map_devices` need no show id yet.

**Checks:** 1,117 Map tests, frozen acceptance (now including Show) and the
full --frontend-browser suite green; 3,520 installed files byte-verified;
server ready.

**Not done:**
- Map's own `e2e/show-workspace.spec.ts` was already stale. It is updated past
  pairing, routing, deploy and release paths, but still times out later
  (live-mirroring segment).
- The saved-file agent worker on the host was not re-installed, so the two new
  commands work in the live editor only until Studio updates the worker
  package.

Evidence: `.verification/map-visualizer-2026-10-22-r15/`.

## Aether Map Properties categories — 2026-10-22

Map-only promotion `map-visualizer-20261022-r14` (Map session), staged from
`map-visualizer-20261022-r13`, `@aether/ui` alpha.206 unchanged. Per Jonathan
("build out each Properties tab; nothing empty"): a selected visual's
Properties is plain categories — General (name, type, playback, layer order),
"<type> controls" (the asset's own values: speed, scale, text, media, presets)
and Surfaces (applied-to list; "Copy on each" vs "One across all"). The Color
tab is now Appearance (opacity, a generator's palette) and Transform edits the
visual's position/size/rotation plus Fit & crop — neither says "select a
layer" any more. Effects stays its own tab. Sub-pill tabs are gone; actions
moved to the ⋮ menu (Replace, Duplicate, Hide, Lock, Reset, Delete). Change
over time (keyframes, motion, timing) stays advanced-only. Card thumbnails
fill their frame. 1,114 Map tests, frozen acceptance (now checks every tab
has content for a selected visual) and the full --frontend-browser suite
green; 3,520 installed files byte-verified; ready.
Evidence: `.verification/map-visualizer-2026-10-22-r14/`.

## Aether Map assets list, timeline assets, surface strip tool bar — 2026-10-22

Map-only promotion `map-visualizer-20261022-r13` (Map session), staged from
`cad-aether-engine-20261020-r47`. Map pins `@aether/ui` alpha.206, which adds
`toolRow` to WorkspaceRibbon/StudioToolBar: workspace content shown under the
command field in place of the icon tool row (the command field still searches
every tool). Visualization's tool bar is now the command field over the
Apply-to-surfaces strip. Sidebar header "Assets & Layers"; the media list lists
every asset alike, nested timelines included, in both editors; the Visual
gallery's Advanced section gains a Timelines shelf (adds a nestable timeline
like any asset). 1,114 Map tests, frozen acceptance and the full
--frontend-browser suite green; 3,520 installed files byte-verified; ready.
Shared UI suite note: OverlayContainers' "Select a sketch plane." showcase
test fails in untouched gallery content (pre-existing, not from this change).
Evidence: `.verification/map-visualizer-2026-10-22-r13/`.

## Aether Map list sections, one Main timeline, shared Properties — 2026-10-22

Map-only promotion `map-visualizer-20261022-r12` (Map session), staged from
`cad-aether-engine-20261020-r42` (the first stage, taken from r41, was refused
by the marker guard after CAD's r42 landed, discarded and re-staged). Map pins
`@aether/ui` alpha.205: alpha.204 drops the Inspector's own padding inside a
studio panel body (the panel body is the one container); alpha.205 adds
`collapsible`/`defaultCollapsed` to TreePanelSplit (closed sections dock as
heading tabs, persisted per storageKey). Per Jonathan: Mapping's list is
Layers (active scene) / Scenes / Outputs and Visualization's is Media /
Scenes / Timelines, Scenes and Timelines collapsed by default; Visualization
picks scenes but can't create them, and can create timelines; the media list
is plain media rows only. New surfaces no longer get a per-surface timeline —
a new show is one scene and one Main timeline (saved surface timelines are
kept). The advanced Media Pool column is gone; one Properties (VisualInspector)
serves both editors, Adjust-first with source controls, motion/timing
advanced-only, Effects only as the sidebar tab. Visualization's center is the
full-space scene render with input side by side and a looping play bar (new
shows loop one minute). Harness change: the Map agent fixture
(`crates/server/tests/native_documents/agent_fixture.mjs`) places onto Main's
video track, and `dev/rebuild/editor_agents_browser.mjs` now asserts the new
surface has no own timeline. 1,113 Map tests, the shared TreePanelSplit tests,
frozen acceptance and the full --frontend-browser suite green; 3,520 installed
files byte-verified; server ready. Known gap: advanced lost the input pane's
canvas surface-composition editor (placement is Properties › Fit).
Evidence: `.verification/map-visualizer-2026-10-22-r12/`.

## Aether Map properties/effects on standard elements — 2026-10-22

Map-only promotion `map-visualizer-20261022-r11` (Map session; r10 was
withdrawn unpromoted). Visualization's right sidebar keeps every inspector
tab with Properties and Effects first. Properties uses the shipped standard
`.ps-properties` panel wrapper, a PanelHeading with a ⋮ menu and the standard
SegmentedControl for Shapes/Adjust/Fit/Effects (tests now query radios);
Map's custom overrides for the card, tabs and buttons were removed. The
Effects tab hosts VisualProperties' existing effects editor (new `only`
prop) instead of a bespoke list; the Media Pool's Effects tab is gone. The
Visual gallery gains an Advanced section: Test pattern, Tracker and "In
this show" (the show's pool, add or remove). Advanced "+" opens the gallery.
1,115 Map tests, frozen acceptance and the full --frontend-browser suite
green; 3,520 installed files byte-verified. Open for Jonathan: compact
four-pill tabs need a standard narrow-panel mode, and the reference's
thumbnail header card has no shared widget yet.
Evidence: `.verification/map-visualizer-2026-10-22-r11/`.

## Aether Map visualizer consolidation — 2026-10-22

Map-only promotion `map-visualizer-20261022-r9` (Map session), superseding
the unpromoted r5–r8 builds of 2026-10-21. Per Jonathan: simple and advanced
share the whole frame and differ only inside the center workspace. The
visualization sidebar follows the reference: "Surfaces & Layers" + add,
Comments-style Surfaces | Visuals tabs, a working-scene picker (replaces the
in-window scene dropdown), then the visual asset list tree (Surfaces tab) or
visual cards (Visuals tab) — the Clip index left Mapping, whose tree is now
Layers over Outputs. Visuals gain an optional `folder` (list grouping,
persisted by readVisual). The apply-to-surfaces tray sits in the toolbar
column above the tool bar in both editors; the input pane splits left of the
render from the view tools, which are now per workspace (mapping: grid,
X-ray, snap, backdrop, blackout; visualization: input, performance,
blackout). Removed as redundant: Edit mapping / Edit visuals (the workspace
dropdown), Agent tools (the aux agent hosts them), the simple "Visualize"
header, the Mapping List/Cards switch (online stock media moved into the
Visual gallery as "Online media"). Simple ⇄ Advanced sits in the workspace
pill beside MIDI; the timeline docks flush in the footer from the aux
toggle. 1,113 Map tests, frozen acceptance and the full --frontend-browser
suite green; 3,520 installed files byte-verified; schema/providers/workers
unchanged. Evidence: `.verification/map-visualizer-2026-10-22-r9/`.

## Aether Map: visualizer sidebar tabs and simple-editor standard frame — 2026-10-21

Map-only promotions `map-visualizer-20261021-r2`…`r4` (Map session), on
`@aether/ui` alpha.203 (adds right-click Toolbar settings to the classic
WorkspaceRibbon too, for the suite-wide density rollout Jonathan ordered;
CAD pins it at its r37). r2: the simple visuals editor rides the standard
frame (aux rail, footer dock). r3→r4, per Jonathan's annotations: the
visualization left panel has standard Surfaces | Visual layers tabs — the
Visual layers tab is the concept's card rail, and in simple it IS the simple
editor's rail, portaled out of the main window; the simple editor now
carries the full standard chrome (toolbar with Command search, right
sidebar whose Properties panel hosts the simple inspector via portal, right
view tools, left pinned sidebar via defaultOpenLeft); the advanced
visualization toolbar keeps the apply-to-surfaces tray while simple keeps
its own targets section; the input split is owned solely by the view tools'
Input button (inline heading toggle removed); the gallery gains "Ink mesh
gradient" and "Shader flow" curated presets. 1,113 Map tests, frozen
acceptance and the full --frontend-browser suite green per round; 3,520
installed files byte-verified. Evidence:
`.verification/map-visualizer-2026-10-21{,-r2,-r3,-r4}/`.

## Aether Map visualizer workspace and toolbar cleanup — 2026-10-21

Map-only promotion `map-visualizer-20261021-r1` (Map session), on `@aether/ui`
alpha.202 (packed from the shared tree at 201; 199–201 were CAD engine
rounds). Visualization follows the Prism pavilion reference on the standard
frame: the toolbar row hosts the apply-to-surfaces bar (Map's SurfacesStrip
with the visual-assignment wiring) above the slim Studio tool bar, and the
Layers panel gains a List ⇄ Cards toggle (cards reuse the media-pool
browser). The classic tab ribbon is retired in every workspace — one Studio
tool bar with the command field remains. alpha.202 adds right-click "Toolbar
settings" on the Studio bar with working density: compact packs the icons,
standard spreads the groups evenly, expanded captions each tool
(StudioToolBar + StudioAppFrame.css; WORKSPACE_RIBBON_DENSITIES re-sourced
from StudioToolBar to break an import cycle; classic path untouched). The
visual gallery gains the reference looks "Ink mesh gradient" (Mesh Gradient)
and "Shader flow" (Warp) as curated presets. Known shared-tree issue, not
from this session: core/ui OverlayContainers.test fails on FeatureWindow
showcase text after the Studio session's in-flight FeatureWindow work.
1,113 Map tests, frozen acceptance and the full --frontend-browser suite
green; 3,520 installed files byte-verified; schema/providers/workers
unchanged. Evidence: `.verification/map-visualizer-2026-10-21/`.

## Aether Map: functional grid, camera control, view toggles — 2026-10-21

Map-only promotion `map-grid-camera-20261021-r1` (Map session). The canvas
grid is now functional: drawn in scene space inside each artboard (the demo's
styling, 32px pitch, line weight counter-scaled to one screen pixel), it pans
and zooms with the artwork, toggles from the view tools, and dragging snaps
to it — geometry targets win over grid lines, grid snaps draw no guides
(snapVertex/snapBounds gained an optional grid, unit-tested). New view-tools
tray order per Jonathan: Grid, X-ray, Snap, Backdrop image (new toggle for
the scene's setup backdrop visibility), Input preview, Blackout. Zoom in/out
and Fit moved into the shared `StudioCameraControl` (CAD's collapsing cube)
at the canvas's top right; the canvas strip keeps only the live zoom readout.
X-ray lifted to app state; snapping preference now applies in every room.
1,113 Map tests, frozen acceptance and the full --frontend-browser suite
green; 3,520 installed files byte-verified; schema/providers/workers
unchanged. Evidence: `.verification/map-grid-camera-2026-10-21/`.

## Aether Map standard aux rail and single status row — 2026-10-20

Update (r3, 2026-10-21): `map-standard-rail-20261020-r3`, Jonathan's
consistency pass against CAD and the demos. Document controls (hamburger) is
back in the file footer's standard actions cluster — Map-only header
placement was wrong and is reverted. Map gains the right-sidebar view tools
(shell `sideBottom.right`, CAD's placement/styling): Fit canvas, zoom in/out
via the canvas's context commands, Input preview and Blackout. The canvas
grid adopts the Map Studio demo's approved raster (near-transparent slate
lines over a depth vignette). New cross-app standard from Jonathan: the
file-footer aux toggle uses the `folder` icon — CAD's Part list toggle is
changed in Aether-CAD's working tree (ships with CAD's next release); the
gallery demo's toggle still uses `mode-docked` (Studio session's lane).
Same gates green; 3,520 files byte-verified.
Evidence: `.verification/map-standard-rail-2026-10-20-r3/`.

Update (r2): `map-standard-rail-20261020-r2` restores the Mapped surfaces
widget's original content — Map's rendered `SurfacesStrip` with the selected
surface highlighted — per Jonathan's correction; the aux-toggle behavior from
r1 is unchanged. Same gates re-run and green; 3,520 files byte-verified.
Evidence: `.verification/map-standard-rail-2026-10-20-r2/`.

Map-only promotion `map-standard-rail-20261020-r1` (Map session), staged from
the live marker (`drive-retry-20261020-r1`, schema 25, capacity host binary
kept), after Jonathan's screenshot review of the previous release. Changes:
the aux toolbar now carries only the standard default toggles (Version
control, Comments, AI advisor, Media library) plus the footer widgets (Open
files, Mapped surfaces, and Timeline outside the Mapping workspace) — the
footer's own switcher rail is deleted, so one toggle pattern drives both the
aux sidebar and the footer, and toggling the active widget off closes the
footer. Tasks are merged into the comments review panel (no separate Action
items toggle); Create version / notes / reminders open from the version
panel's header and the ⌘K palette ("Open document notes", "Open reminders").
Document controls moved into the header utilities. `@aether/ui` alpha.198
makes the app's own status bar yield to the session chrome's injected
`.suite-status-row`, ending the doubled footer on hosted pages; `@aether/session`
alpha.190 (429 retry) adopted. Browser-harness steps updated for the new
entry points (`frontend_branches.mjs`, `frontend_browser.mjs`,
`frontend_live_changes.mjs`). 1,112 Map tests, frozen browser acceptance and
the full `--frontend-browser` suite pass (all seven branch results true);
3,520 installed files match the build; 74 tables, schema, providers and
workers unchanged. Evidence: `.verification/map-standard-rail-2026-10-20/`.

## Capacity: configurable admission, client retry, faster Drive listing — 2026-10-20

Jonathan's direction after the first capacity measurement. Host `host-capacity-20261020-r1`
(schema 25 unchanged; backup taken with the server stopped; 74 tables and store counts
unchanged): `configuration::Capacity::LOCAL` (pool 16, 12 document handlers, 128-request
queue, 5 s queue wait, 256 other requests), each overridable via `AETHER_NATIVE_*`; Drive
listing overlaps each entry's reads (ordered 16-wide window). `@aether/session`
0.2.0-alpha.190 resends a 429 up to four times with jittered backoff (a 429 never ran);
Drive released on it as `drive-retry-20261020-r1`. CAD has adopted 190; Map informed.
Measured (dev/rebuild/CAPACITY_RESULTS.md): 0 failures at 100 simultaneous users (63%
before), 0.45% at a 200-user burst (81% before); Drive 1k/10k folders 2.2 s/24 s
(2.2× faster). Saves remain the bottleneck (~1 s p95 when 100 save at once).
Verified: admission unit tests (new capacity test), 83 Drive native tests, 92 session
tests, 20 Drive tests, full built-frontend browser acceptance (fixed a share-list race in
the harness), rustfmt and clippy (rustfmt/clippy components re-added to the toolchain).

## Live server upgraded to the current host — 2026-10-20

Jonathan approved. Generation `host-upgrade-20261020-r1` (`.verification/host-upgrade-2026-10-20/
upgrade.py`): stopped the server job (PostgreSQL kept running), took a native backup
(459 files, `backups/pre-host-upgrade-20261020T151353-stopped`), ran the new host's
`migrate` (access schema 24→25: adds `agent_limits` only), verified all 73 existing
tables byte-identical and store counts unchanged (2 users, 33 documents, 613
revisions, 446 blobs, 6 uploads), switched the service to the new host and checked
health. Rehearsed first on a restored copy of the same data, including launchd
host/database crash-restart. Now live server-side: Drive paging, agent Drive
commands (profile 3), admin AI limits. Rollback means restoring that backup (the
previous host cannot open schema 25). Frontends, products and agents unchanged.

## Drive pagination — 2026-10-20

Folders, search, shared, favorites, recent and the recycle bin page through any size.
`drive/list` takes `paged: true`, `after` and `limit` (≤1000). Each page scans bounded
batches in id order and returns `next` = the last entry it returned, so a hidden row's
id is never exposed; a page that finds nothing visible keeps scanning up to a fixed
batch budget. Requests without `paged` keep the complete-or-fail behaviour. The Drive
client requests pages until `next` is null and falls back to one complete request
on a host without paging; Drive sorts the merged list itself.
Verified: 83 native Drive tests (new: a 2,049-item folder in three pages, and a
search over 2,049 rows the caller cannot see returns nothing and no cursor), 20 Drive
frontend tests, built-frontend browser acceptance (Map branch steps skipped with
AETHER_SKIP_MAP_BRANCHES=1, stale for Map's new panel; reported to the Map session).
Drive frontend released as `drive-paging-20261020-r1` (this also ships the 10-19
batch move/copy fixes; installed Drive was still the 10-17 build). The paging server
change is not live until the native host is re-installed (next task).

## Aether Map on the standard app design — 2026-10-20

Map-only promotion `map-standard-shell-20261020-r1` (Map session) replaces the
2026-10-17 Map frontend with the current Aether-Map build on `@aether/ui`
alpha.197: `ModelStudioHeader` (⌘K command palette wired to Map's real workspace
and document commands, `WorkspaceQuickControls` utilities, workspace pill),
alpha.197 frame (aux toolbar under the tree, aux sidebar full height at the far
left), `WorkspaceRibbon` compact tools with Command search and Undo/Redo/Frame
chips, and the flush footer widget dock (open files / mapped surfaces /
timeline). Staged from the live marker (`cad-aether-engine-20261020-r4`); every
other app carried over unchanged. 3,520 installed files match the frozen build
byte for byte; 1,112 Map tests, typecheck and the frozen browser check pass;
73 tables, schema, providers and workers unchanged; `/map/` keeps its sign-in
gate. Evidence: `.verification/map-standard-shell-2026-10-20/`. Open for
Jonathan: whether "Edit visuals" and "MIDI" stay in the workspace pill row, and
whether Map should add a view-tools bar under the right inspector (its view
controls currently live in the canvas strip).

## Standard Aether app template in Aether UI — 2026-10-19

Update 2026-10-20 (r6, UI alpha.197): Jonathan moved the aux toolbar out of the
far-left rail. It is now a floating bar under the left tree card (Model Studio
style), separate from the aux sidebar, which opens full height at the far left with
the footer beside it. Changed in shared StudioAppFrame.css and WorkspaceShell's
studio branch for every app (coordinated with the Map and CAD sessions). alpha.197
is in `releases/` and `Aether-CAD/vendor/`. Released UI-only `app-template-20261020-r6`.

Update 2026-10-20 (r5): template now uses Aether CAD's widgets: `WorkspaceRibbon`
compact tools (Studio tool bar with Command search, categories, Undo/Redo/Frame),
`WorkspaceSwitcher`, `StudioCameraControl`, CAD's view tools and
`standardWorkspacePanels` for Comments / AI advisor / Version control / Part list.
A CAD release (cad-solidcraft-20261020-r1) had shipped a stale `ui` copy and
removed the template; re-released as UI-only `app-template-20261020-r5`, CAD kept.
Open question for Jonathan: aux toolbar placement (shared frame draws a far-left rail).

Update 2026-10-20: re-released as `app-template-20261019-r2` with `@aether/ui`
alpha.194 (Map session): the aux rail now runs to the bottom and the footer starts
beside it. alpha.194 is in `releases/` (sha256 e6c0fb24…, identical to the Map
session's build). 910 UI tests, frozen browser check, installed bytes verified.
Then `app-template-20261020-r3` with alpha.195: the footer card aligns with the
tree card and right sidebar and the rail ends at the footer's bottom (within 2px);
card-style trays get the standard inset, flush docks (Map) are unchanged.

`?demo=app-template` (first among the launchable demos) shows the standard app
layout from Jonathan's diagram using only the shared Studio frame that Aether CAD
runs on (`StudioAppFrame`, `StudioDocumentBar`, `StudioWorkspace`, `WorkspaceFileBar`):
Header, far-left Aux toolbar rail with Aux sidebar, pinned Left tree, Center, Right
inspector and Footer tray, with a toggle that colours each region. A duplicate
layout component briefly added to `@aether/ui` was removed; the gallery Model
Studio demos keep a private `ModelStudioLayout` (`model-layout-*` classes)
whose geometry matches the previous demos pixel for pixel at 1440/1000/760.
Coordinated with the Map session (owner of shared `src/ModelStudio*` is now
Claude/Studio): `@aether/ui` 0.2.0-alpha.193 packed to `releases/`. Footer under
the rail is a known gap; alpha.194 (Map session) fixes it.
Verified: 910 UI tests, typecheck, build, frozen browser check (template plus the
four demos). Released UI-only as `app-template-20261019-r1` on 8780 (only `ui`
changed; data, schema, host and other apps unchanged). No commit or push.

## Sketch, Map and IO gallery demos use the Model Studio layout — 2026-10-19

Jonathan asked for the Aether UI demos of Sketch, Map and IO (`?demo=sketch-studio`,
`map-studio`, `io-studio`) to follow Aether CAD's Model Studio format. They now
share its regions: transparent full-width header (app wordmark and mark, document
name, workspace version, command search, pins), the workspace selector pill
(Sketch: Draw; Map: Mapping / Sequence; IO: Board layout), a resizable feature
panel, the slim inspector, the same left/right floating toolbars, the
Comments / AI chat / Version control sidebar and the bottom tray.
`ModelStudioHeader` takes `app`/`title`, `ModelPartsFooter` takes per-app wording,
`ModelPositionReadout` takes a 2-D position and unit; CAD's output is unchanged.
Verified: 908 UI tests (app-demo tests updated for the new layout plus a new
header/workspace/tray test), typecheck, gallery build, browser check of all three
(no console errors). No commit or push.
Released 2026-10-19 as UI-only generation `model-studio-apps-20261019-r1` on
localhost:8780 (3,545 files, only `ui` changed; 73 tables, schemas, host, workers and
every other app unchanged; health/ready pass). The installed bytes match the frozen
build that passed the browser check (`.verification/model-studio-apps-2026-10-19/`).
The signed-in walkthrough on 8780 needs a user session.

## Admins can limit what AI agents do — 2026-10-19

Jonathan's rule: agents get parity with the person; admins may restrict functions
organization-wide or per user. New documents migration 25
(`aether_access.agent_limits`, one row per tenant + user, `''` = organization)
stores disabled patterns: an exact command id (`drive.recycle`), a family
(`drive.*`) or `*`. A person's effective limits are organization ∪ their own;
per-user limits only add restrictions. Limits are read inside each call's
transaction, never cached: the catalog hides matching commands, and dispatch
refuses them with 403 — `authorize_delegation` covers document/drive/review/
product commands, `live_editor_command` covers `editor.*`, and queued editor
calls are cancelled like a revoked grant. Writes are admin-only
(`POST /api/admin/agent-limits {user?, disabled}`), take the exclusive structure
lock, validate patterns and user, and are audited (`agent_limits_changed`).
`/api/v1/admin/directory` returns `agent_limits` (rows plus the installed command
list); a person's own connection listing returns their effective `limits`.
UI (shared `Checkbox` in the existing `policy-list`/fieldset layout, no new
containers): Roles & permissions → AI agent limits (organization), Users → Manage
→ AI settings (per user; organization-disabled commands shown locked), and a note
on the person's Agent connections page.
Verified: pattern unit test; new integration test (catalog hiding and 403 for
exact, family and per-user limits across drive/editor/review; Bob unaffected;
admin-only, validation, audit; clearing restores access at once); automation
14/14 and full native documents suite 395/397 on disposable PostgreSQL (the 2
failures are the CAD-owned project tests already recorded); studio
`agent-limits.test.ts`, vitest 21/21, `tsc`, rustfmt, clippy. Schema-downgrade
tests (shared `access_before_branch_metadata` plus five direct ones) also drop
the new table. Harness note: on this Mac run `postgres_check.py` with
`LC_ALL=en_US.UTF-8`, or PostgreSQL refuses to start. UI not checked in a browser.
Not installed on 8780; no commit or push.

## Agents can move, copy and recycle Drive files — 2026-10-19

Jonathan: agents may do whatever the person can do, with that person's permissions;
admins will be able to limit functions organization-wide or per user (not built yet).
Studio command profile 3 (`@aether/protocol` 0.1.0-alpha.12) adds `drive.inspect`,
`drive.move`, `drive.copy` and `drive.recycle` for one saved document of a granted
app. They run through the ordinary Drive transactions after the grant check: owner
access to move or recycle, read access to copy, structure-revision guards, durable
operation-ID replay. `drive` is now a grantable app (uploaded files); the consent
screen labels it. Folders stay person-only; recycled files are restored by the
person from the Recycle bin.
Verified: protocol-core unit tests, regenerated TypeScript, protocol and core/files
tests, 13 automation integration tests (new Drive test covers inspect, move with
replay and stale refusal, copy, recycle, read-only and other-person refusals), Drive
82/82, full native suite 393/396 before the final fix (2 CAD template, CAD-owned),
gateway 8/8, rustfmt, clippy. Not installed on 8780; no commit or push.

## Drive initial-release review: both High findings fixed — 2026-10-19

Full record: `dev/docs/reality/Drive_Release_Readiness_2026-10-19.md`.
- **Listing capacity:** folder/root/recent/favorites filters now run in SQL, so the
  2,048-resource bound applies to the folder listed, not the whole organization.
  New regression test; 81/81 native Drive tests pass.
- **Batch move/copy:** stable per-item request IDs, every item attempted, failures
  listed, "Retry N failed" resends only failures (no duplicate copies), destination
  locked after start. `drive-batch.test.ts`; Drive 18 tests, typecheck, build.
- **Browser acceptance passes** end to end (`postgres_check.py --frontend-browser`):
  Map versions/branches/comments/tasks/reminders, agents, CAD, Plugins and every
  Drive flow. The harness was stale for UI172 (native prompts, moved version
  actions, new Comments/Tasks/Reminders/agent setup), not the apps; an earlier
  "Map regression" note was wrong and is withdrawn. Browser deadline now 480 s.
No installation, commit or push.

## Studio command profile 2: typed PDM commands for agents — 2026-10-19

Agents, MCP and the CLI can now compare revisions (`document.compare`), read an
earlier revision (`document.revision.read`, bounded 64 KiB preview, never writable)
and restore one (`document.restore`, guarded by the branch head, appends a
recoverable revision, replay-safe by operation ID, marked destructive for clients).
Profile 1's five commands are unchanged; the profile version is 2 and
`@aether/protocol` is 0.1.0-alpha.11 (core/files repinned).

Fixed while adding it: the native compare handler accepted browser sessions only,
so agents could never compare. It now uses the same delegation-aware entry as every
other library read, which also records agent audit entries.

Verified: protocol-core unit tests, regenerated TS + consumer type checks, 12
automation integration tests (new compare/read/restore/replay/stale/read-only test),
52 library tests, 4 agent-access, 48/50 products (2 CAD template, CAD-owned), 8 legacy
gateway, files 13 + browser acceptance and package check. A full gate rerun was
stopped externally (SIGTERM) during its database stage; the earlier full run passed
every stage. Drive move/copy/recycle commands need a structure-revision guard and an
agent grant decision for cross-app Drive access; not started. No install/commit/push.

## Studio verification restored on the split layout — 2026-10-19

`suite.py check` and the incremental framework gate (`dev/rebuild/check.py`) run
again end to end. Every stage passes except two CAD project-template integration
tests (CAD's v3 example used by the project factory; owned by CAD).

Fixed in Studio:
- **Security:** product-worker error messages were returned to clients verbatim.
  `crates/server/src/products.rs` now forwards only short single-line messages with
  no path, source/library file name or traceback (`public_reason`, unit-tested);
  real validation messages still reach users. Regression test now prints any leak.
- Gate: rustfmt drift (14 server files), two clippy collapsible-if errors, and a
  missing-locale default so disposable PostgreSQL starts in agent/launchd shells.
- `core/files` now pins the already-released protocol alpha.10 (byte-identical to
  generated source); browser file acceptance passes.
- Legacy importer schema pins updated (identity 5, access 24) after verifying the
  newer migrations are additive; 104 import tests pass.
- Repository guards ported off monorepo paths (theme literals via projects.json,
  shared home layout, packaged icon catalog); dead package-boundary checker removed.
- `@aether/session` develops against UI172/assets28, matching what it ships.
- Stale tests: catalog counts now derived from Studio/product catalogs, schema and
  CAD part versions read from their sources, additive response fields allowed.

Results: 391/393 native integration, 285 legacy/compat, 91 session, 13 + browser
files, 312/313 platform Python (remaining one is the CAD example). Open for others:
CAD examples/project template at part format v3 (current 21), CAD catalog-count
and 4 CAD frontend test files, 181 shared-UI theme literals, 8 Studio overrides
awaiting shared widget options. No installation, commit or push.

## Model Studio UI172 adopted by Map, Animation, Sketch, IO and Drive — 2026-10-19

At Jonathan's request the CAD-first rollout now covers the other products' source.
Map, Animation, Sketch, IO and Drive move from UI147 to UI172 and session189
(byte-identical archives to CAD's; assets28 unchanged). The approved transparent
header, compact utilities and avatar, floating side cards, trays and two-line
document tabs come from the shared components; product commands, documents and
engines are unchanged. Map, Animation, Sketch and IO also declare CAD's default
header pins (theme, comments, apps, share); existing saved pin choices are kept,
because the shared one-time pin migration is CAD-only. CAD's disabled
Notifications placeholder was not copied. Drive uses the Application Home frame,
so it takes the refreshed shared panels only. Vector is unchanged (home only).

Session189 over 162–164 is additive (agent access, review agent, live editor).
Animation's source already imported `StudioCameraControl`, so it failed type and
build on UI147; it now passes. Tests match the UI147 baseline: Map 1112, IO 17,
Drive 16, Sketch 3; all five typecheck and build. Static builds were reviewed
against the `plasticity-studio` demo at 800×600 and 1440×960 with no JavaScript
exceptions. Unchanged by the bump: IO's Signals panel sits under the floating
command field and tool tray, and Drive shows two header search fields.

Source only: no installed frontend, CAD, shared UI or vendor-manifest change; the
manifests stay pinned to the Alpha release assets, as CAD's are. No commit or push.

## CAD ViewCube corner controls and readable axes — 2026-10-18

Installed `cad-viewcube-corners-20261018-r1`. The existing circle/square animation
now keeps its 40px toggle fixed at the upper-right throughout both directions.
Camera settings are upper-left; Home is lower-right. The lower-left XYZ marker
uses crisp 2.5px SVG strokes and bounded labels with the same camera quaternion.
It stays clear of the cube's depth buffer. The cube and its accessible face
hit targets move together to make room; standard cube variants are unchanged.

Shared UI171 and CAD's metadata-only session188 preserve all 34 session runtime
files. All 581 UI archive files match the installed CAD package. Validation:
889 shared tests, 19 final focused cube checks, 23 CAD camera checks, types and builds.
Compiled CAD with a real FreeCAD solid verifies both animations, stationary
pointer target, all labels within bounds at 1440/1000/760px and after front/orbit,
Home, projection, face selection, Escape and reduced motion. The actual Animation
client regression passes too; browser console has no errors.

All 7,061 installed CAD/UI files match the qualified builds.
Authentication/readiness pass; 73 table projections, schemas,
host binary, providers, workers and other application routes are preserved.
PostgreSQL was not restarted. Reload CAD to load the refinement. No remote push.
Evidence: `.verification/cad-viewcube-corners-2026-10-18/RESULTS.md`.

## Unified animated CAD ViewCube installed — 2026-10-18

`cad-viewcube-morph-20261018-r1` replaces the separate launcher/popover with one
shared StudioCameraControl surface. The existing 40px circle grows into a 220px
rounded square over 260ms; its cube icon travels into the lower-right corner and
collapses the same surface back again. Home stays upper-left and camera settings
upper-right. The projection caption fades while expanded. Reduced-motion
preferences remove the transition.

The navigator stays mounted while collapsed, so opening does not initialize a
new renderer. Closed content is inert and hidden from assistive technology.
Escape returns focus to the toggle; orbit, face clicks, projection and Home use
CAD's existing real camera actions. Removing CAD's old view-cube positioning
class prevents the shared content being offset out of its surface. A stable
content stacking context keeps the collapse icon above the cube's hit area.

UI170 contains the shared change; metadata-only session187 preserves all 34 runtime
files from 186. All 581 UI archive files match the CAD-installed package. 887 full
shared tests, 11 final focused tests, types/library/gallery/CAD builds and 30 CAD
cases pass. The final CAD panel import exceeded its default 10s hook timeout under
build load; all 21 panel cases passed on isolated rerun with a 30s hook allowance.
Compiled CAD/native-host/FreeCAD checks verify a real solid, pointer hits, Home,
projection, orbit, Escape, reduced motion and 1440/1000/760px layouts. Recorded
intermediate widths prove both animation directions retain one surface and a
fixed upper-right anchor. No frame-rate claim is made from the software renderer.
The existing actual Animation-client regression also passes.

All 7,061 installed CAD/UI frontend files match the qualified builds. Authentication
and readiness pass. All 73 database table projections and schemas, host binary,
providers, workers and other app routes are retained; PostgreSQL was not restarted.
The installed Cinema Studio gallery is preserved. Reload an existing CAD window.
No remote publishing. Evidence: `.verification/cad-viewcube-morph-2026-10-18/`.

## Cinema Studio reference demo installed — 2026-10-18

Aether UI → Apps now includes **Aether Cinema Studio** at
`/ui/?demo=cinema-studio&presentation=window`. The additional demo follows the
supplied dark cinema/sculpting references: compact menus/icon rails, a real
sculpture viewport, right scene/properties column, floating material/coordinate
panels, material shelf and expandable animation dope sheet. Three layout presets
retain the same edited scene. Shared containers, fields, timeline, tree, menus,
dialogs and assets are reused; existing demo apps remain available.

The licensed Infinite scan supports orbit/zoom, selection/visibility, transforms,
material edits, cool/warm lights, grid/wireframe, two optional primitives, local
transform keyframes, playback/scrubbing, 60-edit undo/redo and JSON settings export.
Reload resets the demo. This is a gallery layout study, not a production Animation
engine, new document format or approved replacement product shell.

Validation: all 887 tests across 171 shared test files, typecheck and gallery build
pass. Frozen-browser checks cover materials/undo, panel movement, keyframe editing,
playback, transforms, visibility, export, orbit, mobile scene panel and bounds at
1440/1000/760/480px. The gallery card launches the loaded sculpture. No browser
errors or failed asset requests. Screenshots were visually reviewed.

UI-only generation `cinema-studio-20261018-r1` contains 3,545 verified frontend
files. All nine scoped source hashes match the qualified build. The host, every
product frontend (including the new CAD ViewCube), providers, workers, schemas
and 73 data-table projections are preserved; PostgreSQL was not restarted.
Authentication and health/readiness checks pass. No package version bump or remote
publishing. Evidence: `.verification/cinema-studio-2026-10-18/RESULTS.md`.

## Expandable CAD ViewCube installed — 2026-10-18

`cad-viewcube-20261018-r1` restores the official CAD Alpha 0.1 navigator through
shared Aether UI169. The floating cube icon toggles a 220px neutral/slate panel;
Home is at the upper left and camera settings at the upper right. Roll/nudge
arrows are omitted in this variant. The menu exposes checked Perspective and
Orthographic choices alongside existing camera/display actions. Home restores
isometric orientation and frames the actual model. Orbit keeps the panel open
and synchronizes its orientation; clicking the launcher again or Escape closes it.

The shared popover measures the complete cube in flow and anchors below the
launcher caption. The renderer follows the actual 174px stage dimensions, so
visible facets and accessible SVG hit targets coincide. Standard cube consumers
retain their existing variant. CAD uses its real camera store and viewer actions;
no demo, model, engine, provider or worker behavior was substituted.

Final validation: 17 focused shared cube cases, 30 CAD cases, typechecks and
library/gallery/CAD builds pass. The full shared run passed 881/882 cases; the
existing Animation gallery test timed out under parallel load and all six cases
in that file passed on isolated rerun. Compiled CAD on a real native test host and
FreeCAD solid passes face clicks, orbit, projection, Home framing, toggle/Escape,
renderer/hit-target equality and 1440/1000/760px layouts, with no browser errors.
The included actual Animation client regression also passes.

All 581 UI archive files match the CAD installation; metadata-only session186
pins UI169 while preserving 34 runtime files from 185. All 7,061 installed CAD/UI
frontend files and resolved paths match the qualified builds. Authentication,
health/readiness, all 73 database table projections, schemas, host binary,
providers, workers and other apps are preserved; PostgreSQL was not restarted.
Reload an existing CAD window to load the update. No remote publishing.
Evidence: `.verification/cad-viewcube-2026-10-18/RESULTS.md`.

## macOS app drawer repaired — 2026-10-18

The Apps drawer had duplicate CAD/Map entries because Safari web apps coexisted
with nine generated launchers in the retired checkout. Those old launchers still
invoked the disabled Python host. All nine are now unregistered and archived
byte-for-byte under `~/Library/Application Support/Aether Studio Native/launcher-backups.noindex/`
with a `.disabled` suffix. No project, document or browser profile was deleted.

The canonical shortcuts are in `~/Applications`: CAD/Map retain their existing
Safari bundle IDs and unchanged bundle files; the other seven use the original
shared artwork and open the current native Studio origin directly. The builder
now defaults to this location, reads the native installation origin, preserves
matching Safari apps, refuses unrelated apps, stages/signs replacements before
archiving previous generated bundles, and creates no duplicate on repeat install.
It never starts the legacy host or requires the retired checkout/Python runtime.

Verified: 12 focused tests and scoped Ruff checks; all nine bundle signatures and
HTTP launch routes; Studio opens in Safari with its existing account; LaunchServices,
Spotlight metadata and the actual Apps drawer each show nine unique Aether apps.
The repair did not restart services or change frontends, credentials or stored
content. Evidence: `.verification/macos-app-drawer-2026-10-18/`.

## CAD Parts, file tray and grid matched to Model Studio — 2026-10-18

Installed `cad-tray-grid-20261018-r1` updates only the CAD and UI frontends. CAD
now uses the demo's shared DocumentTabBar studio layout and TreePanel part rows:
neutral colors, filled part icons, 50 px tray / 48 px tabs, bounded filename and
revision lines, save-status overlay, adaptive overflow/Next, and a divider before
folder/part/file actions. Existing create/import, tab menus, drag/keyboard reorder,
detach, folder and part actions remain. Appearance is in the part context menu.
The shared modelStudioCamera recipe supplies the original demo view vectors and
36-degree FOV. CAD preserves the current orbit when framing. Its standard grid
uses the shared colors, 40-cell proportions, thin depth-tested lines and fade,
adapted to a 25 mm stage. Subdivided collinear segments fix WebGPU dropping lines
that cross the camera. Only the exact uncustomized old stage recipe migrates;
custom settings are retained. Other presets no longer inherit studio overrides.

UI168 has 880 full shared tests plus 21 final focused checks, types/library/gallery
builds. CAD has 78 distinct targeted checks and its build passing. Compiled
CAD/native-host/FreeCAD browser checks cover nine files, a real body, part actions,
folder/file menus, overflow, and 1440/1000/760 px layouts. The foreground raster
check confirms 4,378 visible grid pixels; screenshots were reviewed. Included
Animation-client regression passes. UI168's 576 library files match its archive;
session185 changes metadata only (34 runtime files unchanged from CAD's180).
All 7,061 installed frontend files and resolved manifests match; entry assets retain their sign-in gate. The host binary,
providers, workers, other apps, schemas and all 73 table projections are unchanged;
PostgreSQL was not restarted. Evidence: `.verification/cad-tray-grid-2026-10-18/`.
Refresh an existing CAD tab to load the installed frontend. No GitHub release.

## Guided agent setup and Claude credential storage installed — 2026-10-18

Generation `agent-setup-20261018-r1` updates Studio/UI, the native host and Claude
adapter, and installs `aether-agent` beside the host. Plugins → Set up an external
agent offers Claude Desktop, Claude Code, Google Antigravity, remote Claude and
other local MCP clients. Studio prepares per-user scoped configuration with
copy/download, exact client setup instructions, an Aether-side permission test,
a read-only agent inspection prompt, and revocation. Cloud Claude refuses a
localhost URL. The browser does not modify desktop config files or claim a
connected agent from the server-only check. Shared `AgentSetupGuide` is UI166 and
appears in the Agent showcase; original theme colors remain. Studio adopts
session183 with all 30 runtime files unchanged from 182.

Claude OAuth's keychain failure was reproduced: the private fabricated HOME could
not find the macOS default keychain. Claude now uses the OS home only for discovery,
while CLAUDE_CONFIG_DIR preserves tenant/user/provider credential isolation.
Official logout precedes private-state deletion on disconnect/uninstall; failures
retain state. If the optional CLI is removed, cleanup targets only its exact
config-directory keychain service/account, qualified against Claude Code 2.1.286.
Requalify that fallback when updating the CLI. No system keychain preferences or
unrelated credentials are changed.

Nine adapter, 14 native lifecycle and 2 host-lifetime tests pass; 19 Studio tests and
build pass. Full UI initially 876/879: the gallery inventory count was corrected
for both new cards, and two parallel-load timeouts passed on isolated rerun;
all 24 tests in the affected files pass, with types/builds. Real compiled Studio
copy/download/permissions, generated stdio MCP, a saved 40×20×5 mm CAD part
(two features, 4000 mm³ within numerical tolerance), grant revocation,
Claude Code/OAuth instructions, cloud-localhost guard and 900/640/390 px layouts
pass. Included real Animation-client regression passes. Release builds pass.

All 7037 installed frontend files, four Claude adapter files, both binaries,
registration, served Studio assets, auth gates and health were verified. All 73
stored table projections, schemas, existing provider roots, product frontends,
workers and the running PostgreSQL process were preserved. ChatGPT and Gemini
adapters are unchanged. Existing windows need reload; no GitHub push/release.

Real Claude OAuth approval and provider inference were not performed this turn.
The official-CLI keychain probe used a temporary synthetic credential and proved
fresh-process recovery, user isolation, logout and missing-CLI cleanup only.
Google still rejects the Gemini CLI for Code Assist individuals; Antigravity MCP
is the documented external-agent alternative, not a repaired in-app Gemini login.
Desktop client sign-in/configuration still needs the user's final steps.
Evidence: `.verification/agent-setup-2026-10-18/RESULTS.md`, browser/results.json,
keychain-probe.json, deployment-report.json and installed-verification.json.

## CAD agent execution repaired and installed — 2026-10-18

Generation `cad-agent-repair-20261018-r1` fixes a reproduced live-provider failure:
ChatGPT streamed complete function-call items but an empty terminal output list.
The old adapter discarded the calls and ended the turn silently. It now retains
ordered completed items and encrypted reasoning, checks successful completion,
and rejects incomplete/conflicting/empty responses before executing.

CAD adds existing-sketch inspection, translation and driving-dimension editing,
with discoverable guidance. These retain feature/contour/segment identities and
extrusion dependencies, reuse editor constraint operations, and qualify exact
native rebuilds before commit. Fixed/external anchors and unsupported projected
geometry are not silently stripped. External clients get `cad_sketch_inspect`
and the same edit steps through `cad_part_runprogram`, with revision guards.

Real ChatGPT decisions and 16 successful tool receipts in the compiled browser
centered an original 40×20 sketch and preserved its 5 mm extrusion, verified
4000 mm³ and center (0,0,2.5), returned PNG evidence, and completed Undo/Redo and
save/reopen. Studio test login and documents were disposable fixtures; the model
and provider account were real. A separate OAuth/HTTP MCP flow discovered the
new tool, centered both original sketches in a drilled plate, retained all four
feature IDs, saved/reopened it, verified 39214.601836602546 mm³, rejected a stale
revision and denied a revoked credential. No production document was edited.

Validation: 77 CAD unit cases, 12 packaged native program cases, 9 provider
regressions, TypeScript and CAD build pass. Both real-server browser workflows
and the accompanying existing Animation regression pass. Installed 3516 CAD
frontend files, provider adapter and worker hashes/registration/auth gates verify.
Only the worker's JS runner and command catalog changed; 76 archive members are
identical. All 73 data-table projections and schemas were preserved, PostgreSQL
was not restarted, and other apps/providers retain their prior configuration.

The original approved UI styling is unchanged. Reload the CAD tab to receive
new tools. Tool coverage is bounded and discoverable, not every manual CAD
command. Claude/Gemini account restrictions recorded above remain separate.
Evidence: `.verification/cad-agent-repair-2026-10-18/RESULTS.md`.

## Provider cards and sign-in recovery installed — 2026-10-18

Studio Plugins now uses the shared `ProviderAccountCard` from UI165. The original
panel/control/border/text colors are retained; the reference contributes internal
layout and alignment. Personal sign-in cards appear first, external MCP setup is
collapsed below, and My account links to the same provider manager. The manager
remounts when the Aether user changes; callback drafts are separate per provider.
Session182 preserves the 30 previous Studio transport files.

Claude login retains stdin for the official manual-code fallback. Claude and
Gemini accept a pasted final browser callback URL bound to the exact generated
loopback origin, path and OAuth state. Safe fixed errors replace raw/generic
provider diagnostics. Tenant/user/provider credential ownership remains unchanged.

Important qualification limit: Google rejected the saved login through both the
installed Gemini CLI0.62.0 and the latest checked0.64.0 as unsupported for Code
Assist for individuals, directing users to Antigravity. Aether now surfaces this
restriction; it does not claim the account is connected. Claude has account
metadata but no usable stored login according to the official CLI; the repaired
callback flow needs a fresh user sign-in. The Mac was locked, so real OAuth consent
and model inference were not completed in this change.

Verification: 7 provider/protocol, 13 native HTTP/multiuser, 2 process-lifetime,
6 shared UI and 16 Studio tests pass; types, package, gallery, Studio and native
release builds pass. Built and installed browser flows cover callback completion,
disconnect, search/filter/view changes, MCP disclosure, personal-account navigation
and responsive layout. Browser provider responses are fixtures; actual provider
findings above are distinguished from those tests.

`provider-signin-20261018-r1` is active. All 7037 frontend files, 5 provider files,
served Studio assets, native registration, health/readiness and four anonymous
provider-route denials verify. All 73 data-table projections and schemas were
unchanged during handoff; PostgreSQL was not restarted. Existing ChatGPT, product
frontends/workers, official CLIs and credential roots are preserved. No remote
publishing. Evidence: `.verification/provider-signin-2026-10-18/RESULTS.md`.

## Standard AI and MCP widget installed — 2026-10-18

CAD now consumes the shared production `WorkspaceAgent` in the approved Model
Studio style, through UI163/assets28/session180. The reference and actual CAD
header, sample rows, composer and control row match measured position, size,
color and rounding at 1440×960. The existing Comments/Tasks standard is retained.

The widget provides provider/model selection, sign-in/callback/reconnect,
disconnect, New chat, streaming/Stop, draft recovery, real tool enablement,
selection context, response instructions, bounded text attachments and supported
browser voice typing. Connections also provides MCP URL, scoped expiring keys,
revocation and explicit editor sharing. Closing Connections keeps sharing;
leaving/changing documents stops it. History and ratings remain editor-session
state. Product tools own modeling and normal undo/save; Studio owns credentials
and permissions. In-app AI retains the same authenticated comment/task tools.

Native generation `standard-agent-20261018-r4` installs CAD/UI frontends and the
matching v21 CAD worker. Qualification exposed and fixed nonblocking stdin EAGAIN
and two stale v16 Part gates. The compiled CAD parser/codec/native sketch adapters
now match the editor: 67 previous archive members unchanged, 4 changed, 7 added.
The separate assembly service codec accepts existing v17–21 authored Parts;
its other 50 archive members remain identical. No new engine semantics were added.

Qualification: all 877 shared UI cases covered (875 pass in the concurrent final
run; two timeout cases pass unchanged in the six-test single-worker rerun),
53 CAD UI/agent/runner tests, 11 session tests, 3 packaged assembly/format checks,
288 native CAD service regressions, types and builds pass. Real-server browser
flows verify provider sign-in through a scripted provider, actual sketch/solid
and eight-instance assembly editing, exact geometry, PNG, save/reopen and Undo/Redo.
External HTTP MCP/OAuth tests verify a real drilled plate at 39214.601836602546mm³,
live/saved editing, scoped key creation/revocation and ending editor access.
The existing Animation client load/pose/save/raster checks also pass. Actual
external-provider inference and microphone hardware were not exercised.

All 7061 installed frontend files and runtime archives match the staged build;
570 shared package source/runtime files match source. 32 prior session runtime
files are preserved. Native host binary, database configuration/process, other
frontends and product workers remain unchanged. Auth redirects/protected APIs,
registration, health and readiness pass. No production document was edited for
testing. The Mac is locked; reload CAD, open AI → Agent connections, and sign in
to a provider or authorize an MCP client. Remote clients need a reachable Studio
address; localhost is for clients on this computer. No public release changed.

Evidence: `.verification/standard-agent-2026-10-18/RESULTS.md`. The obsolete Python
stdio MCP fixture was interrupted; current Rust MCP and native product paths are
the qualified deployment. CAD's longer aggregate browser deadline is 8 minutes;
individual operation deadlines remain bounded. The existing third-level tool
menu can clip at the viewport edge; the assembly test uses the normal command
palette for Linear instance array. Menu positioning remains a separate follow-up.

## Standard production Comments and Tasks installed — 2026-10-18

CAD and the Aether UI gallery now use the same `DocumentReviewPanel` implementation,
with UI159/assets28/session176 in CAD. Native generation
`standard-review-20261018-r1` installs the CAD/UI frontends and qualified Rust host.
The reference comparison exactly matches tabs, filter row, field geometry/colors,
composer and first message dimensions/positions at 1440×960. Real documents retain
actual authors, attachments and discussion data; sample people/model illustrations
are only gallery inputs.

Comments support create/edit/remove, replies, resolve/reopen, tags, member mentions,
image conversion/upload, capture, document/saved-state references and filtering.
Tasks use durable named cards, status/completion, assignment, dates, tags, attachments
and details editing. Shared controllers keep drafts, operation receipts, live updates,
access rechecks and conflict review. Card deletion refuses nonempty cards. The
primary gallery review and document-services specimens consume this same widget.

Studio owns storage and permissions. `review.read`/`review.mutate` are native command
and MCP tools; CAD's advisor uses the shared session adapter. AI-created items have
explicit AI provenance and an authenticated accountable author. Agents cannot
impersonate authors or evade current access, assignment or revision checks.

Qualification: 865/865 shared tests; final 34 focused checks; 35 CAD tests; 3 session
adapter tests; disposable PostgreSQL collaboration11, agent/MCP11, live-stream7 and
Map device compatibility15 pass. Real-server browser testing verifies two users,
live comment/reply visibility, converted image/tag/mention persistence, task cards,
assignment/completion and a real scoped AI credential creating comments and tasks.
Six compiled CAD browser flows pass at 1440×960 and 900×760 with the real isolated
FreeCAD fixture. UI types, package/gallery builds and CAD build pass; all569 package
files match source. Existing test act warnings and build chunk warnings remain.

The installed baseline was access22. Explicit transactional migration to24 includes
the existing additive player/live_receiver field23 and review-card collection24.
Both22/23 review upgrades and existing deployed-player migration are tested. A
private verified PostgreSQL dump precedes migration. All73 existing table projections
are unchanged; content audits before/after retain32 documents,609 revisions/receipts,
442 blobs and6 upload manifests. All7061 CAD/UI files and the native executable match
the staged build; seven worker/session files, other frontend paths and database PID
are preserved. Readiness, registration, sign-in redirects and protected asset/review
API gates pass. No production document/comment was edited for testing.

The existing signed-in macOS CAD window was unavailable to CUA (`cgWindowNotFound`),
so it still needs a reload to display the installed build. Real external-provider AI
inference was not invoked; browser and native agent tool/API paths were tested.
Public Alpha releases were not changed. Evidence:
`.verification/standard-review-2026-10-18/RESULTS.md`.

## CAD auxiliary tray corrected to the approved design — 2026-10-18

The first-review CAD migration had retained older collaboration/history presentation
and opened auxiliary content inside the feature tree. Jonathan rejected that mismatch.
CAD now consumes UI155/assets28/session172. Native generation
`aether-cad-auxiliary-tray-20261018-r1` updates only the CAD frontend.

The 340px auxiliary card opens outside-left of the 216px feature card. Its edge
handle and selected toolbar icon collapse/reopen it without losing mounted drafts.
Comments/Tasks uses the approved segmented tabs, filter row, conversation, bottom
composer and task cards, connected to the existing guarded document mutations,
live updates and conflict handling. Gallery and production share the composer and
review styles; fixture identities/content stay in the gallery. Actual members,
attachments, saved-state references, task/reminder status, due dates and assignees
remain available. Versions uses the approved VersionControl presentation over the
real history graph, preserving original revision IDs and guarded operations;
additional existing history actions remain in its selected-entry menu. No sample
revisions or thumbnail imagery are injected into real documents.

The lower-left tray begins Comments / AI / Versions / Part list. Part list toggles
the real bottom file row independently. Extra CAD panel tools remain reachable;
the redundant Action items panel is folded into the Tasks tab. The auxiliary card
extends alongside the file row at wide sizes; compact windows retain a contained
overlay and accessible collapse control. The canvas keeps its own clipping while
floating chrome can reach the footer, preventing a clipped composer.

Verification: shared full run 860/861 passed; its showcase timeout passed all six
cases when rerun alone. Final shared focus 15/15, CAD focus 35/35, typechecks,
library/gallery/CAD builds and all 567 packaged UI files pass. Six compiled-browser
flows at 1440×960 and 900×760 pass, including outside-left geometry, actual composer
hit testing, draft retention, comment/task controller writes using an isolated
service fixture, Versions, file-row toggles and compact containment. The real
installed FreeCAD worker rebuilt the isolated two-feature fixture. No hosted file
or comment was modified during verification.

All 3516 installed CAD files match the frozen build. Registration/marker, health,
readiness, the eight native/worker/session file hashes and database process pass;
other frontend routes are preserved. The Mac was locked, so the signed-in desktop
window could not be refreshed or checked. Protected HTTP asset delivery still
requires sign-in; the unauthenticated redirect/401 gates pass. Existing public
Alpha releases are unchanged. Evidence: `.verification/cad-auxiliary-tray-2026-10-18/`.

## CAD Model Studio first-review layout installed — 2026-10-18

Jonathan narrowed the rollout to CAD, with the header, left Features/Parts sidebar
and bottom document tabs as the first review. The existing localhost:8780 CAD
frontend now consumes UI152/assets28/session169. Generation
`aether-cad-model-studio-20261018-r2` replaces CAD only; other installed app and
gallery routes retain their previous builds. Earlier all-app source candidates
are paused and are not qualified for promotion by this entry.

The transparent header keeps real document/Main/link state and compact Settings,
appearance, notifications, Comments, app launcher, Share and account controls.
Header pins live in Settings. Studio supplies the real connected account widget;
the local card does not imply a connected session. Features/Parts uses shared
tree/list controls, default geometry, feature icons, context actions, a plain
rollback handle and a 216px resizable default width. Parts uses compact 24px rows.
The 50px floating document tray keeps real tab lifecycle/context/folder actions,
with Folder, Part manager and document menu on its right. CAD retains its full
command catalog through the shared icon tray. The Model Studio environment is
the default; the transparent renderer canvas keeps the solid stage at #101112
without applying model lighting/tone mapping to the workspace background.

Verification: 857 shared tests passed earlier in the work; the final shared
focus set has 44 passing tests, and the final CAD focus sets have 42. Shared and
CAD type/build/package checks pass. All 558 UI archive files match package source.
Sixteen compiled-browser review checks pass at 1440×960 and 900×760, including
header pin settings, local account/share behavior, launcher surface, tree menus,
part visibility, resizing/reset and file/folder/manager controls. The actual
installed FreeCAD worker was exercised in isolated temporary computations:
extrusion 5→8mm changes volume 1000→1600mm³, reopening retains the edit, and Undo
restores 5mm/1000mm³. Editor hit testing passes with an auxiliary card and narrow
windows. No hosted document was changed.

All 3516 installed CAD files match the frozen build; marker/registration, health,
readiness, unchanged native/worker/session file hashes and database process pass.
The actual Aether CAD desktop window is signed out. Its sign-in redirect and
protected asset route are intact; authenticated account/catalog/sharing and HTTP
entry-asset verification remain for the signed-in review. No credentials were
used and no full-store audit was run for this frontend-only change. Existing
public Alpha tags/assets are unchanged; this is a local source and installed
CAD follow-up, not a new public release.

Evidence: `.verification/exact-model-theme-2026-10-17/RESULTS.md`, browser captures,
`cad-review.json`, `cad-final-flow.json` and `installed-verification.json`.

## Version tab reference glyph — 2026-10-17

Corrected the shared `version-control.svg` to the supplied three outlined node
reference: smaller circles, straight left trunk and a rounded elbow from the
right branch. Assets28 is ready in core/ui/vendor; all6456 archive files match
source. The catalog and existing Model Studio/CAD/standard panel mappings reuse
this glyph. No product copies, shared UI version or consumer dependency edits.

The existing5230 preview now serves the frozen Alpha145 gallery source with
verified assets28. Build and472×850 browser checks pass; rendered DOM confirms
all three nodes and the exact new path, and clicking opens Versions. Installed
8780 remains on the coordinated suite generation: the UI146 integration owner
has the archive/hash and owns adopting it across consumers and installation.
No competing native promotion. Evidence:
`.verification/version-tab-glyph-2026-10-17/RESULTS.md`.

## Installed suite adopts the Studio layout — 2026-10-17

Jonathan reported that the public Alpha source/build rollout had not updated his
running apps. The actual localhost:8780 installation now serves the new Studio,
CAD, Map, Animation, Sketch, IO, Vector and Drive builds plus the shared UI gallery.
Generation `aether-suite-studio-layout-20261017-r1` installed all nine frontend
outputs; current `aether-suite-studio-layout-20261017-r2` adds the final CAD editor
placement correction and keeps the other eight paths. All 31,474 installed files
match the frozen candidates. Shared UI145/assets27 own the design; product
commands, engines, stored documents and account/session runtime are preserved.
Vector still has its existing home/navigation foundation, not a completed editor.

CAD, Map, IO and Animation use separate Studio-layout preference keys so an old
saved docked/classic arrangement does not silently restore the previous design.
Old keys remain available for rollback. CAD feature/sketch editors now use the
shared measured floating-panel clearance and remain reachable with auxiliary
cards open or in a narrow window. This is a CAD placement adapter around the
shared FeatureWindow, not another feature editor implementation.

Four affected product builds passed, as did 46 CAD and 36 Map checks. Eight
frontend browser loads reported no JavaScript exceptions, including old-layout
preference checks and 1440/900px layouts. Using the exact installed FreeCAD worker
in an isolated temporary computation, CAD imported a real two-feature part,
changed its extrusion from 5 to 8 mm, rebuilt volume from 1000 to 1600 mm³,
reopened the editor and undid back to 5 mm/1000 mm³. Editor hit testing passed
with Comments open and at both widths.

The native host binary, product worker manifests, database process, account
runtime and data configuration are unchanged. Readiness/health and served root
assets passed after the frontend-only server promotion. The CAD desktop window
remains signed out; an authenticated document workflow has not been claimed and
no credentials were used. A full data-store audit was not run for this UI-only
change. Existing public Alpha tags remain immutable; these preference/placement
corrections are local source and installed-build follow-up work.

Evidence: `.verification/alpha-layout-live-2026-10-17/`, especially
`installed-final-verification.json`, `cad-final-flow.json`, build/test logs and
screenshots. The previous native registration and marker are retained with each
generation for rollback. Older source-only/no-cutover entries below describe the
state before this explicit installed-app update.

## Alpha 0.1 public release — 2026-10-17

Published `v0.1.0-alpha.1` as a public prerelease in the seven existing
JenkinsRobotics repositories. The approved shared design is adopted by all eight
frontends, with UI145/assets27 and preserved product/session semantics. Each
release contains compiled web output, versioned dependency packages, checksum
files and qualification metadata. Source setup uses `tools/fetch-vendor.py`.

The seven exact remote tags, all 49 uploaded artifact sizes/SHA-256 digests,
anonymous verification/UI-package downloads and public source manifests are
verified. Release commits are on `codex/alpha-0.1`; live checkout HEADs and the
running native installation remain unchanged. No desktop installer or automatic
upgrade is included. Root release links to every product release:
https://github.com/JenkinsRobotics/AetherStudio/releases/tag/v0.1.0-alpha.1

Local clean installation/builds passed for all eight frontends. Final browser
checks loaded all eight without JavaScript exceptions; CAD/Map/Sketch/IO layouts
were measured at 1440px and 900px, and two Sketch editing/recovery workflows
passed. Exact test results and exclusions are in the release verification file;
145 Rust tests passed with 432 explicit integration gates ignored. Remote CI is
additional validation and is recorded separately from those local results.

Evidence: `.verification/alpha-0.1-2026-10-17/public-verification.json`,
`published-releases.json`, `qualification.json`, `github-actions.json` and
`live-checkouts-preserved.json`.

## Alpha 0.1 UI rollout — 2026-10-17

All eight frontends now consume UI145/assets27. Their session archives preserve
runtime code and update only compatible peer metadata. Shared Studio wrappers
own the default floating design; product adapters keep real commands and files.
Local candidate previews use 5241–5248. The existing native installation and
legacy original checkout remain unchanged. See ALPHA_0_1.md for release setup
and the evidence directory for package/build/browser qualification.

## Version legend names and button overflow — 2026-10-17

The Version control footer again shows icons with full visible names in compact
16px rows: two columns in side trays and three in wider panels. Changes/Hide,
Compare and Restore stay on one line with bounded labels and full accessible
names/tooltips. Graph, branch selection, filters and existing actions are retained.

25 affected tests, all853 shared tests, typecheck, gallery build and narrow
browser checks pass. Existing5230 and8780/ui serve the same3545 frozen files in
`aether-ui-version-labels-20261017-r1`. Native binary, database process, workers
and other frontend paths are unchanged. Package metadata remains owned by the
concurrent Alpha rollout; no package version, consumer pin or Git push here.
Evidence: `.verification/version-label-polish-2026-10-17/RESULTS.md`.

## Branch timeline, version header and icon legend — 2026-10-17

The version widget uses a title/settings line, full-width search, then actions
and a branch dropdown on the right. Main/Experiment show compact snapshot rows;
All branches returns to the actual branch/merge graph. First-parent ancestry,
row selection/deselection and explicit change/compare actions are preserved.
The bottom legend is a single row of nine icons with hover labels. No Close X,
count or demo caption. New demo versions capture a fitted viewport thumbnail
without changing the working camera; unavailable images use a clear fallback.

853 shared tests and 25 final affected tests, final types and gallery/library
builds pass. UI144 has 543 verified package files and 741 stable source hashes;
assets26 is unchanged. Narrow browser checks cover layout, branch selection,
full graph, creation with a real captured image, selection and header filters.
The existing demo remains window-local and does not perform geometry checkout.
Evidence: `.verification/branch-version-timeline-2026-10-17/RESULTS.md`.

Installed as `aether-ui-branch-versions-20261017-r1` at 8780/ui and the existing
5230 preview. All 3,545 installed files match. Native binary, database process,
other frontends and workers are unchanged. No Git push.

## Version control symbols and footer — 2026-10-17

Removed the entry count, demo footer caption and built-in Close X from the
Version control variant. The existing tray toggle controls visibility. Shared
workspace/version/change/release/obsoletion/automatic-version symbols now match
the reference shapes; the header, branch action and tray use the three-node fork.
The pinned bottom legend, ancestry graph, selection/deselection and filters remain.
Generic logic-branch artwork and the original history reference layout are retained.

UI143/assets26 qualify with 851 tests, types, gallery/library builds and browser
checks at 472 × 850. All 538 UI and 6,456 asset archive files match; 1,065 source
hashes are stable. UI-only generation `aether-ui-version-symbols-20261017-r1`
is installed at 8780/ui and the existing 5230 preview, matching all 3,545 frozen
files. Native binary, database process, other frontends and workers are unchanged.
No Git push. Evidence: `.verification/version-symbols-cleanup-2026-10-17/RESULTS.md`.

## Side-widget title and Close cleanup — 2026-10-17

Removed the Scifirobot title/Close row from Comments/Tasks and the Close buttons
from AI chat and Version control in Model Studio. Full-width tabs, global status/
tag filters, task cards, compact composers, New chat and the version graph remain.
Workspace panel toggles control visibility without resetting drafts or filters.
Narrow sidebars leave those bottom controls exposed and clickable. The Comments
showcase consumes the same widget; other reference designs retain their APIs.

31 affected tests, final typecheck, gallery build and narrow browser checks pass.
The combined UI-only generation `aether-ui-feature-header-20261017-r1` includes
all 10 scoped source/test hashes; all 3,545 installed files match the frozen build.
The existing 5230 preview serves this exact build, and its refreshed Comments flow
was checked. No additional native restart, shared package edit or Git push by this
task. Evidence: `.verification/sidebar-title-close-removal-2026-10-17/RESULTS.md`.

## Feature rollback presentation — 2026-10-17

Shared FeatureTree no longer places a rollback icon in its Features header.
The rollback divider is a plain handle without decorative marks on the right.
Existing pointer drag, keyboard Home/End and feature context-menu rollback remain.
UI142 is built and packaged locally;538 archive files match the library output.
Other products retain their current package pins.

Types, library/gallery builds and five frozen/live browser checks pass. The full UI
run passed849 tests; an unrelated showcase timeout passed unchanged in the final
31-test rerun, and an existing Resolved assertion was scoped to the comments log
to distinguish its badge from the new review filter option. The final combined
build includes the separately qualified sidebar title/close cleanup (31 focused
tests/types/narrow browser), with all ten supplied source hashes matched.

UI-only generation `aether-ui-feature-header-20261017-r1` is installed at8780/ui
and the existing5215 preview. All3,545 installed files and739 sources match.
Native binary, other frontends/workers, sessions and database process are unchanged.
No commit/push. Evidence: `.verification/feature-header-cleanup-2026-10-17/RESULTS.md`.

## Comments/Tasks reference layout — 2026-10-17

Restored the reference's document/Close title, full-width Comments/Tasks tabs and
separate filter row. The dropdowns filter global review content by status and
editable tags, across version references; no Main, branch or part scope exists.
Search preserves full discussions; new items inherit the active tag. Task cards,
completed sections, single-line tickets and compact composers remain.

13 affected tests, types, gallery build and narrow browser checks pass, including
tag editing/deduplication, tag/status combinations, task creation and retained
drafts across close/reopen. Tags and review content remain window-local demo data.
Combined UI141 installed at8780/ui as `aether-ui-workspace-icons-20261017-r1`.
All3545 installed files equal the existing5230 preview, and five scoped source
hashes match. Final browser reload verified the restored header and All/All tags
filters. No extra native restart, package change or Git push.

Evidence: `.verification/review-reference-layout-2026-10-17/RESULTS.md`.

## Model Studio workspace icon controls — 2026-10-17

Design/Render/Simulation remains the sole workspace dropdown. Adjacent controls
use shared glyph buttons: display cycles Solid/Shaded with edges/Wireframe with
filled/outline/dashed cube icons; planes cycle Hidden/XY/YZ/XZ and remain in sync
with selection/camera planes from the inspector. Render and study actions are
icon-only. Active state colors the glyph without filling its cell, including
hover. The actual viewport settings, keyboard navigation and disabled solver
boundary are preserved.

Gallery-only change; UI141 archive and shared APIs remain unchanged. 20 focused
workspace/model tests, 849 full UI tests, types and gallery build pass. The final
review-reference sources are included with their additional 13 focused tests,
types and browser qualification. Seven development/frozen/live browser flows and
18 layouts cover the three workspaces at six widths. All 3,545 installed files
and 739 source hashes match. Combined UI-only generation
`aether-ui-workspace-icons-20261017-r1` is installed at 8780/ui and the existing
5215 preview. Other app frontends, workers, native binary, session configuration
and database process are unchanged. No Git commit/push. Evidence:
`.verification/workspace-icon-controls-2026-10-17/RESULTS.md`.

## Compact AI chat header — 2026-10-17

AI chat no longer has the unrelated part-name/Main row. New chat and the existing
Close button sit beside its title through shared AssistantPanel.headerActions;
an empty detail/toolbar row is omitted. Version control retains its working X.
Draft retention, submission/reset, tray close/reopen and version graph are verified
in the existing narrow5230 preview. UI141:847 tests/162 files, types, gallery/library
builds and538 matching package entries pass. UI-only generation `aether-ui-review-trays-20261017-r1` is installed at8780/ui;
existing5230 serves identical3545 files. Five scoped source hashes match. Other
frontends, workers, session and native data remain unchanged. Verification is in
`.verification/review-tray-cleanup-2026-10-17/installed-report.json`. No Git push.

## Review workspace selector removed — 2026-10-17

Removed the redundant Main workspace dropdown from the Comments/Tasks panel.
Tabs, filter and menu remain on one row; Tasks retains its status filter.
Version control stays in its dedicated panel. Existing11 review tests, types,
gallery build and narrow browser checks pass. UI-only generation
`aether-ui-review-header-20261017-r1` is installed at8780/ui; existing5230 serves
the identical3545 files. Preserved the qualified transparent header; only the
review component differs from its737-source freeze. UI140 package, native data,
workers and other frontends are unchanged. No Git push.
Evidence: `.verification/review-remove-workspace-2026-10-17/RESULTS.md`.

## Transparent header controls installed — 2026-10-17

The transparent header reference and Model Studio demo now include the shared
app tray and Settings icon, with the same CAD account-card dropdown. Compact
controls are28px with16px glyphs. Settings → Header shares CAD pin visibility/order
with the bordered header and preserves later user choices across reload. The
reference shows the sample identity; Model Studio shows Local user / Local preview.
Comments uses the real demo panel; Share copies a clearly labeled preview URL.
The document controls and bottom part-tray file menu remain in place.

Gallery-only composition, with shared account CSS and the existing CAD pin
migration extracted for reuse. UI140 archive/manifests remain unchanged.847 tests
in162 files,23 focused tests, TypeScript and gallery build pass. Seven development,
frozen and live browser checks at six widths (320–1920px) cover account, app tray,
Settings persistence, matching reference pins, Comments, copy link and containment;
dark/light reference checks pass without browser errors.3545 installed files and
12 header source hashes match the frozen737-source build. UI-only generation
`aether-ui-transparent-controls-20261017-r1` is installed at8780/ui and5215;
other frontends/workers/native binary and database process are unchanged.
A separate subsequent Main/Comment dropdown removal was requested after this
freeze and is excluded; that task owns its follow-up release. No commit/push.
Evidence: `.verification/transparent-header-controls-2026-10-17/RESULTS.md`.

## Compact Comments/Tasks layout installed — 2026-10-17

Comments/Tasks tabs, scope/status selector, filter and menu now share one header
row in the existing Model Studio panel. Existing icons and actions remain.
Both composers use a44px text area with reduced padding; the browser resize grip
and demo-review footer caption are removed. Drafts, attachments, references,
submission, task destinations/cards and filtering remain functional.

11 focused existing tests/types/build and actual340px panel/472x850 preview checks
pass, including draft switching and both submissions. Combined847 shared tests
pass. Three review-source hashes match the UI140 part-tray release installed at
8780/ui (`aether-ui-part-tray-20261017-r1`); existing5230 serves the same3545 files.
No second native restart or Git push. Evidence:
`.verification/compact-review-layout-2026-10-17/RESULTS.md`.

## Model Studio part tray controls installed — 2026-10-17

The Model Studio demo's file hamburger moved out of its transparent document
header to the far right of the bottom part tray, preceded by the shared folder
and part-manager icons. The tray starts visible. All original local file actions
remain; the folder manager organizes window-local tabs and Part manager searches
and selects the existing scene bodies. Folder grouping survives tray hide/show;
it does not modify CAD bodies, filesystem folders or the saved study format.
Shared DocumentTabBar.trailing reserves measured action width for responsive
parent-owned controls; the three buttons stay aligned and reachable at390–1920px.

UI140:847 tests/162 files,34 focused tests, types, library/gallery builds and538
archive entries pass. Frozen/live browser checks cover seven interaction/layout
flows at five widths, with no page errors. All3545 installed files and733 frozen
source hashes match. The combined UI-only generation
`aether-ui-part-tray-20261017-r1` is installed at8780/ui and the existing5215 preview;
it includes the qualified UI139 version graph and compact review layout. Native
binary, other app frontends, workers, session configuration and database process
are unchanged. Package ownership is released;5230 refresh handed to the review
task. No Git commit/push. Evidence:
`.verification/model-part-tray-2026-10-17/RESULTS.md`.

## Version graph and bottom legend restored — 2026-10-17

The new VersionControl variant now renders actual parent/merge relationships in
separate colored branch lanes. Connections follow measured rows through filtering,
sorting, expansion and resizing. Rows start collapsed; clicking a selected row
again clears it. The persistent bottom version-type icon legend is restored, and
all nine sample rows fit the checked472x850 window. Original UI references remain.

846 shared tests,28 affected tests, types/gallery/library/package and live/frozen
browser checks pass. UI139 archive includes graph JS/declarations and final CSS;
other product pins unchanged. UI-only generation
`aether-ui-version-control-20261017-r2` is installed at8780/ui; existing5230 serves
identical bytes.3545 files and8 scoped sources verified, with native data/workers/
other frontends preserved. Demo operations remain local; restore/merge need a real
connected document. No Git commit/push. Evidence:
`.verification/version-control-graph-2026-10-17/RESULTS.md`.

**Compact CAD header specimen installed — 2026-10-17 (UI138):**
Overlays → Header bars → Aether CAD now uses document/Main/link/local state on the
left, with compact search, Settings, appearance, notifications, comments, app
launcher, Share and avatar on the right. The Design workspace dropdown is removed
from this variant and the original bordered shell is retained. The sample account
matches CAD's Studio account-card hierarchy; it does not create a real session.
Settings → Header keeps per-app pin choices/order; launcher and Share are added
once and subsequent user changes remain authoritative. Shared opt-in compact
controls keep reading/tab order and all 28px controls/16px glyphs aligned.
Ten focused tests, types, gallery/library builds and536 package-file checks pass.
Full suite:843 pass/one existing NativeLibrary timeout; its complete six-test file
passes in isolation. Frozen and live browser checks pass nine flows at six widths,
plus all available pins at four widths, with no page errors. All3545 installed
files and seven header-source hashes match. UI-only generation
`aether-ui-cad-header-20261017-r1` is active at8780/ui and5215; binary, other apps,
workers and database process are unchanged. UI137 VersionControl content is
preserved; the separate in-flight graph restoration is excluded from this freeze.
No CAD product frontend, connected account behavior, full-store audit or Git push
is claimed. Evidence: `.verification/cad-compact-header-2026-10-17/RESULTS.md`.

## Version control review variant installed — 2026-10-17

Model Studio's tab/sidebar is now Version control. New shared VersionControl
presents a compact searchable/filterable version list, selected preview/changes,
author and status details, and one top Create version split action. The redundant
bottom create area is absent. Styling matches Comments/Tasks in the approved frame.
The original DocumentVersionPanel and Versions and history gallery reference are
preserved; the new specimen is additive. Local demo versions/branches/releases and
metadata comparison work; restore/merge require connected document snapshots.

UI137 built/packaged locally; other products retain existing pins.843 shared tests,
30 final affected tests, types/gallery/library builds and real narrow browser
creation/compare/release/layout checks pass. UI-only generation
`aether-ui-version-control-20261017-r1` is installed at8780/ui; the existing5230
preview serves identical bytes.3545 files/13 scoped sources, marker and readiness
verified; native data/workers/other apps unchanged. No Git commit/push.
Evidence: `.verification/version-control-variant-2026-10-17/RESULTS.md`.

**Model Studio feature model installed — 2026-10-17 (UI136 / assets25):**
The demo now uses the shared FeatureTree for Default geometry,120 actual CAD
construction features, and39 individual solid bodies. A CAD-owned authoring recipe
validates the native `.acpart`, rebuilds it with the existing FreeCAD adapter, and
exports STEP plus66 evaluated intermediate body tips. Rollback previews use these
native meshes; feature selection maps to its output body. Body visibility/rename,
transforms/materials, local study save/open and undo remain connected. Native
parameter edits, suppression and reordering belong to the downloadable CAD source;
the gallery does not run a CAD evaluator or fake those operations.
The Document header/duplicate Scene tree is removed. File menu sits beside the
filename in the transparent header. The left card matches the right card at216px
(206px compact), with shared edge/keyboard resizing and default reset.
840 tests /161 files, focused native-preview/document tests, typecheck, library and
production builds pass. Native full rebuild,66 tips and a sketch-radius edit's
exact volume change pass. Development/frozen/live browser checks cover scrolling,
selection,visibility/undo,rollback,downloads,resizing and responsive widths.
All3545 frozen installed files and727 code/asset sources match; task-card restoration
handoff hashes are preserved. UI-only generation `aether-ui-model-features-20261017-r1`
is active at8780/ui and existing5215 preview. Marker/config/plist guards and service
health/readiness pass; other frontends/workers/database process unchanged. No full
store audit or CAD deployment is claimed; no Git push. Evidence:
`.verification/model-feature-demo-2026-10-17/RESULTS.md`.

**Model Studio task cards installed —2026-10-17:**
Named component/work cards, progress rings, Completed sections and automatic hiding
of finished cards now accompany the restored bottom task composer. Filters reveal
completed cards; users can create/rename cards, choose the new-task destination and
move tickets between cards. Single-line rows and separate Comments remain.
Window-local mockup only.28 focused tests/types/build and narrow browser checks
pass; combined full suite840 passes. Combined generation
`aether-ui-model-features-20261017-r1` is active at8780;5230 serves the same frozen
frontend. All3545 files/scoped sources verified; other apps/native data unchanged.
Evidence: `.verification/model-review-task-cards-2026-10-17/RESULTS.md`.

**Model Studio task management installed —2026-10-17:**
Tasks now uses one compact row per ticket, with aligned assignee/date/status/actions
and truncated titles that open full details. All six sample tasks appear together;
chat messages, assistant receipts and the task composer are removed. New task opens
the shared title/status/assignee/due-date dialog; counts, filters, sorting, completion
and canceled drafts work. Comments keeps the conversation layout.
27 focused existing/adapted tests, types/build and actual narrow browser creation,
long-title, status-menu and detail-dialog checks pass. All3543 frozen installed files
and scoped source hashes match. UI-only generation `aether-ui-model-review-20261017-r3`
is active at8780/ui; the existing5230 preview is refreshed. Configuration guards and
before/after readiness/health pass; other apps, database process and data paths stay
unchanged. No full-store audit claimed (earlier Busy diagnostic retained), no Git push.
Evidence: `.verification/model-review-tickets-2026-10-17/RESULTS.md`.

**Model Studio review mockup installed — 2026-10-17:**
At Jonathan's request, the verified Comments/Tasks mockup is now installed at
`http://localhost:8780/ui/?demo=plasticity-studio&presentation=window`.
Private generation `aether-ui-model-review-20261017-r1` contains all3543 exact
previously tested frozen files. Marker/config/plist equality, frontend hashes,
database-process identity and service readiness/health pass. Only the UI frontend
changed; binary, other applications, workers, sessions and database paths remain.
The optional existing full-store audit timed out and then returned Busy before any
switch; no full-store verification is claimed. The guarded UI-only promotion
completed with ready/health checks before and after. Existing admin authentication
is retained; the in-app browser's unauthenticated session redirects to sign-in.
Refresh an already signed-in UI window to load the update. No Git push occurred.
Evidence: `.verification/model-review-conversation-2026-10-17/installed-report.json`.

**Shared feature tree — 2026-10-17 (UI135 / frozen r43 preview):**
Aether UI now owns a content-only `FeatureTree`, common capability-driven context
menu, feature-type icons and Default geometry / Features / Parts composition.
The sample demonstrates independent hidden/suppressed/rolled-back states, row
visibility, rename, folders, drag/menu reordering, rollback drag/keyboard, type/name
filtering and protected references. CAD-like wheel/enclosure browsers consume the
widget; imported-object browsers use its common menu contract. Application-owned
editing, rebuilds, dependencies and other unconnected services stay disabled.
CAD source consumes the shared menu/type icons and dispatches its existing validated
operations; rollback indices use real document history, independent of folder layout.
No product engine semantics were added to shared UI. UI135 and the peer-only
session150 archive are local packages; no CAD frontend or worker was installed.

CAD verification: 1,941 tests pass; 35 native/integration tests skip as configured.
Production frontend/automation builds and the five adapter tests pass.

Shared verification: 836 tests, final 51 affected tests, TypeScript, gallery/library
builds and 533-file package verification pass. Eight frozen/live browser flows pass
with dark/light screenshots and no page errors; 3543 frozen files and 812 source
hashes match. Preview: `http://127.0.0.1:5215/?review=feature-tree-r43#tab=widgets&section=showcase-trees-hierarchies-every-variant-side-by-side`.
Native promotion stopped before cutover because its read-only verify-store check
exceeded 60 seconds. Existing installation readiness/health pass. No server stop,
product deployment, database modification, commit or remote publication occurred.
Evidence: `.verification/feature-tree-standard-2026-10-17/`.

**App header content and pin settings — Aether UI 20261017-r42:**
CAD, Animation and Map header examples now match the transparent reference's
content hierarchy while retaining their standard surface and border: app/document/
workspace left; command search, utility icons and named account right. Settings →
Header replaces ellipsis customization with per-app icon selection and ordering.
Legacy preferences are retained, unavailable pins preserved, and fixed Settings/
account remain reachable. The standard settings window uses the overlay host;
selecting pins does not run commands. Narrow/crowded examples scroll without
workspace overlap. Shared UI alpha.134 packaged; product dependency pins unchanged.
Final 13 focused tests, types, gallery/library builds and archive checks pass.
Full run: 820 passes, one existing WorkspaceAgent timing failure; that complete
12-test file passes in isolation. Frozen Chromium verifies six interaction flows,
18 default geometry cases, four all-pins widths, reload/cross-tab/legacy preferences,
keyboard and clipboard behavior, dark/light screenshots, and no page errors.
UI-only update: 3543 installed files/799 sources, store equality, readiness/health
and exact live 5215 preview verified. Native binary/workers/other apps/sessions/
database retained. No foreground/authenticated walkthrough, commit or publication.
Evidence: `.verification/header-content-settings-2026-10-17/RESULTS.md`.

**Header logos filed as assets — Aether UI 20261017-r41:**
Application header logos now live in Icons & Assets beside application icons and
app/system tool packs. Header containers remain in Overlays. All nine families,
18 light/dark variants, size choices and37 SVG/PNG/ZIP downloads are retained;
old bookmarks and saved collections resolve correctly. Catalog, Section placement,
existing assertion and WIDGETS updated. UI133/assets24 unchanged.
Types/build and frozen browser routes/downloads/size/legacy collection checks pass;
screenshot reviewed, no page errors. Full run818 passes; the one existing async
Model Studio comments lookup passes in the31-case focused rerun. All3543 installed
files/796 sources/store equality/readiness/health and exact5215 preview verified.
Native binary/workers/other apps/sessions/database preserved. No foreground or
authenticated walkthrough, commit or remote publication.
Evidence: `.verification/header-logo-assets-2026-10-17/RESULTS.md`.

**Functional showcase categories and left app navigation — Aether UI 20261017-r40:**
Thirty studio specimens now sit in eight functional categories. All five studio
feature trees join Lists & trees; inspectors, appearance, timelines, collaboration,
revisions, viewport controls and Measure join their corresponding sections. Source
captions remain, but reference-only headings/disclosures are removed. Legacy links
resolve to the relocated controls; saved mixed collections expand to their new
categories. Standalone demos and approved container ownership are preserved.
The requested AppNavigationBar variant places its rounded selection group directly
after identity on the left, reserving the right for utilities, Share and account.
Narrow layouts retain a scrollable second navigation row. The Share gallery action
is explicitly a presentation preview. Other header variants are unchanged.
All 819 tests in 158 files, final typecheck, gallery/library builds and UI alpha.133
archive validation pass. Frozen browser checks cover all 30 specimens, old links,
selection/editing, header keyboard/actions and 320–1440px header layouts. Screenshots
reviewed; no page errors. Assets24 and product dependency pins unchanged. All 3543
installed files/796 source hashes, store equality, readiness/health and exact 5215
preview verified. Native binary, workers, other apps, sessions and database retained.
No foreground/authenticated walkthrough, commit or remote publication.
Evidence: `.verification/showcase-functional-categories-2026-10-17/RESULTS.md`.

**Model Studio standard tree host — Aether UI 20261017-r39:**
The scene browser already uses the approved TreePanel/TreePanelSplit. Its floating
host had only200px usable content and an extra7px horizontal inset. Scoped CAD CSS
now removes the extra inset and permits the reference's306px content width, scaling
down before reaching the centered modeling tray. Normal desktop labels fit fully;
compact/mobile widths and the app theme remain. Shared rows, selection, filters,
visibility, divider, data and commands are unchanged. No new tree features added.
All816 tests/157 files, types/build and frozen Chromium checks pass. Direct specimen
comparison matches content width, row/font/icon/filter/heading metrics exactly.
Selection/hide-show/filter/hierarchy/splitter plus wide/intermediate/short/mobile
and auxiliary-card toolbar clearance pass; screenshots reviewed, no page errors.
UI132/assets24 unchanged. Installed3543 files/791 sources/store equality/readiness/
health/exact5215 preview verified. Binary/workers/other apps/sessions/database
preserved. No foreground/authenticated walkthrough.
Evidence: `.verification/model-tree-host-2026-10-17/RESULTS.md`.

**Model Studio XYZ placement — Aether UI 20261017-r38:**
The selected-part XYZ readout moved from the document sidebar to the spare gap
16px left of the center modeling tray, aligned with its buttons. It uses no new
frame and never shifts the tools. Actual available/text width controls visibility,
including resized windows, auxiliary cards and longer coordinates. Complete live
values remain intact; the editable Properties fields are unchanged. The document
sidebar uses the released vertical space. Other demo layouts are unchanged.
All816 tests/157 files, types/build and frozen Chromium live-value, exact placement,
content-fit/recovery, auxiliary/footer and wide/short/mobile checks pass. Screenshots
reviewed; no page errors. UI132/assets24 unchanged. Installed3543 files/791 sources,
store equality/readiness/health/exact5215 preview verified. Binary/workers/other apps/
sessions/database preserved. No foreground or authenticated walkthrough.
Evidence: `.verification/model-position-readout-2026-10-17/RESULTS.md`.

**Model Studio workspace controls — Aether UI 20261017-r37-final:**
The top floating tray now selects Design / Render / Simulation, with contextual
controls replacing redundant identity, document menu and filename. Design uses
real display styles and construction planes. Render opens existing materials and
shared environment controls for live exposure/ground shadows, with canonical preset
reset. Simulation is an explicit preview with disabled Run and no fabricated solver
or results. Switching preserves model edits and document state. Existing header,
floating auxiliary card and bottom trays remain; narrow layouts keep the selector
visible. Render settings are local view preferences, outside study-file persistence.
UI132/assets24 unchanged. Final816 tests/157 files,17 focused cases, types/build and
frozen Chromium contextual/real-render/state/search/responsive workflows pass.
Initial asynchronous comment test race fixed by awaiting the actual resolve/reopen
control. Installed3543 files/790 sources/store equality/readiness/health/exact5215
preview verified. Binary/workers/other apps/sessions/database preserved. No foreground
or authenticated walkthrough. Evidence: `.verification/model-workspace-controls-2026-10-17/RESULTS.md`.

**Floating auxiliary card — Aether UI 20261017-r36-final:**
The CAD Model Studio Comments/Tasks, AI and Revisions host now uses the approved
aui-float frame, matching the scene browser's border, surface,10px corners and
shadow. The card is inset20px under the transparent56px header and from the left,
with22px bottom clearance. Mobile uses12px side insets and80px bottom clearance so
panel toggles remain available. Empty host margins pass pointer input through;
content retains existing state, scroll and close/focus behavior. Other demos unchanged.
UI132/assets24 unchanged. Types/build and exact frozen Chromium frame parity,
three panel workflows/drafts/scroll/close/focus and desktop/short/mobile checks pass.
Full814 tests pass; one unrelated WorkspaceAgent receipt timing failure passes in
its complete12-test isolated rerun. All16 Model Studio cases pass. Installed3543
files/788 sources/store equality/health/readiness/exact5215 preview verified.
Binary/workers/other apps/sessions/database preserved; no foreground/authenticated
walkthrough. Evidence: `.verification/model-floating-auxiliary-2026-10-17/RESULTS.md`.

**Transparent CAD Model Studio header — Aether UI 20261017-r35:**
The CAD demo now uses the approved transparent DocumentBar across the full window,
with its live study name/workspace and Aether CAD identity above the scene.
The viewport continues behind the unframed header. Document controls stay in the
left sidebar; panels clear the fixed 56px header and bottom trays remain intact.
Shared command search/Command-K dispatch existing model and file actions; workspace
properties and Help reuse existing dialogs. The account is explicitly local, with
connected share/notification controls unavailable. Other demo layouts are unchanged.
UI132/assets24 unchanged. Types/build and frozen Chromium metadata/search/model,
review/footer and 1440×960,1100×480,390×640,320×568 checks pass; screenshots reviewed.
Full suite:814 passed, one unrelated WorkspaceAgent host-cancellation timing failure;
that complete file passed all12 tests in isolation. All16 model tests passed.
Installed3543 file/788 source hashes, store equality, readiness/health and exact5215
preview pass. Native binary/workers/other apps/sessions/database preserved.
No foreground or authenticated walkthrough.
Evidence: `.verification/model-transparent-header-2026-10-17/RESULTS.md`.

**Full-cell auxiliary toolbar highlights — Aether UI 20261017-r34:**
Both bottom trays in Model Studio, Sketch, Map and IO now use equal edge-to-edge
40px action cells inside42px rows, matching the slim sidebar's active blue fill
and6px corners. Removed composition padding/gaps around the smaller square buttons.
Existing commands, toggle/focus/hover behavior, central40px tools and top28px
buttons are preserved. Touch targets retain44px minimums with horizontal overflow.
CSS-only gallery change; UI132/assets24 unchanged. Full814 tests/157 files, types/
build and four frozen Chromium active-cell metrics/toggles/keyboard checks pass;
1100×480,390×640 and touch verified, screenshots reviewed, no page errors.
UI-only r34 installed:3543 file/786 source hashes, store equality, readiness/health
and exact5215 preview pass. Binary/workers/other apps/sessions/database preserved.
No foreground Safari or authenticated/physical walkthrough.
Evidence: `.verification/auxiliary-trays-2026-10-17/RESULTS.md`.

**Comments and Tasks sidebar — Aether UI 20261017-r33:**
Model Studio, Sketch, Map and IO share Comments / Tasks SegmentedControl tabs,
matching the inspector Display / Properties control, inside the existing sidebar.
Reused DocumentCollaborationPanel's standard comments and ActionItemsView rather
than custom note cards. Official CAD notes/action-item concepts supply the reference.
Gallery-only styles align fields, typography, separators and spacing to Model Studio;
widgets remain unframed. Comment replies/resolution/filtering and task creation,
editing/search/status/assignee/due controls operate on per-window local review data.
Drafts, filters and items survive review, AI/history and close/reopen switches.
Content scrolls while tabs/Close remain visible. Local scope is explicit; review
items are not Studio collaboration or included in study-file downloads.
Full814 tests/157 files,25 focused and final15 panel cases pass; types/build and
four frozen Chromium workflows at1440×960,1100×480 and390×640 pass. No page errors.
UI132/assets24 unchanged;3543 installed files/786 sources/store equality/readiness/
health and exact5215 preview verified. Native binary, workers, other apps, sessions
and database preserved. No foreground/authenticated/physical walkthrough.
Evidence: `.verification/demo-review-2026-10-17/RESULTS.md`.

**Standard demo File menus — Aether UI 20261017-r32:**
Model Studio, Sketch, Map and IO now follow official CAD's document-menu ordering
and groups using shared Menu/Dialog/FieldRow components. Working local Save/Open,
browser recovery, details/rename, workspace properties, independent-copy download,
Export, Print and guarded Close; saved study files preserve editable objects and
metadata and are validated before replacing state. Studio-only commands and fixed
units remain visible with explanatory disabled reasons. Sample actions are grouped
last. All file triggers share the menu; long menus scroll within short windows.
No production document format, CAD command implementation or public package change.
UI132/assets24 retained. Full810 tests/156 files, final types/build and four frozen
Chromium download/reopen/recover/edit/invalid-file/responsive flows pass; print media
checked, physical Print not exercised. UI-only installation3543 files/782 source
hashes/store equality/health/readiness/5215 exact preview pass. Binary, workers,
other apps, sessions and database preserved. No foreground/authenticated walkthrough.
Evidence: `.verification/demo-file-menu-2026-10-17/RESULTS.md`.

**Model Studio app family — Aether UI 20261016-r31:**
Three separate workspace demos now appear in Apps: Aether Sketch Studio
(`sketch-studio`), Aether Map Studio (`map-studio`) and Aether IO Studio
(`io-studio`). Shared Model Studio theme, logos, floating toolbars, detached
sidebars, split trees and document panels frame original speaker vector,
projection-pavilion and controller PCB artwork. Selection, position/color/opacity,
visibility, pan/zoom/fit, comments, footer and SVG export work locally. Sketch adds
basic shapes/stroke edits; Map animates a light pattern; IO toggles copper traces.
Assistant is visibly disconnected and history uses the approved read-only fixture.
No product engine, hardware, AI-provider, document-format or public package change.
UI132/assets24 retained. Six new tests and six launcher tests pass; full suite has
800 passes and two existing agent receipt timeouts. The affected file rerun passes
11/12; the remaining receipt case passes alone. Final types/build and three frozen
Chromium routes/launchers, editing/navigation/export/panel/responsive checks pass.
42px trays remain visible at1100×480;390px panels accessible. Three desktop and
three short-window screenshots retained. UI-only installation:3543 files/775 source
hashes/store equality/health/readiness/stable preview verified; native binary,
workers, other apps, sessions and database preserved. Mac locked; no foreground,
Safari, authenticated or physical walkthrough and no new user browser tabs.
Evidence: `.verification/model-studio-apps-2026-10-16/RESULTS.md`.

**Model Studio reusable assets and CAD adoption — Aether UI 20261016-r30:**
UI alpha.132/assets alpha.24 export unframed TransformFields and SurfacePresetPicker,
generic pointer arbitration, and Model Studio rendering/material recipes. The demo
consumes these; its interface/viewport themes are catalog presets. Original Scifirobot
artwork is preserved as a shared generator and seven-group/113-mesh GLB, downloadable
from the widget showcase. CAD source adds the Model Studio environment/lighting and
six finishes through its existing stores and material library; save/restore/reload
verified. A real viewport shadow-toggle failure was fixed with stable shadow resources.
CAD retains UI88/assets10 peer compatibility, importing the existing assets24 archive
through the model-studio-assets dependency alias. Existing CAD modeling, selection,
measurement, sections, files, agents and Studio history were audited and retained.
UI796 full +18 final focused tests pass. CAD1935 full pass/35 native tests skipped;
15 final focused tests after the shadow fix, final types/builds and actual renderer
browser checks pass. CAD reflection/floor remain its own implementation, not pixel-
identical to the demo. UI-only installation:3543 files, source/store/health/preview
verified; native binary/workers/other apps/session/database preserved. CAD integration
is source/local-preview qualified, not installed with concurrent engine work. No new
foreground tabs, authenticated workflow or deferred MCP benchmark execution.
Evidence: `.verification/model-studio-adoption-2026-10-16/RESULTS.md`.

**Unframed widgets and matching sidebar tray — Aether UI 20261016-r29-final:**
Widgets inherit their host surface. Removed outer frames from native Layer Stack,
hardware/component specimens, shared table/assistant/material/import/action widgets,
workflow form compositions and gallery list/property/history/CAD-content wrappers.
DashboardCard and reference PanelCard have explicit contentOnly composition while
their default container presentation is preserved. Panel/PanelCard anatomy examples
move to Overlays → Floating windows. Approved TreePanel source is unchanged;
controls, internal groups, intentional cards, canvases and actual Overlay frames
retain their visual meaning. The shared slim sidebar strip now measures 42px with
20px glyphs, matching Model Studio's two bottom document toolbars; touch remains.
UI130/assets21; all 512 package entries match the immutable archive. Full suite:
793 tests/153 files pass. The final CSS sizing/filing changes are additionally
covered by 29 catalog tests/four files, final types/build and six frozen Chromium
flows. Audit covers 30 Widgets sections and 86 intended content surfaces; no outer
border/radius/shadow/fill on those surfaces. List selection, local form submission,
material editing, actual overlay frames and hosted trees pass. Sidebar and bottom
rows measure 42px at 1440×960, 1440×480 and 1100×760, including tab collapse/switch.
Dark/light lists, workflow and Model Studio screenshots reviewed; no browser/HTTP
errors. 3542 installed files/753 source hashes, store equality, readiness/health
and exact stable preview verified. Native binary, workers, other apps, sessions
and database remain unchanged. No foreground/Safari/authenticated walkthrough.
Initial r29 candidate was not promoted; only the final frozen build is installed.
Preview: `http://127.0.0.1:5215/?demo=plasticity-studio&review=widget-content-r29`.
Evidence: `.verification/unframed-widgets-2026-10-16/RESULTS.md`.

**Approved Model Studio tree — Aether UI 20261016-r28-final:**
Model Studio's browser now uses the approved TreePanel + TreePanelSplit layout:
Scene hierarchy above, actual Parts collection below, independent scroll areas
and the shared movable divider. Removed the smaller text/icon overrides and
count-only Parts footer. Standard cube/folder glyphs, hidden-state indicators and
visibility context menus match the reference. Selection and visibility project
the same live model in both collections. The CAD document header is retained.
The Scene inspector, parts overview and independent Model browser specimen reuse
the same composition. No camera, shared widget API or package-version changes.
UI129/assets21 retained. All 793 tests/153 files pass with one worker; final
TypeScript/build pass. Five frozen Chromium flows pass without page/HTTP errors.
Rendered metrics match the approved reference: 13px text, 24px rows, 16px icons.
Mouse-wheel checks reach the last row in both lists in short windows; divider,
selection/visibility/search, inspector/overview reuse and mobile containment pass.
Three screenshots reviewed. 3542 installed files/752 source hashes, store equality,
health/readiness and exact stable preview verified. Native binary, workers, other
apps, sessions and database unchanged. No foreground/Safari/authenticated run.
An initial r28 staging directory contained the prior build and was not promoted;
only the validated r28-final build is installed.
Preview: `http://127.0.0.1:5215/?demo=plasticity-studio&review=approved-tree-r28`.
Evidence: `.verification/model-studio-approved-tree-2026-10-16/RESULTS.md`.

**Approved Model Studio history widget — Aether UI 20261016-r27:**
Jonathan rejected the custom undo/redo/restore-state additions to Revisions.
Model Studio now renders the complete shared DocumentVersionPanel, including its
approved header actions, search, graph, context menu and legend. It uses the
existing read-only document-services showcase fixture, extracted for reuse and
explicitly labelled example history. The custom graph wrapper, undo/redo/restore
footer, local-state menu, selection summary and undo-to-version projection are
removed. The independent Model studio controls specimen uses the same widget.
Existing scene editing and undo/redo shortcuts remain independent. Shared widget
implementation and package versions are unchanged: UI129/assets21.
Final types/build pass. Full suite: 788 passed, four failures in unchanged
WorkspaceAgent, AnimationStudioDemo and FlowDiagramEditor tests; those files and
the affected/shared panel tests all pass with one worker (52 tests/five files).
Five frozen Chromium flows pass without page/HTTP errors, including read-only
history, scene independence, panel focus, specimen reuse and short/phone layout.
Three screenshots reviewed. 3542 installed files/752 source hashes, store equality,
health/readiness and exact stable preview verified. Native binary, workers, other
apps, sessions and database unchanged. No foreground/Safari/authenticated run.
This supersedes r23's local session-history projection and restore behavior.
Preview: `http://127.0.0.1:5215/?demo=plasticity-studio&review=approved-history-r27`.
Evidence: `.verification/model-studio-approved-history-2026-10-16/RESULTS.md`.

**Open Overlays specimens — Aether UI 20261016-r26-final:**
All Overlays sections render imported/reference specimens openly alongside their
standard examples. Reference disclosures and separate reference wrappers are
removed; source captions, section identities, collection behavior and controls
remain. The dialogs column allows the 620px import window to fit and wraps
neighboring sections. Elements retains its existing presentation. Visibility does
not change approval of containers for product adoption.
Gallery-only; UI0.2.0-alpha.129/assets21 retained. All 49 imported specimens across
26 sections on 13 Overlays pages retain their identities, with zero hidden
specimens or reference wrappers. Four Chromium flows pass without page/HTTP
errors, including shared editing controls, narrow layout and Elements isolation.
Desktop and 1100px short-window screenshots reviewed. Full suite: 792 passed,
one unchanged WorkspaceAgent in-flight-operation timeout; all 12 tests in that
file pass separately. Final typecheck/build pass. The full suite preceded the
final gallery column-width CSS adjustment, verified by the final browser audit.
3542 installed files/752 source hashes, store equality, health/readiness and stable
preview verified. Native binary, workers, other apps, sessions and database remain
unchanged. No foreground/Safari/authenticated walkthrough. Initial r26 candidate
was not promoted; r26-final is installed.
Preview: `http://127.0.0.1:5215/?review=open-overlays-r26#tab=windows&section=showcase-dialogs-alerts`.
Evidence: `.verification/exposed-overlay-specimens-2026-10-16/RESULTS.md`.

**Visible dialogs and popovers — Aether UI 20261016-r25-final:**
Overlays → Dialogs & popovers shows the shared assembly dialog, confirmation
alert, properties popover and progress window together, already open. Standard
specimens have no launch buttons; their controls give local feedback while the
windows remain visible. Desktop columns wrap in narrower windows. Existing
Dialog/Popover/Progress links resolve to the combined family; collections keep
their existing section identities and focused views. Dialog and Popover gain
opt-in inline presentation using their actual shared markup/styles without modal
focus, scrims, portals, anchors or dismissal listeners. Normal overlay defaults
remain unchanged; ProgressOverlay uses its existing inline mode.
UI0.2.0-alpha.129/assets21; 512 archive files verified. 28 focused tests pass.
Full suite: 792 passed and one unchanged FlowDiagramEditor import-test failure;
all 11 tests in that file pass on isolated rerun. Final types, library and gallery
builds pass. The full suite began before the final inline alignment CSS cleanup;
the final frozen CSS passes five Chromium flows with no page/HTTP errors.
Light/dark desktop and 1100/900px short-window screenshots reviewed. 3542 installed
files/752 source hashes, store equality, health/readiness and stable preview match.
Native binary, workers, other apps, sessions and database unchanged. No foreground,
Safari or authenticated walkthrough. Initial UI128/r25 candidate was not promoted;
its archive remains preserved. Final UI129/r25-final is installed.
Preview: `http://127.0.0.1:5215/?review=visible-dialogs-r25#tab=windows&section=showcase-dialogs-alerts`.
Evidence: `.verification/visible-dialog-popovers-2026-10-16/RESULTS.md`.

**Standard floating feature windows — Aether UI 20261016-r24:**
Overlays → Floating + detached windows now shows the shared modeless FloatingPanel
and both approved FeatureWindow variants as standards. Standard opens with Mate,
its icon/title and accept/discard in the compact header. Compact opens with Sketch,
its icon/title header and bottom Cancel/Apply. Both reuse openFeatureWindow and
the same nine CAD feature body builders used by Widgets. Their content selectors
also offer property forms and information; generic form state and the frame are
retained when switching between those examples. Shared validation, Help, drag,
apply/discard and reopen are exercised. Feature content remains in Widgets.
Gallery-only; UI127/assets21 retained. 788 tests/152 files, 23 focused tests,
typecheck and build pass. Five frozen Chromium flows pass with no page/HTTP errors;
light/dark desktop and 1100/900px short-window screenshots reviewed. 3542 installed
files/749 source hashes, store equality, health/readiness and stable preview verified.
Native binary, product workers, other apps, sessions and database unchanged.
No foreground/Safari/authenticated walkthrough. Preview:
`http://127.0.0.1:5215/?review=floating-feature-variants-r24#tab=windows&section=showcase-floating-detached-windows`.
Evidence: `.verification/floating-feature-variants-2026-10-16/RESULTS.md`.

**Model Studio standard history graph — Aether UI 20261016-r23-final:**
Revisions uses DocumentHistoryGraph and the shared Versions and history styling
from the reference, with SearchField, branch/automatic/merge display controls,
connected rows, expandable changes, selection, legend and row-action Menu.
Main and its changes project the actual local undo states; there are no invented
named versions, timestamps or server calls. Selecting a historical state and
Restore state changes the scene through the existing undoable edit path. Selection
tracks the snapshot rather than a stale array index. Short panels scroll and
phone drawers remain contained. The standalone widget specimen shares the panel.
Audit: core controls and containers are shared; local comments list/composer,
material tile wrappers, chat styling and model-specific content/layout remain
custom. Do not claim every demo widget is a standard shared widget.
Gallery-only; UI127/assets21 retained. 785 tests/152 files and 15 focused tests
pass. Final typecheck/build and six frozen Chromium flows pass without page/HTTP
errors; desktop/short/phone screenshots reviewed. The full suite started before
final search-field CSS cleanup; final built CSS was verified in the browser.
3542 installed/749 source hashes, store equality, health/readiness and exact stable
preview verified. Native binary, workers, other apps, sessions and database
unchanged. No foreground/Safari/provider walkthrough. The initial r23 candidate
was not promoted; only r23-final was installed.
Preview: `http://127.0.0.1:5215/?demo=plasticity-studio&review=standard-history-r23`.
Evidence: `.verification/model-studio-standard-history-2026-10-16/RESULTS.md`.

**Model Studio right-drag menu fix — Aether UI 20261016-r22:** Right-drag
pans without opening Model actions. A stationary right click opens the menu once,
on release; browser contextmenu timing no longer launches it on button-down.
Movement is tracked throughout the gesture, so dragging away and back is still a
drag. Cancellation/blur discard the pending click; left selection/measurement,
Control-click and keyboard menu access are retained. Shared menus and camera
navigation bindings are unchanged. Gallery-only; UI127/assets21 retained.
All 783 tests/152 files, 23 focused tests, typecheck and build pass. Six frozen
Chromium flows verify actual pan/orbit rendering changes, early/late context-menu
events, returning to the starting point, stationary/keyboard menus and continued
61.09 cm measurement while panning. Three screenshots reviewed; no page/HTTP
errors. 3542 installed/748 source hashes, store equality, health/readiness and
exact stable preview verified. Native binary, workers, other apps, sessions and
database unchanged. No foreground/Safari/provider walkthrough.
Preview: `http://127.0.0.1:5215/?demo=plasticity-studio&review=context-drag-r22`.
Evidence: `.verification/model-studio-context-drag-2026-10-16/RESULTS.md`.

**Model Studio Measure popup — Aether UI 20261016-r21:** Measure now opens
in the shared draggable FloatingPanel, separate from Section view. The modeless
popup retains surface picking, live distance, world-space markers/line and Clear;
Close, Escape and the toolbar toggle end measuring and clear the points. Closing
returns focus to Measure. Pointer and arrow-key movement are constrained to the
available workspace, including chat/footer changes and short/phone resizing.
The independent Model studio controls specimen uses the same popup. Gallery-only;
UI127/assets21 retained. Measurement remains straight-line mesh distance in cm.
All 773 tests/151 files, 13 focused tests, typecheck and build pass. Five frozen
Chromium flows pass without page/HTTP errors, including a real 61.09 cm surface
measurement, pointer/keyboard movement, Section independence, close/reopen/Escape,
resize containment and Apps-popup launch. Desktop/moved/short/phone screenshots
reviewed. 3542 installed/746 source hashes, store equality, health/readiness and
exact stable preview verified. Native binary, workers, other apps, sessions and
database unchanged. No foreground/Safari/provider walkthrough.
Preview: `http://127.0.0.1:5215/?demo=plasticity-studio&review=measure-popup-r21`.
Evidence: `.verification/model-studio-measure-popup-2026-10-16/RESULTS.md`.

**Model Studio workspace/view rows — Aether UI 20261016-r20-qualified:** Matching
bottom rows span the side-panel widths. Left: Comments, AI chat, Revisions, Part
list. Right: Ground grid, Auto zoom, Section view, Measure. The left sidebar
switches between retained local comments, AI and actual session undo history;
restoring a prior state is undoable. Part list remains an independent footer.
Auto zoom fits visible geometry, including widely separated parts. Section view
clips meshes and edges by axis/offset/side with a world-space plane helper and
excludes removed surfaces from picking. Measure picks two surface points, draws
world-space markers/line and reports straight-line mesh distance in cm. Scene or
section changes clear stale points. Comments/history are local session data;
sectioning is an uncapped viewport cutaway, not exact CAD. New panel contents are
also available under Model studio controls. Gallery-only; UI127/assets21 retained.
All 773 tests/151 files, 13 focused tests, typecheck and build pass. Six final
frozen Chromium flows pass with no page/HTTP errors; desktop/short/phone, comments,
revisions, section and measurement screenshots reviewed. A separate wide-scene
visual check confirms Auto zoom contains a part moved to X=1000 cm and the robot.
3542 installed/745 source hashes, store equality, health/readiness and exact
stable preview verified. Native binary, workers, other apps, sessions and database
unchanged. No foreground/Safari/provider walkthrough. Initial r20 candidates
were not installed; only r20-qualified was promoted.
Preview: `http://127.0.0.1:5215/?demo=plasticity-studio&review=toggle-rows-r20`.
Evidence: `.verification/model-studio-toggle-rows-2026-10-16/RESULTS.md`.

**Model Studio independent chat and composer — Aether UI 20261016-r19:** AI chat
has its own full-height far-left sidebar beside the model workspace. The CAD
header and scene browser remain visible; viewport controls respond to the width
available beside chat, and the optional parts footer stays inside the workspace.
Phone layouts use a full-height chat drawer. Draft/history retention, selection
context, focus restoration and independent panel toggles remain. The rounded,
graphite composer follows the reference: attachment, Tools, response style, Voice
and send controls. Shared menus retain draft choices; local attachments can be
removed and their names are recorded on send. Tool choices do not execute AI calls;
Voice is disabled until a provider is connected. Gallery-only; UI127/assets21 retained.
10 focused tests, typecheck and gallery build pass. Full suite: 769 passed with one
unchanged WorkspaceAgent cancellation timeout; all 12 tests in that file passed
on isolated rerun. Eight frozen Chromium flows pass with no page/HTTP errors;
desktop, menu, short and phone screenshots reviewed. No foreground/Safari or
provider walkthrough. 3542 installed/743 source hashes, store equality,
health/readiness and exact stable preview verified. Native binary, workers,
other apps, sessions and database unchanged. The earlier r18 candidate was not
promoted; r19 combines the separate sidebar and reference composer.
Preview: `http://127.0.0.1:5215/?demo=plasticity-studio&review=chat-sidebar-r19`.
Evidence: `.verification/model-studio-chat-sidebar-2026-10-16/RESULTS.md`.

**Model Studio workspace toggles — Aether UI 20261016-r17:** The lower-left
undo/redo controls are replaced by Parts footer and AI chat toggles; frame and grid
remain. Shared DocumentTabBar provides a graphite full-width scene-parts row with
add, selection, next, overflow and overview, synchronized with the viewport and
inspector. The left chat retains the CAD header and uses shared AssistantPanel;
drafts/history survive toggling, with New chat and current selection context.
It is a local preview: sample questions read scene data, no AI provider or modeling
pipeline is connected, and arbitrary prompts receive an explicit no-provider
message. Undo/redo shortcuts and command search remain. Desktop/short/phone layouts
reserve footer height above host chrome. Gallery-only; UI127/assets21 retained.
All 769 tests/151 files, nine focused tests, typecheck and gallery build pass.
Six frozen Chromium flows cover footer/scene/undo, chat lifecycle/context/focus,
short/phone containment, host/no-host sizing and Apps-popup launch; no page/HTTP
errors. Screenshots reviewed; no foreground or authenticated provider walkthrough.
3542 installed/743 source hashes, store equality, health/readiness and exact stable
preview verified. Native binary, workers, other apps, sessions and database unchanged.
Preview: `http://127.0.0.1:5215/?demo=plasticity-studio&review=workspace-panels-r17`.
Evidence: `.verification/model-studio-panels-2026-10-16/RESULTS.md`.

**Demo window bottom sizing — Aether UI 20261016-r16:** Standalone demos now
use the available host app area instead of the full browser height or fixed
viewport positioning. Document tabs and bottom controls clear the Studio status
row; content-heavy/minimum-size layouts remain scrollable in short windows.
Gallery-only; UI127/assets21 retained. All 767 tests/151 files, typecheck and gallery
build pass. All 28 local concept/workspace routes passed Chromium sizing checks
at 1440×930 and 1440×480 with the real host status CSS applied as a fixture.
Reference Studio also passed without host chrome, footer document switching,
inspector scroll access and Apps-popup resize/overview interaction. No page or
HTTP errors. Full/short screenshots reviewed; no foreground/Safari or authenticated
product walkthrough. 3542 installed/742 source hashes, store equality,
health/readiness and exact stable preview verified. Native binary, workers,
other apps, sessions and database unchanged. Preview:
`http://127.0.0.1:5215/?demo=wheel-reference&presentation=window&review=demo-bottom-r16`.
Evidence: `.verification/demo-window-bottom-2026-10-16/RESULTS.md`.

**Centered Animation header — Aether UI 20261016-r15:** The Aether Animation
header specimen retains its approved icon/wordmark at the left, places the existing
workspace dropdown in DocumentBar's centered slot, and keeps app/user actions at
the right. Animate, Rig, Show and Hardware choices retain their behavior. CAD/Map
headers and production Animation are unchanged. Gallery-only; UI127/assets21
retained. Full suite: 766 passed and one unrelated WorkspaceAgent receipt-retry timeout;
all 15 tests in the agent/header files passed on isolated rerun. Typecheck and
gallery build pass. Five frozen
browser flows cover exact centering across choices, keyboard/focus, home reset,
sharing/account, light/dark presentation and narrow preview scrolling. No page or
HTTP errors. Screenshots reviewed; no foreground walkthrough. 3542 installed/741
source hashes, store equality, health/readiness and exact stable preview verified.
Native binary, workers, other apps, sessions and database unchanged. Preview:
`http://127.0.0.1:5215/?review=animation-header-r15#tab=windows&section=showcase-app-header-bars`.
Evidence: `.verification/animation-header-center-2026-10-16/RESULTS.md`.

**Model Studio sidebar header — Aether UI 20261016-r14:** Retained the CAD
wordmark, replaced the study subtitle with Scifirobot and a Main workspace badge,
and replaced the About chevron with the approved small borderless file hamburger.
The new menu reuses existing reset, export, About and return actions. Main is local
concept context, not a connected version selector. Full-window layout retained.
Gallery-only; UI127/assets21 unchanged. All 767 tests/151 files, seven final focused
tests, typecheck and gallery build pass. Six frozen-browser flows verify branding,
header containment, shared actions, keyboard/focus, edited-scene export/reset,
phone menu interaction and Apps-window exit; no page/HTTP errors. Header, desktop
and phone screenshots reviewed. 3542 installed/741 source hashes, store equality,
health/readiness and exact stable preview bytes verified. Native binary, other
apps, workers, sessions and database unchanged. No foreground walkthrough.
Preview: `http://127.0.0.1:5215/?demo=plasticity-studio&review=sidebar-header-r14`.
Evidence: `.verification/model-studio-sidebar-header-2026-10-16/RESULTS.md`.

**Full-window Model Studio — Aether UI 20261016-r13:** Model Studio fills
its window edge to edge with its floating panels directly over the live viewport.
Removed the outer showcase caption, margins, rounded frame and external footer;
command feedback stays inside the workspace. Direct and Apps-window launches use
the app title and resize without the former width/height limits. Gallery-only;
UI127/assets21 retained. All 767 tests across 151 files, typecheck and gallery build
pass. Seven frozen-browser checks cover resizing, transforms, undo/redo, primitive
creation/duplication, narrow panel toggles, workspace-window launch/exit and widget
specimens, with no page or HTTP errors. Desktop, phone, short and workspace-window
screenshots reviewed. Installed 3542 files and 741 source hashes match; store,
health and readiness checks pass. Native binary, other apps, workers, sessions and
database are unchanged. No foreground walkthrough. Preview:
`http://127.0.0.1:5215/?demo=plasticity-studio&review=full-window-r13`.
Evidence: `.verification/model-studio-full-window-2026-10-16/RESULTS.md`.

**App identity branding — Aether UI 20261016-r12:** Expanded navigation and
app headers use the existing approved wordmarks; collapsed/icon-only identity
uses each app's standalone A. Square AppIcon artwork remains in app drawers and
launch cards. ApplicationSidebar resolves registered names or an explicit app;
ApplicationIdentity defaults to wordmark; AppNavigationBar recognizes canonical
names. Custom branding stays caller-owned. Updated gallery navigation, concept
headers and IO identity; nearest-surface light/dark colors work in nested previews.
UI127/assets21.767 tests/151 files, typecheck, library/gallery builds and512 archive
file matches pass. Eight frozen-browser flows cover logo fit, collapse/persistence,
selection, themes, launcher icons and six concept launches/interactions. No page
or HTTP errors.3542 installed/741 source hashes, health/readiness and store equality
verified. Product pins/binary/workers/session/database unchanged; this release
updates shared UI and demos, not all product frontends. Screenshots reviewed; no
foreground walkthrough. Preview:
`http://127.0.0.1:5215/?review=app-branding-r12#tab=windows&section=showcase-navigation-sidebars-in-use-and-the-reference-configurations`.
Evidence: `.verification/app-branding-2026-10-16/RESULTS.md`.

**Compact standard feature headers — Aether UI 20261016-r11:** Standard
feature windows now use tinted icon/title headers with16px semibold sentence-case
titles and22px shared feature artwork. The original37px header height and green
Apply/red Cancel header actions are retained. All nine gallery editors supply
their existing ToolIcon. Long titles truncate before the actions and keep their
full tooltip. Body dimensions,300px width, fields/spacing, footer and Compact's
48px header/bottom actions are unchanged. UI126/assets21;765 tests/151 files,
typecheck, library/gallery builds and512 archive file matches pass. Seven frozen
browser flows compare all18 panels with pre-change dimensions, verify light/dark
surfaces, all nine action/reset/icon lifecycles, Enter/invalid selection, dragging,
Compact feedback and narrow long-title handling. No page/HTTP errors.3542 installed/
741 source hashes, health/readiness and store equality verified. Screenshots
reviewed; no foreground walkthrough. Preview:
`http://127.0.0.1:5215/?review=feature-header-r11#tab=widgets&section=showcase-cad-feature-editors`.
Evidence: `.verification/standard-feature-header-2026-10-16/RESULTS.md`.

**Lists and trees consolidated — Aether UI 20261016-r10:** Widgets → Lists &
trees is one review page and one sidebar entry. Existing lists/collections and
trees/hierarchies mount together once, including additional reference designs.
Existing section bookmarks, in-page jumps and focused collection members remain
valid. Gallery-only grouped-review configuration; no widget implementation or
shared package changes. UI125/assets21 retained.765 tests/151 files, typecheck
and gallery build pass. Seven frozen browser flows cover single navigation and
mounts, list selection/tree expansion, Previous/Next, search, old tree bookmarks,
saved collections and narrow containment, with no page/HTTP errors.3542 installed/
741 source hashes, health/readiness and store equality verified. Screenshots
reviewed; no foreground walkthrough. Preview:
`http://127.0.0.1:5215/?review=lists-trees-r10#tab=widgets&section=showcase-lists-collections`.
Evidence: `.verification/lists-trees-showcase-2026-10-16/RESULTS.md`.

**Unified demo workspace windows — Aether UI 20261016-r9:** All 32 Apps cards
now share one full-width LinkCard grid and Open workspace window action. Removed
per-card new-tab fallbacks and component hyperlink lists. A shared gallery launcher
opens resizable windows, focuses an already-open app without reloading its edits,
and handles blocked popups in a retry dialog. Workspace examples fill the window
without an extra showcase header; app return actions close launched windows and
leave the original Apps page intact. Four Studio-hosted CAD/IO cards use the same
action from installed UI; standalone previews retain the address dialog because
of the existing native origin boundary. No host policy or product engine changes.
UI125/assets21 retained (gallery-only).765 tests/151 files, typecheck, library and
gallery builds pass. All 17 local concept apps +11 workspace examples launched
in the exact frozen build with no page/HTTP errors; edit retention, navigation,
resize, close/return, blocked popup and Studio-boundary flows verified.3542
installed/741 source hashes, health/readiness and store equality pass. Automated
screenshots reviewed; foreground/authenticated product walkthrough not performed.
Preview: `http://127.0.0.1:5215/?review=demo-windows-r9#tab=apps&section=showcase-concept-applications-launchable-demos`.
Evidence: `.verification/demo-workspace-windows-2026-10-16/RESULTS.md`.

**Transparent app header — Aether UI 20261016-r8:** Added shared
DocumentBar variant="transparent": no header fill, borders, shadow or backdrop
filter, with fully opaque controls and one inset keyboard-focus edge. Existing
layout slots, dimensions and drag region are retained. The grouped independent
specimen under Overlays → Header bars has continuous light/dark workspace
previews and working local workspace, search/keyboard shortcut, review-link,
notification/help/account controls. Existing headers and apps remain unchanged.
UI125/assets21;764 tests/151 files,types/library/gallery builds,512 archive files
and eight frozen browser flows pass.3542 installed/739 source hashes, readiness,
health and store equality pass. Foreground unavailable: Mac locked; automated
interactions and light/dark/narrow screenshots reviewed. Preview:
`http://127.0.0.1:5215/?review=transparent-header-r8#tab=windows&section=showcase-app-header-bars`.
Evidence: `.verification/transparent-header-2026-10-16/RESULTS.md`.

**Studio document tabs — Aether UI 20261016-r7:** Added an opt-in shared
DocumentTabBar studio variant under Overlays → Navigation bars → Document tabs.
The dark full-width 50px row has 174px thumbnail tabs, 36px app-owned artwork,
two-line name/type labels, leading add, next-document and trailing overview
controls. Responsive overflow preserves the active tab; keyboard arrows/Home/End
and disabled-tab handling remain shared. Active/focus use one inset edge. The
independent specimen has local add/select/reset/overview actions beside existing
CAD/animation/reference designs. Existing apps and variants remain unchanged.
UI124/assets21;763 tests/151 files, types/library/gallery builds,512 archive files
and seven frozen browser flows pass.3542 installed/737 source hashes,
health/readiness and store equality pass. Foreground unavailable: Mac locked;
automated interactions and screenshots reviewed. Preview:
`http://127.0.0.1:5215/?review=document-tabs-r7#tab=windows&section=showcase-document-tabs`.
Evidence: `.verification/studio-document-tabs-2026-10-16/RESULTS.md`.

**Studio navigation variant — Aether UI 20261016-r6:** Added the shared
ApplicationSidebar studio variant beside the existing navigation designs under
Overlays → Navigation bars. Expanded232/collapsed72px, stacked96px A branding,
44px rows,24px glyphs, dark gradient surface and single-edge blue current/focus
states. The optional app-owned footer slot supports document/workspace/status
widgets; default settings/account behavior remains unchanged. Two independently
interactive specimens show collapse, selection, workspace and cloud preview
states. Navigation scrolls above the pinned footer. Shared cloud glyph added;
other artwork and production app pins retained. UI123/assets21; 760 tests/151
files,12 final focused tests,types/library/gallery builds,512 archive files and
seven frozen browser flows pass.3542 installed/735 source hashes, health/readiness
and store equality pass. Mac locked; screenshots and automated interactions
reviewed. Preview: `http://127.0.0.1:5215/?review=studio-nav-r6#tab=windows&section=showcase-navigation-sidebars-in-use-and-the-reference-configurations`.
Evidence: `.verification/studio-navigation-2026-10-16/RESULTS.md`.

**Navigation workspace concept — Aether UI 20261016-r5:** Added Aether
Navigation Studio on Apps. One shared ApplicationSidebar toggles between an
80px icon rail and 224px expanded navigation beside full-height Left, Center and
Right. No outer Header/Footer; both modeling and command/view toolbars stay
inside Center. Left has working Tabs/Features/Parts/Variables; navigation modes,
units, dimensions, documents, visibility, lighting, turntable and PNG export
reuse the live reference wheel. Device navigation preference persists; study
edits are session-only and modeling tools remain UI concepts. The original
reference and Header/Footer standard are retained. The 1140×600px desktop frame
scrolls in smaller hosts. 758 tests/151 files, 14 final focused tests, types/build
and seven exact frozen browser flows pass. Gallery-only: UI121/assets20 retained;
3542 installed and 731 source hashes, health/readiness/store equality verified.
Mac locked; foreground review unavailable, screenshots and browser interactions
reviewed. Preview: `http://127.0.0.1:5215/?demo=wheel-navigation&review=navigation-r5`.
Evidence: `.verification/wheel-navigation-2026-10-16/RESULTS.md`.

**Standard application layout — Aether UI 20261016-r4:** Added shared
`AppLayout` and `APP_LAYOUT_METRICS`: Header, Left, Center, Right and Footer.
Header contains app/workspace/user/share controls at a fixed 56px height. Both
sidebars span the body and use 280px defaults with 220–360px resize limits;
Center reserves at least 360px and contains its optional top/bottom toolbars.
Footer spans full width and follows content, with a 40px minimum and 30% height
cap. Sidebar widgets use 12px padding and 8px gaps. The updated wireframe has
working document selection, properties, toolbar toggles and Status/Documents/
Timeline footer examples. Existing WorkspaceShell behavior and app pins remain.
755 tests in 150 files pass serially; types/library/gallery builds, 510 package
files and six frozen browser flows pass. Two parallel runs hit unrelated agent
timing failures; isolated and full serial runs pass. UI121/assets20; 3542 installed
and 728 source hashes, health/readiness/store equality verified. Mac locked, so
foreground review unavailable; desktop/light/dark browser captures reviewed.
Preview: `http://127.0.0.1:5215/?demo=workspace&workspace=app-wireframe&review=layout-r4`.
Evidence: `.verification/app-layout-standard-2026-10-16/RESULTS.md`.

**Application header logos — Aether UI 20261016-r3:** Nine app-specific A
marks now have matching horizontal wordmarks, with bold Aether and lighter app
names. Studio, CAD, Animation, Map, Sketch, Vector, IO, Drive and UI each have
light/dark SVG and transparent PNG downloads, plus a ZIP. Original A bytes remain
unchanged. Shared `AppWordmark` and opt-in `ApplicationIdentity` support header
use and A-only collapsed mode. Review all variants together under Overlays →
Header bars → Application header logos at 28/36/40px. Three existing app header
specimens demonstrate integration; production app pins remain unchanged.
752 tests in 149 files, typecheck, library/gallery builds, asset/package checks
and frozen browser interactions/downloads pass. UI120/assets20 released locally;
3542 frontend and 724 source hashes, ready/health/store equality pass. Foreground
review was unavailable because the Mac was locked; screenshots were reviewed.
Preview: `http://127.0.0.1:5215/?review=logos-r3#tab=windows&section=showcase-application-header-logos`.
Evidence: `.verification/app-wordmarks-2026-10-16/RESULTS.md`.

**Installed Aether Reference Studio — Aether UI 20261016-r2:** Added a
separate close Train Cart Wheel reference: five header workspace modes, full
modeling ribbon, 19-item feature tree, full-height sidebars, compact inspector
and bottom document tabs, all composed from shared Aether containers and artwork.
Live deep-dish wheel and wheelset have dimension/radius/material/lighting edits,
unit conversion, visibility, hidden lines, section/bounds, camera controls,
turntable and PNG export. Custom properties/comments are local session data.
Independent controls are in Widgets; launch card is on Apps. Modeling tools and
feature history are UI concepts, not CAD operations. Original Wheel Studio kept.
748 tests/148 files, 17 final focused tests, types/build and 12 frozen browser
flows pass, plus live 1280px review. 3505 installed/674 source hashes, readiness,
health and store equality pass; UI119/assets18 and other apps retained. Preview:
`http://127.0.0.1:5215/?demo=wheel-reference&review=reference-r2`. Evidence:
`.verification/wheel-reference-2026-10-16/RESULTS.md`.

**Installed Aether Wheel Studio — Aether UI 20261016-r1:** Added the train
wheel concept to Apps with the standard full-height three-column body, shared
header/rail/toolbars/tree/inspector/document tabs and graphite tool artwork. Live
steel-blue wheel and wheelset assembly share editable profile parameters;
materials, lighting, opacity, cutaway, bounds, visibility, camera controls, notes
and PNG export work. Independent composed controls live under Widgets. This is
procedural preview geometry, not exact CAD evaluation; edits are session-only.
743 tests/147 files, final typecheck/build and twelve frozen browser checks pass.
Live1280px review caught and fixed outer-frame scrolling from hidden inspector
inputs; r38 was superseded before promotion.3505 installed/668 source hashes,
ready/health/store equality pass. UI119/assets18 and other products retained.
Preview5215: `?demo=wheel-studio&review=wheel-r1`. Evidence:
`.verification/wheel-studio-2026-10-15/RESULTS.md`.

**Installed full-height app wireframe — Aether UI 20261015-r37:** Added a
neutral three-column standard beside the existing layouts under Overlays → Window
layouts, with its full-window launcher on Apps. Shared WorkspaceShell sidebars
span the entire body height and align with the center toolbar. Optional header
and footer span all columns; toggles demonstrate every combination. Sidebar
resizing/collapse remain functional. Spotlight Studio now has explicit full-height
side columns, a center-width toolbar and a center-contained live render.
737 tests/146 files,22 focused checks, final types/build and seven frozen browser
flows pass. Actual bounding rectangles verify alignment; live1280px light/dark and
optional-bar review,480px Spotlight controls pass. UI119/assets18 retained;
3505 installed/660 source hashes, ready/health/store equality pass. Preview5215:
`?demo=workspace&workspace=app-wireframe&review=columns-r37`. Evidence:
`.verification/app-wireframe-2026-10-15/RESULTS.md`.

**Installed Aether Spotlight Studio — Aether UI 20261015-r36:** Added the
reference-inspired graphite concept to Apps with shared headers, floating ribbon,
feature browser, inspector, document tabs and live camera cube. The actual WebGL
scene has editable rounded enclosure geometry, raycast selection, part visibility,
physical finishes, a movable spotlight, filtered shadows, an illuminated grid,
turntable/orbit and scene-only PNG export. Three study tabs retain independent
in-memory edits; Widgets exposes the composed controls independently. This is a
procedural render concept, not a CAD kernel or production document format.
736 tests/146 files, final types/build and eleven frozen browser flows pass;
1600px/480px layouts plus live 1280px picking/lighting/scrolling reviewed. UI119/
assets18 retained;3505 installed/660 source hashes, health and store equality pass.
Preview5215: `?demo=spotlight-studio&review=spotlight-r36`. Evidence:
`.verification/spotlight-studio-2026-10-15/RESULTS.md`.

**Installed Aether Model Studio — Aether UI 20261015-r34:** Added the
Plasticity-inspired three-column concept to Apps, using approved compact sidebar,
floating toolbar, tree and field components. Original procedural 3D robot supports
orbit/picking, visibility, numeric/gizmo transforms and locks, primitive creation,
duplication/deletion, materials, undo/redo, camera views, construction grids and
JSON settings export. Independent widget specimens live under Model studio
controls. This is a gallery study, not an exact CAD kernel or production format.
731 tests/145 files pass, with14 final focused checks, final typecheck/build and
frozen desktop/480px browser flows. Real gizmo drag changes X to62.2cm and a single
Undo restores0. UI119/assets18 retained;3505 installed/652 source hashes and
health/store equality pass. Other products/runtime/data preserved. Preview5215:
`?demo=plasticity-studio&review=model-r34`. Evidence:
`.verification/plasticity-studio-2026-10-15/RESULTS.md`.

**Installed Aether UI 20261015-r33:** Apps now presents all demo applications
and ten workspace windows together. Includes the previously unlisted splash and
Workbench windows; removed scattered layout/viewport/electronics launch links.
Workspace popups have always-visible new-tab fallbacks; return links and old
bookmarks lead to Apps. Corrected three CAD paths that returned 404 on preview.
Studio rejects cross-origin launch requests, so previews offer Studio addresses;
installed Aether UI uses normal same-origin links. No security settings changed.
All22 local destinations and representative interactions pass browser review;
four Studio destinations verified through sign-in/return paths only, full
authenticated walkthrough remains user-deferred.724 tests/144 files, types/build,
3505 installed/644 source hashes and health/store equality pass. Gallery-only,
UI119/assets18 retained. Preview5215: `?review=demos-r33`. Evidence:
`.verification/demo-launch-audit-2026-10-15/RESULTS.md`.

**Installed Aether UI 20261015-r29:** Breadcrumb focus uses accent text and a
2px underline, with no outline, border or halo. The showcase marks one link as
focused; slashes and current-page labels stay unchanged. Overflow navigation and
Escape focus return remain intact. UI119/assets18; 717 tests/143 files,
types/gallery/package builds, 503 package matches and frozen/live browser checks
pass. 3505 installed/642 source hashes, health and store equality pass. Preview5215:
`?review=breadcrumbs-r29`. Other product pins unchanged; authenticated installed
walkthrough user-deferred. Evidence `.verification/breadcrumb-text-focus-2026-10-15/RESULTS.md`.

**Installed Aether UI 20261015-r28:** Choice cards and buttons use a single
focus edge. Choice pointer selection has no outer outline; keyboard radio focus
appears once on its card; nested content retains its own focus. Shared/pinned
button focus is inset, contrast-aware and immediate, with no animated outline.
UI118/assets18;717 tests/143 files,types/gallery/package builds,503 package matches,
frozen and live browser pointer/keyboard/light-dark/nested/narrow checks pass.
3505 installed/641 source hashes plus health/store equality pass. Preview5215:
`?review=focus-r28`. UI117/r27 superseded before promotion. Authenticated installed
walkthrough user-deferred. Evidence `.verification/single-edge-focus-2026-10-15/RESULTS.md`.

**Installed Aether UI 20261015-r26:** One borderless resting icon, three active
treatments (glyph color, rounded fill, full-cell fill), three sizes (28/36/40px).
Plain removed as a design; legacy Plain/default requests resolve to Rounded.
Class-only icon/menu/window controls and composer icons share the borderless
standard. Gallery compares all nine combinations. UI116/assets18;717 tests/143
files,types/gallery/package builds,503 archive files and frozen/live browser checks
pass.3505 installed/640 source hashes plus health/store equality pass. Preview5215
uses `?review=active-r26`. Older product pins unchanged; authenticated installed
walkthrough user-deferred. UI115/r25 was superseded before promotion. Evidence:
`.verification/icon-active-standards-2026-10-15/RESULTS.md`.

**Installed Aether UI 20261015-r24:** Rounded is now the approved default
IconButton appearance. The Standard group and Rest/Hover/Focus use the rounded
surface; the redundant Rounded variant row is removed. Legacy appearance="default"
follows the new standard, explicit alternatives and28/36/40px sizes retained.
UI114/assets18;717 tests/143 files,types/gallery/package builds,503 package files,
frozen desktop/narrow/light-dark/touch checks pass.3505 installed/639 source hashes,
health/store equality pass. Mac locked; independent exact-candidate browser used.
Authenticated walkthrough user-deferred. Preview5215 retained. Evidence:
`.verification/rounded-icon-standard-2026-10-15/RESULTS.md`.

**Installed Aether UI 20261015-r23:** Elements → Icon buttons now shows Small,
Medium and Large together in rounded/full-cell styles:28/20,36/20,40/24px button/glyph.
Shared IconButton size API and metrics match compact/floating toolbars and standard
sidebars; coarse-pointer targets remain44px. UI113/assets18;715 tests/143 files,
types/gallery/package builds,503 package files and frozen desktop/narrow/light-dark/
touch interactions pass.3505 installed/638 source hashes,health/store equality pass.
Mac locked; exact frozen candidate tested independently. Authenticated walkthrough
user-deferred. Preview5215 retained. Evidence:
`.verification/icon-size-standards-2026-10-15/RESULTS.md`.

**Installed Aether UI 20261015-r22:** Overlays → Window layouts now presents
both existing frameworks together: two-column general interface (left navigation
+ main workspace) and three-column application workspace (left + wider center +
right). Full-window links, existing Workbench preserved, center-only toolbar/dock.
Gallery-only UI112/assets18;712 distinct tests verified after catalogue assertions
updated, types/build and frozen Chromium desktop/narrow/light-dark checks pass.
3505 installed/634 source hashes,health/store equality pass. Foreground Mac locked;
exact frozen candidate tested independently. Authenticated walkthrough user-deferred.
Preview5215 retained. Evidence `.verification/standard-window-layouts-2026-10-15/RESULTS.md`.

**Installed Aether UI 20261015-r21:** All14 toolbar specimens together under
Overlays → Toolbars: floating bars/dock, ribbons, center tray and tool rails.
Missing native/tinted designs and command states now visible, labelled jump links
retain all four sections. UI112/assets18 unchanged;709 tests/types/build, exact
frozen desktop/narrow/light-dark browser,3505 installed/632 source hashes and
health/store equality pass. Frozen preview intentionally remains on127.0.0.1:5215
for direct review (script `.verification/all-toolbar-review-2026-10-15/preview.py`).
Restage from r21; authenticated installed walkthrough remains user-deferred.
Evidence: `.verification/all-toolbar-review-2026-10-15/RESULTS.md`.

**Installed Aether UI 20261015-r20:** New slim detached sidebar review variant
under Overlays → Sidebars. 216px width, equal full-span icon cells, compact fields,
top/bottom only, stable collapse anchors and retained edits. UI112/assets18;
703 tests/types/builds, frozen desktop/narrow/light-dark interactions,3505 installed/
632 source hashes and health/store equality pass. Existing designs/app consumers
retain their defaults. Evidence: `.verification/slim-sidebar-2026-10-15/RESULTS.md`.
Restage from r20; authenticated installed walkthrough remains user-deferred.

**Installed Aether UI 20261015-r19:** Bottom dock · collapsible tabs moved
from Sidebars to Floating toolbars and sized to the wider center column. Workspace
asset links and the documented three-column container rule match. Tabs, collapse
and values retained. Gallery-only UI111/assets18 unchanged; 697 tests/types/build,
frozen desktop/narrow/workspace browser checks, 3505 installed/630 source hashes
and health/store pass. Evidence:
`.verification/center-toolbar-dock-2026-10-15/RESULTS.md`.
Restage from r19; authenticated installed walkthrough remains user-deferred.

**Installed Aether UI 20261015-r18:** Collapsible navigation header added to
Overlays → Header bars. Captioned sidebar contents are horizontal; A hides the
entire strip to one icon and restores selection. Starts open, accessible hidden
state/keyboard toggle, narrow scrolling. Gallery-only UI111/assets18 unchanged.
697 tests/types/build, source/frozen browser,3505 installed/630 source hashes and
health/store pass. Evidence:
`.verification/horizontal-navigation-header-2026-10-15/RESULTS.md`.
Restage from r18; authenticated installed walkthrough remains user-deferred.

**Installed Aether UI 20261015-r17-final:** Header bars, Navigation bars,
Sidebars and Toolbars now show related designs together, with labelled sections,
jump links, visible references and individual wide-specimen scrolling. Deep links,
search and saved collections retain original section identities. Gallery-only:
UI111/assets18 unchanged; 695 tests/types/build, source/frozen browser, 3505 installed/
627 source hashes and health/store match. Evidence:
`.verification/grouped-design-review-2026-10-15/RESULTS.md`.
Restage from r17-final; authenticated installed walkthrough remains user-deferred.

**Installed Aether UI 20261015-r16-final:** Spacious removed from Feature editors;
Standard and Compact remain. Compact now shares Standard’s 300px width,12px body
text,26px controls and8px gaps while retaining rounded tabs/header/actions.
UI111/assets18;690 full tests,17 final focused tests,types/gallery/library builds,
frozen browser single-line label/value checks,3505 installed/627 source hashes
and health/store match. Evidence: `.verification/remove-spacious-2026-10-15/RESULTS.md`.
Restage from r16-final; authenticated installed walkthrough remains user-deferred.

**Installed Aether UI 20261015-r15:** Material Studio is a live 3D concept app
with independent material, transform, scene, lighting, shelf and preview widgets;
MaterialSwatch is independently catalogued under Elements. UI110/assets18 includes
the attributed CC BY 3.0 head scan. 690 tests/types/gallery and package builds,
frozen desktop/narrow interactions,3505 installed/626 source hashes and health/store
match. Evidence: `.verification/material-studio-2026-10-15/RESULTS.md`.
Restage from r15. Authenticated installed walkthrough remains user-deferred.

**Installed Aether UI 20261015-r14:** Standalone Concept app header under
Overlays → Header bars: slim neutral surface, white active pill, dropdown pages
and working compact utilities. Gallery-only composition of existing components;
UI109/assets17 unchanged. 686 tests/types/build, desktop/narrow frozen browser,
3504 installed/612 source hashes and health/store match. Evidence:
`.verification/concept-app-header-2026-10-15/RESULTS.md`. Restage from r14.

**Installed Aether UI 20261015-r13:** Actual CAD/Animation/Map app headers are
independently visible under Overlays → Header bars. Shared account presentation
slot preserves the host fallback; existing top navigation/header controls grouped
alongside. UI109/assets17; 684 tests/types/builds, frozen browser, 3504 installed/
609 source hashes and health/store match. Evidence:
`.verification/app-header-bars-2026-10-15/RESULTS.md`. Restage from r13.

**Installed Aether UI 20261015-r12:** Aether Avatar Studio demo composes the
existing floating sidebar and toolbar around original artwork, with scene/look
presets, framing, annotations, output ratios and PNG rendering/download. New
MediaPreview/ThumbnailPicker plus independent control specimens under Widgets.
UI108/assets17; 682 tests/types/builds, source/frozen desktop/narrow browser,
3504 installed/606 source hashes and health/store match. Evidence:
`.verification/avatar-studio-2026-10-15/RESULTS.md`. Restage from r12.

**Installed Aether UI 20261015-r11:** Reusable top app navigation composed in
DocumentBar, with rounded page selection, home and utility actions. Independent
Overlays specimen; Analytics defaults to top navigation and retains its sidebar
option in Settings. UI107/assets15; 677 tests/types/builds, frozen desktop/narrow
browser checks, 3502 installed/590 source hashes and health/store match.
Evidence: `.verification/top-app-navigation-2026-10-15/RESULTS.md`.

**Installed Aether UI 20261015-r10:** Aether Analytics launchable mockup, shared
comparison charts/gauges/rankings/compact tables, independent legend/status Elements,
and standard rail navigation; Analytics light/dark theme. UI106/assets15 archived.
674 tests/types/builds, source/frozen browser,3502 installed/587 source hashes and
health/store pass. Product pins unchanged; restage from r10.
Evidence: `.verification/analytics-dashboard-2026-10-15/RESULTS.md`.

**Installed Aether UI 20261015-r9-final:** Eleven independent workflow widget
specimens, five reusable Elements plus text-link buttons, and standard Aether Slate
light/dark themes. Existing DashboardCard/Menu/Popover/Dialog containers reused.
Shared UI105/assets14 archived; product pins unchanged. 667 full/23 focused tests,
types/builds, source/frozen browser, 3502 installed/564 source hashes and health/store
pass. Initial r9 was an unpromoted preview; restage from r9-final.
Evidence: `.verification/reference-workflow-widgets-2026-10-15/RESULTS.md`.

**Installed Aether UI 20261015-r8:** Sidebar Layers reuses the exact standalone
CAD Features/Parts composition: 10 initial feature/folder rows, two parts,
filtering, visibility, commands, split divider and linked item editing. Shared
UI104/assets12 unchanged. 659 tests/types/build, source/frozen browser,
3502 installed/539 source hashes and health/store pass. Restage from this marker.
Initial launchd registration recovered; retry accommodates the shutdown timeout.
Evidence: `.verification/sidebar-cad-tree-2026-10-15/RESULTS.md`.

**Installed Aether UI 20261015-r7:** Borderless glyph locks; slimmer automatic
sidebar tabs (36px/20px), taller Display/Properties selector and compact inspector
rows. Attached/detached dimensions match. Shared UI104/assets12; 658 tests/types/
builds, source/frozen browser, 3502 installed/539 source hashes and health/store
pass. Restage from current marker.
Evidence: `.verification/sidebar-reference-proportions-2026-10-15/RESULTS.md`.

**Installed Aether UI 20261015-r6:** Rounded and full-cell IconButton appearances
are independently showcased under Elements → Icon buttons. FloatingToolbar uses
the shared rounded variant. Shared UI103/assets12; 658 tests/final types/builds,
source/frozen browser, 3502 installed/538 source hashes and health/store pass.
Restage from the current marker.
Evidence: `.verification/icon-button-variants-2026-10-15/RESULTS.md`.

**Installed Aether UI 20261015-r5:** Floating command tools now span the tray,
with rounded blue selected buttons and a trailing evaluation capsule. Shared UI102
archive available; assets12 unchanged. 658 final tests/types/builds, source/frozen
browser and narrow layout checks, 3502 installed/537 source hashes and health/store
pass. Restage from the current marker.
Evidence: `.verification/floating-toolbar-fill-2026-10-15/RESULTS.md`.

**Installed Aether UI 20261015-r4:** Rounded WorkspaceRibbon/ToolSidebar text
category tabs and original ToolSidebar strip spacing restored. Shared UI101
archive available; assets12 unchanged. 658 tests/types/builds, frozen browser,
3502 installed/537 source hashes and health/store checks pass. Restage from the
current marker. Evidence: `.verification/rounded-toolbar-tabs-2026-10-15/RESULTS.md`.

**Installed Aether UI 20261015-r3:** Dark sidebar reference background now uses
#111827 sampled from the supplied image with its embedded color profile accounted
for. 658 tests/types/build, frozen browser, 3502 installed/537 source hashes and
health/store pass. UI100/assets12 unchanged; restage from the current marker.
Evidence: `.verification/dark-sidebar-reference-color-2026-10-15/RESULTS.md`.

**Installed Aether UI 20261015-r2:** All nine compact feature editors reuse the
standard bodies through shared FeatureWindow's compact variant. Header/colors,
full-width pill tabs and bottom Cancel/Apply retained. UI100 archive available;
assets12 unchanged. 658 tests/types/builds, browser, 3502 installed/537 source
hashes and health/store pass. Restage from the current marker before promotion.
Evidence: `.verification/compact-standard-bodies-2026-10-15/RESULTS.md`.

**Installed Aether UI r22, 2026-10-14:** Removed the three decorative dots and
reserved top strip from all four reference sidebars. Icon/name collapse remains.
649 tests/types/build, dev/frozen browser, 3502 installed/536 source hashes and
health/store pass. UI98/assets12 unchanged; restage from the current marker.
Evidence: `.verification/sidebar-no-dots-2026-10-14/RESULTS.md`.

**Installed Aether UI r21, 2026-10-14:** The captioned reference sidebar's icon
and name are one collapse/expand button. Overview remains navigation; the separate
collapse control is removed. Shared UI 98 archive available; assets 12 unchanged.
649 tests/types/builds, keyboard/persistence/browser checks, 3502 installed/536
source hashes and health/store pass. Restage from the current marker.
Evidence: `.verification/brand-sidebar-toggle-2026-10-14/RESULTS.md`.

**Installed Aether UI r20, 2026-10-14:** Captioned sidebar reference now retains
small group labels in the collapsed rail, with 40px A marks, uniform 18px icons,
matching reference palettes and unclipped navigation/aligned footers. Shared
UI 97 archive available; assets 12 unchanged. 649 tests/types/builds, browser,
3502 installed/536 source hashes and health/store pass. Restage from latest marker.
Evidence: `.verification/captioned-sidebar-reference-2026-10-14/RESULTS.md`.

**Installed Aether UI r19, 2026-10-14:** Compact reference editors now use rounded
panels, title-only headers, pill controls and one bottom action row. Popup/reopen
controls removed; samples apply/reset in place. 647 tests, final 8 focused,
types/build/browser and 3502 installed/536 source hashes/health/store pass.
UI96/assets12 and product pins unchanged. Restage from the current marker.
Evidence: `.verification/compact-feature-reference-2026-10-14/RESULTS.md`.

**Installed Aether UI r18, 2026-10-14:** Feature accessory rows are icon-only
state toggles; gray off / blue active, no inline help or geometry changes. Shared
UI96 archive is available; assets12 unchanged. 646 tests/types/gallery and package
builds, all 13 browser specimens, 3502 installed and 536 source hashes, health/store
checks pass. Product app pins are unchanged. Restage from the latest marker.
Evidence: `.verification/fixed-feature-accessories-2026-10-14/RESULTS.md`.

**Installed Aether UI r17, 2026-10-14:** Overlays is the shared container collection,
with neutral floating/editing specimens and explicit content/containment ownership.
646 full/17 focused tests, types/build/browser checks, 3502 installed hashes,
536 source hashes and health/store verification pass. UI95/assets12 unchanged.
Restage from the latest marker before promotion. Evidence:
`.verification/overlay-container-standard-2026-10-14/RESULTS.md`.

**Installed Aether UI r16, 2026-10-14:** Workspaces only composes independently
showcased assets, with source-page links and missing form/panel/welcome specimens.
643 tests/types/build, browser checks, 3502 installed hashes, 532 source hashes and
health/store verification pass. UI95/assets12 unchanged. Restage from the latest
marker before promotion. Evidence: `.verification/workspace-asset-reuse-2026-10-14/RESULTS.md`.

**Installed Aether UI r15, 2026-10-14:** Standalone sidebar/dock specimens and
Workspaces popup launcher directory.641 tests/types/build, source/frozen browser
checks,3502 installed hashes and health/store checks pass. UI95/assets12 unchanged.
Restage the latest marker before any promotion; preserve all other app entries.
Evidence: `.verification/standalone-workspace-demos-2026-10-14/RESULTS.md`.

**Installed Aether UI r14, 2026-10-14:** Navigation bars, Sidebars and Toolbars
share Windows & Overlays. Floating toolbars has its own reference page; old URLs
and collections preserved.637 tests/types/build/browser and3502 hashes/health/store
pass. UI95/assets12 and other apps/runtime/data unchanged. Restage latest marker.
Evidence: `.verification/window-controls-showcase-2026-10-14/RESULTS.md`.

**Installed Aether UI r13, 2026-10-14:** Larger default sidebar cells44px/icons26px
in both attached and detached trays; explicit Compact retained. UI95 archive
available.635 tests/types/builds/browser,3502 hashes/health/store pass. Other app
pins/runtime/data unchanged. Restage latest marker before promotion. Evidence:
`.verification/larger-sidebar-tabs-2026-10-14/RESULTS.md`.

**Installed Aether UI r12, 2026-10-14:** The inspector widget is independent on
Widgets; sidebar composition remains in context demos. 635 tests/types/build,
3502 hashes/health/store pass. Mac locked, visual inspection unavailable.
UI94/assets12 and other apps/runtime/data unchanged. Restage the latest marker.
Evidence: `.verification/standalone-inspector-2026-10-14/RESULTS.md`.

**Installed Aether UI r11, 2026-10-14:** Sidebar Layers now uses the approved
TreePanel with working collection commands and shared preview/inspector selection.
635 full / 12 final focused tests, types/build and browser checks pass; 3502 hashes,
health and store verified. UI94/assets12 and other apps/runtime/data are unchanged.
Restage the latest marker before promotion. Evidence:
`.verification/sidebar-layer-tree-2026-10-14/RESULTS.md`.

**Installed Aether UI r10,2026-10-14:** Unified selection cells and identical
attached/detached tray geometry. UI94/assets12 packages available.634 full/68 final
focused tests,types/builds/browser and3502 hashes/health/store checks pass. Other
app pins/runtime/data unchanged; restage this marker before later promotions.
Evidence: `.verification/unified-selection-cells-2026-10-14/RESULTS.md`.

**Installed Aether UI r8, 2026-10-14:** Command and compact document toolbar
variants released in Widgets → Toolbars; reusable UI92 available. 633 tests,
types/builds/browser and 3502 hashes/health/store checks pass. Other apps/runtime/data
unchanged. Evidence: `.verification/floating-toolbars-2026-10-14/RESULTS.md`.

**Installed Aether UI r7,2026-10-14:** Shared sidebar edge anchoring and larger
detached icons released. UI91 package available; 629 tests/types/builds/browser and
3502 installed hashes/health/store checks pass. Other apps/runtime/data unchanged.
See `.verification/sidebar-anchors-2026-10-14/RESULTS.md`.

**CAD Pierce topology candidate,2026-10-14 (not installed):** Exact Split/Trim
now preserve finite Pierce contacts on retained line/arc/ellipse/cubic/conic pieces.
Circle splitting chooses the actual containing arc; center and scaled control
references retain their meaning. Trimming away a contact removes its relationship
through ordinary Undo/Redo. Shared Aether UI and Part21/codec18 remain unchanged.

1,446 distinct cases/types/build/scoped lint pass:1,396 TypeScript,49 packaged native
service and1 exact STEP reopen. Four actual editor saves and32 operation fixtures
reach native checks.3507 frontend files,72 matching Python entries and77 scoped
hashes frozen; worker31cde3e6da84 is unchanged from interactive Pierce. Evidence:
`../Aether-CAD/.verification/sketch-pierce-topology-2026-10-14/RESULTS.md`.

Source-edge replacement still refuses orphaned downstream references; saveable
broken-reference recovery, solid-edge sources and full sketch parity remain open.
CUA is still locked; no browser bypass, installation, host/data/other-app change or
publication. Restage latest suite state before eventual qualified promotion.

**CAD interactive Pierce candidate,2026-10-14 (not installed):** The approved
sketch window now supports Shift+G/menu authoring, selected-target and repeated
picks, exact named source/intersection choices, unit-aware contacts and missing-
source repair. Source identities and target geometry share Undo/Redo/cancel/save;
no transient contact context is saved. Independent valid support faces remain
attached during Pierce repair; in-world surface picking is covered.

1,438 distinct automated checks, production types/builds and scoped lint pass.
Ten actual editor-generated documents rebuild through the packaged native engine;
three exact STEP reopens verify their independent volume and location. Part21/
codec18 unchanged;3507 frontend files,72 matching Python entries and67 scoped
hashes frozen. Worker31cde3e6da84. Evidence:
`../Aether-CAD/.verification/sketch-pierce-ui-2026-10-14/RESULTS.md`.

Actual Mac/CUA remains locked, so visual/browser qualification and installation
are pending. No host/data/other-app change or publication. Full sketch parity,
solid curved-edge sources and native equation-solver equivalence remain open.
Continue source work; preserve latest suite state before eventual promotion.

**Map surface automation candidate, 2026-10-14 (not installed):**
Eight surface channels now use shared keyframes and Time/LFO/audio/MIDI/body
modulation; corner radius and bend angle are newly keyframeable. Manual takeover,
range controls, Undo and locks use the canonical operation. Canvas/output share
motion inputs; picking, snapping, grouped bounds and inverse handle movement use
the same evaluated geometry. Mapping keeps calibration still. Surface MIDI
assignments feed controller lights, and source projections omit target motion.

1,084 distinct Map tests qualify through the final broad run and24 focused checks;
102 player and28 service tests pass. Types/builds/scoped lint, actual CLI/MCP/native
worker agreement, mounted handles/Undo and old-reader refusal pass. Frozen
`map-surface-automation-20261014-r1` contains3,511 verified frontend files and
matching format12 worker/CLI/Pi. map.surface.animate adds one command (16 total),
preserving all15 previous descriptors. Exact Android APK/schema23 host and
UI85/session148/assets8/sketch4 remain. Evidence:
`../Aether-Map/.verification/surface-automation-2026-10-14/RESULTS.md`.

Actual CUA remains locked. No install, restart, schema/TLS/data or other-product
change; installed Map remains body-modulation r1. Restage the latest suite marker
before coordinated promotion and browser/device/HTTPS/schema23 qualification.
Radius affects rectangular outlines; bend affects Repeat content, not Span.
Deterministic offline export, LAN discovery, specialized remaining surface channels
and the browser/device/performance matrix keep full parity open.

**Map aligned automation tracks candidate,2026-10-14 (not installed):**
Main/child timeline rows now align animated visual/source/shader/effect channels
under clips to the shared ruler/zoom/scroll/playhead. Base curves, repeated keys,
trim/media/shader/nested clocks and held intervals preserve canonical source-time
meaning. Double-click adds, drag commits once, arrows/Delete edit only keys;
cancellation, locks, stale gestures and ordinary Undo are checked.

1,053 distinct Map cases qualify through the broad run and final24 focused checks;
types/builds/scoped lint pass. Actual App Simple→Main→Undo→Simple works. Frozen
`map-automation-tracks-20261014-r1` has3511 verified frontend files. Format11
worker/CLI/player/15-command manifest bytes are unchanged from full-presets r1;
exact Android APK/schema23 host and UI85/session148/assets8 remain. Evidence:
`../Aether-Map/.verification/automation-tracks-2026-10-14/RESULTS.md`.

Actual CUA remains locked. No install, service/schema/TLS/data/other-app change;
installed Map remains body-modulation r1. Preserve latest suite state when
restaging for browser/device/HTTPS/schema23 qualification and coordinated
promotion. Broader surface automation, deterministic export, discovery and the
physical/browser performance matrix keep full parity open.

**CAD saved Pierce candidate,2026-10-14 (not installed):** Part21 stores a single
associative constraint with stable sketch-curve/branch references; temporary contact
context is never saved. Source edits, dependency/suppression, expressions, shared
editor reopen/plane changes, resolved region selection and independent native
source/target validation are integrated. Codec18 and old-reader refusal protect
portable files.1,666 distinct automated cases, types/build/scoped lint, actual
native/project/STEP and immutable-reader checks pass. Frozen candidate:3507 frontend
files,72 matching Python entries,52 scoped hashes; worker b8be17aec04f.

Read `../Aether-CAD/.verification/sketch-pierce-integration-2026-10-14/RESULTS.md`
and INTEGRATION.md. New source-selection/repair controls remain unexposed; solid
curved-edge identity and full sketch parity remain open. Actual Mac/CUA is locked;
no browser bypass, installation, service/data/other-app change or publication.
Continue source UI work; restage latest suite marker before qualified promotion.

**Map full visual presets candidate,2026-10-14 (not installed):**
Format11 adds A/B/C full source/effect/visual-motion snapshots, cross-visual reuse,
Clear and deterministic Random in Simple/Advanced/Performance and agent commands.
Identity/timing/targets/order remain local; media used only by presets stays in
cleanup/export references. Legacy shader-only slots retain their semantics.
Actual App callbacks keep rapid preset actions individually undoable.

1,032 Map/147 files,101 player and27 service tests pass; types/builds/scoped lint
pass. Actual CLI/MCP/native-worker recall and format10-reader refusal pass.
Frozen `map-visual-presets-20261014-r1` has3511 verified frontend files and matched
format11 worker/CLI/Pi; exact prior Android APK/schema23 host retained.15 command
schemas and UI85/session148/assets8 remain; visual-edit description expanded.
Evidence: `../Aether-Map/.verification/visual-presets-2026-10-14/RESULTS.md`.

Actual CUA remains locked. No install, service/schema/TLS/data/other-app change.
Installed Map remains body-modulation r1. Restage from the latest suite marker;
coordinated frontend/worker/player promotion requires browser/device acceptance
and inherited schema23/HTTPS qualification. Global parameter tracks, broader
surface automation, deterministic export, discovery and physical performance
remain. Full parity is not claimed.

**CAD Pierce target-solving candidate,2026-10-14 (not installed):** a source/branch
reference now composes with point or finite curve coincidence in an immutable draft
solve. Distant curve seeds, dimensions/Fix, source updates and conflicts are checked;
isolated native Sketcher independently verifies the exact contact and fixed geometry.
258 distinct checks, types/build/lint and packaged native repeats pass.3507 frontend
files are unchanged;71 Python entries/6 scoped hashes frozen. Part20/codec17 unchanged.
Read CAD `.verification/sketch-pierce-solving-2026-10-14/RESULTS.md` and INTEGRATION.md.
Saved canonical constraints, native dependency/job integration, shared editing controls,
solid curved-edge identity and live browser/install acceptance remain open. CUA is
still locked; no UI exposure, installation, data/shared-package change or publication.

**Map color/choice automation candidate,2026-10-14 (not installed):**
Format10 adds real HSV/supported-alpha and held named-choice source automation
through the shared Simple/Advanced/Main/Performance and agent paths. Whole-color
manual takeover, channel-specific takeover, locks/Undo, source/nested clocks and
shader reverse/loop/freeze agree; 256-channel limits refuse additions without
losing existing assignments. RGB-only generators omit alpha; visual opacity
handles layer fading. Actual preset audit fixed pulsing-border aspect choices.

997 distinct Map checks,100 player and26 final service checks pass; types/builds
and scoped lint pass with two documented existing-pattern warnings. Actual
CLI/native-worker outputs agree; frozen format9 reader refuses10 without writes.
Frozen `map-color-choice-motion-20261014-r2` contains3511 verified frontend files,
matching format10 worker/CLI/Pi bundle and the exact prior Android APK/schema23
host. UI85/session148/assets8 and15 commands remain unchanged. Evidence:
`../Aether-Map/.verification/color-choice-motion-2026-10-14/RESULTS.md`.

Actual CUA still reports locked Mac. No installation, service/schema/TLS/data or
other-app change. Installed Map remains body-modulation r1. Browser/GPU/device
acceptance, inherited schema23+HTTPS qualification and coordinated frontend/
worker/player promotion remain open. Restage from the newest suite marker.
Global parameter lanes, broader surface automation, general visual presets,
deterministic export, discovery and the physical performance matrix remain;
full parity is not claimed.

**CAD Pierce foundation,2026-10-14 (not installed):** exact finite browser/native
curve-plane contacts and stable source/branch references pass192 distinct checks;
types/build/lint pass. Part20/codec17 unchanged.3507 frontend files match the previous
conic-handles candidate;70 worker Python entries and8 scoped hashes frozen. Read
CAD `.verification/sketch-pierce-foundation-2026-10-14/RESULTS.md`. Saved constraints,
editing controls, source-dependent native rebuilding and live browser/install
acceptance remain open; this is not completed Pierce or sketch parity.

**Map Android/Google TV candidate,2026-10-14 (not installed):**
Native Android/Google TV receiver now builds an installable local APK with
QR/manual pairing, receive-only native WebRTC, muted-by-default audio, remote
controls and lifecycle/reconnect cleanup. A delayed old-server reply cannot
overwrite credentials after changing server. Studio schema23 adds immutable
player/live_receiver kind and blocks offline assignment to live receivers.
Optional verified distribution schema2 adds the APK; the actual setup download
appears only when available. Legacy Pi/schema1 behavior remains compatible.

963 Map,18 Android JVM,25 service and37 native checks pass, including disposable
PostgreSQL migration/ACL/cast cases and actual frozen APK distribution loading.
Types/builds/changed-module lint pass; Android lint has four documented warnings.
Frozen `map-android-tv-20261014-r2` has3511 verified frontend files, matching
worker/Pi bundle, schema23 native host and debug-signed49MB APK. Map format9/15
commands and UI85/session148/assets8 remain unchanged. Evidence and exact hashes:
`../Aether-Map/.verification/android-tv-2026-10-14/RESULTS.md`.

**Not installed:** actual CUA still says Mac locked. Installed Map remains body-
modulation r1; no installed DB migration, host restart, TLS activation, user-data
change, other-app change, commit or publication. Schema23 migration plus HTTPS
LAN/browser/physical-TV acceptance are required before promotion. Restage from
the latest marker and preserve concurrent suite work. Android decoder/display/
audio/network performance has not run on a device; automatic discovery and the
remaining automation/effect/output/hardware matrix keep full parity open.

**CAD conic curvature candidate,2026-10-14 (not installed):** derived rho handles,
automatic entry/Enter and early formulas, linked-dimension edits, Fix/formula
protection, snap/Alt and corrected conic selection/colors pass626 distinct checks
across broad/final focused and native runs. Types/build/lint pass;3507 frontend
files/69 Python entries/21 scoped hashes frozen. Part20/codec17 worker is unchanged.
Read CAD `.verification/sketch-conic-handles-2026-10-14/RESULTS.md`; frozen QA server
is prepared for57829 but not started. Actual CUA remains locked. Browser/install
and full parity stay open; preserve latest Map/UI/native/data at eventual promotion.

**CAD conic authoring candidate,2026-10-14 (not installed):** Part20/codec17 adds
exact conic placement, editable scalar rho, real control nodes and ordinary
constraints/copies/projection/native rebuilding through the existing Aether UI.
1,352 distinct checks/types/builds/lint pass;3,507 frontend files/69 worker Python
entries/71 scoped hashes frozen. Read CAD
`.verification/sketch-conic-integration-2026-10-14/RESULTS.md`. Browser/install await
Mac unlock; direct rho handle, full constraint/topology/reference/offset coverage
and the wider parity matrix remain open. Older Part19/codec16 refuse new meaning.
Do not promote implicitly; preserve latest Map/UI/native/data and older candidates.

**Map QR pairing combined candidate,2026-10-14 (not installed):**
map-qr-pairing-20261014-r1 adds offline Pi QR generation, an authenticated scan-to-
pair form, shared manual pairing and actual Players return.958 app/99 player/
22 service tests, packaged QR execution, ten independent image decodes and native
read-only sign-in redirect checks pass. Types/builds/changed-module lint pass;
3511 frontend/matched player hashes verified. Worker/CLI/format9/15 commands and
native distribution shape unchanged. Mac still locked; physical/browser/install
acceptance pending. Installed Map remains body-modulation r1. Resume Map
`.verification/qr-pairing-2026-10-14/RESULTS.md`; restage from the latest suite
marker before a qualified promotion. Android TV/discovery and full parity remain open.

**Map live cast combined candidate,2026-10-14 (not installed):**
map-live-cast-20261014-r1 adds capture/lease cleanup, bounded reconnect, actual
connection diagnostics, pairing validation and Pi saved-show/autoplay fixes.
935 full +25 final focused app checks (936 distinct),62 player/22 service tests,
types/builds/lint and3511 frontend/matched player bundle hashes pass. Native
worker/CLI and15-command schema unchanged. Mac locked; browser/device acceptance
and promotion pending. Installed Map stays body-modulation r1. Resume Map
`.verification/live-cast-2026-10-14/RESULTS.md`; restage from the newest suite marker.

**CAD conic geometry foundation,2026-10-14 (not installed):** exact rational
quadratic rho curves now pass630 distinct sketch/native/package checks, including
split/trim/reversal, native Block, solids, STEP and FCStd round trips. Frozen worker
has69 matching Python entries; see CAD
`.verification/sketch-conic-foundation-2026-10-14/RESULTS.md`. Part19/codec16 and
the frontend remain unchanged: new conic authoring/file/constraint integration
is still required. This foundation does not supersede the previous ellipse
candidate's pending browser/install acceptance. Mac remains locked; full goal
active. Preserve latest Map/UI/native/data state when eventually promoting.

**Map source-motion combined candidate,2026-10-14 (not installed):**
map-source-motion-20261014-r1 adds14 source-specific motion channels and format9,
including inspector/Performance/agent integration and a matching player. It also
contains preceding MIDI, cube, visual-motion and library work.911 full app tests,
24 final focused,22 service and62 player tests/types/builds/lint pass;3511 frontend
hashes and matched worker/player artifacts verified. Frozen prior reader refuses9.
CUA remains locked; browser/device acceptance and promotion await unlock. Installed
Map stays body-modulation r1. Use Map `.verification/source-motion-2026-10-14/RESULTS.md`.
Always restage from the latest suite marker; preserve other apps and old candidates.

**CAD ellipse handle candidate,2026-10-14 (not installed):** visible full-ellipse
center/axis/rotation controls and exact constrained drag transactions pass504
sketch tests and10 packaged native checks.3,507 frontend files and matching
Part19/codec16 worker are frozen; earlier joined-region/Fix/spline work is included.
No schema/codec change in this unit. Browser/in-world/visual acceptance still
awaits Mac unlock. Resume CAD
`.verification/sketch-ellipse-manipulation-2026-10-14/RESULTS.md` and preserve the
latest Map/UI/native/data state when promoting a qualified combined candidate.

**Map MIDI + cube + motion + library candidate,2026-10-14 (not installed):**
map-midi-feedback-20261014-r1 adds explicit controller setup and MK1/MK2 LED
feedback to the earlier combined candidate.892 app/21 service tests, final
App/runtime12, types/builds and frozen3511 frontend/matching worker/player checks
pass. Catalog remains15 commands. Browser/physical-controller acceptance is
pending; CUA still reports Mac locked. Installed Map remains body-modulation r1.
Use Map `.verification/midi-feedback-2026-10-14/RESULTS.md`. Preserve earlier
candidates and restage from the newest suite marker before any promotion.
No app/data/server/other-product state was changed. Full parity remains open.

**CAD connected-region UI/file candidate,2026-10-14 (not installed):** Part19
and codec16 integrate the preceding native foundation with saved contributor
references, filled sketch/3D picking and approved Extrude/Revolve/Sweep/Loft
controls.1,015 distinct tests/types/builds pass;3,507 frontend files and the
matching worker are frozen. Mac lock still prevents live acceptance/install.
Resume CAD `.verification/sketch-connected-region-integration-2026-10-14/RESULTS.md`;
use its combined frontend/worker, which includes earlier Fix/ellipse/end-tangent
work. Earlier candidates are preserved. Never use a frontend-only promotion or
overwrite concurrent Map/UI/native/data state; re-read the installation marker.

**Map cube + motion + library candidate,2026-10-14 (not installed):**
map-cube-pose-20261014-r2 includes the cube pose/inside-out inspector and canonical
agent commands plus the prior motion/library packets.876 full app/21 service
tests, final App35 flow tests, types/builds and frozen3511 frontend/matching
worker/player checks pass. Mac lock still prevents browser acceptance/install.
Use Map `.verification/cube-pose-2026-10-14/RESULTS.md`; preserve earlier candidates
and restage from the newest suite marker before promotion. Installed Map remains
body-modulation r1. Full parity, receiver/controller and device gates remain open.

**CAD connected-region geometry foundation, 2026-10-14 (not installed):**
The exact joined-region adapter and native `sketch-region` boundary have 142
passing source/native/package cases. The frozen frontend/worker is evidence,
not an installable completed UI feature on its own. The newer integration
candidate above adds explicit references, Part19 and picker/FeatureWindow support.
The Mac is locked; actual browser acceptance remains pending. Resume from CAD
`.verification/sketch-connected-regions-2026-10-14/RESULTS.md`. Preserve earlier
Part17/18 candidates and the latest concurrent Map/UI installation state.

**Map motion + library candidate, 2026-10-14 (not installed):**
`map-visual-motion-20261014-r1` includes the expanded library plus format8 visual
opacity/placement curves and modulation across inspectors, Performance and Main
clip automation.854 distinct app/20 service/61 player tests pass.3511 frontend
files, matching worker and player installer are frozen. Mac unlock and actual
browser acceptance remain required; installed Map remains body-modulation r1.
Use Map `.verification/visual-motion-2026-10-14/RESULTS.md` for resume and restage
from the newest suite marker before any promotion. The earlier library-only
candidate is preserved; the newer cube-pose r2 candidate supersedes this combined build.

**Map visual library candidate,2026-10-14 (not installed):**41 generators,
155 presets/recipes and six original video loops are source-qualified.829 app/
19 service tests, decoded video and native shader checks pass. Browser acceptance
awaits Mac unlock. Frozen3511-file frontend, matching worker and player archive
are in `map-visual-library-20261014-r1`; see Map's
`.verification/visual-library-2026-10-14/RESULTS.md`. Preserve newer suite entries
by restaging from the latest marker before any future promotion.

## GitHub checkout locations — 2026-10-10

The active Studio server repository is `AetherStudio`. Independent app checkouts
are `Aether-CAD`, `Aether-Map`, `Aether-IO`, `Aether-Animation`, `Aether-Sketch`
and `Aether-Vector`, beside it. `projects.json` and `Aether.code-workspace` use
these exact names. Drive is built into `AetherStudio/drive`. Earlier lowercase
folder references below are historical names. The original `Aether Studio`
folder (with a space) is historical; the active native installation is described below.

GitHub origins now exist. No changes were pushed. Temp Aether was removed at
Jonathan's request on 2026-10-10 after verifying the migrated source; its older Git
histories were explicitly discarded. Migration evidence is preserved under
`migration/import-verification-2026-10-10/`. See the cleanup JSON in `migration/`
for the separate small retired-development-data recovery copy.
See `migration/github-checkout-adoption-2026-10-10.json` for provenance.

# Aether local development

**CAD spline end-tangent candidate,2026-10-14 (not installed):** Part18/codec15
adds independent open-spline end handles and retains the preceding Fix/ellipse
work. Matching native display meshing removes the measured spline-sweep timeout
without changing solid geometry or increasing deadlines.885 distinct tests,
types/builds and source/package hashes pass. CUA still reports the Mac locked;
live browser verification and a combined CAD frontend/worker promotion remain
pending. Frozen candidate/resume: CAD
`.verification/sketch-end-tangents-2026-10-14/RESULTS.md`. The preceding Part17
candidate stays preserved; use the latest candidate for combined verification.

**CAD sketch Fix/ellipse candidate,2026-10-14 (not installed):** Part17, native
Block, exact ellipse-wire mapping and codec14 pass source/native/package checks.
Live browser acceptance is pending because the Mac is locked. The installed CAD
remains the spline generation; do not promote this frontend without its matching
new worker. Candidate/resume details are in CAD
`.verification/sketch-fixed-geometry-2026-10-14/RESULTS.md`.

**Company-network setup, 2026-10-13 (pending trust):** `https://aether-studio.local:8780`
is staged with TLS and Bonjour, but macOS certificate authorization was canceled.
The current server remains unchanged. See `dev/rebuild/COMPANY_NETWORK.md` for the
public workstation certificate, verified setup and guarded activation command.
Future deployment tasks must read the current marker's origin/TLS configuration;
never assume localhost after this named address is activated.

**Current installation,2026-10-12:** `http://localhost:8780` is the Rust native
server with PostgreSQL. Both old Python listeners are stopped;8781 is retired.
Sign in again with the original account. The approved merge retained both users,
31 files,8 folders and549 revisions. The historical notes below do not override
this deployment state. See `dev/rebuild/CUTOVER_STATUS.md` for evidence and limits.

**Map body update,2026-10-14:** `map-body-modulation-20261014-r1` adds local
pose-based shader/effect modulation with explicit camera start, saved assignments,
output forwarding and loss clearing.3497 installed hashes and matching worker/
player bundle, readiness and unchanged store pass. CAD/UI/native/database preserved.
Evidence: `Aether-Map/.verification/body-modulation-2026-10-14/RESULTS.md`.
Full parity and physical-device qualification remain open.

**Map performance update,2026-10-14:** `map-performance-controls-20261014-r1`
serves Performance from Simple Visualization and Advanced asset Properties.
Frontend3494 hashes, matching worker/player bundle, readiness and store integrity
pass; latest UI gallery r2/CAD/native/database process are preserved. See
`Aether-Map/.verification/performance-controls-2026-10-14/RESULTS.md`.
Full parity and device qualification remain open.

**Map parameter motion update,2026-10-14:** `map-parameter-motion-20261014-r1`
adds effect amount modulation and shader/effect keyframe curves in both modes.
Frontend, native worker and app.zip match; readiness/store checks pass. Current
CAD/UI gallery/other apps/native binary/database process remain unchanged.
Evidence: `Aether-Map/.verification/parameter-motion-2026-10-14/RESULTS.md`.
Full Lazy Lighting parity is still incomplete.

**Compact Elements cards,2026-10-14:** `aether-ui-showcase-20261014-r2` now
serves the gallery.614 tests/types,3,502 hashes and staged card/input/slider
checks pass. The release composes the current Map motion/CAD builds and retains
the native binary, session, workers and data. Health/ready/store checks pass.
Previous generation retained; see
`.verification/ui-compact-cards-release-2026-10-14/RESULTS.md`.

**UI gallery update,2026-10-14:** `aether-ui-showcase-20261014-r1` now serves
`http://localhost:8780/ui/`, including the final Apps-card/sidebar/inspector changes
and app marks. Only the UI frontend entry changes; current CAD, Map, session,
native binary, workers and PostgreSQL are preserved.3,502 recursive hashes and
health/readiness/store checks pass. Evidence:
`.verification/ui-showcase-promotion-2026-10-14/RESULTS.md`.
Future promotions must derive from `current-installation.json`; the earlier
Claude `aether-ui-showcase-20261013-r1` command is superseded.

**CAD spline interaction update,2026-10-14:** `cad-sketch-spline-20261014-r1`
adds double-click/Enter/context spline confirmation, pending-point history and
visible tangent controls. Current Map parameter-motion/UI/native/workers/data are
preserved;350 tests/types/build and native edited-spline solid checks pass.
Full sketch parity remains open. CAD evidence: `.verification/sketch-spline-2026-10-14/RESULTS.md`.
Finish or cancel the current command before reloading an existing CAD tab.

**CAD sketch tool update,2026-10-14:** `cad-sketch-tool-first-20261014-r1`
now includes persistent constraint picking and all-region sketch → Extrude
handoff. Latest UI showcase, Map, session, native workers and database are
preserved. Finish/cancel an active command, then reload CAD to use it. Full
sketch parity remains in progress; see the current parity gates and CAD
`.verification/sketch-tool-first-2026-10-14/RESULTS.md`.

**CAD sketch constraint update,2026-10-13:** `cad-sketch-constraints-20261013-r1`
now serves the CAD frontend and matching feature gallery. It retains Map effects,
the live-editor native binary/schema22, shared bootstrap and workers. Multi-selection
constraints, one-step undo and downstream native rebuilds are qualified. Finish or
cancel an active CAD command before reloading a tab. See the CAD verification record
at `.verification/sketch-constraints-2026-10-13/RESULTS.md` in Aether-CAD.

**Live editor server update,2026-10-13:** `live-editor-access-20261013-r1/service-generation`
now serves8780 with access schema22. Editor presence/receipt storage and delegated
live commands are installed. Subsequent CAD sketch r2 and Map effects r1 deployments
include the session 147/148 sharing panels and retain this native binary. The later CAD constraint generation composes these independently qualified app builds.
Do not deploy a pre-schema22 native binary. Verification retains32 documents,
609 revisions and442 blobs. See `.verification/live-editor-access-2026-10-13/RESULTS.md`.

**Agent access update,2026-10-13:** `unified-agent-access-20261013-r1/service-generation`
is now active. Studio → Plugins → Agent access provides `http://localhost:8780/mcp`
for compatible clients using Studio OAuth sign-in and app/edit consent. Local
stdio/CLI connections remain supported; the installed executable is the generation's
`bin/aether-agent`. Identity schema5 preserves users/sessions/grants; before/after
integrity retains32 documents,609 revisions,442 blobs and6 upload manifests.
Latest Map flat controls and all other apps/workers/provider storage are retained.
The database was not restarted. Full external live-editor parity and real provider
client enrollment remain separate acceptance work. See
`dev/docs/roadmap/Agent_Access_Standard.md` and `dev/rebuild/AGENT_COVERAGE.md`.

**CAD agent update,2026-10-13:** port8780 now runs the qualified
`cad-agent-activation-20261013-r1/service-generation-v2`:16 live Part tools,
5 live Assembly tools and17 saved-file CLI/MCP commands, with exact FreeCAD
validation, atomic programs/recipes and live viewport PNG proof. Connect a
provider in Plugins → My connections, open CAD and use AI advisor. The matched
host/provider/worker deployment preserves the latest Map generation, other
frontends, provider storage and the same database. Read-only integrity retained
32 documents,595 revisions/operations,431 blobs and6 upload manifests. The
production browser workflow passed with a scripted provider; real provider
sign-in/inference remains unqualified. See `dev/rebuild/AGENT_COVERAGE.md` and
`.verification/cad-agent-activation-2026-10-13/deployment-report.json`.

**Map controls update,2026-10-13:** the official app at
http://localhost:8780/map/ runs `map-flat-controls-20261013-r1`, with shared
UI85/session142 flat fields/actions and separate inspector tabs. The qualified
Map frontend, worker and downloadable player bundle match; other applications,
current native binary and data are retained. Sign in through Studio to open Map.
See `.verification/flat-map-controls-2026-10-13/RESULTS.md`.

**Shared footer update,2026-10-13:** the installed session bootstrap now embeds
Aether UI86 ApplicationStatusBar: status/product on the left, configured company
on the right. Generation `application-status-standard-20261013-r1` retains the
current unified-agent native runtime and all product bundles, including Map's
flat controls. Source is core/session/account-source.js/account-layout.css;
run `npm run build:bootstrap` there before staging its generated account.js/CSS.
All hosted apps receive the same presentation on reload. See the UI standard in
core/ui/WIDGETS.md and `.verification/application-status-standard-2026-10-13/`.

**CAD widget consistency update,2026-10-13:** `cad-widget-consistency-20261013-r1`
is installed at8780. CAD and its embedded feature gallery now ship together with
matching sketch fields/shared footer icons and continuous sketch environment.
Document controls and revision/status identity are consolidated in the bottom
tray; context actions target the clicked tab. The latest shared status bootstrap,
Map, workers/native binary and database are preserved. Reload an existing CAD tab
after saving or canceling unfinished edits. Evidence:
`../Aether-CAD/.verification/tab-actions-2026-10-13/RESULTS.md`.

The local folder/repository split is complete. Make new changes in these project
homes. The original `Aether Studio` checkout retains its historical deployment,
branches, tags and uncommitted working state; it no longer serves requests.

| Folder | Owns |
| --- | --- |
| AetherStudio | Aether Studio server/admin, Drive workspace, accounts, documents, sharing, design system and shared packages |
| Aether-CAD | CAD interface, FreeCAD adapter, browser engine, CAD service |
| Aether-Map | Mapping editor, show service and headless player |
| Aether-Animation | Animation web interface, Python engine and host adapter |
| Aether-Sketch | Sketch application |
| Aether-Vector | Vector application shell (editor planned after release 1; see its README) |
| Aether-IO | IO application |
| AetherStudio/drive | Built-in Drive file workspace; ships with Studio |

Open `Aether.code-workspace` to work across the folders, or open one app folder.
Standalone apps have independent Git history, lockfiles and frontend CI. Drive
is now part of Studio; the former aether-drive checkout is an inactive history
backup. GitHub origins are configured; these imported changes have not been uploaded. Read each `SOURCE_HISTORY.json` for ancestry.
Drive's history includes Studio because Drive was originally developed there.

## Set up and verify

Use Python 3.11/3.12 and Node 22.12 or later. From `AetherStudio`:

```sh
python3.11 bootstrap.py
.venv/bin/python suite.py doctor
.venv/bin/python suite.py check
```

`projects.json` locates sibling products; `AETHER_PROJECTS_FILE` can select another
operator-owned manifest. The runner reports every check and saves logs under
`.verification/`. It does not run installers, change launch agents or start output
hardware. Native FreeCAD checks require a working FreeCAD installation; other
optional integrations report explicit skips.

## Run the new suite locally

```sh
.venv/bin/python dev_server.py
```

This reports the installed native server at `http://localhost:8780`. macOS
LaunchAgents supervise its server and private database after user login; this
is not a pre-login system service. The original Python LaunchAgent is disabled.
The private `~/Library/Application Support/Aether Studio Native/current-installation.json`
records the active binary/configuration/data paths. Do not start the old Python
server or reuse `.dev-data` as an authority.

For an isolated native foreground host, explicitly supply both `--binary` and
`--config` with `--serve`; prepare its separate PostgreSQL database, objects and
free listener port using `dev/rebuild/NATIVE_INSTALLATION.md`. No silent legacy
fallback or schema migration occurs.

For hot reload, run `AETHER_DEV_SERVER=http://localhost:8780 npm run dev` inside
the app (Animation uses `web/`). This uses the installed data; choose a separate
native host for destructive fixtures. Ports are CAD5173,
Animation5178, Map5179, Studio5180, Sketch5182, Vector5183, IO5184 and Drive5185.
Use the platform-served builds at `http://localhost:8780` for navigation between
apps. Installed assets/workers are frozen snapshots; rebuilding a working tree
does not silently change them. Qualify and stage a new generation before promotion.

## Shared package changes

Apps consume pinned archives in their own `vendor/` directories. The platform
owns canonical UI/assets/session/sketch source; never edit installed copies or
import sibling source. Rebuild the owning package, create a new versioned archive,
update a consumer's dependency and lockfile, and run its checks. Existing archives
are immutable. Studio, Map, CAD, Drive, IO, Sketch, Vector and Animation pin UI alpha.36, session alpha.57 and assets alpha.6 (standard sidebar,
distinct browser-style document tabs, macOS-style ribbon/inspectors, pinned panels and
three-column layout); other baseline
packages retain their existing pins. Publish archives with `file:vendor/...` pins rewritten to
plain versions, as the alpha.4 archives were; a published `file:` dependency
cannot be installed by consumers. Shared session UI/artwork dependencies are
versioned peers supplied by each app, not nested development-only file paths. Native desktop packaging is a separate feature, not required to use
this completed multi-repository web development structure.

## Deployment and remaining product work

The native installation replaced both local Python hosts on2026-10-12. Do not run
historical macOS installers; they would reactivate the retired authority. Final
source captures and a verified native backup/independent restore are retained.
CAD retains an explicit dependency on Animation's legacy workspace serializer/RPC.
That future protocol cleanup does not require moving CAD source back into Studio.
Desktop Tauri packaging, remote publishing/signing and real
Pi/hardware qualification remain product/release work; they are not claimed here.

## Agent integration development

**Live Map update,2026-10-13:** the native installation now includes Map's11
open-editor tools alongside CAD and Sketch. Open a show and its AI advisor after
connecting a supported provider through Plugins → My connections. Map uses its
canonical commands and normal undo/autosave. Only Map's frontend/worker changed
in this generation; the qualified native executable, provider configuration and
other installed frontend builds were preserved. The original2 users,31 files
and549 revisions remain. The database was not restarted. The private current
installation marker locates `map-live-agents-20261013-r1/service-generation`.
Evidence: `.verification/map-live-agents-2026-10-13/`; live external-provider
account/inference qualification and pixel previews remain open.

Personal Studio **Plugins → Agent access** now manages expiring app-scoped
connections. The first CLI/MCP adapter operates on saved file metadata/history
and supports guarded rename and named versions. It connects only to a local
127.0.0.1 host. See `core/host/automation/README.md` for setup and current limits.
The next development phases are in
`dev/docs/roadmap/Aether_Architecture_Integration.md`; desktop packaging remains
later work.

## Map agent runtime

`Aether-Map` now builds an additional local command worker during `npm run build`.
Its service wheel includes the worker and requires platform 0.2.0a3 or newer; the
server needs Node.js on PATH. `suite.py test` includes Map's service/MCP integration
tests. See `core/host/automation/README.md` for the separate saved-edit permission.

## Map and CAD framework acceptance

Run `.venv/bin/python suite.py release --workers 2` before publishing these first
products. This focuses on Map/CAD and their shared framework; other app frontends
are not prerequisites. It builds before testing, requires a working FreeCAD
installation, enables the CAD native document workflows, rejects skipped native
acceptance, and verifies the installed service wheels and pinned shared archives.
Results and individual logs are in `.verification/release/`. Compatibility
manifests live in each product's service package and ship inside its wheel.

See `dev/docs/reality/Map_CAD_Framework.md` for evidence, remaining release gates,
and how to update immutable shared package pins. A passing framework check does
not certify physical Pi behavior or an offline desktop installer.

## Native server rebuild integration

Port8780 now serves the qualified Rust native host;8781 is stopped. React/TypeScript
frontends and product-owned Map/CAD/Animation workers are retained behind native
authorization, storage and process boundaries. Studio owns PostgreSQL/history;
standalone apps do not acquire a server database. Remaining performance/release
gates are tracked in `dev/rebuild/CUTOVER_STATUS.md`. See
`crates/server/NATIVE_HOST.md` and `crates/server/DOCUMENT_ACCESS.md` for contracts.

Native `/api/status` now provides account readiness and the authorized application
catalog through the existing browser response format. Optional
`AETHER_NATIVE_FRONTENDS` names an operator build manifest for Studio/shared assets
and selected app builds. Only loaded apps report installed. `runtime_ready` reflects each app's configured
dependencies, and `applications_ready` requires a nonempty visible catalog with
all dependencies configured. These are configuration checks, not release signoff. See the native-host guide for configuration,
permission requirements and actual-browser qualification. Optional
`AETHER_NATIVE_PRESENTATION` selects a validated operator JSON file for the server
name/theme; see `crates/server/NATIVE_HOST.md`. This does not change the Python
installation's settings, database or session cookies.

## Original-demo account/file transfer — 2026-10-10

A read-only SQLite/WAL snapshot of the actual original demo has been imported into
an isolated, stopped PostgreSQL/object-store target: 1 user, 18 library entries
(14 documents/4 folders), 516 Main revisions and 358 content blobs. IDs, password
hashes, owners, locations and current access records were compared; Rust integrity
verification and a dump/copy/restore rehearsal passed. Two Drive attachment files
and one workspace asset are preserved outside Git alongside the complete original
SQLite snapshot. Existing sessions require fresh login.

This is staging, not cutover: the original server remains authoritative. Native imported-attachment downloads now have an opt-in verified snapshot adapter
(see `crates/server/NATIVE_HOST.md`). Workspace delivery and
network/TLS settings adapters remain open; the originals are retained, not claimed as working native APIs. A final
snapshot/import after draining writes is required before switching. See
[transfer details](dev/rebuild/LEGACY_TRANSFER.md) for private paths, limitations and
reproduction. No production server was restarted or remote repository pushed.


## Native account preference migration

Identity schema2 preserves account appearance, personal theme and profile picture.
Existing Studio controls use native `/api/preferences`; status/session display
responses include the saved fields. Updates are current-user-only, bounded and
atomic with their audit. Imports now compare preference values during initial load
and portable restore. The latest private demo target is
`native-20261011T062112Z-preferences` beside the earlier targets; it remains stopped.
All516 revisions remain. Full administration/network settings, workspace assets, uploads and the other
product/service migration gates remain open. See `crates/server/NATIVE_HOST.md`
and `dev/rebuild/LEGACY_TRANSFER.md` for configuration, evidence and limitations.


## Native server appearance settings — 2026-10-11

The native host now stores its name and base/per-app themes in Studio PostgreSQL
(`aether_settings` schema1). Explicit migration initializes it; startup is read-only.
Admin saves are version-guarded and audited; status reflects updates without a
restart. The legacy theme endpoint is also native. Demo imports and restores now
include server appearance as well as account preferences. Seed configuration is
initialization-only; a conflicting seed at startup is refused.

This slice does not complete the legacy administration screen. Network/TLS/restart,
mail, workspace assets, uploads and remaining app services are still migration work.
See `crates/server/NATIVE_HOST.md` for the exact API and operator upgrade steps.

## Native editor history reads — 2026-10-11

Existing editor history and read-revision requests now use native Studio storage
and current permissions. Opening an old revision returns read-only content and
leaves the current file and recent visits unchanged. Access schema6 imports the
original notes, timestamps and parent references; earlier staged imports need
fresh re-import for those fields. The latest stopped demo rehearsal is
`native-20261011T062112Z-history`, with all516 revisions and annotations retained.

The old unpaged history panel explicitly refuses histories over1,000 revisions;
native paging and individual revision reads remain available. Legacy restore,
branches, named versions and collaboration are still migration work. See the
native-host and transfer guides for exact limits and recovery evidence. The
original server remains authoritative; app readiness and cutover gates stay open.


## Native workspace delivery and editor restore — 2026-10-11

Private legacy workspace files now have authenticated native GET/HEAD delivery via
AETHER_NATIVE_WORKSPACES, using each logged-in user's root and current app access.
The existing editor Restore control now appends an earlier content revision while
keeping the current filename, protecting later edits with an expected revision
and replay-safe operation ID. No old history is deleted.

Protocol alpha7 adds optional preserve_name without changing existing Restore
requests; the browser file adapter pins a new immutable archive. No product UI or
shared UI source changed. Focused HTTP tests and actual-demo workspace delivery/
12 disposable restore-and-retry flows pass. Full migration remains incomplete;
see the native-host guide for exact limits. The original installation is unchanged.


## Native named checkpoints — 2026-10-11

Main checkpoint create/rename/remove and history/home projections now use access
schema7. Their transactions retain current permissions, guarded heads, exact retry
receipts and audit events; removing a label preserves its content/history. Legacy
import keeps all checkpoint metadata and protected release states without modifying
frozen recovery archives. The latest stopped demo rehearsal is
`~/Library/Application Support/Aether Studio Migration/native-20261011T062112Z-versions`.
The original installation remains authoritative. Release-lifecycle transitions,
branches, collaboration, mutable uploads, remaining product/agent/admin APIs and
full framework/desktop/performance qualification remain pending. No push or cutover.


Native Studio collaboration now requires access schema8 (explicit `migrate`).
Main comments, notes, tasks and reminders reuse the existing React panels; see
`crates/server/COLLABORATION.md`. The schema8 stopped demo rehearsal is
`~/Library/Application Support/Aether Studio Migration/native-20261011T062112Z-collaboration`.
It is a verified recovery copy, not the running installation or a cutover signal.


## Native releases and workspace navigation — 2026-10-11

The existing checkpoint release controls now run on native Studio storage with
expected-head/status guards, exact replay and atomic audit. Session alpha34 is
installed in Studio, CAD and Map; their builds and actual browser release and
collaboration flows passed. Native Drive context supplies current organizations,
workspaces and allowed apps. Favorites/recents for workspaces, Drive listing/uploads,
branches and remaining app/admin/agent services still need migration. No database
upgrade for these additions; access schema8 remains current. Original8780 still runs.
See `crates/server/NATIVE_HOST.md` for contracts and limitations.


## Shared home layout — 2026-10-11
UI30/session38 are new immutable archives; UI30 contains the shared application updates feed and session38 adds IO/Sketch welcome artwork while retaining37 transport. All application frontends pin both. Studio's library-apps.ts keeps home-specific formats/actions out of the shared widget. Hosted IO and Sketch entry points open Studio's common library via `/?home=io` and `/?home=sketch`; document URLs still open their own editors, and `?editor=1` explicitly bypasses the home. Local IO retains its independent library; local Sketch retains its existing recovery/editor entry. No server restart, native migration cutover or remote publication occurred.

### Future startup splash preview

Available local archives: assets alpha.5, UI alpha.33 and companion session alpha.51.
Existing app pins remain UI32/session50; this preview is not wired into app startup.
Session51 was packed from released50 with UI33 peer only. Gallery route:
`?demo=application-splash`. Source assets/prompts: core/assets/branding/splash-backgrounds.

Updated splash-preview archives: assets6/UI34/session52. CAD-specific modeled-object artwork replaces abstract defaults. Existing app consumer pins unchanged.


## Native sharing links — 2026-10-11

Access schema15 migrates organization link creation, redemption and revocation.
All app consumers use session53 with UI32; splash preview archives51/52 remain
separate. Links retain current organization/app access, expiration and revocation.
The importer preserves original hashed credentials and visits; existing snapshots
remain immutable. See `crates/server/SHARING_LINKS.md`. No live cutover or push.


## Branch storage protocol — 2026-10-11

The Studio-only hosted store now uses explicit schema3 provisioning. Browser
branch controls are still pending integration. Generated protocol alpha9 adds
branch commands and optional immutable revision lineage; the ordinary-file adapter
pins its immutable local archive. Its browser/recovery checks pass without a
Studio dependency. Protocol alpha7/8 archives were retained unchanged. Existing
UI32/session53 app pins remain unchanged by this storage-only work.
See `crates/store/BRANCHES.md`; production8780 and development8781 were not switched.


## Native browser branches — 2026-10-11

Shared UI36/session57/assets6 are installed and build-verified in all eight apps.
Branch selectors now retain permanent IDs while history and Map tabs display
readable names. Native merge conflicts and explicit exact-request retry are wired
into the existing controls. The browser qualification covers branch creation,
rename/open, a deliberately lost checkpoint reply, comments, merge resolution and
history-preserving deletion. See `crates/server/LIBRARY_BRANCHES.md` and
`.verification/framework-branch-client-2026-10-11/summary.json`.

This does not enable a production cutover or finish the global branch capability:
validated legacy branch import is qualified; live metadata delivery remains open. No app startup splash
was enabled by adopting the newer shared assets. Original8780 and development8781
retain their existing server roles.

Legacy branch transfer (2026-10-11): the operator importer now preserves validated
branch lineage, merges/restores, checkpoints and comments, and retained deleted
branches. Ambiguous reused names/unrecorded comment aliases are refused. The
original private demo snapshot reimports and restores into
`native-20261011-branch-import` (stopped). See `dev/rebuild/LEGACY_TRANSFER.md`.
This does not switch the running server or enable global branch capabilities.


## Browser live document updates — 2026-10-11

UI36/session57 add native-host change subscriptions for mounted history and
collaboration panels; Drive uses the same adapter for document dialogs. Hosts
advertise `capabilities.document_changes = 1` in `/api/status`. Legacy hosts keep
their existing polling behavior. Panels share one stream per app/document,
validate incoming state, reconnect with bounded backoff, and close old streams on
browser offline/account-change events. Product content is never auto-reloaded.
Notes drafts and original conflict guards survive reconnect; pending operation
receipts remain under the existing explicit retry controls. This is live metadata
invalidation, not simultaneous geometry/timeline editing or an offline outbox.

### Native agent runtime (optional)

The native server supports an authenticated agent catalog and an explicitly
configured ChatGPT controller. `AETHER_NATIVE_AGENTS` points to an operator-owned
JSON file naming a new private state root, Node22+ executable and the existing
ChatGPT adapter. Configuration and limitations are in
[`crates/server/NATIVE_AGENTS.md`](crates/server/NATIVE_AGENTS.md). It does not
inherit the development/production host's provider accounts. Claude/Gemini and
real provider qualification remain migration work.

## Plugin artwork package update — 2026-10-11

Studio now pins assets alpha7/UI37/session58 for provider icons. UI37/session58
only align package metadata; runtime files match UI36/session57. Other apps keep
the preceding pins. This does not change native provider runtime availability.


## Native CAD product installation — 2026-10-11

CAD's eleven saved-part commands now use the native product-worker boundary.
Build `npm run build:automation` in Aether-CAD, then install its service wheel's
`runtime/runner.pyz` and `native-worker.json`. Add that manifest to
`AETHER_NATIVE_PRODUCTS` with explicit `node`, `python` and `freecad` absolute
paths. The zipapp contains the product's existing FreeCAD boundary and requires
no Python Studio host. Only trusted operator packages are supported.
`dev/rebuild/postgres_check.py --products-only` now requires both built product
bundles and real FreeCAD; explicit fixture paths and CI setup are documented in
`crates/server/NATIVE_PRODUCTS.md`. Browser product-service migration and provider
account/runtime qualification remain separate unfinished gates.


## CAD browser engine migration — 2026-10-11

The installed native CAD bundle now covers all six existing stateless browser
engine endpoints, in addition to saved-file CLI/MCP commands. Rebuild the CAD
worker and install its matching manifest; the configuration remains
`AETHER_NATIVE_PRODUCTS` with explicit Node/Python/FreeCAD paths. No schema upgrade
is required for this slice. See `crates/server/NATIVE_PRODUCTS.md` for limits,
current authorization and qualification. Native CAD metadata/settings routes,
Map services and full editor cutover remain separate gates; the original8780
installation is still unchanged.


### Native CAD project containers

Rebuild CAD's automation bundle and service wheel to include the pinned workspace
codec. Studio now supports project/assembly create, read, embedded Part edits,
linked Part snapshots and stable-ID branch edits over the existing library routes.
Use session alpha59 (Studio and CAD are updated) so Home creation sends operation
IDs and handles uncertain replies. See `crates/server/NATIVE_PRODUCTS.md` for
limits, authorization and remaining migration work. No database schema change or
live-server cutover is part of this slice.


### What’s new wheel scrolling — 2026-10-12, Codex UI

ApplicationUpdates removes proximity snapping so small horizontal wheel gestures
retain their movement. Regular vertical wheel input over overflowing cards scrolls
the row; boundaries release page scrolling. Native horizontal/diagonal/Shift
gestures and browser zoom are preserved; line/page delta modes normalized and
listener removed on unmount. UI511 and Drive11 tests pass; UI package compilation
and Drive build pass. Live browser horizontal right0→194 and left194→97, regular
wheel97→120 verified; computed snap is none. Physical user mouse not directly tested.

Released immutable UI38 and session60 (repacked released session58 with UI peer
only, not the active native session59 source). Drive pins UI38/session60/assets7.
Other consumers retain existing releases pending their package integration;
Studio/CAD native-lane pins were not touched. Changed UI ApplicationUpdates
TSX/CSS/test/package metadata, Drive package/lock/vendor, releases and docs.
No restart, commit, push or server-data change.


### Drive upload toolbar and shared Button alignment — 2026-10-12, Codex UI

Removed repeated Upload files/Upload folder controls from DriveHome; the selection
command bar is hidden when empty. Sidebar creation/upload menu, context upload
and existing drag/drop remain. Shared widgets.css Button now uses inline-flex,
center alignment,6px gap, non-shrinking direct icons/images and16px SVG sizing.

UI39/session61 immutable archives; session61 repacks released60 with UI peer only,
preserving active native session59 work by leaving its source/consumer pins alone.
Drive adopts UI39/session61. Other apps keep their pinned UI until upgraded.
UI511/Drive11 tests and package/Drive builds pass. Browser confirms Home/Favorites
without upload controls, sidebar uploads available and centered16px sidebar icon.
Changed DriveHome, widgets.css, UI/Drive package metadata/archives and docs.
No data changes, restart, commit or push.


### Selected hover contrast — 2026-10-12, Codex UI

Fixed widgets.css selector specificity: settings hover excludes active items,
and active hover explicitly preserves accent/on-selected colors. Shared primary
and active Button hover similarly retains accent instead of neutral background.
UI40/session62 archives (session61 runtime, UI peer only) installed in Drive;
other consumers retain their pins. Package and Drive builds pass,9 focused
settings/native migration tests pass. Browser verifies Desktop sync with actual
:hover=true stays rgb(37,99,235) background and white text. No data mutation,
server restart, commit or push.


### Cascading submenu dismissal — 2026-10-12, Codex UI

Shared Menu now keeps only the current ancestor branch expanded. Hovering a
sibling/leaf closes previous branches; leaving an entry collapses its submenu
after160ms, with re-entry cancelling dismissal for safe gap traversal. Clicking
a hovered submenu opener no longer immediately toggles it shut. Keyboard right
opens the corresponding branch; existing Escape/outside-click behavior remains.
Timers are cleaned on close/unmount.

UI41/session63 immutable archives (session62 runtime/UI peer only) installed in
Drive; other apps retain their pins.15 menu/context tests pass, including pointer
sibling switching, leave/re-entry, delayed collapse and keyboard regressions.
Package/Drive builds pass. Live Drive browser verification was redirected to
sign-in after the previous session ended, so new browser validation is outstanding.
No data changes, server restart, commit or push.


### Compact shared menus — 2026-10-12, Codex UI

Menu styling now uses24px command rows,4px outer padding/separator margins,5px
gaps and14px glyphs. Unused checkmark gutter is removed from ordinary menus,
retained for checkable menus. Menus size to labels within viewport bounds;
illustrated tool variants retain28px rows. UI42/session64 (released63 runtime,
UI peer only) installed in Drive. Package/Drive builds and15 menu/context tests
pass. Live local gallery screenshot confirms compact layout; Rename measured24px
height with2px6px padding and5px gap. No server restart, data changes or push.


### Compact application sidebars — 2026-10-12, Codex UI

ApplicationSidebar uses34px navigation/footer rows with20px glyphs,2px navigation
gaps and14px section/content gaps; collapsed brand spacing is8px. Standard and
product-supplied rows share the same dimensions. UI43/session65 archives (released
64 runtime/UI peer only) adopted by Drive; other consumers retain existing pins.
Package and Drive builds pass;7 sidebar tests pass. Live devadmin browser verifies
expanded and collapsed Home rows34px/icons20px/gaps2px, collapsed icon horizontal
center offset0, Settings34px/20px. Screenshot reviewed; expanded state restored.
No backend changes, restart, commit or push.

### Shared compact list spacing — 2026-10-12, Codex UI

Aether UI44 centralizes list spacing in `ListSpacing.css`: 34px navigation rows,
20px navigation icons, 2px item gaps, 8px content gaps and 14px section gaps.
File cells use 8px vertical padding (49px two-line rows verified in Drive),
listbox options use 28px minimum rows, and settings cards use tighter padding.
Existing 24/28px tree heights remain intact for virtualization. Coarse pointers
retain 44px navigation/listbox targets and 12px file-cell vertical padding.

Immutable UI44/session66 (released session65 runtime with UI peer update only)
are installed in Drive. Other app pins are unchanged; the native CAD/Studio
session59 lane remains untouched. Shared UI512 and Drive11 tests pass, package
and Drive builds pass, and browser inspection confirms sidebar34px/icon20px/gap2px
and file-row49px with 8px vertical padding. No server restart, commit or push.

### Unified menu surfaces — 2026-10-12, Codex UI

Corrected the previous audit: Drive file menus used the CollectionView-specific
popup override, while background menus used the older Menu default. Promoted the
approved collection surface/text/icon styling to widgets.css for all Menu and
MenuButton consumers, including nested menus; removed the three CollectionView
popup overrides. Command glyphs now inherit text color. UI45/session67 (peer-only
update from released66) installed in Drive; other app pins and session source
unchanged. Package/Drive builds and15 menu/context tests pass. Browser confirms
both background root and View submenu use13px corners,5px padding,13px text and
the same soft22% shadow; screenshot reviewed. Single-branch submenu behavior is
retained. No restart, backend/data change or push.

### Native text context menus — 2026-10-12, Codex UI

ApplicationContextMenu now leaves browser defaults intact for inputs, textareas,
editable content and selected page text at the clicked target. Its capture guard
stops product handlers from replacing those native menus without preventing the
browser action. Shift-F10/ContextMenu keys also remain native for text. Object
and background menus retain Aether commands. Tests cover editable fields,
selection inside an object handler, contenteditable and unchanged object actions.
UI46/session68 (peer-only from released67) installed in Drive; other app pins
unchanged.16 menu/context tests and package/Drive builds pass. No backend change,
restart or push. This replaces the earlier application-wide custom text menu.

### Comfortable Create menu — 2026-10-12, Codex UI

Menu/MenuButton now accept density=comfortable for creation pickers:250px
viewport-clamped minimum width,36px rows,20px icons,9px content gaps and6px
outer padding. Default context-menu density remains compact. Drive Create or
upload uses this variant and bottom-start alignment to line up with its button.
Existing folder/upload/file-type grouping and commands are unchanged.
UI47/session69 (peer-only from released68) installed in Drive. Package/Drive
builds and16 menu/context tests pass. Browser confirms250px width,36px rows and
left alignment at12px; screenshot reviewed. Other app pins unchanged; no restart
or backend/data changes.

### Stable Drive rail and workspace identities — 2026-10-12

Drive moves SidebarToggle into a user-name row below Create; ApplicationSidebar
exposes toggleInContent for this placement. Brand height remains32px, rail width
69px preserves the navigation icon column and row positions. Workspace heading
is now a34px chevron disclosure in both modes with persisted device preference;
workspace initials distinguish existing spaces without inventing saved metadata.
Explicit workspace icon metadata is rendered when provided by the server.

Studio DriveAdministration adds a capability-gated icon selector on workspace
creation and existing workspace rows. Python Drive persists validated shared-icon
IDs in a separate drive_workspace_icons table, exposes them in context/admin
responses, and enforces existing server-admin authorization for changes. Unknown
icons/types are rejected; no workspace IDs, files or memberships are modified.
Native Rust provisioning does not yet support icon metadata and therefore does
not advertise workspace_icons; its picker stays hidden, preserving creation.
The running Python host was not restarted: icon selection requires its next
server reload. This activation/native parity remains outstanding, not shipped.

UI48/session70 (peer-only from released69) installed in Drive. Studio/Drive/package
builds pass;35 existing Drive tests,1 new persistence/permission/validation test
and4 sidebar tests pass. Browser verifies Home y165 in both modes, disclosure
hides/reveals workspaces; expanded preference restored. No server restart,
live data edits, remote publish or commit.

### Coming-soon feature cards — 2026-10-12

Removed the shared planned-feature footer. ApplicationUpdates displays Planned
items as Coming soon on each card. Drive now includes individual cards for
real-time collaboration, desktop sync/offline/on-demand files, document-content
search and workspace-wide recovery, with distinct colors and shared-icon artwork.
These are roadmap descriptions, not shipped capability claims or release dates.
Existing available directory/history and welcome cards remain.
UI49/session71 (peer-only from released70) installed in Drive; other pins unchanged.
Package/Drive builds and2 carousel tests pass. Live browser confirms four Coming
soon cards, no disclaimer footer and collaboration artwork/layout after scrolling.
No backend change or restart.

### Consistent menu columns and background controls — 2026-10-12

Menu rows now always reserve the same16px check and16px icon columns, matching
the approved file-menu inset; nested/checked menus no longer shift their labels.
Selected radio/checkbox commands use a shared check glyph. Comfortable creation
menus retain 36px rows and20px icons with the same column scheme.
Drive background View/Sort/selection commands and submenu entries now all have
shared icons. View separates Details from List/Gallery; Sort shows selected field
and adds working Ascending/Descending controls without resetting direction when
choosing another field. No speculative clipboard command is advertised.
UI50/session72 (peer-only from released71) installed in Drive. Package/Drive builds,
16 shared menu tests and13 Drive tests pass. Browser confirms every background
and View row has an icon and identical grid; Descending updates and reopens checked,
then Ascending restored. Other consumers require package adoption. No restart.

### Submenu surface gap — 2026-10-12

Shared Menu submenus now start4px beyond the parent menu border, accounting for
the containing row's parent padding and border. Comfortable menus use their6px
padding in the same calculation. Removed the negative inset that caused overlap;
existing160ms pointer traversal grace and keyboard controls remain unchanged.
UI51/session73 (peer-only from released72) installed in Drive. Package/Drive builds
and11 Menu tests pass. Browser measures exactly4px between root and New submenu;
screenshot reviewed. No restart or backend changes.

### Shared sidebar row adoption — 2026-10-12

Drive main navigation and workspace entries now both render Aether UI SidebarRow,
including its fixed icon slot,12px gap,34px height and shared hover/selection styles.
Exported existing SidebarRow and added optional item onContextMenu support; removed
Drive's hand-built row markup and mismatched aui-sidebar-row class. Workspace
monograms live inside the shared icon slot, not beside an unspaced label.
UI52/session74 (peer-only from released73) installed in Drive. Package/Drive builds
and4 sidebar tests pass. Live Home and Engineering measurements both show icon
x24,label x56,gap12px,height34px; collapsed Engineering icon stays x24 and workspace
context actions still open. Expanded preference restored. No server restart.


### Persistent sidebar selection — 2026-10-12

Restored solid accent background and on-selected text/icon color in shared
ApplicationSidebar current rows, explicitly including hover. The previous
SidebarRow adoption exposed its older faint-tint design. UI53/session75
(peer-only from released74) installed in Drive; session source and other
consumer pins unchanged. Package and Drive builds pass. Browser confirms
Home stays blue/white while hovered and after pointer exit; Engineering has
the same selection in expanded/collapsed modes and previous Home clears.
Expanded Home restored. No backend/data changes or server restart.


### Native CAD settings

Rebuild/install CAD's matching automation bundle and wheel for the settings
services, as documented in `crates/server/NATIVE_PRODUCTS.md`. No schema migration
is required. The canonical product settings codec and pinned units resource now
run without Studio Python. Details, units, properties, deleted-item restore,
atomic rename, private copy, Main-file moves and linked-source/feature updates
are integrated. Named-branch folder moves remain explicitly unsupported. Run `dev/rebuild/postgres_check.py --cad-settings-only`
for the focused disposable checks. This does not cut over the original server.


### Suite-wide UI adoption — 2026-10-12

Promoted Drive list heading/controls and selection into Aether UI ApplicationList
and list-selection; ApplicationFileTable has optional controlled multi-selection.
SidebarRow is used by main/workspace navigation, Studio personal/admin navigation
and DashboardShell. ApplicationSidebar owns user-row toggle and stable rail geometry;
SidebarGroup owns disclosure and optional persistence; WorkspaceIcon owns initials.
Drive adopts these rather than separate geometry/user-row/monogram implementations.
ListToolMenu replaces the legacy Sort/View dropdown; session LibraryToolMenu is
now a compatibility re-export. Menu/button/hover/native text/spacing/carousel fixes
from UI38–53 are adopted by all eight frontend packages.

Studio LibraryHome is shared by CAD, Map, Animation, hosted IO and Sketch: common
heading, breadcrumbs, pill filters, controls, column order, selection without
replacing filters, compact background/item menus and comfortable Create picker.
Organization root workspaces appear as folder entries; no fake file identities.
IO standalone home also adopts shared heading/controls/table multi-selection.
Vector remains a coming-soon shell using the updated common sidebar/carousel.

Final UI57 installed in Drive, Studio, CAD, Map, Animation, Sketch, Vector and IO.
Session85/86/87 preserve each consumer's prior75/59/57 runtime respectively: archive
changes are package metadata and LibraryToolMenu JS/declarations only. No transport
or engine replacement; source session UI peer/dev dependency updated for the
compatibility helper. Intermediate immutable54–56 archives remain unused.

All8 frontend builds pass. Shared UI full suite515 tests passed at UI56; final
sidebar/dashboard changes pass16 focused tests, additional disclosure test gives
5 sidebar tests; final UI typecheck and gallery build pass. Session79 tests and
typecheck, Studio13 and Drive15 tests pass. Browser checked CAD selection(3 rows),
Create250px/36px; Map Sort240px/13px corners and no legacy dropdown, organization
rows/navigation; Animation/IO/Vector home shells; Studio34px/12px/blue-white rows;
final Drive icon x24/y158 stable expanded/collapsed,34px rows and disclosure.
Sketch is disabled on the current host: build verified, not live browser verified.

Added dev/check-ui-adoption.mjs and npm run check:ui to detect stale manifests,
installed UI versions and session peer pins. Check passes for8 frontends. Standard
and adoption matrix documented in WIDGETS.md and Suite_UI_Adoption_2026-10-12.md.
No restart/cutover, commit, push, file relocation or permissions change. Native
workspace icon metadata activation remains the previously documented separate gap.


### Full-height home sidebars — 2026-10-12

Fixed the shared ApplicationHome frame's legacy status-tray compatibility: body
bottom padding is zero for home frames without a mounted Studio tray. This removes
the unused 27px strip below the sidebar while retaining spacing for an actual tray.
Aether UI58 adopted by all8 frontends. Session88/89/90 differ from85/86/87 only in
package metadata; existing runtime variants are preserved. Source session peer/dev
UI dependency and lock updated, no runtime changes.

Verification: all8 frontend builds and check:ui pass; shared UI516 tests/111 files,
typecheck and gallery build pass. Browser Drive sidebar bottom now720/720px in both
expanded and collapsed modes (previously693/720); Map720/720. No restart or cutover.


### Context menu icons — 2026-10-12

App-home Rename used nonexistent edit artwork; replaced with canonical pencil.
Shared ApplicationContextMenu settings command now supplies the settings gear.
Verified literal AetherIcon names in Studio/Drive against the shared SVG catalog.
UI59/session91–93 adopted by all8 frontends; session variants differ from88–90
only in package metadata. Shared UI516 tests/111 files, typecheck/gallery build,
all8 frontend builds and check:ui pass. Context-menu regression asserts settings
SVG presence. Live screenshot verification unavailable while Mac remains locked.
No server restart, runtime changes or publishing.


Native Map device checks: `dev/rebuild/postgres_check.py --map-devices-only`.
This uses disposable PostgreSQL, the Map player and actual React Players panel in
Chromium. Schema18 is an explicit operator migration, never a startup mutation.
Native media/export/installer delivery and physical Pi qualification remain open;
keep using the preserved installation until all cutover gates pass.


### Map save status belongs to its document tab — 2026-10-12

DocumentTab supports optional status/statusTitle rendered inside the owning tab.
Map ShowFileTabs supplies Saved/Saving/Saved in this tab/Not saved only to its
active document (or draft), removes the detached save label, and preserves global
operation messages/recovery actions. Status does not change filenames or close
labels. UI60/session94–96 adopted across8 frontends; Map consumes the new field.
All8 builds and check:ui pass. Map4 tab tests pass; shared full suite516 passed
with one WorkspaceAgent timing failure under concurrent builds; that test suite
and DocumentTabs rerun pass10 tests. Typecheck/gallery build pass. Visual check
blocked by pending computer-use permissions. No save semantics/runtime changes,
server restart, cutover or publishing.

Native Map media now requires access schema19. Use the explicit development
migration command before testing a disposable native host. Existing browser
uploads and range reads are supported; [MAP_MEDIA.md](crates/server/MAP_MEDIA.md)
describes ownership, revision retention, limits and the explicit legacy media
ownership import. Paired-device transfer is supported for records with a valid
private pairing proof; original-data review and cutover remain separate gates. Do not use this incremental checkpoint to replace the original installation.


2026-10-12: UI alpha61 (floating sidebar center anchoring) is installed across all
eight frontends, with session alpha97 for Drive,98 for Studio/CAD,99 for the other
apps. Session runtime variants are preserved; only shared UI peer metadata changes.


2026-10-12: All8 frontends now use UI alpha63 (shared customizable workspace user
bar), session103 Drive,104 Studio/CAD,105 other apps. Existing session runtime
variants preserved. UI62 was the intermediate local quick-controls build.


2026-10-12: UI alpha64 now provides compact quick controls with subtle pin toggles
and right-click pin/unpin, plus consistent context-command icons/separators.
All8 frontends use alpha64 with session106 Drive,107 Studio/CAD,108 other apps.
Existing session runtime variants remain unchanged.


2026-10-12: All8 frontends use UI66 (universal bottom tray; retains UI65 tab action
slot), session110 Drive,111 Studio/CAD,112 others. Runtime variants preserved.

2026-10-12: UI alpha67 adds shared shell-backed layout/comments/reminders
shortcuts and connected plugin manager, stable cross-app pin IDs. All8 adopt
session113 Drive,114 Studio/CAD,115 other apps. Prior bottom-tray styling retained.


2026-10-12: native Map setup/app downloads are opt-in through
`AETHER_NATIVE_MAP_DOWNLOADS`, pointing at Map's built `map-downloads.json`.
The Rust host verifies and snapshots all six product artifacts before serving.
No sibling paths are inferred and no installer runs automatically. See
[MAP_DISTRIBUTION.md](crates/server/MAP_DISTRIBUTION.md). This is not a live cutover.

### Saved Map export installation — 2026-10-12

Rebuild Map with `npm run build:automation` and install its hashed worker manifest
through `AETHER_NATIVE_PRODUCTS` to enable native project ZIP/SVG downloads.
Map owns wireframe/show semantics; Studio owns current authority and stored media.
See `crates/server/MAP_EXPORTS.md`. Development verification uses disposable data;
original installation cutover remains gated.


## Live editor agent tools — 2026-10-13

The pre-alpha installation on8780 now includes CAD/Sketch live editing through
ChatGPT, Claude and Gemini. After Studio sign-in, use Plugins → My connections,
then AI Advisor in an open Part/drawing. Try “Create a40×20mm rectangle onXY and
extrude it5mm.” Operations use normal exact rebuild, history and document saves.
Live provider sign-in/inference is still unqualified; native/provider fixtures
and actual browser/kernel edit/save/reopen paths pass. See
`crates/server/NATIVE_AGENTS.md` for tool coverage and limitations.

All8 frontends consume immutable UI75. Session123 retains Studio119 runtime;
124 retains Drive120;125 retains CAD121 including import fixes;126 retains122
for Map/Animation/Sketch/Vector/IO. These are peer-only repacks. Session source
runtime is unchanged. CAD/Map compatibility manifests contain matching hashes.
The active private marker points to `agent-editing-20261013-r2/service-generation`
with current native data, provider accounts and Interactive scheduling preserved.
Both legacy Python authorities remain off.


## CAD alpha-0.1.1 available update — 2026-10-24

Staged from Aether-CAD alpha-0.1 commit
`acb2fa94104fd2a8fb9595b7fe57515e71b0c743`, with its matching CAD worker:
`alpha-0.1.1`, manifest SHA-256
`3b6f8a9ce704c01488ac75f42cff53d7645ebbeef4ee74c4d1fd37016f665124`
(3,519 files). This is an available app update, **not activated**. Studio and all
installed app selections remain unchanged, including the latest Map installation.
The operator status before/after staging confirms every other app record is equal.

This increment aligns UI and agent closed-region selection, fixes curved-edge
picking, and adds explicit agent sketch frames. Verification passes: 1,771 app
tests (one existing skip), 1,114 engine tests, 258 packaged-worker release tests,
types/builds, fresh-process geometry/STEP checks, and the seven-step mouse
model/edit/save/reopen workflow with analytic volume and stable-identity checks.
The CAD test oracle now uses its hash-pinned codec wheel, not an editable sibling.
No host restart, database/settings change, remote push or other-app activation.
The broader CAD baseline remains in progress; drawings and assembly/agent coverage
are not declared complete. Source status and evidence live in the CAD repository.


## CAD alpha-0.1.2 available update — 2026-10-24

Staged from Aether-CAD alpha-0.1 commit `f52bcc5feef1d816bd2123b6368cc74043b13984`.
Manifest SHA-256 `3242be11b9d4d8587fe2ee621453a7e27aa35c5a3976330c267215bfddb7336f`; 3,519 files,
including the matching CAD worker (zipapp SHA-256
`61eb92c82883ce55ffb7bb6c52c5aa1638e6968f9805932416f60dc97052082b`).
This is an available update, **not activated**. Before/after operator status
confirms every installed selection, every non-CAD app record and activation
sequence 0 are unchanged. Map remains `bundled-49d20aa86d0814e0`. No host restart,
database or network/settings changes, and no remote push.

Real Part drawings now have canonical local .acdrawing save/open, OCCT base and
projected views, hidden lines, editable sheets/views, overall dimensions and
notes, explicit source refresh, undo/redo and SVG/DXF exports. UI and local
headless operations share the document commands/projector. Validation: 1,124
engine tests; 1,775 app tests passed in the full run, one old text expectation
corrected and all 32 affected tests pass (one existing skip); all 258 native
release tests; types/build; fresh-process drawings/STEP/full-kernel/zipapp; the
seven-step authenticated drawing browser flow and existing Animation browser
fixture. All checks use disposable fixtures, not the live installation.

Remaining: sections, assembly drawings/BOM, edge-attached/angular/radial
dimensions, PDF, title-block editing, drag placement, Studio drawing storage and
live AI/MCP exposure. Assemblies/agent breadth and remaining modeling variants
still keep the broader baseline goal open. Evidence: CAD
`.verification/baseline-2026-10-24/`; supported contract: `DRAWING_FORMAT.md`.


## CAD alpha-0.1.3 available update — 2026-10-24


Local CAD commit `2fb2c35e98e587bd2425860d6dac5733e2b6e6c2` qualifies Drawing
storage, source links and guarded live editing. All 1,786 app tests (one existing
skip), 1,125 engine tests, 260 native worker tests, type/build checks and fresh
headless drawing/region/STEP/package checks pass. Ten authenticated browser flows
cover separate autosave IDs, source edit/refresh, undo/redo, SVG/DXF, file reopen,
read-only sheet browsing, live MCP edits/stale refusal, new Drawing creation,
rename/copy and reopen. Existing Animation browser regression passes. Earlier
UI-state and harness-selector/rejection failures are retained and described in
CAD STATUS.md; final checks use frozen worker bytes.

Staged CAD `alpha-0.1.3`, manifest SHA-256
`58243eb971a46657d76184b31177cc7b6227f01ebc81b93c91768fa1c7eb574a`, 3,519 files,
matching worker SHA-256
`0939774f6b26b9b2018ccee3640a6d786059e19e83137b73fa1c2fd7b31673b2`.
**Not activated**, no push. Before/after operator status proves every installed
selection and every non-CAD app record is unchanged, including Map's newly
activated `alpha-0.1.1`; activation sequence remains 1. No host restart, database,
network or settings change. Evidence is under CAD
`.verification/baseline-2026-10-24/drawing-lifecycle-*` and
`release-drawing-browser/results.json`.

Changed files: CAD drawing document/source reference/file types, controller/file
adapter, hosted document transport/navigation, main lifecycle, tabs/dialogs/routes,
live drawing agent and AI context, metadata-only product adapter, packaged runtime,
focused unit/native/browser tests and Drawing/release/status/roadmap documentation
(35 files). No shared UI or other app implementation changed. This releases only
the drawing lifecycle claim. The overall baseline goal remains active: sections,
assembly drawings/BOM, edge/angular/radial dimensions, PDF, preview images,
assembly/agent edit breadth and remaining modeling variants are not complete.


## CAD alpha-0.1.4 staged — Assembly editing — 2026-10-24

Source: Aether-CAD `alpha-0.1`, local commit
`8a108e96d54c2ccdc117f983adb1c88d64542156`. Staged immutable CAD
`alpha-0.1.4`, 3,519 files, manifest SHA-256
`ff71b55039926027b6f492ed9a9972bbdaf3871d9f6f6235589a1ad09fe4c0f9`.
**Not activated.** Matching worker remains SHA-256
`0939774f6b26b9b2018ccee3640a6d786059e19e83137b73fa1c2fd7b31673b2`.

Live agents can inspect and edit explicit instances, connectors, mates, DOFs and
limits, and linear relations through the existing native Assembly operations.
An isolated archive is solved before replacing the open document; cancellation,
permission/context changes, stale revisions and failed solves preserve it.
Opaque editor revision tokens also refuse old requests after undo/reopen when
the archive counter repeats. One-step atomic edit/recipe history remains an
explicit limit. Contact editing is refused by the pinned codec; the tracker now
records that packaging gap rather than claiming parity.

Qualification: full app 1,816 passed/one existing skip; 64 focused tests pass after
the final revision-token correction; types and frontend/worker builds pass. The
worker bytes exactly match the prior 260-test native qualification. Six real
MCP/browser flows pass, including the undo/divergent-edit revision reuse case,
failed edit guards, creation/removal/suppression, saved reopen and stale requests
after reload. The existing eight-instance UI/provider-agent recipe, undo/redo and
reopen fixture passes too; both runs also pass the Animation browser regression.
No real provider inference is claimed from the scripted provider fixture.

Immediate before/after operator status proves all installed selections and all
non-CAD app records are unchanged. Map stays `alpha-0.1.1`; activation sequence
stays 1. No host restart, database/network/settings change or push.
Evidence: `../Aether-CAD/.verification/baseline-2026-10-24/assembly-edit-*`,
`release-assembly-edit-browser/results.json`, and
`release-assembly-regression-browser/cad-browser-report.json`.


## CAD alpha-0.1.5 staged — owned Assembly runtime and contacts — 2026-10-24

Local CAD `alpha-0.1` commit `b61c73a0fd687790886f1237f4f27e2b97a65265`.
Staged `alpha-0.1.5`, 3,519 files, manifest SHA-256
`ab0e13adb3be5ef6eb17c668c6c5ddbb8be259a40cf243d0d161df8a2b3a3e1a`;
matching worker SHA-256
`acdfefceed193f27f0669b585160a43b59a210562892743acb6bb75e107606fd`.
**Not activated**, no push. Immediate pre/post operator checks prove every
installed selection and all non-CAD app records unchanged. Map remains
`alpha-0.1.1`; activation sequence remains 1. No host restart, DB, portal/network
or security setting change.

CAD Assembly metadata now uses its own release-pinned codec via an explicit
workspace operation on the existing authorized `/api/cad/assembly` service.
No production Studio change. The old solve request remains supported; request,
response and client document limits are unchanged. Browser-local immutable
archive handles preserve cancellation, concurrent-edit and closed-handle guards.
Contact-enabled UI and agent edits validate exact geometry before the live swap.
Suppressed sets/occurrences stay off, missing solids refuse verification, and
failed contact checks preserve the original document. Checks are discrete poses,
not continuous swept collision detection.

Canonical Animation source commit `453b382a2d690ab588848c5e917c75a6c1158be8`
fixes silent old-reader loss of contact intent. New codec20's five runtime modules
match that immutable commit; contact/cam intent requires graph schema 2. Ordinary
files keep schema 1 and old/new/old byte-identical roundtrips. Old readers reject
new intent; restoring an old CAD cannot open newly authored contact/cam files.
Animation's installed app/runtime is untouched. Canonical source has 66 focused
passing tests and actual frozen-codec19 rejection evidence.

Qualification: 1,824 app tests passed/one existing skip; 1,126 engine tests;
app/engine types and build. The first browser run exposed ignored free-DOF values
in the TS job translator. Fixed without changing authored rest placements; all
76 affected tests and the final build pass. The frozen final worker passes all
268 native tests plus headless geometry/STEP/region checks. All six real
MCP/browser steps pass with contactsVerified true, no browser errors and no
`/cad/rpc` calls: actual overlap refusal, suppression, clear slider movement,
stale/undo/reopen guards and schema-2 persistence. The eight-instance UI and
scripted-provider recipe/history/reopen regression passes too; both also pass
Animation's existing browser flow. No real model inference is claimed.

Changed files: 27 scoped CAD source/test/packaging/docs files; Animation canonical
codec, focused tests and ALPHA source-status only (3 files). Evidence under CAD
`.verification/baseline-2026-10-24/assembly-owned-*`, including the initial failed
browser attempt and final `assembly-owned-browser/results.json`.

A further nonzero-DOF probe found two remaining pose inconsistencies: combined
Ball XYZ rotations disagree with the canonical saved pose, and Pin Slot travel
uses the wrong axis (with canonical motion ordering needing review). Other
movable mate kinds agree. These are the next bounded task, ahead of full history,
contact editing/list panels, nested assemblies and cam/sweep joints. Drawings and
remaining modeling variants still keep the overall baseline goal active.


## CAD alpha-0.1.6 staged — saved joint pose consistency — 2026-10-24

Local CAD alpha-0.1 commit `5ab1d1c6d76ee9e2828b318504cc36a3aab90591`.
Staged `alpha-0.1.6`, 3,519 files, manifest SHA-256
`e4fb9eb58d796d40e99b3f5926856d6b66cd816d4787cca43499af3fc97b9270`;
matching worker `75569b0425185c9d2b813dd7ffa466314d20f15a48a2884bb056fc22d1bbe3b4`.
Not activated; no push. Immediate pre/post checks prove all installed selections
and all non-CAD app records unchanged, including Map alpha-0.1.1. Activation
sequence remains 1. No host restart, database, portal/network or security change.

Ball XYZ rotations, exact half turns and Pin Slot travel/order now match saved
canonical poses. Signed relations retain offsets and whole turns. Browser,
contact checks and saved workers use the same derived initial pose without
rewriting authored placements. Invalid/conflicting coordinates fail atomically.
Canonical Animation source `855619103608f0c6edd79e29141af30dde39db60` fixes reverse
mate-tree grounding and dependency-ordered relations, with cycle/anchor guards.
Its five codec21 modules are hash-verified inside CAD's immutable wheel and worker;
installed Animation is unchanged. Codec SHA-256:
`9c1b9eef4d47a2a831b74242e0cfb9da13a53a971e1ce4b65a94e5e4012d8083`.

Qualification: 1,830 app tests/one existing skip, 1,137 engine tests; final affected
90 app and 37 engine tests; types/build. Canonical focused tests: 76. Final frozen
native suite: 307, including 39 saved/reopened pose comparisons across all eight
mate types and both ground directions. Exact headless/STEP/region checks pass.
All eight actual MCP/browser flows pass with contactsVerified, no browser errors
and no legacy /cad/rpc calls. Ball and Pin Slot receive nonzero edits and another
contact validation after reopen. Eight-instance UI/scripted-provider composition,
history/reopen and Animation-client regressions also pass. No real model inference
claimed. Earlier two browser attempts failed at fixture cleanup only; short unique
connection names fix duplicate/truncated-name lookup. Failed evidence retained.

Evidence: CAD `.verification/baseline-2026-10-24/joint-pose-*`, especially
`joint-pose-qualified-browser/results.json`, final package verification and
release-verification.json. Changed 18 scoped CAD source/test/runtime/docs files;
canonical Animation correction is a separate three-file local commit. This
releases the bounded pose claim only. Next: shared multi-step UI/agent history,
multi-coordinate mate UI and the misleading assembly Parts(0) panel; then contact
editing/list panels, closed loops, nested/cam/sweep and remaining drawing/modeling
gates. No full baseline parity claim.


## 2026-10-24 — CAD alpha-0.1.7 staged: assembly editing continuity

Local CAD commit `741b07bbfbd4995d8438a6d2f979d5515e5b5acc` is staged as
`alpha-0.1.7`, 3,519 files, manifest SHA-256
`7e3689f31a9b1f9a0c8a71dcd1f8650b30573ca0047b4163034361b5e426f2f0`.
Not activated or pushed. Immediate before/after checks prove every installed
selection and every non-CAD record unchanged; activation sequence remains 1,
Map remains alpha-0.1.1. No server, database, network or settings changes.

The 22-file packet adds bounded shared UI/agent Assembly history (64 steps,
64 MiB archive text), keyboard undo/redo, atomic compound operations, editable
multi-DOF coordinates/limits, and the canonical Components panel. Real browser
copying exposed an existing embedded Part identity mismatch; copies/extracted
parts now receive geometry after the codec assigns the new definition ID, and
regeneration preserves ownership. Failed actions leave the original unchanged.

Verification: fresh full app run 1,840 pass/one existing skip; final affected 71
pass, types/build. All nine final actual MCP/browser flows pass (474.53 seconds),
contactsVerified true, no page errors or legacy /cad/rpc. Covers multi-step
history/ABA refusal, relations/contact guards, Ball/Pin Slot UI values/limits,
keyboard undo/agent redo, copy identity/geometry and saved reopen. Existing
eight-instance UI/scripted-provider recipe and Animation-client regressions pass.
No real model inference claimed. Earlier stale-import/selector failures and the
real copy failure are retained. Worker `75569b0425185c9d2b813dd7ffa466314d20f15a48a2884bb056fc22d1bbe3b4`
and codec21 are byte-identical to the prior 307-native/1,137-engine-test qualified
release; source/codec/zipapp equality rechecked after build.

Evidence: CAD `.verification/baseline-2026-10-24/assembly-continuity-*` and
`assembly-copy-identity-*`, especially final-browser/results.json and
release-verification.json. The bounded editing-continuity claim is released.
Next: contact list/edit UI, compound Unlock, and refusal of body moves between
two occurrences of the same definition; then remaining closed-loop/nested/cam/
sweep and drawing/modeling gates. The overall baseline goal remains active.


## 2026-10-24 — CAD alpha-0.1.8 staged: assembly contact management

Local CAD commit `6d3080c332c059ff32a312f5f99d2f2273fd1a53`; 3,519 files; manifest
`90e79e2f6588225b88a059af1eef63ec9905d5d0a03d8f98069752418ebbcef3`. Not activated or pushed. Before/after staging checks
prove all installed selections and all non-CAD records unchanged, including Map
alpha-0.1.1; activation sequence remains 1. No host, database or settings change.

Visible canonical contact list/edit/member/suppress/remove controls share agent
operations and exact validation. Suppressed members are retained; stale/read-only
edits are refused; collision failures are visible and atomic. Unlock is one
undoable transaction, and body moves between linked occurrences are refused.
Full app tests: 1,852 pass/one existing skip. Final affected checks: 80 pass;
types/build pass. Actual contact UI/MCP browser workflow and Animation-client
regression pass, including overlap refusal, undo and saved reopen; no page errors
or legacy /cad/rpc calls. Earlier missing-menu browser failure is fixed and retained.
Worker `75569b0425185c9d2b813dd7ffa466314d20f15a48a2884bb056fc22d1bbe3b4`
and pinned codec21 remain byte-identical to the prior 307-native/1,137-engine-test
qualification. Source/package equality rechecked. Contacts check discrete positions;
continuous collision, closed loops, nested/cam/sweep and drawing/modeling gates remain.

Evidence: CAD `.verification/baseline-2026-10-24/contacts-*`, especially
`contacts-qualified-browser/results.json` and `contacts-release-verification.json`.
This releases the bounded contact claim. Overall baseline goal remains active.


## 2026-10-24 — CAD alpha-0.1.9 staged: contextual history controls

Local CAD commit `1e32ad48066ea569ae3d4e7e62ebee534afeb4ec`; 3,519 files; manifest
`ede862b95c3cae4ffd20e7ab60131451a6c19a4ba527db34bda3b21435dab924`. Not activated or pushed. All installed selections
and all non-CAD records remain unchanged, Map alpha-0.1.1 and activation sequence 1.
No host, database, portal/network or security changes.

The common Undo/Redo buttons now use Sketch, Part or Assembly history according
to the active workspace. Inactive/read-only Part snapshots cannot be restored
through that command, and modal/text/sketch keyboard ownership is preserved.
24 focused tests, types/build and the actual copy/common-button undo/redo/reopen
browser flow pass; copied definition/occurrence geometry is retained. Animation
client regression passes; no browser errors or legacy /cad/rpc. Two initial DOM
fixtures omitted the public StudioWorkspace container and are retained as failed
evidence. Worker/codec hashes equal the prior native-qualified release. Evidence:
CAD `.verification/baseline-2026-10-24/contextual-history-*`. Bounded claim released;
overall baseline remains active. Next: real drawing sections and hatching.


## 2026-10-24 — CAD alpha-0.1.10 staged: exact drawing sections

Local CAD commit `7147e06b0ee2eef047a744219ff35601d02c5747`; 3,519 files;
manifest `01e6351b1ba8861691019f343b678bc6a5cf54696e5fab8a15f42578addb9520`.
Not activated or pushed. Immediate pre/post checks prove all installed selections
and non-CAD records unchanged, including Map alpha-0.1.1; activation sequence 1.
No host, database, portal/network, download or security settings changed.

Principal planar sections use exact cut solids and hole-clipped hatching, with
paper spacing, source refresh/history/reopen, SVG/DXF and shared UI/agent commands.
Drawing format 2 preserves cut intent; the prior reader refuses it, and the new
reader retains format-1 compatibility. Full engine: 1,146 pass. Full app: 1,856
pass/one existing skip. Types/build and 308 native tests pass. All 11 browser
workflows pass, including live MCP and saved/read-only reopening; no page errors.
The actual Animation-client regression passes. The final readability cleanup
passes 14 focused cases, types/build, fresh-process drawing/reader/package checks
and all 308 native tests again. Its 3,517 frontend files are byte-identical to
the browser-qualified output. Final worker hash:
`360daff4a45cc586fdcd8bc4f5838370d85cbd5aacc9804882150b87f7ede504`.
Canonical codec21 is unchanged. Evidence: CAD
`.verification/baseline-2026-10-24/drawing-sections-*`.

Jonathan requested maintainable feature modules. CAD AGENTS.md now records that
contract, DRAWING_FORMAT.md maps ownership, and the section implementation has
readable resource-lifetime handling in its own module. Next: extract existing
feature implementations from the older 3,337-line evaluator. General baseline
gaps remain: assembly sources/BOM, edge/angular/radial dimensions, PDF, stepped
cuts/cutting-line annotations, general assembly loops/nesting/cam/sweep and the
remaining modeling variants. Overall goal remains active.


## 2026-10-24 — CAD alpha-0.1.11 staged: focused kernel feature modules

Local CAD commit `0b813659e2d55199f7bc59551b023c087d3e766d`; 3,519 files;
manifest `0dd39fbb100e47416337cee7e9aef3e80c9de0a89fa05ef2d0c1eec9f47118e5`.
Not activated or pushed. Immediate pre/post staging checks prove every installed
selection and all non-CAD records unchanged, including Map alpha-0.1.1; activation
sequence remains 1. No host, database, portal/network, download or security changes.

Fillet/chamfer, Boolean and pattern implementations now own focused modules under
`aether-engine/src/kernel/features/`, with typed dependencies, explicit resource
ownership, shared error identities and product-local vector helpers. The evaluator
retains replay/cache/transaction coordination and decreases from 3,337 to 3,069
lines. ARCHITECTURE maps ownership; RELEASING includes the CAD-owned modeling
browser fixture. Larger extrusion/revolve, sheet-metal, surface and other branches
still need extraction. This is the first extraction, not a claim that all older
large files or the overall CAD baseline are finished.

Verification: 1,146 engine tests, 1,856 app tests/one existing skip, types/build,
308 native tests, headless exact geometry/export, saved region/frame/replay and
drawing section/export/reopen checks pass. All 16 actual modeling browser steps
and the Animation-client regression pass in 293.61 seconds, with no browser errors
or server geometry requests. Before/after frozen-worker comparisons retain stable
IDs/anchors/fingerprints, geometry/bounds/measurements, body outputs/scopes/frames
for the saved model and both hole directions (1e-9 numeric tolerance; diagnostic
OCCT traversal indexes excluded, incidence degrees retained). An old-to-old
control passes. Two earlier browser attempts remain: one unreproduced default
hole-preview refusal, then an incorrect negative assertion that assumed no
material where the prior revolve/union put material. Explicit direction passes;
no separate product fix is claimed for that first refusal.

Matching worker SHA-256:
`09c42ffe5c7d44a7958ea32a43e0fc3e7a01304cce01246f2135d6f143ced3e8`.
Canonical codec21 is unchanged. Evidence: CAD
`.verification/baseline-2026-10-24/evaluator-modules-*`, particularly
`evaluator-modules-tools-qualified/log.json`, `evaluator-modules-before-after.json`
and `evaluator-modules-release-verification.json`. This releases the bounded
module-extraction claim. The baseline goal remains active.


## 2026-10-24 — CAD alpha-0.1.12 staged: vector drawing PDF

Local CAD commit `3e8a4ab9146006b9e0038c361ebad3ab66b447f0`; 3,526 files;
manifest `0459bc4148489bea8b8e55d9fcd6340c35b8bde87d9d73c924a270486f7d266e`. Not activated or pushed. Immediate pre/post staging
checks prove every installed selection and all non-CAD records unchanged,
including Map alpha-0.1.1; activation sequence stays 1. No host, database,
portal/network, downloads or security-setting changes.

Active/all-sheet PDF is functional through the UI, explicitly shared live MCP
and the packaged local runner, using the same built drawing and bundled font.
Geometry/text remain vector/searchable with physical paper sizes and clipped
section hatches. Missing glyphs and invalid selections are refused. Async
revision/context/cancellation guards prevent stale results; read-only export does
not alter stored revisions. A real rendered defect was corrected: dimension-label
alignment now comes from the shared layout and agrees across canvas/SVG/DXF/PDF.

The feature owns focused PDF/envelope modules and browser/Node font adapters with
adjacent tests. No new feature implementation was added to a large entry point;
the large worker diff is generated dependency bundling, not maintained source.
Full suites: 1,149 engine, 1,865 app/one existing skip. Final alignment checks:
13 engine and 34 app; final synchronous route guard: five checks; types/build pass.
Final matching worker: 308 native tests pass (213.24 s). Packaged drawings pass
12 fresh-process cases, PDF passes 10, existing kernel/region/replay regressions
pass. Independent pypdf/pdfplumber checks and both rendered pages pass. Final
browser: all 11 workflows and the actual Animation-client regression pass
(133.89 s), errors []; independent parsing of actual UI/MCP/read-only downloads
passes. Initial test assumptions and the corrected visual defect remain recorded
in CAD STATUS and evidence.

Worker SHA-256: `57bf791c7344dafd3eb1ccbc14b4bd2f0f416421a9aa8d78d4db6b47451223b8`.
Codec21 is unchanged. Font and notices match the pinned asset package in frontend
and worker. Evidence: CAD `.verification/baseline-2026-10-24/drawing-pdf-*`.
Remaining baseline work includes model edges projected onto sketch planes,
assembly drawings/BOM, richer dimensions, advanced assembly/modeling variants
and further extraction of older large files. This releases the bounded PDF
claim; the overall baseline goal remains active.


## 2026-10-24 — CAD alpha-0.1.13 staged: model geometry in sketches

Local CAD commit `d633dc14647598c2d9d49fdba62c47eaf8cef16d`; 3,526 staged files
(3,524 frontend files plus worker artifacts); manifest
`7e085f3688a58458b4e24569f84839ee59ab57d9faf0ea1b1511c9c35ae481a5`. Not activated or pushed. Immediate pre/post staging
checks prove all installed selections and all non-CAD records unchanged,
including Map alpha-0.1.1; activation sequence stays 1. No host, database,
portal/network, downloads or security-setting changes.

Include 3D edges projects selected exact body boundaries, faces, edges or vertices
onto an arbitrary sketch plane. Analytic conics/cubics stay analytic; other curves
use explicit bounded approximation. Duplicate projected boundaries are removed.
The UI, live agent and saved runner share validated insertion, history scoping
and atomic commit behavior. Coplanar face auto-projection stays separate.
The actual browser exposed a registered-but-disabled Include command: registration
and editing availability now share one focused sketch-tool module.

Geometry, selection/lifetime, coordinate mapping, deduplication, validated UI
transactions and agent adapters own separate modules with adjacent tests. New
production modules range from 19 to 102 lines. Entry points only route calls;
main.ts shrank. No new dependency, document format or canonical codec change.

Verification: full engine 1,160; full app 1,887/one existing skip; final focused
projection/command checks 22; final native worker 313. Types/build, headless exact
kernel, saved region/frame/replay and codec-package checks pass. Actual projection
browser passes UI include/undo, live MCP refusal/commit/history, extrusion and
saved reopen (64.20 s), with no browser errors or server geometry requests.
The broader 16-step modeling browser and Animation-client regression pass
(293.10 s), errors []. Screenshots inspected; all frozen frontend and worker
hashes match after qualification. Initial fixture cleanup, saved-command naming
and disabled-command failures remain recorded in CAD STATUS and evidence.

Worker SHA-256:
`59d55a5e97721c6140e8a940e321930dee695965b789446be511bfdb665fac67`.
Pinned codec21 unchanged. Evidence: CAD
`.verification/baseline-2026-10-24/model-projection-*`.
These are independent editable copies, not persistent model links or silhouettes.
Associative source edits, split/deleted-edge behavior, repair/break-link and
constraint intent remain open; see Model_Sketch_Projection.md. The broader CAD
baseline goal remains active. This releases only the model-projection claim.


## 2026-10-25 — CAD alpha-0.1.14 installed locally

Jonathan authorized a local checkpoint and frequent qualified CAD app updates.
Installed immutable CAD alpha-0.1.14 from local commit
`00f1286309f2a8944d0cff7e6e536f5cbea67d66` (implementation `262cf78`).
Manifest SHA-256: `aa92ba1e1a07d82279da03051d82b1931e5c8bdd6314a215af92f4fac1b83da1`.
Worker SHA-256: `a7ac606b13ac5e4fe72c7b16119dbc91fa86c853d4e14ee68c11e44143657105`.
The release includes the Files panel/tray commit `5c6f4a1` and pinned Aether UI
alpha.208 (`ec905e3`). It also includes the previously staged CAD baseline
increments and the signed projected-dimension/compact projection-editor fixes.

Verified engine 1,173, app 1,893 plus one existing skip, native 315, focused
projection window 10, TypeScript/build, exact kernel/region replay and codec
provenance/refusals. Final projected-dimension browser three workflows pass;
broader modeling 16 and existing-editor/new-worker seven workflows pass, with
actual Animation-client regression. Newly saved Part22 documents require a
compatible reader; rollback does not downgrade documents. Persistent model-edge
association and the broader SolidCraft baseline remain unfinished.

The host is ready, still studio-alpha-0.1.1, hash
`37f530ba22e4c933c2f6b9965e126d4875043cdab0948ed1ae96571f117d3378`.
Host process unchanged (22157), activation sequence 2 to 3. All non-CAD app
records and configuration hashes unchanged, including Map alpha-0.1.2.
Map entry/ping, 3,530 package files and six Pi download files verified; five
public downloads match and the protected app.zip requires authentication and
matches its disk hash. No host/database restart, portal/network/security change
or remote push. Evidence: CAD `.verification/baseline-2026-10-24/` files
`projected-dimension-installed-release.json`, `projected-dimension-install-*`,
`projected-dimension-activation.json` and browser/qualification reports.


## 2026-10-25 — Installed Files panel and shared tray confirmed

The user's requested CAD commit 5c6f4a1 and Aether UI ec905e3/alpha.208 are
already ancestors/inputs of the newly installed CAD alpha-0.1.14; no duplicate
release, rebuild or second activation was needed. Verified all 3,526 installed
CAD file hashes. Three real-browser workflows against those installed frontend
and worker files pass (32.67 s): Files/list/gallery/persistence; folder creation,
drag into/out of folder and synchronized tray; relocated Part tray toggle,
right-click actions and non-overflowing layout. Screenshots inspected. Test data
lived only in the disposable host. The initial smoke script's ambiguous New
folder selector was scoped to its dialog; no product fix was necessary. Both
runs are retained. Actual Animation-client regression also passes.

Host ready; process22157 and configuration unchanged. Map alpha-0.1.2, all other
app selections, all 3,530 Map package files and six Pi downloads unchanged.
Source STATUS now records installation; local documentation checkpoint only.
Evidence: CAD `.verification/baseline-2026-10-24/files-panel-installed-release.json`,
`files-panel-installed-browser-final/` and `projected-dimension-install-files-panel.json`.
User entry: http://localhost:8780/cad/; open Files with the bottom-left folder
button. Existing tabs should reopen the canonical CAD entry to pick the new
release rather than retain a previously pinned app URL. No remote push.


## 2026-10-25 — CAD alpha-0.1.15 installed: contextual panel menus

Jonathan requested functional panel/item right-click actions and removal of the
generic Undo/Redo/Fit/Settings popup and footer. Local CAD commit
`1ce8f1b56a7a7e1416d1bbd8a263eb79097a14ab` consumes shared Aether UI alpha.209,
commit `4a02c8a`. Installed manifest SHA-256:
`a0d990cd9f77c4f368f31abaf17c158e99cd743b381ea227b63ef93521276812`.
All 3,524 frontend files match the manifest and the browser-qualified candidate.
This frontend-only package retains the identical alpha-0.1.14 CAD worker.

Files/folder/document menus expose creation, folder organization, import/manage
and list/gallery controls. Features and Parts provide contextual creation,
visibility, folder, tree, camera/display and item operations through existing
validated handlers. Unsupported placeholder feature commands are omitted.
The browser exposed a separate Part Undo/Redo availability defect: the persistent
SketchEditor controller must be tested for active state, not existence. The
single guard fix restores ordinary history without adding it back to the menus.

Qualified UI/CAD types and builds, 1,173 engine and 315 native tests, headless
kernel/region checks, 48 final focused CAD and 33 final focused UI tests. Full
source suites were exercised; the obsolete CAD placeholder assertion and UI
load-related timeouts passed on focused rerun. Four actual authenticated browser
workflows pass (110.59s, no page errors), including folder mutations, feature
suppression/history, body visibility/save/reopen and camera/edit commands.
All browser mutations used disposable documents, not production data.

CAS activation alpha-0.1.14 -> alpha-0.1.15 advanced sequence 3 -> 4 without restart.
Host ready, process 22157, generation studio-alpha-0.1.1; host SHA-256
`37f530ba22e4c933c2f6b9965e126d4875043cdab0948ed1ae96571f117d3378`.
Pre/post audits prove configuration hashes, all other app selections/records,
Map alpha-0.1.2 and all 3,530 Map package files unchanged. Map entry and ping
pass; all six Pi download files are verified (five public responses match;
protected app.zip correctly requires authentication and matches its disk hash).
No host/database restart, portal/network/security changes or remote push.

Evidence in CAD `.verification/baseline-2026-10-24/`: `panel-context-stage.json`,
`panel-context-activate.json`, `panel-context-installed-release.json`,
`panel-context-preservation.json`, `panel-context-browser-qualified/`,
`panel-context-qualification/` and the pre/post `projected-dimension-install-panel-context-*` audits.
User document entry: http://localhost:8780/cad/_releases/alpha-0.1.15/index.html?document=6ef9bdfff3979d8734329aa539efbe7b
Older pinned tabs remain on their named release until reopened. The broader CAD
baseline goal remains unfinished; this completes only the panel-menu claim.


## 2026-10-25 — UI alpha-0.1.1 installed: shared panel context standard

Gallery release alpha-0.1.1 uses library alpha.210, source
`38161b979c1fdbcac71c6a781e27e09c4c5f1fae`. Manifest SHA-256:
`eb9dfa59bac28d02debf25eb55d2d4fc9db432669043e8f90264e94e967c64f8`.
All 3,545 installed frontend files match the qualified build. UI's full suite
passes 920 tests/176 files, final tree/specimen checks 9; types, library and
gallery builds pass. Chrome verifies folder creation, collection visibility,
row menus and rollback; screenshots inspected, no page errors. Shared widget
menus omit unconnected actions and expose real panel controls on empty space.

Host ready with unchanged process 22157 and hash
`37f530ba22e4c933c2f6b9965e126d4875043cdab0948ed1ae96571f117d3378`;
all other app selections/records and configuration hashes unchanged. CAD stays
alpha-0.1.15. Map stays alpha-0.1.2 with all 3,530 package files and six Pi downloads
verified. No host restart, database/network/security changes or remote push.
Map's UI210 adoption is pending its other agent's Files/media checkpoint, as
Jonathan explicitly requested. Evidence: Aether-UI
`.verification/context-standard-2026-10-25/{installed,stage,activate}.json`,
pre/post audits, test logs and gallery-browser results/screenshots.

## 2026-10-25 — UI alpha-0.1.2 installed: live context submenu stability

Independent gallery release alpha-0.1.2 uses shared library alpha.211 and source
`f5f7f2ed141301cd27974565c4d9c76610e22285`. Manifest SHA-256:
`ecc30a552a55ff8fcdfc79d03daf53674e2f4fe11288baf94ceb9cb37226fac4`.
A point-anchored menu now retains its submenu and keyboard focus while its parent
panel refreshes. Map's real Chrome cards/list workflow exposed the defect and
passes with this fix. Full UI rerun: 921 tests/176 files pass; types, library and
gallery builds pass. The first full run had one unrelated WorkspaceAgent readiness
timeout; its focused rerun and the full rerun both pass without test relaxation.

All 3,545 installed frontend hashes match the qualified build. Server ready;
no restart (same PID 22157), host hash/configuration and every other app selection
and installed record unchanged. Map remains alpha-0.1.2: all 3,530 package files
and six Pi downloads verified. CAD remains alpha-0.1.15. No database, network,
portal or security changes; local source commit only, nothing pushed.
Evidence: Aether-UI `.verification/context-standard-2026-10-25/installed-211.json`,
`stage-211.json`, `activate-211.json`, `install-ui211-{before,after}.json` and logs.

Map integration is waiting for the Files/media/tray agent's checkpoint, as
Jonathan requested. Its source is still HEAD 483e646 with that agent's changes
uncommitted. Our scoped patch and tests are parked in Aether-Map
`.verification/context-standard-2026-10-25/`; HANDOFF.txt describes integration.
Prospective Map: 1,189 full tests pass; final affected UI211 checks 14 pass;
build/types and four browser workflows pass, including clip copy/paste and the
Files background. The test-only snapshot must not be promoted before checkpoint.

## 2026-10-25 — Map alpha-0.1.4 installed after Files/media checkpoint

The other agent's source 397ada9 and install record d988d11 / alpha-0.1.3 landed
before integration. The shared context standard is now installed as Map
alpha-0.1.4, source `902b2e92580a2d21c9af33aa4a7eb9a29f0aa930`, manifest SHA-256
`696f917207ac37f4627f6cb4f7404982c103ad7212c7cc76b16c341e2c8df319`.
Map consumes shared UI alpha.211; UI gallery remains alpha-0.1.2. This supersedes
the earlier pending-checkpoint entries above. The new Files/media panels are
included, with the full Files background receiving its creation/view menu.

Canonical Map 1,190 tests/166 files, types, production/automation builds and five
Chrome workflows pass. The previous broad e2e suite has stale pre-existing
selectors, documented by the other agent under alpha-0.1.3; this release qualifies
the affected workflows rather than claiming that entire suite is green. Runtime
worker build bytes are unchanged. Source and install records committed locally
on alpha-0.1; no remote push.

All 3,520 installed frontend hashes match the qualified build. The old Map
alpha-0.1.3 package remains byte-identical and supplies the exact existing worker
and downloads; all six Pi files verified, public download endpoints and Map ping
working. Server ready, no restart: same process22157 and host hash
`37f530ba22e4c933c2f6b9965e126d4875043cdab0948ed1ae96571f117d3378`.
Every other app's selection/installed records and all configuration hashes are
unchanged; CAD remains alpha-0.1.15 and UI alpha-0.1.2. No database, portal,
network or security settings were changed.

Evidence: Aether-Map `.verification/context-standard-2026-10-25/installed.json`,
`stage.json`, `activate.json`, `canonical-{tests,build-final,browser}.log`,
`verify-map-install.py`, plus Aether-UI's `install-map4-{before,after}.json`.
Browser screenshots: Aether-Map `test-results/9205/`.

## 2026-10-25 — CAD alpha-0.1.16 installed: Hybrid design contents and Drive

CAD source `ca0506737173091224c8447ed824f55b65c0685d` is installed with its matching product worker.
Release manifest SHA-256: `cd6af4cf7eda9cecfef468e2d0950645fdfebe40105ab78c85c0cfdbcabc83c6`.
Shared UI library alpha.214 (source 6aec3ef, creation contract bf50f09) and
canonical Animation codec 23 (source b826ce8) are pinned by hash in CAD.
UI gallery remains alpha-0.1.2; the installed Animation app is unchanged.

Files has This design and Drive tabs. Internal Parts, Assemblies and Drawings
share one Hybrid archive and saved revision history. Standalone Parts offer an
explicit copy into a new Hybrid design; their original files are preserved.
Drive navigates real folders/workspaces and creates independent files in the
displayed directory. Shared browser controls and previews adapt to narrow panels.
Drawings use graph schema 3; old readers refuse rather than discard their content.
Drawing sources remain Parts, and tab-folder layout remains a device preference.

Qualification: CAD full app 1,900 pass/1 skipped, final focused 28 pass, engine 1,173
pass, packaged native 318 pass, canonical codec 84 focused pass, shared UI 922 pass
plus final browser-widget 3. Types, UI library/gallery and CAD frontend/worker
builds pass. Four actual Hybrid/Drive browser workflows and all 11 standalone
drawing workflows pass, including geometry, annotations, source refresh, agent
edits, exports, saved reopen and read-only revisions. Headless kernel/region and
12-process drawing qualification pass. Tests used disposable documents only.

All 3,529 installed frontend files match the build; the installed worker hash also
matches. Server ready; no restart (same PID 22157), host SHA-256
`37f530ba22e4c933c2f6b9965e126d4875043cdab0948ed1ae96571f117d3378`. Map remains alpha-0.1.4: all 3,521 package files,
Map route/ping and six Pi downloads verified. Every other app selection/installed
record and host/configuration hash is unchanged. No database, network, portal or
security settings changed. All source commits are local; nothing pushed.

Evidence: Aether-CAD `.verification/hybrid-files-2026-10-25/` stage/activate/installed
records, verify-install.py and logs; `.verification/baseline-2026-10-24/`
hybrid-files-browser-release and hybrid-drawing-regression screenshots/results;
Aether-UI `.verification/context-standard-2026-10-25/` install-before-hybrid-release
and install-after-hybrid snapshots. The source commit records the implemented
behavior; this entry records activation after the existing Map entries.

## 2026-10-25 — CAD alpha-0.1.17 installed: actual Part insertion and compact sketch tools

CAD source `ae28e4047f54d263d432a6377f790461b759742b` is installed with its matching compatible worker.
Manifest SHA-256: `29ffbdb02d696d891556540b3335aa8fe528d3e20e0bc035e5a01da0b3e5608e`. Shared UI library alpha.215 is pinned
from local source `938ce38`; the UI app remains alpha-0.1.2.

Insert selects actual Parts from this Hybrid design or a pinned saved Part/Hybrid
revision, with preview, inline XYZ placement and grounding. Current-design
instances share definitions; external designs are independent copies. Files/Drive
Part drag uses the same atomic insertion operation at the origin. Undo/redo and
saved reopen are verified. Unused unfinished Parts no longer prevent a solve.
Nested subassemblies and external associative links are still unsupported.
Sketch tools use shared compact XY fields, contextual titles, relevant controls
and a snapping disclosure. The tool temporarily replaces sketch settings, then
Done restores them, removing overlapping cards and duplicate footers.

Qualification: full CAD 1,916 pass / 1 skipped; final compact regression 166;
engine 1,173; native packaged service 318; UI 924. Types, UI library/gallery and
CAD builds, headless kernel and region checks pass. Six actual insertion/sketch
browser flows and all ten existing Assembly edit/history/pose/contact flows pass.
The Assembly suite ran as two complete bounded groups after the combined fixture
hit its 480-second deadline after eight passing steps; no assertions or deadlines
were weakened. Browser fixtures used disposable documents only.

All 3,528 frontend files and the installed worker match the tested build.
Server ready; same process 22157, generation studio-alpha-0.1.1, host SHA-256
`37f530ba22e4c933c2f6b9965e126d4875043cdab0948ed1ae96571f117d3378`. The fresh preactivation snapshot already contained Map
alpha-0.1.5: all 3,530 Map package hashes, its route/ping and six Pi downloads
are unchanged. UI alpha-0.1.2 and every other app selection/package record and
host/configuration hash are unchanged. No restart, database, network, portal or
security-setting change; no push. Source checkpoint `ae28e40`, qualification/docs
checkpoint `bcc6cd8`, all local on alpha-0.1.

Evidence: CAD `.verification/assembly-insert-2026-10-25/` stage/activate/installed/
qualification records, verify-install.py, logs and browser screenshots/results;
UI `.verification/context-standard-2026-10-25/install-before-assembly-release.json`
and `install-after-assembly-release.json`. This release record follows the existing
Map records and preserves the newer installed Map release observed during work.


## 2026-10-25 — CAD-only alpha-0.1.18 installed

Source `8b246ce39ee6eb65e1f996bd29f48fcafc74b83e` and its matching worker are live.
The first active insertion/Files drag automatically anchors the Assembly. Reused
Parts get a shared origin connector when none is available, and the individual
mate commands are registered at boot (they previously depended on opening the
generic mate dialog first). Gates follow editable workspace/selection state.

Components have a real right-click menu and double-click properties editor:
rename, inline XYZ position/rotation, visibility and grounding. An active mate
controls a free occurrence's placement; direct movement is refused until its
mate is suppressed. Updates use the canonical atomic edit/history operation,
with revision/cancellation guards. Metadata edits preserve authored rest poses;
explicit grounding pins the current solved pose. Open source Part navigates
through the saved Hybrid container; editing the Part updates shared occurrences.
New code lives in focused `src/assembly/instance-*` and dialog modules. Connector
origin controls also use the shared UI coordinate row.

Qualification: 1,923 distinct CAD app tests pass across the full run and focused
rerun (one integration test skipped). The initial full run had two outdated
expectations for the newly created connector and revised help text; the corrected
68-test regression passes. Engine 1,173; native packaged worker 318; app/engine
checks and builds; headless exact kernel and region checks all pass. Five new
actual browser workflows verify first drag, placement/rotation/history, visibility
and reopen, source-Part editing/shared reuse, and direct revolute mating. All ten
existing Assembly agent/edit/history/pose/copy/contact workflows also pass. The
new test's preliminary failures were readiness timing and formatted-number
expectations; the final numeric/asserted readiness run passes all checks. No
browser errors. All fixtures used disposable files, not the user's documents.

All 3,528 installed frontend files and worker hashes match the qualified build.
Manifest `9e2021daefd601d32648d1bda8dc7d005c506a0c0d501f9eb93b842162d39cf7`.
Server ready; unchanged host PID 22157 and Studio alpha-0.1.1. Map alpha-0.1.5
loads/pings; its 3,530 package files and six Pi downloads are unchanged. All other
apps/configuration remain unchanged. No restart, database/settings change or push.
Evidence: `.verification/part-assembly-2026-10-25/`.

This qualifies the basic reusable-Part Assembly workflow. Nested assemblies,
associative external links, general closed-loop graphs and cam/sweep joints
remain open; broader CAD/reference parity is not declared complete.



## 2026-10-25 — Shared panel updates: UI alpha-0.1.3, Map alpha-0.1.7, CAD alpha-0.1.19

Completed the stopped Map handoff and shared auxiliary-panel changes. Comments,
AI, Versions and Files use Aether UI alpha.216 headers, panel tabs and notification
bells. Notices overlay content rather than shifting controls. Both appearances
and narrow sidebar controls are qualified. AI uses the assets alpha.30 chat/sparkle
icon and actual model, connection, mode and context controls. Ask/Plan are restricted
to the product's explicit read-only capabilities. No connected-status footer.

Independent local activations, in order:

| App | Release | Source | Manifest SHA-256 |
| --- | --- | --- | --- |
| UI gallery | alpha-0.1.3 | 99720e8 | 33325a010907f0c65b76fe8f94e33b8ec645f78f2511fd85f4b15b2fa1288d73 |
| Map | alpha-0.1.7 | 45a56ac | 736fcb08ac727e7ebac0fc152fcd1e052b15011645636f2cf582ba6c76652881 |
| CAD | alpha-0.1.19 | 854c7db | b1c918af8b0dce83ab0e661acd6228b7dcd2eb7f2d7b111645992de72e139b69 |

Map includes the Files/Drive panel, left four-tab toolbar and right-side Media pool.
Its order-dependent test inherited prior sidebar preferences; isolated scenario
storage fixes it without removing within-scenario persistence. All 1,193 Map tests,
build and the Files/media/playback/save/reopen/theme/reconnect browser checks pass.
Map retains alpha-0.1.6's worker and all six Pi downloads.

Shared UI: 927 tests, types, library and gallery builds pass. Standardized behavior
is documented in Aether-UI/WIDGETS.md. Library archive SHA-256:
`2d865269ae4d9cb6bd634267b51c8c66a6554da57ab92d2d287c73912f10388a`.
Assets alpha.30 was produced from the released alpha.29 package, changing only
package version and advisor.svg; the dirty Studio asset checkout was not packaged.
Provenance is committed in Aether-UI/vendor/assets30-provenance.json. Archive SHA:
`84f57d4604b151a97e34171a16fd4fe59366fd736313980a6506f03725da9a1e`.
The canonical advisor.svg is checkpointed here; other Studio work is left intact.

CAD also includes foundation checkpoint f951f04: typed dependency extraction,
shared agent argument validation and stable whole-Part pattern output identities.
Full app 1,936 pass/one existing skip, engine 1,189 pass, native service 318 pass;
after the pattern correction the new native regression passes, along with focused
body-output and UI/argument/read-only tests. Types/build/headless region checks pass.
Actual browser qualification: seven Hybrid/UI workflows, three foundation workflows
and all 16 modeling workflows pass with no page errors. AI provider behavior uses
a deterministic transport fixture; no real provider-account availability is claimed.
CAD's 3,528 frontend files and packaged worker match the qualified output.

Final server: ready; generation studio-alpha-0.1.1; process 22157; host SHA-256
`37f530ba22e4c933c2f6b9965e126d4875043cdab0948ed1ae96571f117d3378`. No restart was required. The fresh before-CAD snapshot
already contained Map alpha-0.1.7 and UI alpha-0.1.3. After activation, all 3,521
Map package hashes, six downloads, Map route/ping, other app records and host/config
hashes are unchanged. HTTPS CA serving is checked. Protected app.zip retains its
expected anonymous 401; its installed bytes match the download manifest. No database,
portal, network or security settings changed. Commits remain local; nothing pushed.

Evidence is in Aether-UI/.verification/context-standard-2026-10-25/,
Aether-Map/.verification/shared-panels-2026-10-25/ and
Aether-CAD/.verification/foundations-2026-10-25/, with browser artifacts under CAD's
.verification/baseline-2026-10-24/. This release does not complete overall CAD parity.

## 2026-10-26 — Approved navigation sidebar rollout installed

Studio, Drive, hosted CAD/Map/Animation/Sketch/IO homes, standalone IO/Vector
homes, and the Aether UI gallery use the captioned reference navigation. One
full-height left sidebar replaces the old sidebar/top header combination. Apps
and account controls remain in the sidebar; real workspace data and commands
are retained. Plugins is absent from navigation. Collapsed rails show icons
and dividers, preserving expanded-section preferences. File-list filters remain.

UI source 5c25554 / library alpha.239 / app alpha-0.1.15; IO 470b380 and Vector
4b6132c are both alpha-0.1.6. Studio/Drive are installed as immutable frontends in
sidebar-navigation-20261026-r1 with the same Studio alpha-0.1.2 binary. The bundled
Drive baseline is bundled-1f7bbc26fc164c0e. CAD alpha-0.1.34, Map alpha-0.1.12,
Animation/Sketch alpha-0.1.5 and all retained app packages are preserved.

Validation: UI 959 tests; Studio 22; Drive 20; IO 3; shared types/library/gallery
and all consumer builds pass. Signed-in native browser checks cover nine pages,
light/dark and narrow layouts, section persistence, Apps, Map creation menu,
Drive Workspaces/selection/context menu/settings, and Studio administration.
No browser errors. All 10,502 independent release files and 6,980 Studio/Drive
frontend files match tested builds. The LAN origin remains
https://aetherstudio.local:8780; live health/authentication/player-download/CA
checks pass. PostgreSQL was never restarted or migrated; all 74 checked tables
were unchanged during the stopped-host swap. Nothing was pushed.

The first activation started successfully but its legacy preservation helper
looked up an obsolete, unversioned Map asset and triggered rollback on its correct
404. The verifier now resolves the selected release indexes (regression-tested);
the guarded retry passed. Each host startup currently spends roughly twelve
minutes hashing the retained app generations. No release history was removed.

Existing unrelated Studio/Drive working changes were preserved. The immutable
generation retains all 100 qualified frontend source files; the owned patch and
source hashes are tracked in dev/rebuild/sidebar-navigation. Operator/checkpoint
commits: 7e43015, c7aa9f3, 372e3b6. Full evidence is in
.verification/sidebar-rollout-2026-10-26, with the installation report also saved
in the immutable generation.

## Current navigation gallery — 2026-10-26

Aether UI alpha-0.1.16 (local source bdc2b20) now represents the installed
sidebars of all nine apps: Drive, UI, Studio, CAD, Map, Animation, Sketch, IO and
Vector. Studio includes personal/admin states; Drive includes Favorites and
Workspaces; UI derives its example and real Browse/category rows from one helper.
Original palette/workspace studies remain separately labeled. Workspace names
are examples; product operations remain with their owning apps.

All 960 UI tests, typecheck, package/gallery builds and the isolated native
browser comparison of real destinations, icons, creation menus, footer controls,
Apps launchers, section/rail state, light/dark and narrow layouts passed. All
3,545 installed files match the tested build. UI was hot-activated without a host
restart. The installation marker, HTTPS/Bonjour origin and other app records
are unchanged; LAN health remains ready. Shared package alpha.239 is unchanged.
Evidence: .verification/sidebar-gallery-2026-10-26; UI comparison script is
tools/verify-sidebar-gallery.mjs. Nothing was pushed.
