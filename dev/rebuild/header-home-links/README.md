# Transparent header home links — 2026-10-27

The Model Studio header used by Map rendered the app wordmark without a link.
It now uses a native, keyboard-accessible link covering the full wordmark and
the compact icon, with the same `/<app>/` home destination as the standard
Studio document header. `homeUrl` and `onHome` support product-owned adapters.
The gallery's transparent/header examples also use actual home links instead
of pretending to navigate by resetting the selected workspace.

IO now flushes pending hosted edits before opening `/io/`, which resolves to its
current Studio library. A failed save keeps the editor open. Standalone IO
retains its local home behavior. Modified clicks keep normal link behavior.
CAD, Animation and Sketch already use functioning home links and require no
source or release change. Studio, Drive and Vector use home navigation sidebars
rather than this transparent editor header; sidebar-brand collapse is retained.

Qualified locally:

- Map: 1,213 tests and production build passed on UI package alpha.240.
- IO: all three tests and production build passed.
- UI: 958/960 tests passed initially; the identity expectation was updated from
  image to home link, and an unrelated five-second UI timeout passed on rerun.
  Both affected suites passed all 25 tests. Typecheck, library and gallery
  builds passed.
- Native browser qualification used a disposable database/object-store copy
  and a synthetic session. Clicking the name area returns Map, CAD, Animation,
  Sketch and IO to their current home pages. Map keyboard activation, canceled
  navigation with unsaved work, and the compact Aether UI reference also passed.

Map retains session alpha.191 and its save guards. The frontend-only app updates
preserve the current native host, LAN/TLS, other app selections, workers, player
downloads and document heads. No production session is used in browser tests,
and tests do not write to the production database.

Private evidence: `.verification/header-home-2026-10-27/`. UI and product build
logs are in each owning repository's matching `.verification` directory.
Source is committed locally on `alpha-0.1`; no remote publication is included.
