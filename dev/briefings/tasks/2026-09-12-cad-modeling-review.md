# Everyday CAD modeling acceptance — 2026-09-12

Later integration update: Jonathan authorized "do it". The shared backend now
contains the reconciled repairs and STEP/STL export; the production build and
normal service were updated. The patch alongside this report is historical and
must not be applied to the newer worker. Current verification and limitations
are in STATUS's "Integrated Part modeling and manufacturing export" entry.
The text below records the earlier isolated review, not the final integration.

Jonathan requested a usable sketch → selected contour → extrusion → modification → repeat workflow. This review found and repaired substantial correctness gaps. **The repaired backend is an isolated candidate, not integrated into the normal port 8780 service.** The active briefing still assigns `Aether CAD/freecad-engine/**` to Claude; ownership confirmation was requested and remains unanswered.

## What was wrong

- Sweep and Shell had schema, dialogs and translation, but the inspected shared worker had neither operation handler. A compiler pass did not establish end-to-end support.
- The normal build client discarded translation failures and error diagnostics accompanying partial geometry. A failed feature could look like a successful part.
- Document rollback was applied twice, even though a multiregion sketch expands into multiple engine features.
- New bodies and additions shared one FreeCAD Body. Body targeting and identity could disagree with the document.
- An open drawing path could be implicitly closed into a polygon. Curved profiles and explicit sketch frames did not reach the native builder correctly.
- Sweep did not participate consistently in body production/dependency tracking.
- The sketch-to-feature region handoff ran before controls were connected; subsequent layout also reset the choice.
- A stuck worker had no effective response deadline.

## Frontend working-tree repairs

- One typed build adapter rejects incomplete translations, native feature errors and unexpected body counts; preserves canonical body IDs and topology candidates; removes duplicate rollback.
- Translator distinguishes closed regions from open paths, preserves sketch frames/offsets, passes body operation/target identity and reversal, translates arcs/Bézier wires, and resolves stable contour references.
- Viewport region picking while Extrude/Revolve/Sweep is open; dropdown fallback; smaller containing contour wins. This selects one contour, not a Boolean region constructed from overlapping contours.
- Stable region IDs across save/edit; missing references fail visibly. Sketch-to-feature handoff is deferred until dialog layout completes.
- Sweep body/dependency schema corrections. Explicit extrusion reversal. Unsupported extrusion options are disabled. Clearing the sketch chip revalidates Apply; native form submission cannot bypass validation.
- Explicit **View normal to sketch** button, without rotating the camera automatically when opening a sketch.
- Session-local document undo/redo for successful rebuilds, excluding active text/sketch/feature editing. History resets on document switch and is not persisted across reloads.

Changes are in the active CAD claim: `src/features/`, `src/modeling/`, build client/adapter/translator, scoped main/viewer/sketch-workspace wiring, document schema/history, and focused tests. Other contributors' changes remain in the shared checkout.

## Backend candidate

`2026-09-12-cad-modeling-backend.patch` contains six files: engine, worker, protocol, new modeling helpers and two test modules. `2026-09-12-cad-modeling-baseline.json` records the shared files' hashes used to generate it. The candidate is also running from `/tmp/aether-cad-engine-review` with an isolated host/data/build on port 8799.

The candidate adds native AdditivePipe/SubtractivePipe, Thickness/open-shell and closed-shell construction, wire sketches and explicit frames, detached reusable profiles, independent canonical bodies, targeted cuts, invalid-solid checks, and bounded worker pipe I/O with restart after timeout. It rejects disconnected additive solids. Existing mirror behavior is retained. Face removal remains a principal-plane selector, not arbitrary viewport face selection.

`git apply --check dev/briefings/tasks/2026-09-12-cad-modeling-backend.patch` passed. Apply only after coordinating the active backend claim and reviewing changes since the recorded baseline. Do not replace another contributor's newer implementation wholesale.

## Verification

- Full CAD suite: **556 passed**, one opt-in native integration test skipped. After the last handoff fix, its focused DOM suite passed **19 tests** (one additional regression).
- Parked TypeScript engine full suite: **737 passed**.
- CAD TypeScript check and production build passed; output went to `/tmp/aether-cad-review-dist`. Existing bundler warnings remain.
- Isolated native FreeCAD suite: **25 passed**; Ruff passed.
- Opt-in translator → serialized/reparsed document → real FreeCAD integration test passed: selected circle, two independent bodies, targeted reversed bore, depth edit and rollback, with numerical volume and identity assertions.
- Real headless Chromium against the isolated host: created a part; drew two separate rectangles in one sketch using pointer events; clicked the second shaded contour in Extrude; extruded it; reused the first contour for another body; shelled that body; edited the earlier extrusion; saved and reopened with both bodies and four features intact.
- Undo restored depth 18 → 17 and saved revision 9; redo restored 18 and saved revision 10. A rejected 1000 mm fillet left revision 10 and four features unchanged, with its error visible in the still-open editor. A 0.5 mm fillet on the other body subsequently saved revision 11 with five features and two bodies.
- A valid retry stalled once after the failed fillet. The worker deadline/restart is covered by native tests; a fresh worker completed the same valid operation. The root cause of that intermittent native stall is not established. Do not claim uninterrupted production reliability.
- Normal-to-sketch control was exercised in the browser. Sweep was checked through native and dialog tests, not a complete browser-authored sweep.

To rerun the native translator acceptance after integration, from the repo root:

```sh
AETHER_FREECAD_INTEGRATION=1 npm test --prefix 'Aether CAD' -- src/modeling/freecad-workflow.integration.test.ts
.venv/bin/python -m pytest 'Aether CAD/freecad-engine/tests' -q
```

For the isolated candidate, additionally set `AETHER_CAD_ENGINE_ROOT=/tmp/aether-cad-engine-review` on the first command and use the candidate test directory on the second.

## Remaining limits and next step

This is not yet evidence that Aether CAD can replace a mature primary CAD system. Integrate and validate the candidate on the normal app first, then run Jonathan's actual part through creation, modification, export and reopen. Investigate the intermittent worker stall before relying on long sessions. Live feature previews, arbitrary face/edge selection for modifications, persistent face references across topology changes, projected/elliptical profiles, and compound regions with holes/overlaps remain outside this acceptance. Multi-contour sweep paths still require an unambiguous path reference; the dialog does not yet expose a path-contour picker. STEP export and a production-document migration were not verified in this session.

No production accounts or documents were used for acceptance. The test database is isolated in `/tmp/aether-cad-review-data`. No commits were made.
