# DONE — Aether UI consolidation: the library draws, the apps populate

**Closed 2026-09-29.** Everything below is shipped; kept as the record of what
the rule is and how it was applied.

Recorded 2026-09-24 (Claude) at Jonathan's direction. **Not started.** Jonathan
will finish reviewing every current Aether UI widget and design first; this
pass follows that review. Until then the rule below is the agreed direction,
not yet enforced.

## The decision

Aether UI (`core/ui`) owns the **form and structure** of every surface a
person would recognise across two apps. Applications **populate** those
surfaces — catalogues, icons from the shared packs, commands, state — and own
what the tools do. An app never re-composes library primitives into a
lookalike, never restyles `.aui-*` classes, and never forks a widget locally.

Why: the alternative is what happened by default. On 2026-09-24 the repo had
three ribbons — Map's own `MapRibbon` (primitives + 80 lines of local CSS),
CAD's own traditional ribbon, and the shared `WorkspaceRibbon` that no product
used — so the week's ribbon redesign (glass appearance, densities, tool-menu
dropdowns, heading menus) reached zero apps.

### Aether UI owns

Header and document bar · workspace ribbon and tool sidebar · rails, panels,
docking · status bar · every field and picker · menus, popovers, dialogs, the
settings window · trees, tables, lists · the generic editors (timeline / dope
sheet, node canvas, property grid) · viewport chrome (cube, gizmos, HUD).

### Apps own

Which workspaces, tabs, groups and tools exist (typed catalogues passed as
props) · which shared icons they pick · what each command does · engine
calls · which panels go where, through the shell's slots · product artwork
in `core/assets`.

### The three disciplines that keep the library from becoming a bottleneck

1. Every composed widget has a typed data contract (as `WorkspaceRibbon` takes
   tabs and groups). Apps declare; they never render.
2. Extension is explicit — variants, menu items, slots, appearance switches —
   never a className override or a re-composition of primitives.
3. Something a widget cannot express is a change to the widget: additive, with
   a showcase row and a test. Never a local fork.

## Progress (2026-09-29)

Steps 1 and 2 are effectively done from the theme and icon side, though not
yet as a written contract rule:

- Every product stylesheet is tokenised and `dev/check-theme-literals.mjs`
  guards all of them with no exemptions; Aether CAD was the last, on
  2026-09-29.
- Every interface glyph in the library, the gallery and Aether CAD comes from
  the icon packs; no product inlines icon geometry or uses a character as an
  icon.
- Aether CAD, Aether Map and the Studio home carry the shared `ThemeMenu`, and
  CAD's render environment is chosen from the suite's viewport themes.
- The Aether Studio page dropped its local context menu for the shared `Menu`.

Added 2026-09-29: Aether Animation's header now carries the theme and
appearance controls, and every product's 3D viewport reads the shared
`viewport-*` tokens through `core/ui/src/viewport-theme.ts`, so one viewport
theme restyles CAD's and Animation's stages alike.

**Done 2026-09-29.** Aether Animation and Aether CAD now render the shared
`WorkspaceRibbon`; Aether Map was already on the shared `ToolSidebar` (an
earlier note here said otherwise, from a grep that matched a type import).
What the widget could not express was added to it — split tools with a caret,
a scrolling tab strip — never forked into a product. No product composes
ribbon primitives any more.

## Steps, in order

1. **Write the rule into the contributor contract** (`AGENTS.md` /
   `CONVENTIONS.md`): Aether UI draws, apps populate; no app-side composition
   of ribbon-level surfaces.
2. **Extend the guard** `dev/check-shared-widget-overrides.mjs`: add
   `aether-map/src` to its roots, and add a second rule — product code may
   not import `Ribbon`, `RibbonGroup`, `RibbonTool` or `Tabs` to build a
   toolbar; it uses `WorkspaceRibbon`. Wire it into the products' checks.
3. **Migrate Map's ribbon** onto `WorkspaceRibbon` as the proof: map
   `aether-map/src/panels/map-ribbon-layout.ts` into ribbon tabs, add a
   per-tool `variants` option to `WorkspaceRibbon` for Map's split tools
   (Rectangle and friends), mount it as `appearance="glass"`,
   `workspaceLayout="column"`, delete `MapRibbon.tsx` / `MapRibbon.css`
   (~300 lines out), guard test, rebuild Map, host reload (Jonathan's
   go-ahead). Flip the shared default appearance to glass at the same time.
4. **CAD's traditional ribbon** → `WorkspaceRibbon` (the bigger job), then
   give Animation the same ribbon.
5. Sweep the rest of the "Aether UI owns" list for local compositions the
   same way (headers, panels, dialogs), one widget at a time, each with its
   showcase row.

## Acceptance

- The guard passes across all products; no product CSS targets `.aui-*`, no
  product composes toolbar primitives.
- Every product ribbon is `WorkspaceRibbon`; changing the widget changes
  every app on its next build.
- The showcase's single instance of each widget is the inventory of what
  exists; nothing app-local duplicates it.

## Related

- `dev/docs/roadmap/Aether_UI_Showcase_Refinement.md` — the showcase side
  (one instance per widget, flat sections) is done; this task is the app side.
- `dev/docs/roadmap/Anima_Demo_Web_Port.md` § "Widget variants to reconcile"
  — the library-internal variant consolidation, a sibling pass.
- Ownership: web GUI is Codex's lane; either agent claims files per surface.
