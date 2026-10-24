# Aether CAD functional audit — 2026-10-23

This audit continues Jonathan's core modeling request and the handoff in
`Aether-CAD/dev/docs/roadmap/HANDOFF-2026-10-23-sketch-core-loop.md`.
The comparison reference is the supplied SolidCraft 0.16.2 source snapshot.
Tool availability alone is not acceptance: the part must build, retain its
references when edited, and survive save/reopen.

## Baseline and immediate release

The initial alpha source was `c58708f`, following overlay fix `1d0b30a`.
The first clean release pass found one CSS-scope guard failure, corrected locally
in `c6c042b`. The engine passed 1,083 tests in 247 files. The app passed 1,749
and failed only that guard; all nine affected in-world checks passed after the
selector correction. The production build and all 16 tools-browser flows pass.
The bracket, bent-pipe and table model-browser flows also pass. r65 is installed
and ready: 3,517 frontend files, 74 unchanged database tables, unchanged schema,
host/providers/workers and other frontends; PostgreSQL was not restarted.
No remote push has been made.

## Region implementation and core-loop qualification

`wip/sketch-arrangement` was completed in `Aether-CAD-regions-review` and its
source is now integrated on `alpha-0.1` through `8eae3a9`. One arrangement projection drives the
sketch fill, 2D pick, 3D pick and evaluator. Intersections split exact line, arc,
ellipse, cubic and rational-conic spans. Rings carry explicit holes. Duplicate
shared edges retain contributor provenance, and endpoint tolerance is not scaled
to snap visible gaps together at large sketch coordinates.

New features persist contributing contour identities and container identities.
Where those do not distinguish cells, directed source-span identities preserve
the chosen side through rotation. Indistinguishable boundary signatures are
refused for new references. Legacy whole-contour references retain their meaning
and remain available when editing; Hole still picks authored circle centres.
Transient derived boundaries do not replace authored sketch curves or constraints.

Focused exact-volume tests cover an overlap extrusion, nested ring/disc,
dividing lines, add/cut, dimension edits, source reorder, rotation, serialization
and a disappeared region. DOM and ray-picking tests cover the matching selection
paths. The final engine pass has 1,106 tests. The final app pass has 1,760 passing
assertions and one pre-existing skip; pending React teardown errors were fixed.
A final preview-handle disposal check now closes its panel and verifies removal
before JSDOM closes. Mouse testing
then exposed a real face-reference omission: the topology display deduplicates a
circular face's center marker, but sketch support lookup was treating that marker
list as the face inventory. The lookup now projects measured planar faces when a
circle marker replaces their center. A supported sketch can follow a unique face with matching area and in-plane
centroid translated along its normal after an upstream depth edit;
lateral changes and ambiguous matches still require reselection. Focused face
reference and engine contract regressions pass. The complete seven-step mouse
loop now passes: offset plane, overlapping cells,
selected extrusion, face sketch/cut, another face sketch/add, upstream depth edit,
and reopen. Browser errors and server geometry calls: zero. Independent saved-file
rebuilds verify volumes of 3392.920065877, 3330.088212805, 3380.353695263 and
4511.327050555 mm³, matching analytic calculations within 1e-7 relative tolerance.
The reopened result retains exactly the same volume and body ID. The final main runner reproduces these results, not just the isolated worktree.

## Packaged backend gaps and fixes

The actual packaged Node runner was also exercised, not just the browser worker.
Two oracle fixtures fail there despite browser support: `transform-scale-xyz`
(non-uniform scale) and `extrude-up-to-cone` (cone stopping surface). Its adapter
loads only the small OCCT build; it lacks the browser's full-kernel retry path.
STEP export of a simple plate also writes OCCT transfer statistics before the
JSON response on stdout, which breaks the orchestration JSON parser. These are
reproduced findings, not repaired by the frontend-only r65 generation.

The candidate Node adapter now loads the full kernel on demand, including one
retry for capabilities discovered while rebuilding. Build, analysis and export
share this policy; native kernel diagnostics go to stderr. The packaged runner
includes both wasm files. Fresh-process checks pass non-uniform scale and cone
stops against exact volumes, and delete-fillet healing through build, properties
and STEP export. A fresh extracted zipapp rebuilds without checkout dependencies.
The full kernel exceeded the old 256 MiB JS heap during initialization; the native
runner now allows a bounded 512 MiB heap with a 25-second geometry operation
deadline inside the host’s existing 35-second worker limit. Both native-command
full-kernel tests pass. All 258 native service tests pass, including all eight mate kinds through
the isolated worker. All 16 tool flows and bracket/bent-pipe/table browser models pass on the
production-profile disposable host, with zero browser errors, server geometry
calls or engine fallbacks. Both runs also pass the actual Animation client
load/save/reopen regression. Installed delivery awaits the explicit host/worker
cutover approval.

The native service gate now uses the exact hashed codec wheel, rather than the
newer editable Animation checkout exposed by Studio's development environment.
This exposed a real mismatch: CAD offered eight mate types, but its codec18
accepted only three. Immutable codec19 takes exactly the already-verified
Animation commit `726c0af`; all five runtime modules match that source and only
the workspace module differs from codec18. Eight isolated-worker compose/reopen
cases exercise the types. Newer contact/cam semantics are not included.

The complete self-contained worker is 18,830,139 bytes. A disposable browser host
refused it at its existing 8 MiB operator-bundle bound before launching the UI.
A narrow host candidate permits 32 MiB packages; document/request/response bounds,
hashes, executable-path validation and deadlines are unchanged. The bound passes a
32 MiB acceptance / 32 MiB + 1 rejection test. The host release build and
62 host unit tests pass (one pre-existing ignored test). This needs a separately approved
host/worker release: CAD AGENTS.md's release contract permits only CAD frontend
generations. r65 remains installed; no candidate host was silently cut over.

Cam's CAD-side relation/table work, Surface Match and the sweep joint remain
outside the current core-loop slice. No claim of complete SolidCraft or Onshape
parity is made by this audit.

## Failed gates retained and resolved

- The broad native gate exposed a real legacy joined-profile collision: omitted
  `inside` and explicit `inside: []` used the same identity. `e189dce` separates
  those meanings and preserves legacy whole-profile groups independently.
- The first full UI runs logged pending React/MutationObserver work after JSDOM
  teardown. The owning tests now dispose/drain before closing the window; the
  last handle test verifies that both actual handles are removed.
- Testing against a newer editable Animation checkout produced misleading
  serialization comparisons. Testing the pinned wheel fixed the comparison
  environment and then exposed the actual three-versus-eight mate mismatch,
  repaired by the immutable canonical codec19 dependency.
- The first candidate browser host refused the 18 MiB bundle before UI startup.
  This was a real packaging boundary, not an ignored browser failure. The new
  host is tested with the full bundle and retains a finite 32 MiB bound.
- Stalled debug compiler attempts were stopped without changing assertions.
  Browser qualification uses the existing harness in the optimized release
  profile via `AETHER_TEST_RELEASE=1`.

## Evidence

`AetherStudio/.verification/cad-functional-audit-2026-10-23/` contains the suite
logs, packaged-runner reproductions and strengthened mouse test. The existing
tools/models harnesses use disposable native hosts and disposable PostgreSQL;
their test credentials must never be used on the live installation. The new
mouse harness rethrows failures and records saved `.acpart` files for independent
exact-geometry verification.

## Qualified candidate and delivery boundary (before approval)

All gates above are complete. `release-gates.json` records source commit and
frontend, worker, host and test-log hashes. `promote-r66.py stage` prepares the
immutable candidate without changing the running installation. The separate
host/worker cutover requires Jonathan’s approval under CAD AGENTS.md: “A CAD
generation changes only the `cad` frontend.” The candidate needs a 32 MiB
operator-package limit to carry the complete 18 MiB worker. r65 remains live.
The stage/promote guards preserve the latest Map and other app/worker paths,
provider configuration, schemas and PostgreSQL process. Nothing was pushed.

Staged successfully as `cad-aether-engine-20261020-r66`: 3,517 frontend files,
CAD worker and release host, source commit `f30a49c`. The current installation
marker remained byte-identical to the staged parent (`map-visualizer-20261023-r19`,
carrying r65 CAD). No live cutover or remote push was performed.

## Approved r66 installation — 2026-10-24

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

