# Goal — Aether Map: multi-artboard canvas, scene hide/suppress, explicit output binding (2026-09-19)

Jonathan, 2026-09-19: "we have support for multiple scenes… similar to artboards
in other apps I should be able to create and see multiple scenes in my render
screen. Today only the selected one is shown. If I want to I should be able to
hide, suppress etc a scene (icons should be applied to the row when hiding or
suppressing — this should be a common feature)."

Follow-up, same session: "an output device needs to be linked to a scene. If not
it will not be rendered to an output, because nothing is connected."

## Decisions taken with Jonathan before implementation

1. **Side-by-side artboards**, Figma-style — not a stacked composite and not
   thumbnails. Every artboard renders live.
2. **Only the active artboard is interactive.** Clicking another artboard makes
   it active; then you edit it normally. This keeps `activeScene()` meaning
   exactly one scene, so `useSurfaceInteraction`, `TransformOverlay`,
   `CropOverlay`, the SVG handle layer, the drawing tools, `surfacesAt`, the
   timeline and the properties panel are all unchanged.
3. **Layout is computed, not stored** — a row in scene order. No document field,
   no migration, no drag-to-arrange. Scene position on a projection canvas means
   nothing to the output, and the Scenes panel's reorder already moves it.
4. **Hide ≠ suppress.** Hide is editor-only (off the canvas, still plays, still
   cuttable). Suppress takes the scene out of the show (no output, not in the
   crossfade list) while staying editable on the canvas.
5. **An output renders only the scene it is bound to.** Unbound is dark — it no
   longer follows the active scene. This *matters* under artboards: once
   `activeSceneId` means "the artboard I am editing", an output following it
   would repaint the wall whenever the operator clicked a different artboard
   mid-show.
6. **No viewport culling yet.** All artboards render live, with a `ponytail:`
   comment naming the ceiling and the fix.

## Live claims

| Agent | Task | File globs | Acceptance | Status |
|---|---|---|---|---|
| Claude | Multi-artboard canvas, scene hide/suppress, explicit output binding | `aether-map/src/document.ts`, `aether-map/src/artboards.ts`(new), `aether-map/src/artboards.test.ts`(new), `aether-map/src/show-file.ts`, `aether-map/src/SurfaceCanvas.tsx`, `aether-map/src/map.css`, `aether-map/src/panels/ScenesPanel.tsx`, `aether-map/src/panels/OutputsPanel.tsx`, `aether-map/src/panels/OutputProperties.tsx`, `aether-map/src/use-scene-commands.ts`, `aether-map/src/use-output-commands.ts`, `aether-map/src/App.tsx`, `aether-map/src/outputs.test.ts`, `dev/docs/reality/STATUS.md` | `npm test && npm run build` from `aether-map/` | **released** |

| Claude | Crossfader out of the Scenes tray into its own Program panel; Properties panel follows the selection (scene + output) | `aether-map/src/panels/ProgramPanel.tsx`(new), `aether-map/src/panels/SceneProperties.tsx`(new), `aether-map/src/panels/ScenePropertiesDialog.tsx`, `aether-map/src/panels/ScenesPanel.tsx`, `aether-map/src/App.tsx`, `aether-map/src/map.css`, `aether-map/e2e/performance-pipeline.spec.ts`, `dev/docs/reality/STATUS.md` | `npm test && npm run build` from `aether-map/` | **released** |

Jonathan, 2026-09-20: the crossfader in the Scenes tray read as an unexplained
opacity control — "it doesn't belong there", and the Properties panel should be
smart, showing whatever the selection is. Decisions: crossfader moves to its own
always-available **Program** panel rather than into Properties (it is a live
instrument you ride, and a selection-driven panel would take it away the moment
you clicked a surface); Properties gains **scene** and **output** branches.

Note: `aether-map/` is untracked in git as of this claim, so nothing here
overlaps the in-flight `Aether CAD/engine` → `aether-engine` rename.

| Claude | Merge the Scenes and Layers trees into one artboard-style tree, with cross-scene layer moves | `aether-map/src/scene-tree.ts`(new), `aether-map/src/scene-tree.test.ts`(new), `aether-map/src/panels/LayersPanel.tsx`, `aether-map/src/panels/ScenesPanel.tsx`(deleted), `aether-map/src/use-scene-commands.ts`, `aether-map/src/document.ts`, `aether-map/src/App.tsx`, `aether-map/src/App.test.tsx`, `aether-map/e2e/*.spec.ts`, `dev/docs/reality/STATUS.md` | `npm test && npm run build` from `aether-map/` | **released** |

Jonathan, 2026-09-20: layers are already nested under a scene in the document,
so two trees were one tree split for no structural reason. Merging them matches
how artboards work in Affinity/Illustrator. Decisions: panel keeps the name
**Layers**; clicking a layer in a non-active scene cuts to that scene first;
only the active scene starts expanded; a **Scenes** filter chip collapses the
tree to scene rows (the "flip between scenes and layers" Jonathan asked for);
dragging a layer onto another scene **moves** it there (same id, cues and clips).

| Claude | Assets tab becomes a browse-and-import library, with Openverse as the first provider | `aether-map/src/assets/openverse.ts`(new), `aether-map/src/assets/openverse.test.ts`(new), `aether-map/src/panels/AssetBrowser.tsx`(new), `aether-map/src/panels/MediaPanel.tsx`, `aether-map/src/document.ts`, `aether-map/src/show-file.ts`, `aether-map/src/App.tsx`, `aether-map/src/map.css`, `dev/docs/reality/STATUS.md` | `npm test && npm run build` from `aether-map/` | **released** |

Jonathan, 2026-09-21: the Assets tab should show what you *can* import, not only
what you already did. Verified before designing: Openverse needs no key and
sends `Access-Control-Allow-Origin: *` on search, thumbnails **and** the source
files, so the browser can do all three and the Python host needs no proxy.
Pexels and Pixabay have keyed video APIs and are the obvious next providers;
the projection-mapping-specific libraries (VJ Loops Farm, Video Mapping Store,
StageLoops) are download sites with no API. "Luma box" and "4 mapper" could not
be found as API providers and were not invented.

## Requests

(none)

## Handoff log

### 2026-09-19 — Claude — released

**Changed** (all under `aether-map/` unless noted):
`src/artboards.ts` (new) + `src/artboards.test.ts` (new, 14 tests) ·
`src/document.ts` · `src/show-file.ts` · `src/SurfaceCanvas.tsx` · `src/map.css` ·
`src/panels/ScenesPanel.tsx` · `src/panels/OutputsPanel.tsx` ·
`src/panels/OutputProperties.tsx` · `src/use-scene-commands.ts` ·
`src/use-output-commands.ts` · `src/App.tsx` ·
tests: `src/SurfaceCanvas.test.tsx` (+9), `src/outputs.test.ts` (+3),
`src/show-file.test.ts`, `src/deployed-layout.test.ts` ·
e2e: `e2e/helpers.ts` (new `bindOutputScene`), `e2e/artboards.spec.ts`,
`e2e/scenes.spec.ts`, `e2e/wireless.spec.ts` ·
plus `dev/docs/reality/STATUS.md`.

**Results.** `npm test` 301 passing / 35 files. `npm run build` green.
`npm run lint` 0 errors, 17 warnings — all pre-existing, none in new code.
`npx playwright test` 68 passed / 5 failed, and **none of the five is caused by
this work**; each was diagnosed rather than assumed:

| Spec | Cause | Evidence |
|---|---|---|
| `show.spec.ts:143`, `video.spec.ts:8`, `authoring.spec.ts:139` | Drive Timeline widgets without calling the `openTimeline` helper. Broken by the 2026-09-18 "Mapping opens on Surfaces" change — `openTimeline`'s own doc comment states the reason. | Adding one `openTimeline(page)` call to `video.spec.ts` made it pass; reverted, as it is outside this claim. |
| `launcher.spec.ts:18` | Race: `page.evaluate` reads `.library-top` with no wait after `goto`, so it fails on a cold dev server (passes when another worker has warmed the route, which is why it is intermittent in full runs). | Adding `waitForSelector(".library-top")` made all 3 pass; reverted. |
| `player.spec.ts:74` | Needs a real paired local player; expected `index.html?output=1`, got the bare host URL. Environmental. | Unrelated to scenes, outputs or the canvas. |

**Note on a mid-work correction.** An experiment that reverted only
`showForOutput`'s fallback appeared to show the binding rule was not the cause
of the `scenes`/`artboards` failures. That was wrong: outputs are now *born*
bound (`newOutput`/`emptyShow`), so reverting the lookup alone changed nothing.
The binding rule is the cause, and those specs were updated to it deliberately.

**Open question for Jonathan — please confirm.** The binding rule changes the
everyday single-projector workflow: create a scene, and the output window stays
on the previous scene until you relink it (Output properties → Scene). Three
e2e specs encoded the old "output previews whatever I am editing" behaviour and
were rewritten. If that relinking step proves annoying in practice, the fix is
an explicit **"Program"** binding — a third state, chosen rather than implied,
that follows the cut — which keeps "unbound means dark" intact. Not built; say
the word.

**Not done, deliberately.** Viewport culling: every artboard renders live, so a
show pays N sets of video decodes. `ponytail:` comment at the call site names
the ceiling and the fix (`artboardLayout` already returns the boxes to test).

### 2026-09-20 — Claude — released (panel consolidation)

Jonathan asked for the industry standard: one Properties panel whose contents
follow the selection. Delivered as the full collapse — the right rail went from
five panels to two.

**Changed:** `src/panels/ProgramPanel.tsx` (new) + `ProgramPanel.test.tsx` (new,
5 tests) · `src/panels/SceneProperties.tsx` (new) · `src/panels/SceneSizeFields.tsx`
(new) · `src/panels/ScenePropertiesDialog.tsx` · `src/panels/ScenesPanel.tsx` ·
`src/panels/PropertiesPanel.tsx` · `src/panels/OutputProperties.tsx` ·
`src/features/CommonFields.tsx` · `src/App.tsx` · `src/map.css` ·
`src/App.test.tsx` (+5) · e2e: `helpers.ts`, `performance-pipeline.spec.ts`,
`transforms.spec.ts`, `viewport.spec.ts` · `dev/docs/reality/STATUS.md`.

**Results.** `npm test` 333 passing / 37 files. `npm run build` green.
`npm run lint` 0 errors. `npx playwright test` **87 passed / 1 failed** — the
failure is `video.spec.ts`, pre-existing since the 2026-09-18 Surfaces-tab
change (it drives Timeline widgets without `openTimeline`), proven earlier in
this briefing and still outside my claim.

**Two real defects found by doing this, fixed rather than worked around:**

1. *Clicking the already-active scene row reported nothing.* `ScenesPanel`
   suppressed the callback when the id matched `activeSceneId`, to avoid a
   redundant cut. Once selection drove the Properties panel that meant the
   panel would not follow a click on the scene you were already on. The tree
   now reports every click and `App` decides that only a *different* scene is a
   cut. Caught by a new `App.test.tsx` case, not by inspection.
2. *Selecting an asset lost the layer's geometry.* The asset branch replaced
   the whole panel with `AssetProperties`; Transform and Color had been
   always-open panels, so collapsing them removed a capability for anything
   with a clip selected. The asset branch now also renders the owning layer's
   Transform and Appearance. Caught by `transforms.spec.ts` — I had started to
   treat it as a test to update and the screenshot showed it was not.

**Duplication removed.** `CommonFields` and `TransformPanel` each drew a lock
button and an "Align to scene" row for the same `surface.locked` and the same
layer, spelled "Centre" in one and "Center" in the other. Harmless as separate
panels, plainly wrong as adjacent sections. Transform keeps both.

**Note for anyone running the browser suite.** The e2e host serves
`aether-map/dist` (`core/host/server.py`), so `npm run build` must run *before*
`npx playwright test`. Screenshots and assertions otherwise reflect the previous
build — this bit me mid-session and briefly made a fixed duplication look
unfixed. Worth a line in the Verification section of AGENTS.md if others hit it.

**Still open from the 2026-09-19 entry:** the "Program" output binding question
(an output that follows the cut) is unanswered and unbuilt.

### 2026-09-20 — Claude — released (ribbon strip + blue accent)

Jonathan, from the live app: the MAPPING dropdown read as a box inside a box,
and then — looking at a Fusion ribbon as the reference — "move the dropdown to
tabs along the top and remove that mapping dropdown", plus "use the blue in the
reference image, not the purplish highlight".

Changed:
- `aether-map/src/panels/MapRibbon.tsx` / `.css` — the workspace `MenuButton`
  and its 112px column are gone. `MAP_WORKSPACES` renders as a `Tabs` strip
  leading the tool tabs inside the same `nav`, divided by a rule, caps; the
  ribbon panel spans the full width.
- `core/ui/src/WorkspaceRibbon.tsx` / `.css` — same composition in the shared
  component, so products get one strip rather than a selector column.
- `core/assets/themes/aether-default.json` (+ regenerated
  `core/ui/tokens/tokens.css` via `node dev/build-theme-css.mjs`) — accent,
  accent-strong, accent-icon, selection-edge, border-focus and bg-selected are
  a blue ramp in both modes. No source file hard-codes the old purple.
- Tests that drove the old menu: `core/ui/src/WorkspaceRibbon.test.tsx`,
  `aether-map/src/App.test.tsx`, `aether-map/e2e/{helpers,ribbon}.spec.ts`.

**Trap for the next agent:** two test helpers walked *every* tab in the nav
looking for a tool. With workspaces in that strip, such a walk now switches
workspace. Both are scoped to `nav > .aui-tabs`; any new helper must be too.

Verified: 354 Map unit tests, 198 `@aether/ui` tests, both production builds,
and both Chrome ribbon flows (rebuild before the e2e run — see the note above).

Not done: `Aether CAD/src/react/CADTraditionalRibbon.tsx` keeps its own
workspace switcher. It is a third ribbon implementation with its own tests;
say the word and it gets the same strip.

### 2026-09-21 — Claude — released (one content tree; ribbon is tools only)

Scenes + Layers merged into one artboard-style tree with cross-scene layer
moves, and every document command moved out of the ribbon into the header menu.

**New:** `src/scene-tree.ts` + `scene-tree.test.ts` (16 tests).
**Changed:** `LayersPanel` (merged tree, selection-aware toolbar),
`ScenesPanel` **deleted**, `PropertiesPanel`, `CommonFields`,
`MapDocumentHeader`, `MapRibbon`, `map-ribbon-layout`, `App.tsx`,
`App.test.tsx`, and 15 e2e specs + `e2e/helpers.ts` (new `documentCommand`).

**Results.** 362 unit tests, build green, lint 0 errors, e2e 90 passed / 2
failed — both pre-existing (`launcher`, `video`), diagnosed above.

**Two defects found and fixed, not worked around:**
1. Clicking the already-active scene row reported no selection, so the single
   toolbar stayed pointed at a layer. The tree now reports every click and the
   caller decides that only a *different* scene is a cut.
2. `defaultOpenLeft` still referenced the deleted `scenes` panel id.

**A reversal worth recording.** The 2026-09-20 entry collapsed Transform,
Color, Output and Scene setup into Properties. Jonathan then found the right
rail had lost its tools and asked for them back. Keeping both meant the same
editor mounted twice, which made ~17 e2e locators ambiguous and read as
duplication. Resolution: the rail keeps every panel, and Properties covers what
those panels do not (surface identity/content/corners/outline, scene, asset,
backdrop). Properties still follows the selection — that part was the actual
request.

**Note for the browser suite.** Layer rows are `aria-level="2"` now and scenes
are level 1; a scene row with children carries a disclosure control in its
accessible name, so `{ name: "Scene 1", exact: true }` no longer matches. Most
of the 23 initial e2e failures were one of those two facts.

### 2026-09-21 — Claude — released (Assets browses; provider plugin planned)

**New:** `src/assets/openverse.ts` + test (13), `src/assets/sources.ts`,
`src/panels/AssetBrowser.tsx` + test (6),
`dev/docs/roadmap/Aether_Map_Asset_Providers.md`.
**Changed:** `MediaPanel` (Browse / In this show), `document.ts`
(`MediaRef.credit`), `show-file.ts`, `App.tsx`, `map.css`,
`core/host/server.py` (`/api/map/assets/search`), and 4 e2e specs +
`e2e/helpers.ts` (`openShowMedia`).

**Verified:** 19 new unit tests; `ruff` clean; 121 host tests passing; live
end-to-end browse and import confirmed in a real browser.

**Two findings.** Openverse returns `401` for `page_size > 20` anonymously — an
auth status for a paging problem, which sent me down a long wrong path until I
read the response body. The proxy now forwards the upstream `detail`. And the
same request that succeeds from a server is refused from a page, so the proxy is
required even though this provider needs no key.

**Concurrent editing — unresolved.** From about 12:15 another session has been
editing `src/scene-tree.ts` (mine), `src/SurfaceCanvas.tsx`,
`src/useSurfaceInteraction.ts` and `src/App.tsx`, adding
`show.unassignedSurfaces`, `unassignCanvasItem`, `groupBounds` and a nullable
`TreeTarget.scene`. Jonathan said no other agent was running; the evidence says
otherwise. I stopped touching those files rather than clobber in-flight work.
As of this entry the tree does **not** compile (1 error) and
`SurfaceCanvas.test.tsx` has 1 failing case, both in that work, not this.
**A caution that cost me real time:** `npm run build` failing while I grepped
only for "built in" meant the e2e host served a stale bundle, and I drew a wrong
conclusion about tree expansion from it. Check the build actually succeeded
before trusting an e2e result.

### 2026-09-22 — Claude — external asset sources as cards

Jonathan supplied URLs for 4mapper and Lumabox, which I had reported as
unfindable — they are real, and the earlier note in this briefing was wrong on
that point. Added with Storyblocks, Pond5 and Motion Array.

`src/assets/sources.ts` now carries eleven sources with an `access` field
(free / mixed / paid) and an `integration` field (api / site), rendered as cards
with a coloured cost stripe rather than a list of links.
`src/assets/sources.test.ts` (5 tests) asserts the list is https-only, free
before paid, uniquely named, and **carries no tracking parameters** — several
URLs arrived with `gclid`, `gbraid`, `srsltid` and `utm_*` attached.

Two things found by driving it: a flex column was shrinking its children below
their content, so the empty state and the sources list drew on top of each other
(`.map-asset-browser > * { flex: none }`); and 4mapper's library is Pixabay
content, which makes Pixabay the next provider to integrate rather than Pexels.

402 unit tests, build green, lint clean. The tree compiles again — the
concurrent session resolved its own errors.
