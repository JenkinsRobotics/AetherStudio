# Jenkins Robotics directory reconciliation — 2026-10-26

Status: rehearsal and browser verification passed; local host activation in progress. Jonathan approved preserving Dev Admin’s
existing access only on 2026-10-27. Production changes follow rehearsal.

## Verified cause

The native database contains two organization records with the same display name:

| Organization ID | Default workspace | Content / workspaces | Organization owners |
| --- | --- | --- | --- |
| `default` | `shared` | Company folders: Train Cart, Jaeger, Halloween 2026 Jonathan's House | Jonathan Jenkins |
| `development-default` | `development-shared` | Engineering, Video Production, Admin; shared verification folder | Jonathan Jenkins, Dev Admin |

Both default workspaces are also named Jenkins Robotics. The development record
was deliberately retained separately by `dev/rebuild/merge_demo_sources.py` so
that the imported Dev Admin account would not gain original-company access.
It is a real directory/data split, not merely a repeated React navigation row.

The current file inventory is 35 documents and 8 folders. Personal files exist in
both organizations. Three legacy Drive journal records reference these company
IDs. The source's default-workspace projection shows sibling team workspaces and
shared folders at the company root; default-workspace labels therefore currently
appear to be a second company identity.

## Intended visible hierarchy

- Jenkins Robotics — one company directory
  - Workspaces directory — lists the five accessible workspaces
  - Company files — Train Cart, Jaeger, Halloween 2026 Jonathan's House
  - Engineering, Video Production, Admin — existing team workspaces
  - Imported shared files — preserved imported shared content

Keep project folders as folders. Keep personal files under My files. Preserve the
imported verification folder and all existing objects/history; do not silently
delete test-looking content. Aether UI's examples must match this hierarchy.

## Required access decision

Recommended: preserve Dev Admin's current content access only; do not give it
access to original-company files or company-wide ownership by merging owner
lists. Alternative: explicitly make Dev Admin an owner of the combined company.
Jonathan selected the recommended option on 2026-10-27. The imported default
workspace will become an ordinary “Imported shared files” workspace so its
permission boundary remains intact. The original default workspace becomes
“Company files”; neither is presented as a second company root.

## Implementation / acceptance after that decision

1. Capture a fresh read-only inventory and effective-access matrix for both users,
   plus object/revision/link identities; reject changes to the reviewed source.
2. Prepare a guarded atomic reconciliation of directory relationships under the
   canonical `default` company. Resolve both default-workspace identities and
   imported-folder permissions explicitly; never coalesce merely by display name.
3. Rehearse against a disposable database copy, preserving document/folder IDs,
   parent chains, version bytes, personal-file ownership, links and history.
   Verify the selected access outcome per user/resource, including no accidental
   expansion under the recommended choice. Preserve journal provenance.
4. Update Drive and the Studio-hosted app library navigation/breadcrumbs together;
   update Aether UI references. Test company → workspace → folder and return
   navigation, creation targets, empty workspaces, and duplicate-name handling.
5. Apply the qualified change with backups and stale-state guards. Activate only
   the freshly qualified relevant frontends, retaining current LAN HTTPS,
   selected editor releases, workers and database authority. Verify live state.

No permission choice can be inferred from elapsed time or from matching company
names. Existing navigation defects do not authorize broadening file access.
