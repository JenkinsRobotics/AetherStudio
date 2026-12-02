import { useState, type ReactNode } from "react";
import { sharedSettingsPages, type AetherIconName } from "@aether/ui";
import { librarySettingsPages } from "./LibrarySettings";
import { readLibraryPreferences, writeLibraryPreferences, type LibraryPreferences } from "./library-preferences";
import { ServerSettings } from "./ServerSettings";
import type { AppHomeDefinition } from "./types";

/** One settings page: its row in Settings and the page (or settings-window pane) it opens. */
export interface AppSettingsPage { id: string; label: string; icon: AetherIconName; group: string; hint: string; body: ReactNode }

/** An app's whole settings, in one place (Jonathan, 2026-12-01): the same pages wherever Settings is opened — the
 *  home's Settings section and the editor's settings window, in the standalone app and on Studio. In order: the
 *  library's pages, the app's own pages, the shared Aether Studio pages, then Connections › Aether Studio server. */
export function useAppSettingsPages({ app, brand, design, hosted, workspace = "Workspace", appPages = [], preferences, onPreferences }: {
  app: string; brand: string; design?: AppHomeDefinition["design"]; hosted: boolean; workspace?: string;
  appPages?: readonly AppSettingsPage[];
  /** The home keeps the library preferences it acts on; elsewhere they are read and saved here. */
  preferences?: LibraryPreferences; onPreferences?: (value: LibraryPreferences) => void;
}): AppSettingsPage[] {
  const [own, setOwn] = useState(() => readLibraryPreferences(app));
  const change = (value: LibraryPreferences) => {
    if (onPreferences) { onPreferences(value); return; }
    try { writeLibraryPreferences(app, value); } catch { /* kept for this session */ }
    setOwn(value);
  };
  return [
    ...librarySettingsPages({ design, hosted, name: brand, workspace, preferences: preferences ?? own, onChange: change }),
    ...appPages,
    ...sharedSettingsPages(app),
    { id: "server", label: "Aether Studio server", icon: "cloud", group: "Connections",
      hint: hosted ? "This server, your account and signing out." : "Find a Studio server, connect and sign in for your account, Drive, sync and sharing.",
      body: <ServerSettings app={app} hosted={hosted} /> },
  ];
}
