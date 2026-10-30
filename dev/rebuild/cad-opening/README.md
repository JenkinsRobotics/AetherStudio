# CAD opening performance — 2026-10-29

Installed **CAD alpha-0.1.58**, source `f4734d5` (implementation `2b05204`),
manifest SHA-256 `b427db25fa6df69406a468362a16203b0ed322b418cc354859f5e9349347db25`.
All 3,577 installed frontend files match the qualified clean build. CAD retains
worker51. No native host restart, saved-document migration or user-file rewrite
was required. LAN HTTPS, host/configuration hashes and stored document heads are
unchanged. Map24 was independently installed during qualification and preserved.
Other app selections were preserved. Nothing was pushed.

The loader now opens only the requested assembly, derives example tabs from its
canonical projection, overlaps revision-checked metadata reads, and stops kernel
warm-up when real work starts. Example opens make four metadata requests instead
of nine. Orion builds 14 relevant definitions instead of starting work on all 30
launch-vehicle definitions before switching configurations.

Native display results are cached in bounded browser storage, keyed by the full
document and built version. Sketches, dimensions and features remain the source.
This does not replace them with imports or alter document persistence. Edits and
engine changes invalidate cached results; exact analysis/export and feature
previews still run through the kernel.

## Matched GPU measurements

Median milliseconds from navigation to all expected bodies plus two render frames,
three cold/repeat pairs per model. Cold uses a fresh browser context; repeat is a
full-page reload in the same context. This includes kernel startup and real
authenticated archive/assembly requests, not just a synthetic mesh upload.
Both releases use identical example archive bytes and Chromium with Metal/WebGPU.

| Model | CAD57 cold | CAD58 cold | CAD57 repeat | CAD58 repeat |
| --- | ---: | ---: | ---: | ---: |
| Wrench | 2,882 | 1,996 | 2,521 | 1,284 |
| Orion configuration | 4,243 | 2,615 | 4,195 | 1,522 |
| Scifirobot | 10,587 | 9,646 | 10,221 | 1,555 |

All repeated CAD58 opens made zero feature-evaluation requests. Body, face, edge
and triangle counts match CAD57 for every sample. Scifirobot's first native shell
build remains expensive; this release does not claim instant cold reconstruction
or support for thousand-part production assemblies. The service's existing
512-instance limit and GPU instancing/progressive display remain separate work.

## Qualification

- Frontend 2,103 passed / one existing skipped; engine 1,190 passed; types/build.
- Native release gates: 319 passed; headless exact geometry, bounds, lazy
  capabilities/export and saved sketch regions passed.
- Standalone and authenticated Home, real UI/agent source edits, dimension
  rebuild, shared undo/redo, save and reopen passed.
- All 16 modeling browser workflows passed with zero server geometry requests.
- Actual IndexedDB fallback checks passed: engine mismatch rebuilt six parts,
  one corrupt entry rebuilt one, denied storage rebuilt all, unchanged reload
  rebuilt none. Rendered geometry counts remained identical.

The modeling harness initially referenced a removed modal command palette. It
was corrected to use the current inline search and the full rerun passed. Initial
default headless-fallback timings are retained separately and are not mixed into
the GPU table. Final qualification uses immutable copies of the already qualified
Studio browser fixture and automation CLI, with complete assertions and private
disposable PostgreSQL. No production user document was used as a writable fixture.

Private evidence: Studio `.verification/cad-opening-2026-10-29/`; CAD
`build/Example-Collection/opening-*/host/`, `build/opening-*.log`, and
`build/opening-release/`. The installed source predates the independent later
`3b17c86` sketch-row change; subsequent CAD releases should retain these commits.
