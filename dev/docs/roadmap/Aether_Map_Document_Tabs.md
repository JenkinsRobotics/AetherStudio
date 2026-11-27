# Aether Map: Show, Scene and Mapping

**Status: steps 1–7 built and installed as `map-visualizer-20261022-r15` (2026-10-22); step 8 later.**
Owner: Map session. Studio and CAD gave input on 2026-10-22.

## The idea in one paragraph

Aether Map keeps three concerns apart:

- **Content:** what plays.
- **Show control:** when it plays.
- **Projection mapping:** where it appears.

Each has a workspace of its own. Everything lives in **one file**. A Show
schedules **Scene Clips** on a show timeline. Scene Clips reference reusable
**Scenes**. Scenes animate **Layers**. The result renders into **Canvases**,
which **Outputs** route to projectors and physical **Surfaces**.

## Terminology

| Term | Meaning | Map before this change |
| --- | --- | --- |
| **Show** | The whole production: show timeline, canvas tracks, cues, players, schedules | the document plus the Show workspace |
| **Sequence** | A reusable ordered arrangement of scene clips with its own timeline (later) | none |
| **Scene** | Reusable content: layers plus its own local timeline | a saved **timeline** and its visuals |
| **Scene Clip** | A scene placed on the show timeline: start, duration, speed, loop, blend, transition, overrides | a nested-timeline visual (`timelineRefID`) |
| **Layer** | One item of content in a scene: media, generator, text, tracker… | a **visual** |
| **Cue** | A show-control command, triggered by the timeline, by the operator (GO), or externally (MIDI, OSC, sensor) | none at show level |
| **Canvas** | A composition space: an artboard and its mapped surfaces | a **Scene** |
| **Surface** | A mapped physical region | a surface |
| **Output** | A display or projector endpoint, routing canvases | an output |
| **Camera** / **Act** | A 3D viewpoint and an optional show section (later) | none |

Map's existing surface-level "cues" (show, hide and opacity keys on a surface)
are renamed **surface keys**, so that **Cue** means show control.

## Workspaces: one per thing you make

| Workspace | You make | Lists (left) | Center | Right tabs |
| --- | --- | --- | --- | --- |
| **Show** | the production | Scene clips · Players · Canvases (collapsed) | every canvas rendering live at the show playhead, with the **show timeline** in the footer (one track per canvas, scene clips on it, cues) | Properties (selected clip or cue), Program (blackout, crossfade, playback), Export |
| **Scene** (today's Visualization) | reusable animation and visualization | Layers · Scenes · Timelines | the scene's render and play bar; its own timeline (advanced) | Properties, Appearance, Transform, Effects |
| **Mapping** | the projection setup | Surfaces · Canvases · Outputs | the canvases (artboards) for warping and masks | Properties, Transform, Output (routing, calibration) |

- **Outputs and routing belong to Mapping**, since they are projection setup.
  A canvas can span two blended outputs, and an output can carry several
  canvases. The Show owns players, schedules and deployment.
- **The Show center combines Mapping and Scene:** Mapping's multi-artboard
  layout, with every canvas rendering its scene clips live. Scenes on air
  carry a live badge.
- **Double-clicking a scene clip** opens that scene in the Scene workspace.

## One file, one file row

- **The file:** `.aethermap` keeps its name. No `.aethershow`, `.aetherscene`
  or separate mapping file. A standalone scene format is deferred until Aether
  Animate actually needs to exchange scenes.
- **One file row (the footer):** it lists entries by type: Show · Ghosts
  (Scene) · Snowfall (Scene) · House (Canvas). This follows CAD's bottom tray,
  where Part Studios and Assemblies are typed tabs and "+" opens
  `NewDesignDialog` (here: new Scene, new Canvas, new Show).
- **Entries and workspaces:** picking an entry opens the workspace for its
  type. The workspace dropdown stays as a shortcut to the last entry of that
  type.
- **Shared UI:** `DocumentTabBar` and `NewDesignDialog` are already shared in
  Aether UI. `CADTabStrip` and `CADDocumentTabs` are CAD-local, and the pieces
  Map needs move into Aether UI first.
- **Package format:** no new one. Media already lives as separate Drive
  assets. Moving into the suite's `.aether` container
  (`Aether_Workspace_Format.md`) can come later.
- **References:** everything references by stable ID, so renaming a scene
  never breaks a clip.

## Behaviour decisions

1. **Always live.** A scene clip plays the scene as it is now. There is no
   pinning and no revision step; editing a scene updates every show that
   plays it, like a robot task edited in place and picked up by the scripts
   that link it.
2. **The show timeline has one track per canvas.** Scene clips sit on canvas
   tracks, and outputs route canvases.
3. **Reusing a scene on another canvas uses named surface roles.** A scene's
   layers target roles ("facade", "door"), and each canvas maps its surfaces
   to roles. A scene clip can override that mapping. Existing visuals, which
   target surface IDs directly, keep working: a direct surface target is a role
   bound to one canvas.
4. **Show control:**
   - **Cues:** automatic (on the timeline), manual (GO) or external (MIDI,
     which exists; OSC and sensors later).
   - **Script-like logic comes later:** loops, conditions, sequences, and
     shows within shows.

## Data model sketch

```text
MapShow (document, .aethermap)
├── canvases[]   (was scenes[])  artboard, surfaces[], roles{}        Mapping
├── outputs[]                    routing: canvasIDs[], projector, calibration
├── scenes[]     (was timelines[]) tracks[], layers[] (was visuals[]),
│                                 durationS; layers target roles or surfaces
└── show         { tracks: [{ canvasID,
                               clips: [{ id, sceneID, startS, durationS, inS,
                                         speed?, loop?, blend?, transition?,
                                         roleOverrides? }] }],
                   cues: [{ id, atS?, trigger: 'timeline'|'go'|'midi'|…, action }],
                   players/schedules, playback }
```

- **Field names in the stored JSON** may keep their old names behind the
  normalizer, so old files open unchanged and the rename stays a vocabulary
  change.
- **Migration:** today's scenes become canvases and today's timelines become
  scenes. A Main timeline becomes a scene per canvas. Today's outputs keep
  their routing. One show is created with a track per canvas, playing that
  canvas's Main scene for its duration.

## Concurrency

Two people editing the same file at once is a suite-wide question (CAD and
every app), to be handled later by real-time collaboration. Until then, saves
follow today's per-document revision rules.

## Build order

1. **Vocabulary and migration.** Rename in the UI and API: Scene → Canvas,
   timeline → Scene, visual → Layer, surface cues → surface keys. Rename the
   Visualization workspace to Scene. Pure normalizer and tests, no behaviour
   change.
2. **Outputs into Mapping.** Output routing and calibration move into the
   Mapping workspace's lists and Output tab.
3. **Shared file row.** Move CAD's typed tray pieces into Aether UI. Map's
   footer lists Show, Scene and Canvas entries; picking one opens its
   workspace.
4. **The Show workspace.**
   - Show data model (tracks per canvas, scene clips).
   - The center: all canvases rendering live.
   - The show timeline in the footer.
   - Properties, Program and Export tabs.
5. **Cues.** Timeline, GO and MIDI triggers.
6. **Scene reuse across canvases.** Named surface roles and per-clip overrides.
7. **Players and the agent API.**
   - The player deploy payload references the show.
   - Studio adds the show id to `map_cast` and `map_devices`; old payloads
     default to the migrated show.
   - Automation and MCP tools gain the new nouns.
8. **Later:** sequences, loops, conditions, OSC and sensors, cameras, acts,
   and the `.aether` container.

**Built, with simplifications:**
- **One show per document.** Players need no show id yet.
- **Outputs route one canvas each** (`sceneId`); multi-canvas routing is
  later.
- **Players section:** lists devices and opens the existing manager.
- **Show clip list:** clips are edited on the show timeline. There is no
  separate clip list.
- **Show audio:** none yet (canvas audio is unchanged).
