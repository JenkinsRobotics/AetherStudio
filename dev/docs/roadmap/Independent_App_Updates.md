# Independent app updates

Jonathan requested this on 2026-10-24 and authorized implementation immediately.
AetherStudio, Aether-CAD and Aether-Map keep independent alpha-0.1 development
branches and product releases. App releases must not require a Studio restart.

Studio should discover staged releases per application, validate their immutable
artifacts and host compatibility, and activate only the requested app. Keep
current sessions on complete compatible assets and preserve in-flight requests;
new sessions receive the new release. Retain the prior app generation for safe
rollback. Never roll back a database, silently downgrade a document codec, or
replace another application's manifest entry from a stale installation snapshot.

The first implementation should make local agent-driven staging and activation
fast and auditable. Studio host updates, database migrations and system/network
settings remain separate release operations. A future remote release feed can
use the same staged-release contract; this does not authorize remote publication.

The current implementation loads frontend and worker packages at host startup.
The new behavior is development work, not part of the installed CAD r66 host,
whose only production source delta is the operator package limit of 32 MiB.
