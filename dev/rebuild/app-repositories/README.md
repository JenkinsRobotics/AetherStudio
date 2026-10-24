# App source repositories

All application development belongs on the owning repository's `alpha-0.1`
branch. Each repository contains `aether-release.json`, `RELEASING.md`, source,
its build configuration and exact versioned dependency pins.

| Application | Authoritative repository | Built frontend |
| --- | --- | --- |
| CAD | `../Aether-CAD` | `dist/` |
| Map | `../Aether-Map` | `dist/` |
| Animation | `../Aether-Animation` | `web/dist/` |
| Sketch | `../Aether-Sketch` | `dist/` |
| IO | `../Aether-IO` | `dist/` |
| Vector | `../Aether-Vector` | `dist/` |
| UI library and gallery | `../Aether-UI` | `dist/` (gallery), `dist-lib/` (library) |

Paths are relative to the Studio repository. Studio owns hosting, accounts, PDM,
Drive and shared protocol/assets. It runs copies of selected release artifacts
under its private installation store. Editing, building, changing branches or
committing an app checkout does not update the running app.

`core/ui` is a compatibility symlink into Aether-UI, with no second editable UI
copy. Earlier UI history remains in Studio; the new UI repository records its
source import inventory. Six existing repositories retain their GitHub origins.
UI is a new local Git repository; no new GitHub repository or push was performed.

The imported Sketch, IO and Vector source is now committed rather than left as
untracked working files over starter repositories. This does not certify new
application features or release those sources to the running installation.

## Build and release

Restore dependencies with the app's `python3 tools/fetch-vendor.py`, then use
`npm ci` and its tests/build scripts. Dependency manifests now match the actual
package.json pins. Archives are hash-verified against the local immutable cache
(`~/Library/Caches/Aether/packages`, overridable with `AETHER_PACKAGE_CACHE`) or
an already-published URL. A null URL means the exact archive is local and has not
been remotely published; the tool reports it rather than inventing a download.
The generic fetch script in this folder is copied into app repositories so clean
app builds do not require a Studio checkout or import another product's source.

Build and qualify in the app repository, commit locally, then use
`dev/rebuild/app_update.py stage`. The operator checks the owning Git root,
`alpha-0.1` branch, app identity and frontend/worker/player paths against the
tracked source contract. Each app receives a monotonically increasing
`alpha-0.1.N` release ID. Activation remains explicit and affects only that app;
see [the update workflow](../app-updates/README.md).

Map's unfinished worker edits were preserved and were not committed or released
by this setup. Its owner must qualify and commit them before staging that release.
Animation's separate engine adapter still needs a coordinated host release;
compatible independent updates cover its frontend today. Stable `0.1`/master,
remote package publishing and remote source pushes remain separate work.

Read-only ownership/install audit:

```sh
.venv/bin/python dev/rebuild/app-repositories/audit.py
```

The audit checks source branches, tracked manifests, exact dependency pins and
installed frontend/worker/player/archive paths. It does not restart a service,
activate an app, change settings or write to the database.

## Integration record

`verification.json` records source commits, clean-checkout qualification and the
unchanged installation. Studio still contains pre-existing uncommitted migration
work. To avoid adopting that unrelated work, `integration.patch` and
`documentation.patch` record only this task's already-applied edits to those
files. Their `.json` companions identify exact before/after SHA-256 hashes. Apply
with `git apply --unidiff-zero` only to the recorded before-state; do not apply
them again to the current workspace. The UI compatibility link, source-contract
guards, repository map and these records are committed normally.
