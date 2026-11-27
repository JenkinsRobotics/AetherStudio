# Product-owned homes and installation modes

Each app owns `src/home/Home.tsx`, its creation function, start cards, destinations,
filters, previews and update content. Animation uses `web/src/home/`. Vector retains
its existing home-only screen. There is no Studio `library-apps.ts` product registry.
Studio redirects old `?home=` bookmarks and serves each app's selected release.
Drive and the administrative UI remain Studio services/showcase, not standalone editors.

The shared `@aether/session/home` controller uses Aether UI layout/widgets and a
`HomeStorage` adapter. Studio supplies identity, file permissions, Drive, sharing
and revision APIs. The controller owns no product engines or product action list.
Map's Output device card and Players navigation are declared in Map.

## Runtime and files

- A hosted page uses Studio APIs. Visiting it does not install an application or
  request a local folder. `storage=local` cannot override hosted mode.
- An explicitly installed **Aether App (Studio)** web client has a server badge,
  connects to the selected server, and still keeps normal saves on that server.
  This is not an offline desktop engine. Browser installation remains user initiated.
- A standalone build uses the same product home with local storage. The browser
  adapter requires an explicit folder selection, starts the picker in Documents,
  and suggests `Documents/Aether/<app>`. It saves ordinary files. IndexedDB keeps
  only directory capabilities; existing editor crash recovery is separate.
  Saved files are guarded with full SHA-256 content checks and Web Locks.
- Connect to Studio opens the server's app home and normal sign-in. It neither
  uploads local documents automatically nor changes their storage silently.

The browser adapter is qualified in Chrome with a selected-directory test fixture;
Safari does not support this folder API. This change does not ship Tauri installers
or a native Documents-path adapter. Those must implement the same storage contract
and be tested before claiming full offline desktop operation. CAD parts have a local
file factory; local CAD project/assembly creation and Animation still need their
engines. No offline engine capability is inferred from a working home page.

## Installed macOS clients

`core/host/build-browser-launcher.py` is an explicit operator command, never invoked
by serving a page. It labels generated clients `(Studio)`, badges their existing app
artwork, and uses the current installation origin. `--reconnect-safari` updates only
recognized existing Aether Safari web apps, preserving their bundle UUID and browser
container. Complete previous bundles are backed up outside app discovery. Changing
HTTP localhost to HTTPS LAN uses normal browser origin isolation and may require
signing in again. Canonical product artwork is unchanged.

If macOS denies a Safari bundle update, the updater retains the original bundle
and reports the denial. Enabling App Management may require restarting the
controlling application before retrying. Do not replace or relocate a protected
bundle to work around that denial. Prepared updates are verified on disposable
copies without registering extra applications.

## Verification

`browser.mjs` exercises the actual six frontend builds in hosted and standalone
modes, checks no automatic picker/server access in local mode, creates/reopens an
ordinary file, checks external-edit conflicts and duplicate/path protections, and
rejects hosted storage overrides. Native frontend tests cover hosted manifests.
Launcher unit tests cover URL ownership, identity preservation and backups.

`package_session.py` extends each app's existing pinned SDK without downgrading its
UI or unrelated session behavior. Generated archives use a new `.home.N` version;
package locks and vendor manifests must match the exact qualified archive.

## Retained-release startup

The first deployment exposed repeated hashing of all retained frontend buffers
on every release loaded at startup. `Asset` now shares an in-memory digest cache
across immutable snapshot clones. New file bytes receive a fresh cache; loading
packages still verifies every file against its manifest. Published URLs, baseline
fingerprints, release retention, and rollback behavior are unchanged.

Frontend and release tests cover content changes, deduplication, retained URLs,
and rollback. `AETHER_HOME_TEST_RETAINED=1 python3
dev/rebuild/app-owned-homes/qualify_host.py` exercises the optimized host with a
disposable database, object directory, and full copy of the retained releases.
`refresh_host.py` requires that qualification and changes only the host binary,
preserving app selections, configuration, and the running PostgreSQL instance.

Deployment verified on 2026-10-28: six app homes activated; the later CAD
`alpha-0.1.48` release from another session was preserved. The optimized live
host started in 169.13 seconds with 106 retained releases. All 74 application
tables compared equal during the host swap, and PostgreSQL was not restarted
or migrated. Eighteen live HTTPS/manifest/icon checks passed. Detailed local
evidence is in `.verification/app-owned-homes/`.

Seven existing macOS clients were updated and signature-verified. Safari's CAD
and Map bundles remain unchanged: macOS still denied modification after App
Management was enabled. Their prepared updates passed on disposable copies;
refreshing the Codex process's OS permission is the remaining client-update step.
