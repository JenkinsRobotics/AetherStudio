# Developer notes

Working notes for contributors, newest first where dated. The product overview is in [README.md](README.md).

## GitHub checkout handoff — 2026-10-10

Active development is now in `AetherStudio`. The existing app snapshot was
imported from `Temp Aether` into this GitHub-linked checkout. Source history and
original starter files are preserved there; this checkout keeps its GitHub
history and origin. No upload or running-installation cutover was performed.
Studio (server, Drive and shared packages) lives in `../AetherStudio`.
Earlier migration notes below describe historical folder names.

## Local repository handoff — 2026-10-09

This is the new local development home. The folder split, package boundaries,
setup/build integration and local Git history are complete. The original monorepo
remains the running deployment and historical backup. The GitHub origin is configured; see SOURCE_HISTORY.json.
See [development setup](../AetherStudio/LOCAL_DEVELOPMENT.md) and
[verification](../AetherStudio/migration/LOCAL_STRUCTURE_COMPLETE.md).
The earlier extraction notes below describe the initial snapshot.

# Aether Studio

Local migration candidate for Aether. Extracted from the current working source,
including uncommitted changes. **Production still uses the original Aether Studio
checkout.** Read `MIGRATION.md` before switching development to this folder.

## Build

Use Node 22.12+ and npm. From `studio`:

```sh
npm ci
npm run build
```

Shared Aether packages are versioned archives under `vendor/`, with lockfile
integrity checks. No frontend imports source from the original checkout. Archives
are temporary local distribution until the package registry is configured.
The platform serves these builds using `projects.json`.

The existing product README is retained as `README.pre-split.md` where present.
Some older paths in historical documentation refer to the former monorepo.

## Local installation

Keep the sibling app folders alongside this folder, or edit `projects.json`.
Run `python3.11 bootstrap.py` to install Python and web dependencies and build the
suite. This uses only the new projects. The bootstrap does not start a server or
change login items, launch agents, or existing installation data.

The installed local server is now Rust/PostgreSQL at `http://localhost:8780`.
Run `.venv/bin/python dev_server.py` to inspect it. The original Python hosts are
retired; do not reactivate their databases as writers. For an isolated native
development installation, follow [native setup](dev/rebuild/NATIVE_INSTALLATION.md).
See [the current cutover status](dev/rebuild/CUTOVER_STATUS.md) for data preservation,
verification and the remaining release gates.

Remaining architecture work is recorded in `migration/IMPLEMENTATION.md`.
