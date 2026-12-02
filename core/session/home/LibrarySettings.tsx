import type { ReactNode } from "react";
import { SettingsCard, SettingsRow, SelectField, Button, NumberField, type AetherIconName } from "@aether/ui";
import { defaultLibraryPreferences, type LibraryPreferences } from "./library-preferences";

export interface LibrarySettingsPage { id: string; label: string; icon: AetherIconName; group: string; hint: string; body: ReactNode }

/** The app's own settings as pages (the rail frame's Settings section, 2026-12-01): the same rows the settings
 *  window held, one topic a page. The shared Aether Studio pages come from Aether UI's SHARED_SETTINGS_PAGES. */
export function librarySettingsPages({ design, hosted, name, workspace, preferences, onChange }: {
  design?: import("./types").AppHomeDefinition["design"]; hosted: boolean; name: string; workspace: string; preferences: LibraryPreferences;
  onChange: (value: LibraryPreferences) => void;
}): LibrarySettingsPage[] {
  const set = (patch: Partial<LibraryPreferences>) => onChange({ ...preferences, ...patch });
  return [
    { id: "general", label: "General", icon: "settings", group: name, hint: "App preferences are saved in this browser. Changes to startup defaults apply the next time you open the library.", body: <SettingsCard>
      <SettingsRow label="Start page"><SelectField aria-label="Start page" value={preferences.startPage} options={[{value:"home",label:"Home"},{value:"personal",label:"My files"},...(hosted ? [{value:"workspace",label:workspace}] : [])]} onChange={e => set({startPage:e.target.value as LibraryPreferences["startPage"]})}/></SettingsRow>
      <SettingsRow label="Default file view"><SelectField aria-label="Default file view" value={preferences.view} options={[{value:"list",label:"List"},{value:"grid",label:"Grid"}]} onChange={e => set({view:e.target.value as "list"|"grid"})}/></SettingsRow>
      <SettingsRow label="Table thumbnails" caption="Gallery and Details always try to show the saved object. Empty or unsupported files use a file icon."><SelectField aria-label="Table thumbnails" value={preferences.objectPreviews ? "preview" : "icon"} options={[{value:"preview",label:"Object previews"},{value:"icon",label:"File type icons"}]} onChange={e => set({objectPreviews:e.target.value === "preview"})}/></SettingsRow>
      <SettingsRow label="What’s new"><SelectField aria-label="Show updates" value={preferences.showUpdates ? "show" : "hide"} options={[{value:"show",label:"Show on Home"},{value:"hide",label:"Hide on Home"}]} onChange={e => set({showUpdates:e.target.value === "show"})}/></SettingsRow>
      <Button onClick={() => onChange({...defaultLibraryPreferences})}>Reset app defaults</Button>
    </SettingsCard> },
    { id: "navigation", label: "Navigation", icon: "sidebar", group: name, hint: "The navigation tray: the rail or the captioned sidebar, and how it opens.", body: <SettingsCard>
      <SettingsRow label="Style" caption="Rail: a slim column of sections down the left, a section's pages in a panel beside it (NexusUI). Sidebar: the captioned list with groups. Everything else in the app is the same."><SelectField aria-label="Navigation style" value={preferences.navigation} options={[{value:"rail",label:"Rail"},{value:"sidebar",label:"Sidebar"}]} onChange={e => set({navigation:e.target.value as "rail"|"sidebar"})}/></SettingsRow>
      <p>On the rail, the app's name at the top shows or hides the section names, and the panel button at the top right docks a section's panel beside the rail or lets it float over the page. Under 760 px the panel always floats. These choices are kept on this device.</p>
    </SettingsCard> },
    { id: "workspace", label: "Default workspace", icon: "folder", group: name, hint: "Choose where files created from Home are saved. Creating inside a folder or workspace continues to use that location.", body: <SettingsCard>
      {!!design && <SettingsRow label="Default design"><SelectField aria-label="Default design" value={preferences.designKind} options={design!.kinds.map(kind=>({value:kind.id,label:kind.title}))} onChange={e => set({designKind:e.target.value as LibraryPreferences["designKind"]})}/></SettingsRow>}
      <SettingsRow label="New file location"><SelectField aria-label="New file location" value={preferences.destination} options={[{value:"personal",label:"My files"},...(hosted ? [{value:"workspace",label:workspace}] : [])]} onChange={e => set({destination:e.target.value as "personal"|"workspace"})}/></SettingsRow>
      <p>Editor docking and panel placement are managed in the editor’s Layout settings. Toolbars, sidebar tabs and spacing are under Aether Studio in this list.</p>
    </SettingsCard> },
    ...(design ? [{ id: "units", label: "Units", icon: "ruler" as AetherIconName, group: name, hint: "Applies to newly created CAD documents. Existing documents retain their own Workspace units. Geometry is stored in millimeters; these preferences control input and display.", body: <SettingsCard>
      <SettingsRow label="Length"><SelectField aria-label="Default length unit" value={preferences.lengthUnit} options={[{value:"mm",label:"Millimeters"},{value:"cm",label:"Centimeters"},{value:"m",label:"Meters"},{value:"in",label:"Inches"},{value:"ft",label:"Feet"}]} onChange={e => set({lengthUnit:e.target.value as LibraryPreferences["lengthUnit"]})}/></SettingsRow>
      <SettingsRow label="Angle"><SelectField aria-label="Default angle unit" value={preferences.angleUnit} options={[{value:"deg",label:"Degrees"},{value:"rad",label:"Radians"}]} onChange={e => set({angleUnit:e.target.value as "deg"|"rad"})}/></SettingsRow>
      <SettingsRow label="Display decimals"><NumberField aria-label="Default display decimals" min={0} max={8} precision={0} value={preferences.decimals} onCommit={value => set({decimals:value})}/></SettingsRow>
    </SettingsCard> }] : []),
    ...(hosted ? [{ id: "extensions", label: "Extensions", icon: "package" as AetherIconName, group: name, hint: "Installed extensions and agent connections are managed by Aether Studio. Availability depends on your account and server permissions.", body: <SettingsCard>
      <p>Open the extension manager to review installed plugins and available connections.</p>
      <Button onClick={() => location.assign("/?section=plugins")}>Manage extensions</Button>
      <p>Installing third-party tool extensions is not supported yet.</p>
    </SettingsCard> }] : []),
  ];
}
