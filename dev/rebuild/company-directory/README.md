# Company directory reconciliation

This is the bounded operator repair approved by Jonathan on 2026-10-27. It merges
`development-default` into `default`, preserving Dev Admin's existing file access.
It is deliberately not a general-purpose organization merge API.

One Jenkins Robotics company contains five workspaces. The original `shared`
workspace is named Company files. Its Train Cart, Jaeger and Halloween folders
remain folders there. The imported default workspace is retained as an ordinary
Imported shared files workspace. Engineering, Video Production and Admin retain
their IDs. My files stays personal. Dev Admin is a company member and an explicit
owner of the four imported workspaces, with no original Company files access.

## Verification and ordering

1. `rehearse.py` creates a private PostgreSQL dump, restores it into a disposable
   socket-only cluster, then runs dry-run and commit paths there. Both users'
   effective roles are checked for every resource, including recycled access.
   A separate native HTTP check compares actual read/edit/manage results before
   and after. Hidden-workspace creation must return 404.
2. Built browser checks exercise company → workspace → folder → breadcrumb
   navigation in Drive and all five hosted libraries using disposable sessions
   only. The UI gallery's verifier checks nine app configurations. Production
   sessions, user credentials and document contents never enter test reports.
3. `promote.py` stages qualified Studio/Drive frontends and the native workspace
   creation guard from the current installation. It preserves all selected app
   releases, workers, LAN HTTPS/Bonjour configuration and database paths. Stage
   and installation use stale-state guards. A changed installation requires a
   fresh generation; an old stage must never overwrite a newer release.
4. Once the new host is ready, `reconcile.py apply --state <reviewed-state.json>`
   requires the rehearsed operator hash, identical source state and qualified
   installed binary. The transaction uses the host's tenant advisory lock plus
   table locks. Changed source data aborts before mutation. A fresh state requires
   a fresh dump and rehearsal; never edit the captured state to bypass the guard.
5. Verify the live directory, access matrix, resource IDs, hierarchy and store
   revision fingerprint. Refresh open app home pages to load the new directory.

The database transaction preserves workspace/resource IDs, parents, owners,
content revisions, grants and links. Imported resource structure revisions get
one event each, containing old/new locations. Journal IDs, authors, timestamps
and details remain intact; original organization references are retained in the
operator receipt and private dump. The receipt contains directory provenance,
not a copy of private file metadata or sharing tokens.

The host fix makes creation in the legacy shared root require actual workspace
access; organization membership alone is insufficient. Explicit shared viewers
retain the legacy ability to create their own files. Its four native creation
regressions pass, and the remaining native source matches the previously
installed host's qualified source hashes.

## Evidence and recovery

Evidence is under `.verification/company-directory-2026-10-27/`. Private dump,
reviewed state and rehearsal receipt are under the installation's
`recovery/company-directory-20261027/`. They are mode-private and must not be
committed or printed. The immutable installation generation includes its exact
qualified source snapshot. `source-changes.patch` records only this task's delta
against the pre-task working files, preserving unrelated ongoing source work.

A failed reconciliation rolls back atomically. A failed host promotion restores
its previous configuration and executable without restoring the database. After
successful reconciliation, do not restore the old SQL dump over new user writes.
Use the recorded operation and preserved references to plan an explicit repair.
No remote push, schema migration, document rewrite or editor app rollback is part
of this repair.
