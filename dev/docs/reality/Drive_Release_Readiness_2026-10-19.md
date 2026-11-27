# Aether Drive — initial release readiness, 2026-10-19

Scope: the Alpha 0.1 Studio release for internal, on-site teams (Jonathan,
2026-10-03: external guests and native Files On-Demand are not required). Drive is
Studio's file experience over the native Rust/PostgreSQL authority. This review
follows up the [2026-10-12 quality review](Drive_Quality_Review_2026-10-12.md).

## Verdict

**Ready for an internal initial release.** Server, frontend and built-frontend
browser acceptance pass (see Verified). State the limits below in the release notes. Both High findings from 2026-10-12 are fixed and covered by tests.
Remaining items are maintainability, scale and roadmap work, not correctness or
data-safety blockers for on-site teams with libraries of ordinary size.

## Fixed in this review

| 10-12 finding | Fix | Evidence |
| --- | --- | --- |
| **High** — listing scanned the whole organization (2,048 cap) before folder filtering, so a small folder became unreachable as the organization grew | Folder, personal/workspace root, recent and favorites filters now run in SQL (`drive_listing.rs`), using the existing `browse_children` index. The bound applies to the folder being listed. Per-row permission checks are unchanged. | New native test `drive_listing_bound_applies_to_the_listed_folder_not_the_organization` (2,049-child folder beside a small one); existing bounded-failure test unchanged |
| **High** — batch move/copy had no per-item outcome; a retry resent everything with new request IDs, so copies could duplicate | `drive-batch.ts`: every item gets a request ID fixed for the dialog, all items are attempted, failures are listed per item, "Retry N failed" resends only failures with the same IDs (the server replays committed writes), the destination locks once a batch starts, and the listing refreshes after a partial result | `drive-batch.test.ts`; Drive frontend 18 tests, typecheck and build |

## Verified

- Native Drive suites (listing, items, sharing, links, members, membership, grants,
  copy, edits, create, recycle, activity, context, provisioning): 81/81.
- Drive frontend: 18 tests; strict TypeScript; production build.
- Built-frontend browser acceptance (`postgres_check.py --frontend-browser`)
  passes end to end. Drive steps cover create, rename, move, copy,
  upload/download/range, favorites, shared/sharing details, grants, activity,
  recycle/restore, workspaces directory and opening a Map file. Screenshots:
  `.verification/drive-release-2026-10-19/browser/drive-*.png`.

## Release limits to state

- **Folder size:** one folder, root, recent or favorites view lists at most 1,000
  visible items (2,048 scanned); larger views fail explicitly rather than partially.
- **Search, Shared and Recycle bin** still scan the whole organization with the same
  bound; very large organizations need server pagination (below).
- **File size:** 512 MB uploads; 6 MB for in-editor saves; 20 GB backup restore.
- **No storage quotas or blob garbage collection yet:** permanently deleted files do
  not reclaim disk space.
- **Name search only** (no document-content search); no simultaneous co-editing,
  desktop sync UI, files on demand or point-in-time workspace recovery.
- **Bundle:** Drive entry JS 667 KB (173 KB gzip), CSS 535 KB; first load on slow
  links is not measured.

## Not blocking, next

1. Server pagination with a stable cursor for search/shared/trash and very large
   folders, plus client incremental loading.
2. Split `DriveHome.tsx` (1,304 lines) into listing/navigation/transfer/command hooks
   with focused tests.
3. Folder upload batches should use the same per-item outcome/retry model.
4. Measure 1k/10k-item directories before choosing virtualization; lazy-load dialogs.
5. Shared UI (Codex): duplicate header search on studio-design homes; Studio
   overrides awaiting shared widget options.

## Found during this review (not Drive)

- The browser harness was stale against UI 172, not the apps. Published UI 172 asks
  version rename/remove/release questions through native prompts (headless Chrome
  dismisses them unless answered), keeps those actions under "Selected version
  actions", and redesigned Comments, Tasks, Reminders and agent setup. The harness
  now answers native or in-page dialogs and uses the current controls. An earlier
  note here calling this a Map regression was wrong and is withdrawn.
- A Drive screenshot appeared to highlight two sidebar rows. It was the shared
  120 ms selection fade caught mid-way after navigation; Drive screenshots now wait
  for transitions to finish. Not a product defect.
- Shared UI (Codex): the branch filter keeps a renamed branch's old name until
  reload; the studio-design home sidebar leaves an empty strip above
  "Create or upload" (Map and Drive alike).

## Decisions

- 2026-10-19, Jonathan: agents may do whatever the person can do; admins may limit
  functions organization-wide or per user. Built: profile 3 Drive commands
  (`dev/rebuild/COMMAND_PROFILES.md`). Admin limits are open work.
