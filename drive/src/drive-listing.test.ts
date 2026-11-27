import { expect, test, vi } from "vitest";
import { listDriveFiles, rowsFor, type DriveListQuery, type DriveListing, type ScopedListing } from "./drive-listing";
import type { DriveFile } from "@aether/session/library/drive-api";

const file = (id: string) => ({ id } as DriveFile);

test("lists personal files against hosts that require a real organization ID", async () => {
  const request = vi.fn(async (query: DriveListQuery): Promise<DriveListing> => {
    if (query.organization === "all") throw new Error("You do not have permission in this organization.");
    return { files: [file(query.organization)], path: [] };
  });
  const result = await listDriveFiles({ organization: "all", view: "recent" }, [{ id: "default" }, { id: "team" }, { id: "team" }], request);
  expect(result.files.map(item => item.id)).toEqual(["default", "team"]);
  expect(request).toHaveBeenCalledTimes(2);
  expect(request.mock.calls.map(([query]) => query.organization)).toEqual(["default", "team"]);
});

test("forwards filters and server-scoped workspace/folder breadcrumbs unchanged", async () => {
  const result: DriveListing = { files: [file("part")], path: [{ id: "folder", name: "Models" }] };
  const request = vi.fn().mockResolvedValue(result);
  const query = { organization: "team", view: "workspace", workspace: "engineering", parent: "folder", query: "wheel", shared_scope: "by" as const };
  expect(await listDriveFiles(query, [{ id: "default" }], request)).toEqual({ files: result.files, path: result.path });
  expect(request).toHaveBeenCalledExactlyOnceWith({ ...query, paged: true, limit: 1000 });
});

test("does not invent access when the account has no organizations", async () => {
  const request = vi.fn();
  expect(await listDriveFiles({ organization: "all", view: "personal" }, [], request)).toEqual({ files: [], path: [] });
  expect(request).not.toHaveBeenCalled();
});

test("reports failed scopes instead of showing an incomplete successful result", async () => {
  const request = vi.fn(async (query: DriveListQuery) => {
    if (query.organization === "removed") throw new Error("Membership changed.");
    return { files: [file("part")], path: [] };
  });
  await expect(listDriveFiles({ organization: "all", view: "shared", shared_scope: "with" }, [{ id: "default" }, { id: "removed" }], request)).rejects.toThrow("Membership changed.");
});

test("pages through a large listing until the server reports no next cursor", async () => {
  const pages: Record<string, DriveListing> = {
    first: { files: [file("a"), file("b")], path: [{ id: "big", name: "Big" }], next: "b" },
    b: { files: [file("c")], path: [{ id: "big", name: "Big" }], next: null },
  };
  const request = vi.fn(async (query: DriveListQuery) => pages[query.after ?? "first"]);
  const result = await listDriveFiles({ organization: "default", view: "personal", parent: "big" }, [], request);
  expect(result.files.map(item => item.id)).toEqual(["a", "b", "c"]);
  expect(request.mock.calls.map(([query]) => query.after)).toEqual([undefined, "b"]);
});

test("falls back to one complete request on a host without paging", async () => {
  const request = vi.fn(async (query: DriveListQuery) => {
    if (query.paged) throw new Error("Invalid request.");
    return { files: [file("old")], path: [] };
  });
  expect((await listDriveFiles({ organization: "default", view: "personal" }, [], request)).files.map(item => item.id)).toEqual(["old"]);
  expect(request).toHaveBeenCalledTimes(2);
});

test("a quick view switch never shows the previous view's rows under the new heading", () => {
  let listing: ScopedListing = { scope: "home", files: [file("report"), file("deleted")], path: [] };
  // Home → Recycle bin: the heading changes at once; Home's rows must not stay.
  expect(rowsFor(listing, "trash").files).toEqual([]);
  listing = { scope: "trash", files: [file("deleted")], path: [] };
  expect(rowsFor(listing, "trash").files.map(f => f.id)).toEqual(["deleted"]);
  // Recycle bin → My files before its reply: no recycle-bin rows under "My files".
  expect(rowsFor(listing, "personal").files).toEqual([]);
  // A refresh of the same view keeps its rows while reloading.
  expect(rowsFor(listing, "trash")).toBe(listing);
});
