# CAD assembly display performance — 2026-10-28

CAD `alpha-0.1.36` is installed locally, replacing `alpha-0.1.35`. The frontend
keeps WebGPU and the Aether OCCT engine. It evaluates each distinct visible Part
definition once, reuses unchanged returned geometry across occurrences, and
retains viewport meshes on placement updates. Consecutive faces with the same
appearance share draw groups while preserving independent face picking.

The session cache validates the entire serialized source and bounds its
estimated retained payload to 128 MiB / 2,048 entries. It is not a persistent
cache or a cap on total browser memory. Changed definitions invalidate their
geometry; moved sectioned occurrences refresh their local clipping and caps.

On this Mac, the real-worker WebGPU fixture with 1,000 simple occurrences of
10 definitions improved first display from 3,104 ms to 249 ms, movement from
16,765 ms to 43 ms, and a one-definition edit from 16,887 ms to 46 ms. Geometry
requests are now 10 initially, zero on movement and one for that edit. Draw
calls fall from 7,003 to 2,003. These measurements exclude worker startup,
document downloads, assembly metadata and constraint/contact solving.

Cold loading of 1,000 unique definitions did not improve (final run 3,945 ms).
The 5,000-occurrence / 20-definition case took 1,072 ms initially, 103 ms on
movement and 244 ms on one-definition edit, but rendered at about 13 FPS with
10,003 draw calls. Persistent validated caches, progressive loading, GPU
instancing/batching and realistic constrained-assembly qualification remain.
This release does not establish general large-assembly or SolidCraft parity.

Qualification:

- 2,034 app tests passed; one existing skip. All 1,189 engine and 319 native
  product tests passed. Typecheck, production build, headless exact-kernel and
  saved sketch-region checks passed.
- Real-worker benchmarks assert content invalidation, retained GPU geometry
  during movement and independent face highlights through 5,000 occurrences.
- All 10 assembly browser workflows passed against a disposable copy of the
  installed PostgreSQL/object store and the selected installed product workers,
  including editing, stale-write refusal, contacts and save/reopen.
- The built measurement/section browser flow passed, as did 28 WebGPU/WebGL
  analytic section cases. The measurement regression script was adjusted to
  open its now-collapsed Display disclosure before changing units.
- All 3,529 installed CAD frontend files match the qualified build. The host
  reports ready and the network health check passes. Native binary/configuration,
  LAN/TLS marker, saved document heads, CAD worker/download references and every
  other app selection were unchanged by activation.

The initial preservation script compared Map's served installer against its
obsolete configured fallback. Verification was corrected to resolve the current
Map release's immutable download manifest; the HTTP byte checks then passed.
No production Map configuration or files were changed.

Source is CAD commit `90411c2ed6f9002fbf6abb6669592d376b99c538`; test-only
follow-up `13ab4ae` updates the measurement harness. Staging used an isolated
clean checkout and the frozen qualified build, preserving concurrent CAD toolbar
source edits. The existing CAD `alpha-0.1.20` worker is inherited. No host restart
or remote push was performed.

Private evidence is in Studio `.verification/cad-assembly-performance-2026-10-28/`
and CAD `.verification/assembly-performance-2026-10-28/`. The detailed design,
SolidCraft source review, benchmark method and limitations are recorded in CAD
`dev/docs/reality/Assembly_Performance_2026_10_28.md`.
