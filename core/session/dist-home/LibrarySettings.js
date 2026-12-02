import { jsx, jsxs } from "react/jsx-runtime";
import { SettingsCard, SettingsRow, SelectField, Button, NumberField } from "@aether/ui";
import { defaultLibraryPreferences } from "./library-preferences.js";
function librarySettingsPages({ design, hosted, name, workspace, preferences, onChange }) {
  const set = (patch) => onChange({ ...preferences, ...patch });
  return [
    { id: "general", label: "General", icon: "settings", group: name, hint: "App preferences are saved in this browser. Changes to startup defaults apply the next time you open the library.", body: /* @__PURE__ */ jsxs(SettingsCard, { children: [
      /* @__PURE__ */ jsx(SettingsRow, { label: "Start page", children: /* @__PURE__ */ jsx(SelectField, { "aria-label": "Start page", value: preferences.startPage, options: [{ value: "home", label: "Home" }, { value: "personal", label: "My files" }, ...hosted ? [{ value: "workspace", label: workspace }] : []], onChange: (e) => set({ startPage: e.target.value }) }) }),
      /* @__PURE__ */ jsx(SettingsRow, { label: "Default file view", children: /* @__PURE__ */ jsx(SelectField, { "aria-label": "Default file view", value: preferences.view, options: [{ value: "list", label: "List" }, { value: "grid", label: "Grid" }], onChange: (e) => set({ view: e.target.value }) }) }),
      /* @__PURE__ */ jsx(SettingsRow, { label: "Table thumbnails", caption: "Gallery and Details always try to show the saved object. Empty or unsupported files use a file icon.", children: /* @__PURE__ */ jsx(SelectField, { "aria-label": "Table thumbnails", value: preferences.objectPreviews ? "preview" : "icon", options: [{ value: "preview", label: "Object previews" }, { value: "icon", label: "File type icons" }], onChange: (e) => set({ objectPreviews: e.target.value === "preview" }) }) }),
      /* @__PURE__ */ jsx(SettingsRow, { label: "What\u2019s new", children: /* @__PURE__ */ jsx(SelectField, { "aria-label": "Show updates", value: preferences.showUpdates ? "show" : "hide", options: [{ value: "show", label: "Show on Home" }, { value: "hide", label: "Hide on Home" }], onChange: (e) => set({ showUpdates: e.target.value === "show" }) }) }),
      /* @__PURE__ */ jsx(Button, { onClick: () => onChange({ ...defaultLibraryPreferences }), children: "Reset app defaults" })
    ] }) },
    { id: "navigation", label: "Navigation", icon: "sidebar", group: name, hint: "The navigation tray: the rail or the captioned sidebar, and how it opens.", body: /* @__PURE__ */ jsxs(SettingsCard, { children: [
      /* @__PURE__ */ jsx(SettingsRow, { label: "Style", caption: "Rail: a slim column of sections down the left, a section's pages in a panel beside it (NexusUI). Sidebar: the captioned list with groups. Everything else in the app is the same.", children: /* @__PURE__ */ jsx(SelectField, { "aria-label": "Navigation style", value: preferences.navigation, options: [{ value: "rail", label: "Rail" }, { value: "sidebar", label: "Sidebar" }], onChange: (e) => set({ navigation: e.target.value }) }) }),
      /* @__PURE__ */ jsx("p", { children: "On the rail, the app's name at the top shows or hides the section names, and the panel button at the top right docks a section's panel beside the rail or lets it float over the page. Under 760 px the panel always floats. These choices are kept on this device." })
    ] }) },
    { id: "workspace", label: "Default workspace", icon: "folder", group: name, hint: "Choose where files created from Home are saved. Creating inside a folder or workspace continues to use that location.", body: /* @__PURE__ */ jsxs(SettingsCard, { children: [
      !!design && /* @__PURE__ */ jsx(SettingsRow, { label: "Default design", children: /* @__PURE__ */ jsx(SelectField, { "aria-label": "Default design", value: preferences.designKind, options: design.kinds.map((kind) => ({ value: kind.id, label: kind.title })), onChange: (e) => set({ designKind: e.target.value }) }) }),
      /* @__PURE__ */ jsx(SettingsRow, { label: "New file location", children: /* @__PURE__ */ jsx(SelectField, { "aria-label": "New file location", value: preferences.destination, options: [{ value: "personal", label: "My files" }, ...hosted ? [{ value: "workspace", label: workspace }] : []], onChange: (e) => set({ destination: e.target.value }) }) }),
      /* @__PURE__ */ jsx("p", { children: "Editor docking and panel placement are managed in the editor\u2019s Layout settings. Toolbars, sidebar tabs and spacing are under Aether Studio in this list." })
    ] }) },
    ...design ? [{ id: "units", label: "Units", icon: "ruler", group: name, hint: "Applies to newly created CAD documents. Existing documents retain their own Workspace units. Geometry is stored in millimeters; these preferences control input and display.", body: /* @__PURE__ */ jsxs(SettingsCard, { children: [
      /* @__PURE__ */ jsx(SettingsRow, { label: "Length", children: /* @__PURE__ */ jsx(SelectField, { "aria-label": "Default length unit", value: preferences.lengthUnit, options: [{ value: "mm", label: "Millimeters" }, { value: "cm", label: "Centimeters" }, { value: "m", label: "Meters" }, { value: "in", label: "Inches" }, { value: "ft", label: "Feet" }], onChange: (e) => set({ lengthUnit: e.target.value }) }) }),
      /* @__PURE__ */ jsx(SettingsRow, { label: "Angle", children: /* @__PURE__ */ jsx(SelectField, { "aria-label": "Default angle unit", value: preferences.angleUnit, options: [{ value: "deg", label: "Degrees" }, { value: "rad", label: "Radians" }], onChange: (e) => set({ angleUnit: e.target.value }) }) }),
      /* @__PURE__ */ jsx(SettingsRow, { label: "Display decimals", children: /* @__PURE__ */ jsx(NumberField, { "aria-label": "Default display decimals", min: 0, max: 8, precision: 0, value: preferences.decimals, onCommit: (value) => set({ decimals: value }) }) })
    ] }) }] : [],
    ...hosted ? [{ id: "extensions", label: "Extensions", icon: "package", group: name, hint: "Installed extensions and agent connections are managed by Aether Studio. Availability depends on your account and server permissions.", body: /* @__PURE__ */ jsxs(SettingsCard, { children: [
      /* @__PURE__ */ jsx("p", { children: "Open the extension manager to review installed plugins and available connections." }),
      /* @__PURE__ */ jsx(Button, { onClick: () => location.assign("/?section=plugins"), children: "Manage extensions" }),
      /* @__PURE__ */ jsx("p", { children: "Installing third-party tool extensions is not supported yet." })
    ] }) }] : []
  ];
}
export {
  librarySettingsPages
};
