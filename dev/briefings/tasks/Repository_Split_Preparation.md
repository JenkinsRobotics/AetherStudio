# Task — prepare the suite for one repository per app

**Owner:** Codex. **Raised by:** Jonathan, 2026-10-03. **Status:** in progress; first boundary safeguards implemented, extraction gates still open.

## The decision

Jonathan's direction, and it is settled: **each Aether app owns its own code in
its own repository**, consuming Aether UI the way any application consumes a
third-party component library — as a published, versioned dependency, not as a
folder next door.

An earlier review
([Code quality and repository structure](../../docs/roadmap/Code_Quality_And_Repository_Structure.md))
recommended deferring the split. That recommendation is superseded. Its
*findings* are not: they are the reason the split cannot be done as a single
move, and they define the order of the work below. The disagreement was only
ever about sequencing, and the sequence is what this task is.

**Do not begin by moving code into new repositories.** Today the boundaries are
not boundaries — 250 imports cross package roots by relative path and resolve
only because everything shares one working tree. Splitting first would convert
every one of those into a broken build. The work below makes the boundaries
real *inside* this repository, so that the split becomes a move rather than a
rewrite. When stage 4 is reached, each app can be lifted out with its history in
an afternoon.

## What is already done

Do not redo these; they were completed 2026-10-03:

- Every web package is in CI with its tests, type checking and build.
- All four `dev/check-*.mjs` guards run in CI, with a ratchet on the
  shared-widget detector.
- Aether Map has `strict` enabled.
- Active PNG artwork converted to WebP (92.5% smaller payload).
- Drive and IO `.app` bundles are gitignored.

## Stage 1 — make the shared layer publishable

Nothing else can proceed until Aether UI can be installed from a registry by an
application that has no Aether source beside it.

1. **Cut `core/ui`'s dependency on a product.** It declares `@aether/core`
   (Aether CAD's engine) as a devDependency, resolved by file path with a
   matching Vite alias. `CLAUDE.md` permits this for the gallery, so it is not
   a rule violation — but it means the design system does not build without the
   CAD product present. Move the gallery demos that need an engine into Aether
   CAD's own gallery, and delete the dependency, the alias and the
   `server.fs.allow` widening.
2. **Move product features out of the shared library.** Roughly thirteen
   widgets in `core/ui/src` are product features, not design-system material:
   harness widgets, circuit symbols, the signal monitor, material browser and
   editor, relation editor, sequence editor. Each one ties `@aether/ui` to a
   product. Inspect consumers first — keep anything engine-free with genuine
   cross-product use, and move the product data and operations into that
   product's adapter.
3. **Remove the host call from the design system — implemented 2026-10-03.** `ApplicationChrome.tsx` now accepts the catalogue without fetching. Hosted
   editors call `@aether/session/applications` and pass the projection in;
   gallery pages use their gallery adapter. Session tests cover unavailable
   catalogs, disabled apps and request cancellation; UI tests verify no host call.
4. **Make `core/assets` a package.** `core/ui/src` reaches into it by relative
   path about thirty times, and four of the files it imports are machine
   generated, the largest 10,641 lines. Publish it as `@aether/assets` with
   generated catalogues produced at build time rather than committed.

**Acceptance:** `npm pack` each of `@aether/ui` and `@aether/assets`, install
the tarballs into an empty directory outside this checkout, and render a
component. No product source path may appear in either package's resolution.

## Stage 2 — convert every cross-root import into a package import

The hard prerequisite, and worth doing even if the split never happens: it is
what makes the ownership contract enforceable by a tool instead of by review.

- **325 occurrences cross a package root in the current scanner** (including
  tests, CSS, asset globs and configuration). The earlier narrower count was 250: `core/ui` into `core/assets`
  141 times, Aether CAD into `core/session` and `core/assets` 76, Studio 18,
  Map 7, Animation 5, Sketch 3. Replace all of them with `@aether/*` specifiers.
- **Convert the existing root verification package to npm workspaces.** It
  currently orchestrates independent package installs and lockfiles;
  versions have already drifted — Map is on Vite 8 and TypeScript 6 while
  everything else is on Vite 7 and TypeScript 5.9. Workspaces give one install,
  one `npm test`, and one place to pin shared versions.
- **Boundary ratchet implemented:** `dev/check-package-boundaries.mjs` runs in
  repository guards/CI. Each existing relative import is recorded by file,
  specifier and occurrence count. New crossings fail; resolved entries must be
  removed. This is a migration safeguard, not the zero-crossing completion gate.

**Acceptance:** zero relative imports cross a package root; a clean
`npm install` from the lockfile passes every package's checks; the new guard
fails on a deliberately introduced violation.

## Stage 3 — give every app its own folder, properly named

A repository per app is only coherent once each app is one folder.

- **`Aether CAD` contains a space.** Every script, path and CI reference must
  quote it, and some tooling will not. Rename to `aether-cad`. Rename `studio`
  to `aether-studio` for consistency. One mechanical commit, touching imports,
  fixture paths, scripts, installers, documentation and CI together.
- **Aether Drive has no folder.** The host serves it from `studio/dist` and its
  source sits beside Studio's. Give it `aether-drive/`.
- **Review `harness-demo/` ownership with its actual purpose.** It is the
  explicitly requested CAD harness reference demo (see the 2026-10-01 claim),
  not an independently registered product. Keep it with CAD until a separate
  application boundary is established; its name alone does not justify a move.
- **Decide what Aether Vector and Aether Dynamics are.** Vector is 31 lines of
  source carrying a full package manifest, lockfile, Vite config and a built
  bundle, and the host registers it as a real application. Dynamics is a README.
  Either commit to them or remove them; do not create repositories for them.

**Acceptance:** every application the host registers maps to exactly one
top-level folder whose name matches it, in one naming convention.

## Stage 3b — get product code out of the platform

Added 2026-10-03 after
[Aether Studio as a platform](../../docs/roadmap/Aether_Studio_As_A_Platform.md).
**The server cannot be extracted while it contains product code**, and today it
does: twenty-eight `/api/cad/*` and `/api/map/*` route references in
`core/host/server.py`, plus three product modules — `cad_settings.py`,
`map_project.py`, `map_provisioning.py`.

The rule to apply, here and everywhere: *would a second application need this?*
If yes it is platform; if no it belongs to that application. Move what fails the
test into the owning product, behind a generic platform capability where one is
needed.

## Stage 4 — the split itself

Only after stages 1 to 3b. The end state is a **platform repository plus
application repositories**, chosen for Aether’s ownership boundaries — the platform
changes together and ships as one version, while each
application keeps its own release train:

```
aether-platform     core/host + core/session + the shared packages, published
                    as @aether/ui, @aether/assets, @aether/sketch and a
                    documented HTTP API. This is Aether Studio itself.
aether-cad          one repository each, consuming the platform as a versioned
aether-map          dependency exactly as a third party would
aether-animation
aether-studio-apps  Drive, IO, Sketch and Vector together until they earn
                    separation; Vector is currently a placeholder
```

- Extract in order of independence: shared packages first, then the server
  (`core/host` + `core/session`, the cleanest boundary in the suite), then the
  most independent product, then CAD and Map last.
- **Filter history per repository.** A naive split gives every repository the
  same 351 MB of history, most of it other applications' binaries. The largest
  objects are two WASM modules and two ML models totalling 42 MB in Map's
  vendor directory — move those to Git LFS or fetch them in `prebuild` before
  splitting, or Map's repository inherits them forever.
- Each repository needs its own CI from day one. After the split, its CI is the
  only thing standing between it and a broken shared dependency.

## Housekeeping, any time

- Roughly 900 MB of untracked material sits in the working tree with nothing
  referencing it: an upstream FreeCAD clone and its zip (543 MB), three
  unrelated third-party example clones (285 MB), ` REFERENCE CAD/` (54 MB) and
  two stale `*.egg-info` directories from the September rename. None of it is
  in git, so none of it affects a clone — but ` REFERENCE CAD/` actively
  distorts repository-wide searches, since its 5,360-line vendored stylesheet
  is the largest CSS file in the tree.
- `onshape mockup/` is the one piece of top-level clutter that *is* tracked, at
  34 files. Nothing imports it and no build touches it, but it is the
  interaction reference the CAD work is measured against. Move it out and link
  to it, or absorb what is still useful into a gallery.

## Structural work that is independent of the split

These improve the codebase whether or not it is ever split, and each is a
move-and-rename rather than a rewrite. **In every case the filenames already
name their destination folder**, which is why these are cheap.

- **Aether Map — 97 of 207 files loose at the root**, the worst in the suite.
  They fall into seven folders: `scene/` 18, `surfaces/` 17, `outputs/` 14,
  `timeline/` 9, `media/` 8, `viewport/` 4, and an `app/` shell of about 25.
  Also: `masks.ts` at the root duplicates what `mask/` owns; `map.css` is one
  1,598-line stylesheet whose selectors are already prefixed `map-*`, so it
  splits the same seven ways; and six test files have no sibling
  implementation, their subjects having moved.
- **Aether CAD — 111 of 343 files loose at the root**, pre-grouped by filename
  prefix instead of by folder: seven `cad-*-store` files, five assembly
  authoring modules, three bridges. The `cad-` prefix is noise inside an app
  called Aether CAD. `sketch/` separately holds 175 files flat, and its names
  already encode the grouping: `text-*` 24, `dimension-*` 15, `constraint-*`
  13, `selection-*` 9, `dxf-*` 7.
- **`core/host` — 27 of 48 files loose at the root.** Five folders: `drive/` 6,
  `library/` 5, `server/` 4, `install/` 6, `backup/` 3. `state.py` stays at the
  root — it is the accounts and sessions store with 31 importers. `server.py`
  (2,033 lines) splits cleanly: `StudioHost` is host state, `make_handler` is
  HTTP routing, and they barely overlap. Two names are the wrong way round:
  `host_storage.py` means backup policy, `backup.py` means offline restore.
- **`aether_animation` — 29 root modules into seven folders:** `format/` 5,
  `hardware/` 6, `kinematics/` 4, `canvas2d/` 4, `bridge/` 3, `cad/` 3,
  `extensions/` 2. Two decisions while in there: five modules have no non-test
  importer (`asset_catalog`, `frame_serial`, `tracking`, `pack`,
  `serial_transport`) — **confirm intent before deleting any of them**, since
  this is a library with a planned hardware lane and a transport module may
  simply be ahead of its consumer. And `aether_project.py` and
  `cad_document.py` are imported only from `core/host`, so they are host
  concerns living in the engine.
- **Studio needs broader local unit coverage.** It already has host-backed
  Playwright coverage under `aether-map/e2e` (Drive, admin, storage and app homes).
  A direct `studio` Vitest command and ten route-contract tests are now in the
  CI inventory. Routing separation tests do not replace authorization tests;
  server permission tests and browser checks remain required. Extract additional
  controllers from `main.tsx` behind behavior tests rather than moving it blindly.
- **Aether CAD's engine is the model.** 455 files, six at the root, sixteen
  feature folders, 195 test files, one naming convention used 323 times.
  Whoever organised it was already applying the standard being asked for.
  Where a target shape is unclear, copy that.

## Working agreement

The usual contract applies: claim files in the active briefing before editing,
one active claim per file, preserve unrelated working-tree changes, and record
a handoff entry with results. Several files named above sit under existing
claims — do not take them until those are released.

Sequence matters more than speed here. A reorganisation landed before stage 2
will have to be redone, because moving a file changes every relative import
that points at it.

## Review decisions — 2026-10-03

- Agree with the platform/app target and staged acceptance gates. No repositories
  have been extracted, renamed or published by this work. Stage 1's tarball
  acceptance remains open; do not report the boundary ratchet as its completion.
- Drive already supports permission-checked cross-app browsing and file-name
  search; comments, notes and action items persist through the shared service.
  Corrected the platform document so the roadmap does not rebuild these features.
- Entitlements are application access control, not an implemented commercial
  licensing/billing system. Content search and concurrent editing remain gaps.
- The named domain widgets import React, shared presentation, and artwork rather
  than product engines. Most have one product plus gallery consumers today
  (CircuitSymbol/SignalMonitor: IO; harness controls: CAD demo; RelationEditor:
  Animation). Material/Sequence widgets also serve the live reference gallery.
  Audit/move domain APIs deliberately during packaging; retain generic controls
  and preserve showcase routes. Neither speculative second use nor a gallery
  alone proves cross-product ownership.
- Keep product-specific original assets with their product when established;
  shared icon geometry, themes and suite-visible identity artwork stay in the
  versioned shared assets package. Do not duplicate the Aether logo per consumer.
- Actual pinned-version references need a contract covering access, deletion,
  cycles and staleness before adding CAD-in-Map behavior. This review adds no
  speculative cross-product engine import.

Verification also found an install-order defect: installing CAD prunes 67 nested
engine dependencies, including its test WASM. `setup:web` now orders consumers
before their local file dependencies, with tests for ordering and cycles. This
fixes the existing independent-install workflow while the workspace conversion
is pending.
