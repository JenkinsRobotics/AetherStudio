# Independent app updates

Jonathan authorized this feature and per-app `alpha-0.1.N` release numbering on
2026-10-24. Each app develops on its own `alpha-0.1` branch. Stable `0.1` promotion
to `master` and remote publication remain separate approval gates.

The implementation adds an operator inbox of immutable, content-hashed app
packages, a durable per-app activation registry, administrator discovery/update/
restore controls, and a private local control socket for agents. App updates
switch only the selected frontend and compatible worker/player distribution.
The existing host listener, database and unrelated apps keep running. Every
release records its effective worker/download pairing, including after rollback.
Versioned editor URLs retain their own assets and deferred modules; in-flight
worker bundles remain alive. Existing command contracts cannot be removed or
changed by a hot update. Format/semantic compatibility remains an explicit
operator qualification requirement.

This is source development separate from the installed CAD r66 release. Enabling
it requires a qualified Studio host upgrade once. Subsequent app updates use the
new path without a Studio restart. See
[the operator workflow](../../rebuild/app-updates/README.md) for commands, bounds
and qualification. No database migration or portal/security setting change is
part of this feature.

Remaining production distribution work: signed remote catalogs and packages,
remote update transport, release retention/cleanup that accounts for open
clients, coordinated breaking app/host upgrades and stable 0.1 promotion. The
local inbox is the foundation for that work, not a claim that remote publishing
is already available.
