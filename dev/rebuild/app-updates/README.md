# Independent app releases

Development stays on each repository's `alpha-0.1` branch. User-facing release
IDs are `alpha-0.1.1`, `alpha-0.1.2`, and so on, **independently for each app**.
The operator reserves every index before staging; failed stages leave a gap,
never a reused ID. Keep normal package-manager SemVer separate from this display
ID. Stable `0.1` and promotion to `master` are a later, explicitly approved release.
No command below pushes Git or publishes to a remote service.

## One-time host enablement

Installed locally as **studio-alpha-0.1.1** on 2026-10-24 with explicit approval.
Latest Map r23 and all other app packages are unchanged; the server is ready.
`install_host.py` records this guarded one-time installation and rejects a changed
parent marker. Use the per-app workflow below for subsequent compatible releases.

This feature needs a qualified Studio host/frontend release. It is not in CAD r66.
Set `AETHER_NATIVE_APP_UPDATES` in that release's private installation config to
an existing owner-only directory. The service owns a lock and a mode-0600 Unix
control socket there. Leave all existing app/worker/download/configuration entries
unchanged. The initial host upgrade requires one restart; subsequent compatible
app activations do not restart Studio or PostgreSQL.

Use a short directory path: macOS Unix socket names have a 104-byte limit.
The runtime refuses a second host using the same update directory. Retain this
operator directory and the baseline immutable installation in backups. Never
roll back the database to roll back an application.

## Agent/operator workflow

1. Read the app's contributor contract; build and qualify the app in its own
   repository, then commit the source locally on `alpha-0.1`.
   The tracked `aether-release.json` identifies the app and its artifact paths.
   Staging verifies the Git repository root, identity and paths; a nested Studio
   directory or another app's worker cannot stand in for the owning repository.
   See [the repository map](../app-repositories/README.md).
2. Stage the built frontend, optionally its matching compatible worker and (Map
   only) player downloads. The tracked source must be clean and unchanged during
   staging. Build outputs remain the app's responsibility.

   ```sh
   python3 dev/rebuild/app_update.py stage \
     --app cad --repo /absolute/Aether-CAD --frontend /absolute/Aether-CAD/dist \
     --backward-compatible
   ```

   Add `--worker /absolute/native-worker.json` for a matching self-contained
   worker, and `--downloads /absolute/map-downloads.json` for a Map player release.
   A frontend-only update inherits the **currently active** worker/downloads,
   including after rollback; that exact pairing is recorded for restart/restore.
3. Run `python3 dev/rebuild/app_update.py status`. Studio → Administration →
   Applications also discovers the staged release automatically (30-second
   polling, or **Check for updates**).
4. Activate with the package digest from staging and the app's current version
   from status. Both are checked before any active state changes:

   ```sh
   python3 dev/rebuild/app_update.py activate --app cad \
     --release alpha-0.1.1 --expected-current bundled-<fingerprint> \
     --sha256 <manifest-sha256>
   ```

   Alternatively select **Update Aether CAD** in Studio. Only that app changes.
   `--updates-root /absolute/private/directory` before the command overrides
   discovery from the current local installation, for isolated qualification.

The stage is immutable and content-hashed. Activation revalidates every byte,
loads a complete snapshot, atomically persists the app pointer, then publishes
it. Concurrent releases use per-app expected versions; a CAD activation preserves
Map even when Map has updated since CAD was staged. Duplicate activation after a
lost reply is idempotent. No browser request can supply a path or executable.

Document URLs stay stable (for example `/cad/index.html?document=…`). Refreshing
loads the currently selected release. Historical `/_releases/<version>/*.html`
bookmarks redirect to that stable address with their query and fragment retained.
Each loaded HTML shell pins its asset base and script/style URLs, so relative and
absolute app assets and deferred modules stay with that loaded release until refresh. The server keeps
in-flight worker bundles alive and retains the same process admission limits.
Later API calls use the active compatible worker: changed existing command
schemas/encoding/write semantics or removed services are refused. The operator's
compatibility attestation also covers saved formats and semantic behavior that
cannot be inferred from a wire schema. Breaking changes are not safe hot updates.
For an intentional contract change (for example CAD's `.aethercad` format),
convert stored documents first with the host stopped, restart, then activate
with `--contract-change` on the operator control socket only (never the browser
route). The registry records it; restarts trust activated packages after hash
verification, and rollback to a release before the change is refused.

## Restore

Choose an installed version under **Previous versions**, or run:

```sh
python3 dev/rebuild/app_update.py rollback --app cad \
  --release alpha-0.1.1 --expected-current alpha-0.1.2
```

Restore switches the frontend and its recorded worker/download pairing together;
it never changes documents. The target must still support the current client
contract, so removing commands added by a newer release is rejected. Other apps
and already-open editors remain unchanged until refresh. A later stage always gets a
new alpha index; restoring a version does not reset the counter.

## Boundaries and qualification

- Local trusted operator packages and administrator activation only; signed
  remote feeds, remote publishing, automatic updates and garbage collection are
  future work.
- Compatible frontend/Node/Python workers and Map player downloads are supported.
  The separate Animation service adapter, Studio itself, runtime binaries and
  database migrations still use explicit host releases.
- Retain up to 512 installed releases and 2 GiB of distinct frontend assets;
  identical assets share allocations. Refuse exceeding these bounds rather than
  deleting assets used by open editors. Package: ≤1 GiB/100,000 files; public
  frontend and worker limits remain separately enforced.
- Startup verifies baseline app, worker and player identities; an unrelated host
  upgrade cannot silently replace the baseline underneath accepted app releases.
  Preserve those baseline files when staging a later Studio-only host release.
- Tests: `pytest dev/rebuild/test_app_update.py`; `cargo test -p aether-server
  --lib`; Studio tests/build; disposable real HTTP/browser checks via
  `AETHER_TEST_NODE=/absolute/node AETHER_TEST_UPDATES_STUDIO=/absolute/studio/dist
  .venv/bin/python dev/rebuild/postgres_check.py --app-updates-only`.

## Local source checkpoint

The Studio migration working tree predates this task and is not yet fully
tracked. New feature modules are committed as source files. `integration.patch`
records only this feature's changes to existing migration sources; its SHA-256
sidecar identifies the exact before/after files. `documentation.patch` does the
same for the large shared ledgers. These changes are already applied in the
working tree—do not apply the patches twice or bulk-stage unrelated migration
files. The qualified candidate and source fingerprints are recorded separately
in `release-record.json` and the private verification directory.
`installation.patch` and its hash sidecar record the subsequent approved install
and preservation results against the post-qualification documentation baseline.
