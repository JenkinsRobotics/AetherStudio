import type { DriveWorkspace } from "@aether/session/library/drive-api";

/** The company contains workspaces. A default workspace contains only files. */
export function organizationChildren(workspaces: readonly DriveWorkspace[], organization: string): DriveWorkspace[] {
  return workspaces.filter(w => w.organization === organization)
    .sort((a,b) => Number(!!b.is_default) - Number(!!a.is_default) || a.name.localeCompare(b.name));
}
