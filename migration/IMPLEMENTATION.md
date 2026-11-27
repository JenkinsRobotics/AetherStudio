# Current status: local structure complete

See [LOCAL_STRUCTURE_COMPLETE.md](LOCAL_STRUCTURE_COMPLETE.md). Product folders,
service registration, shared library ownership, Git ancestry, per-app checks and
local development startup are implemented and verified. The remaining desktop,
command/protocol and release work is independent of this completed folder split.

## Earlier staged plan (historical)

# ArtCraft-inspired implementation status

## Implemented in the candidates

- Product folders: CAD, Map (including player), Animation (Python engine plus web),
  Sketch, Vector, IO, Drive, and a platform/server folder.
- Versioned local archives for UI, assets, session, and shared sketch. Apps have
  their own lockfiles and consume package APIs, not sibling frontend source.
- UI emits JavaScript plus declarations; no CAD engine dependency in shared UI.
  CAD-backed gallery examples are owned by CAD.
- Drive has a dedicated entry and build; Studio registers sibling build locations
  via an explicit operator-owned `projects.json` manifest.
- Original installation, working changes, archived branding and product engines
  retained. No ArtCraft source was copied and no remote publishing performed.

## Next implementation gates

1. Product HTTP/runtime adapters and Map device storage now live in the owning
   products, discovered through installed entry points. Details and compatibility
   dependencies are recorded in [PHASE2.md](PHASE2.md).
2. Studio/Drive library transport, membership and presentation are consolidated
   in the platform session package. Audit shared UI's feature-shaped widgets
   before declaring the design system fully neutral.
3. Reconcile original-source drift, remaining tests, licenses and repository
   history before switching development or production to the extracted projects.
4. Add a typed command/transaction interface to each product incrementally,
   using existing product commands. Do not create a second document truth.
5. Add one thin desktop shell around the same web UI, with explicit filesystem,
   native engine and device adapters. Tauri is the proposed shell, not installed
   by this extraction. Keep FreeCAD and Animation Python engines; evaluate Rust
   and WebGPU only against a concrete workload and measurable benefit.
6. Complete desktop, browser and headless-player acceptance. Registry publishing,
   remote repositories and release signing follow separately.

## Reference

VectorCraft documents reusing its application UI in native and web hosts:
https://github.com/storytold/vectorcraft/blob/main/apps/vectorcraft-web/src/main.rs
EffectCraft browser architecture:
https://github.com/storytold/effectcraft/blob/main/docs/web.md
These inform boundaries and host adapters. Aether retains its React interface
and product engines; it is not a source or stack transplant.

Migration scripts in this folder are an implementation record. The extraction
runner assumes it is under the original monorepo dev/migration directory. Use
bootstrap.py at the platform root for normal setup of these new projects.
