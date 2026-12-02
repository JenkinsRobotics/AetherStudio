import { jsx } from "react/jsx-runtime";
import { useState } from "react";
import { sharedSettingsPages } from "@aether/ui";
import { librarySettingsPages } from "./LibrarySettings.js";
import { readLibraryPreferences, writeLibraryPreferences } from "./library-preferences.js";
import { ServerSettings } from "./ServerSettings.js";
function useAppSettingsPages({ app, brand, design, hosted, workspace = "Workspace", appPages = [], preferences, onPreferences }) {
  const [own, setOwn] = useState(() => readLibraryPreferences(app));
  const change = (value) => {
    if (onPreferences) {
      onPreferences(value);
      return;
    }
    try {
      writeLibraryPreferences(app, value);
    } catch {
    }
    setOwn(value);
  };
  return [
    ...librarySettingsPages({ design, hosted, name: brand, workspace, preferences: preferences ?? own, onChange: change }),
    ...appPages,
    ...sharedSettingsPages(app),
    {
      id: "server",
      label: "Files and server",
      icon: "cloud",
      group: "Connections",
      hint: hosted ? "Your files are on this server: your account, signing out, or working locally." : "Where your files are: a folder on this computer or an Aether Studio server, and signing in.",
      body: /* @__PURE__ */ jsx(ServerSettings, { app, hosted })
    }
  ];
}
export {
  useAppSettingsPages
};
