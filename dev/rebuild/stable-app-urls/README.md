# Stable document URLs

The 2026-10-24 app update host redirected editor HTML into `/_releases/<id>/`.
That pinned browser refreshes and bookmarks to an old app. Normal document links
now remain at `/cad/index.html?document=…` (and equivalent app paths). HTML uses
the existing no-store HTTP boundary and serves the currently active release.
Old versioned HTML links redirect to the stable path with query/fragment intact,
even if that historical package is no longer retained. App authorization still
runs before HTML redirects or asset serving.

Only assets are pinned: each document gets its release asset base, and absolute
script/style references are rewritten into it. Deferred modules keep the loaded
release while another release activates. Fragment links remain in-page. App
selection and rollback do not force an open editor to navigate; refresh loads
the selected release. No application package, worker, database or shared shell
is changed by this host release.

`qualify.py` runs real HTTP/browser activation, old-page deferred loading,
refresh, bookmark normalization, fragment navigation and rollback checks on a
disposable PostgreSQL database, then the existing frontend boundary suite.
The CAD Environment browser check additionally exercises the real current CAD
build through the hot-update host. Unit/build and qualification results belong
in `.verification/stable-app-urls-2026-10-26/`.

`promote.py` stages a qualified host-only generation. `--install` requires the
same host marker, configuration, app registry, frontend/worker files, qualified
sources and logs. It restarts only the native host, retains PostgreSQL and all
active app versions, verifies health/authorization and preservation, and can
restore the prior host binary without rolling back the data. It never pushes.

Studio's untracked migration source remains separate. `integration.patch` and
its before/after hashes capture just the changes to the existing `frontends`
composition and serving modules. The patch is already applied in this checkout.

Installed locally as **studio-alpha-0.1.2** on 2026-10-26. CAD remains alpha-0.1.20; all app selections and workers are preserved. Live health, the new navigation script bytes, and authorization boundaries passed. PostgreSQL was not restarted or migrated.
