import { driveRequest, type DriveFile } from "@aether/session/library/drive-api";

export interface DriveListQuery {
  organization: string;
  view: string;
  parent?: string | null;
  workspace?: string | null;
  query?: string;
  shared_scope?: "with" | "by";
  paged?: boolean;
  after?: string;
  limit?: number;
}
export interface DriveListing {
  files: DriveFile[];
  path: { id: string; name: string }[];
  /** Paged mode: id of the last returned entry when more remain, otherwise null. */
  next?: string | null;
}
const PAGE_SIZE = 1000;
// ponytail: loads every page before showing; progressive rendering if 10k+ folders feel slow.
const MAX_PAGES = 200;

/** Every page of one scope. A host without paging (rejects the fields) still
 *  answers the complete-or-fail request, so retry that once before failing. */
async function listScope(query: DriveListQuery, request: (data: DriveListQuery) => Promise<DriveListing>): Promise<DriveListing> {
  const files = new Map<string, DriveFile>();
  let path: DriveListing["path"] = [], after: string | undefined;
  for (let page = 0; ; page++) {
    if (page === MAX_PAGES) throw new Error("This view has too many items to list.");
    let result: DriveListing;
    try {
      result = await request({ ...query, paged: true, limit: PAGE_SIZE, ...(after ? { after } : {}) });
    } catch (error) {
      if (page > 0) throw error;
      return request(query);
    }
    for (const file of result.files) files.set(file.id, file);
    path = result.path;
    if (!result.next) break;
    after = result.next;
  }
  return { files: [...files.values()], path };
}

/** Personal navigation spans the authorized catalog, using the same organization
 * request contract as workspace navigation. A freshly built client must also
 * work while an older Studio host is keeping editors' live sessions open. */
export async function listDriveFiles(
  query: DriveListQuery,
  organizations: readonly { id: string }[],
  request = (data: DriveListQuery) => driveRequest<DriveListing>("list", data),
): Promise<DriveListing> {
  if (query.organization !== "all") return listScope(query, request);
  if (query.parent || query.view === "workspace") throw new Error("Choose a workspace or folder organization.");
  const scopes = [...new Set(organizations.map(organization => organization.id))];
  // Do not silently turn a failed scope into an apparently complete file list.
  const results = await Promise.all(scopes.map(organization => listScope({ ...query, organization }, request)));
  return {
    files: [...new Map(results.flatMap(result => result.files).map(file => [file.id, file])).values()],
    path: [],
  };
}

/** A listing remembers which view/scope fetched it. */
export interface ScopedListing extends DriveListing { scope: string }
const NONE: never[] = [];
/** Rows of the current scope only: after a view switch the table is empty (loading)
 *  until that view's own reply arrives, so a new heading never sits over old rows. */
export const rowsFor = (listing: ScopedListing, scope: string): ScopedListing =>
  listing.scope === scope ? listing : { scope, files: NONE, path: NONE };
