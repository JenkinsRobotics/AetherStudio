# Shared panel releases — 2026-10-25

Completed the stopped Map handoff and shared auxiliary-panel changes. Comments,
AI, Versions and Files use Aether UI alpha.216 headers, panel tabs and notification
bells. Notices overlay content rather than shifting controls. Both appearances
and narrow sidebar controls are qualified. AI uses the assets alpha.30 chat/sparkle
icon and actual model, connection, mode and context controls. Ask/Plan are restricted
to the product's explicit read-only capabilities. No connected-status footer.

Independent local activations, in order:

| App | Release | Source | Manifest SHA-256 |
| --- | --- | --- | --- |
| UI gallery | alpha-0.1.3 | 99720e8 | 33325a010907f0c65b76fe8f94e33b8ec645f78f2511fd85f4b15b2fa1288d73 |
| Map | alpha-0.1.7 | 45a56ac | 736fcb08ac727e7ebac0fc152fcd1e052b15011645636f2cf582ba6c76652881 |
| CAD | alpha-0.1.19 | 854c7db | b1c918af8b0dce83ab0e661acd6228b7dcd2eb7f2d7b111645992de72e139b69 |

Map includes the Files/Drive panel, left four-tab toolbar and right-side Media pool.
Its order-dependent test inherited prior sidebar preferences; isolated scenario
storage fixes it without removing within-scenario persistence. All 1,193 Map tests,
build and the Files/media/playback/save/reopen/theme/reconnect browser checks pass.
Map retains alpha-0.1.6's worker and all six Pi downloads.

Shared UI: 927 tests, types, library and gallery builds pass. Standardized behavior
is documented in Aether-UI/WIDGETS.md. Library archive SHA-256:
`2d865269ae4d9cb6bd634267b51c8c66a6554da57ab92d2d287c73912f10388a`.
Assets alpha.30 was produced from the released alpha.29 package, changing only
package version and advisor.svg; the dirty Studio asset checkout was not packaged.
Provenance is committed in Aether-UI/vendor/assets30-provenance.json. Archive SHA:
`84f57d4604b151a97e34171a16fd4fe59366fd736313980a6506f03725da9a1e`.
The canonical advisor.svg is checkpointed here; other Studio work is left intact.

CAD also includes foundation checkpoint f951f04: typed dependency extraction,
shared agent argument validation and stable whole-Part pattern output identities.
Full app 1,936 pass/one existing skip, engine 1,189 pass, native service 318 pass;
after the pattern correction the new native regression passes, along with focused
body-output and UI/argument/read-only tests. Types/build/headless region checks pass.
Actual browser qualification: seven Hybrid/UI workflows, three foundation workflows
and all 16 modeling workflows pass with no page errors. AI provider behavior uses
a deterministic transport fixture; no real provider-account availability is claimed.
CAD's 3,528 frontend files and packaged worker match the qualified output.

Final server: ready; generation studio-alpha-0.1.1; process 22157; host SHA-256
`37f530ba22e4c933c2f6b9965e126d4875043cdab0948ed1ae96571f117d3378`. No restart was required. The fresh before-CAD snapshot
already contained Map alpha-0.1.7 and UI alpha-0.1.3. After activation, all 3,521
Map package hashes, six downloads, Map route/ping, other app records and host/config
hashes are unchanged. HTTPS CA serving is checked. Protected app.zip retains its
expected anonymous 401; its installed bytes match the download manifest. No database,
portal, network or security settings changed. Commits remain local; nothing pushed.

Evidence is in Aether-UI/.verification/context-standard-2026-10-25/,
Aether-Map/.verification/shared-panels-2026-10-25/ and
Aether-CAD/.verification/foundations-2026-10-25/, with browser artifacts under CAD's
.verification/baseline-2026-10-24/. This release does not complete overall CAD parity.
