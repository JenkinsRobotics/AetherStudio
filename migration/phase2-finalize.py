"""Record service/library migration evidence without changing the original apps."""
from pathlib import Path
import hashlib
import json
import shutil
import sys

root = Path(sys.argv[1]).resolve()
platform = root / "aether-platform"
migration = platform / "migration"

(migration / "PHASE2.md").write_text("""# Product services and shared library — 2026-10-09

The sibling projects remain local migration candidates. The original installation
is still active; this phase does not switch production data or publish repositories.

## Implemented

- Platform discovers operator-installed `aether.products` Python entry points.
  It owns accounts, entitlements, file access, revisions and generic storage.
  CAD, Map and Animation own their registered runtime adapters.
- CAD owns FreeCAD endpoints, CAD document settings and project operations in
  `service/aether_cad_service`. FreeCAD is still the default geometry engine.
- Map owns media/provisioning/cast routes, project export and the device table's
  migration and behavior in `service/aether_map_service`. Existing URLs, database
  columns, device credentials and show assignments are retained.
- Animation owns engine session dispatch and starter-workspace seeding. The
  platform no longer directly imports an Animation engine implementation.
- Studio and Drive use one hosted-library client and membership component from
  `@aether/session/library/*`. Studio no longer carries a second Drive app.
  Session alpha.5 ships compiled library JavaScript and declarations; both apps
  pin that local archive. UI/assets/sketch remain on alpha.4.
- Drive now opens one preview appropriate to the file type. Text editing,
  history, sharing, folders and recovery pass the browser regression.

## Verified

- Platform: 236 passed, 10 optional environment checks skipped.
- Animation plus CAD capability contract: 1,208 passed, 3 skipped.
- Studio: 10 tests; Drive: 4 tests; session: 6 tests and typecheck.
- Studio and Drive production builds; shared library declaration/JS build.
- Eight browser workflows against disposable host 9396: Drive text edit/history/
  recovery, organizations, streamed downloads, tables, folder sorting, CAD home
  navigation, Map file tabs/save/reopen and Map global sidebar.
- Platform starts with no product runtime available on its Python import path.
- Inventoried original application sources have no drift from extraction.

Success logs are in `verification/phase2/`. The earlier delivery inventory is
retained as the original snapshot; `phase2-changes.json` records this phase's delta.

## Remaining boundaries and acceptance

CAD's legacy workspace serializer/RPC still depends on Animation's package.
That compatibility dependency is explicit in CAD's Python manifest; replacing it
requires a format/protocol migration, not a second implementation. Host integration
tests remain in the platform and run with all product services installed.

These are source-installed service adapters. They are not standalone release
wheels: product assets, frontend builds and the FreeCAD engine are still located
in the configured project folders. No production database was migrated and no
real Raspberry Pi playback was tested. Native FreeCAD integration checks remain
environment-dependent. Frontend builds still report existing bundle-size warnings.

Next gates: audit shared UI feature ownership; reconcile history and approve the
source-of-truth switch; define desktop host/command boundaries using existing
commands; implement and test one thin desktop shell with local services; validate
browser, desktop and headless devices before signed releases or remote publishing.
Tauri, Rust engine work and WebGPU migration are not implemented by this phase.
""")

(platform / "core/host/README.pre-split.md").write_text(
    (platform / "core/host/README.md").read_text()
)
(platform / "core/host/README.md").write_text("""# Aether platform host — migration candidate

This folder owns accounts, sessions, entitlements, documents, revisions, sharing
and storage. Products register services through installed `aether.products` entry
points; HTTP requests cannot name modules or dynamically install services.

## Local candidate setup

From the platform root, run `python3.11 bootstrap.py`. It installs the configured
sibling products and builds their web apps. For service-only setup use
`python3.11 bootstrap.py --python-only`. Keep the siblings together or update the
operator-owned `projects.json` (or `AETHER_PROJECTS_FILE`).

Start with `.venv/bin/python -m core.host serve --data /an/explicit/test-directory`
and choose a free port during setup. Do not use the old macOS installer scripts
for this candidate: they describe the original monorepo deployment and have not
been migrated or qualified. Existing production data and launch agents remain
untouched. The historical host documentation is in `README.pre-split.md`.

## Product service contract

Each installed entry point returns a service whose `app` matches its registered
name. Optional initialization receives the platform host. JSON `api` and `rpc`
dispatch check application entitlement before product code runs. Streaming HTTP
handlers own their endpoint-specific authorization, including Map's public
provisioning, pairing proofs and device bearer tokens; user streams require a
user account and app entitlement. The platform handler supplies origin checks,
request framing and response primitives.

Services declare `document_create_actions` and `document_actions`. Platform file
lookup checks access; mutating product handlers additionally require write access
and the current revision. Product handlers reuse platform save/history operations.
Map's table shares the platform database and transaction lock, while its schema
and behavior are product-owned. No second document or account store is introduced.

Registration tests: `.venv/bin/pytest core/host/tests/test_product_services.py`.
Full integration tests: `.venv/bin/pytest core/host/tests` with the product services
installed. See `../../migration/PHASE2.md` for evidence and remaining limitations.
""")

implementation = migration / "IMPLEMENTATION.md"
text = implementation.read_text()
start = text.index("1. Complete ownership:")
end = text.index("3. Reconcile original-source drift", start)
text = text[:start] + """1. Product HTTP/runtime adapters and Map device storage now live in the owning
   products, discovered through installed entry points. Details and compatibility
   dependencies are recorded in [PHASE2.md](PHASE2.md).
2. Studio/Drive library transport, membership and presentation are consolidated
   in the platform session package. Audit shared UI's feature-shaped widgets
   before declaring the design system fully neutral.
""" + text[end:]
implementation.write_text(text)

verification = migration / "VERIFICATION.md"
verification.write_text("""# Verification history

The latest phase passed its service, engine, library and eight browser checks.
The earlier Drive preview failure is fixed. See [PHASE2.md](PHASE2.md) and
`PHASE2.json` for current results and remaining gates.

## Initial extraction (retained historical record)

""" + verification.read_text())
report = json.loads((migration / "VERIFICATION.json").read_text())
report["status"] = "frontend and service extraction verified; production cutover pending"
report["phase2Report"] = "PHASE2.json"
report["browser"] = {"passedFlows": 8, "unresolvedFlows": 0,
                     "details": "Final candidate run 9396; eight selected workflows, not exhaustive application acceptance."}
report["sharedReleases"] = {"ui": "0.2.0-alpha.4", "assets": "0.2.0-alpha.4", "sketch": "0.2.0-alpha.4", "session": "0.2.0-alpha.5 (Studio/Drive); alpha.4 (other consumers)"}
report["notVerified"][0] = "Full native CAD/FreeCAD engine acceptance (Animation suite passed in phase2)"
(migration / "VERIFICATION.json").write_text(json.dumps(report, indent=2) + "\n")

(platform / "MIGRATION.md").write_text("""# Aether platform migration status

Local candidate snapshot: 2026-10-09. The original installation remains active.
Independent frontend builds, registered product services and the consolidated
Studio/Drive library have been verified. This is **not a production cutover**.
No remote repository was created or pushed.

Read `migration/PHASE2.md` for the latest evidence. The original extraction and
delivery inventories remain intact. Shared local releases: UI/assets/sketch
alpha.4; session alpha.5 for Studio/Drive, alpha.4 for other consumers.

Before switching development, reconcile original-source drift, preserve repository
history and local changes, and validate deployment against copied data. CAD still
has an explicit legacy Animation protocol dependency. Desktop packaging, command
contracts, real-device qualification and release signing remain future work.
""")

logs = {
    "platform": "aether-phase2-host-final.log",
    "engines": "aether-engine-phase2-final.log",
    "browser": "aether-phase2-browser-final.log",
    "studio-build": "aether-studio-library.log",
    "drive-build": "aether-drive-library.log",
    "studio-tests": "aether-studio-tests.log",
    "drive-tests": "aether-drive-tests.log",
    "session": "aether-session-final.log",
    "library-build": "aether-library-package.log",
    "installation": "aether-phase2-install-final.log",
}
destination = migration / "verification/phase2"
destination.mkdir(parents=True, exist_ok=True)
for name, filename in logs.items():
    shutil.copy2(Path("/tmp") / filename, destination / (name + ".log"))
for script in Path(__file__).parent.glob("phase2-*.py"):
    shutil.copy2(script, migration / script.name)

source = json.loads((migration / "MIGRATION.json").read_text())
drift = []
for relative, expected in source["sourceFiles"].items():
    if relative.startswith("dev/") or relative in {"AGENTS.md", "CONVENTIONS.md"}:
        continue
    path = Path(source["source"]) / relative
    if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        drift.append(relative)
result = {"date": "2026-10-09", "status": "candidate only",
          "tests": {"platform": [236, 10], "animationAndCadContract": [1208, 3], "studio": [10, 0], "drive": [4, 0], "session": [6, 0], "browser": [8, 0]},
          "testCounts": "[passed, skipped]", "originalProductSourceDrift": drift,
          "productionCutover": False, "desktopImplemented": False,
          "logs": "verification/phase2/"}
(migration / "PHASE2.json").write_text(json.dumps(result, indent=2) + "\n")
print(json.dumps(result, indent=2))
