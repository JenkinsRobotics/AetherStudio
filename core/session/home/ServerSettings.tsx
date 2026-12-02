import { useEffect, useState } from "react";
import { Button, SettingsPageRow, SettingsPageSection, TextField } from "@aether/ui";
import { chooseLocalFolder } from "../local-documents";

/** Settings › Aether Studio server (Jonathan, 2026-12-01). Offline, the app looks for a Studio server and connects to
 *  it: the server's copy of this app (the same code) opens, and sign-in, account, Drive, sync and sharing are the
 *  server's. Inside Studio it shows the connection and the signed-in account, and returns to this computer's copy
 *  when the app was opened from it. */
const SERVER_KEY = "aether.studio-server";
const LOCAL_KEY = "aether.local-app";
// Where a Studio server usually is: the one used last, the office LAN host, then this computer.
const CANDIDATES = ["https://aetherstudio.local:8780", "https://localhost:8780", "http://localhost:8780"];

const remembered = () => { try { return localStorage.getItem(SERVER_KEY) ?? ""; } catch { return ""; } };
/** A server answers when its address is reachable; the page cannot read another origin's reply, so reaching it is the test. */
async function reachable(origin: string) {
  const controller = new AbortController(), timer = setTimeout(() => controller.abort(), 2500);
  try { await fetch(`${origin}/`, { mode: "no-cors", cache: "no-store", signal: controller.signal }); return true; }
  catch { return false; }
  finally { clearTimeout(timer); }
}
export function studioServerAddress(value: string) {
  const url = new URL(value.trim());
  if (!["https:", "http:"].includes(url.protocol) || url.username || url.password || url.pathname !== "/" || url.search || url.hash)
    throw new Error("Enter the Studio server address, for example https://aetherstudio.local:8780.");
  return url.origin;
}

export function ServerSettings({ app, hosted }: { app: string; hosted: boolean }) {
  return hosted ? <ConnectedServer /> : <FindServer app={app} />;
}

function FindServer({ app }: { app: string }) {
  const [address, setAddress] = useState(remembered), [found, setFound] = useState<string | null>(null);
  const [searching, setSearching] = useState(false), [error, setError] = useState("");
  const search = async () => {
    setSearching(true); setFound(null);
    for (const origin of [...new Set([remembered(), ...CANDIDATES].filter(Boolean))]) if (await reachable(origin)) { setFound(origin); if (!address) setAddress(origin); break; }
    setSearching(false);
  };
  useEffect(() => { void search(); }, []);
  const connect = (value: string) => {
    try {
      const origin = studioServerAddress(value);
      try { localStorage.setItem(SERVER_KEY, origin); } catch { /* the address is still used this time */ }
      // The server's copy of this app; it remembers this computer's copy so "Work on this computer" can return.
      location.assign(`${origin}/${app}/?local=${encodeURIComponent(location.origin + location.pathname)}`);
    } catch (problem) { setError((problem as Error).message); }
  };
  const [folder, setFolder] = useState(""), [folderError, setFolderError] = useState("");
  const pickFolder = async () => {
    try { setFolder(await chooseLocalFolder(app)); setFolderError(""); window.dispatchEvent(new Event("aether-local-folder")); }
    catch (problem) { setFolderError((problem as Error).message); }
  };
  return <>
    <SettingsPageSection title="Files">
      <SettingsPageRow label="Where your files are" hint="A Studio server that is found or connected is used by default; without one, a folder on this computer.">On this computer</SettingsPageRow>
      <SettingsPageRow label="Local folder" hint={folderError || (folder ? `Using ${folder}.` : "The folder that holds your documents, for example Documents/Aether.")}>
        <Button onClick={() => void pickFolder()}>Choose local folder</Button>
      </SettingsPageRow>
    </SettingsPageSection>
    <SettingsPageSection title="Aether Studio server">
      <SettingsPageRow label="Status" hint={searching ? "Looking for an Aether Studio server…" : found ? `Aether Studio answered at ${found}.` : "No Aether Studio server answered. Enter its address below. On a Mac, the app needs Local Network access: System Settings › Privacy & Security › Local Network."}>
        {searching ? "Searching" : found ? "Server found" : "Not connected"}
      </SettingsPageRow>
      {found ? <SettingsPageRow label="Connect and sign in" hint="Opens this app on the server, where you sign in. Your account, Drive, sync, sharing and version history are the server's.">
        <Button primary onClick={() => connect(found)}>Connect</Button>
      </SettingsPageRow> : null}
      <SettingsPageRow label="Server address" hint="The address your administrator gave you, for example https://aetherstudio.local:8780.">
        <TextField aria-label="Studio server address" placeholder="https://aetherstudio.local:8780" value={address} onChange={event => { setAddress(event.target.value); setError(""); }} />
      </SettingsPageRow>
      <SettingsPageRow label="" hint={error || undefined}>
        <Button onClick={() => void search()} disabled={searching}>Search again</Button>
        <Button onClick={() => connect(address)} disabled={!address.trim()}>Connect to this address</Button>
      </SettingsPageRow>
    </SettingsPageSection>
    <SettingsPageSection title="Account">
      <SettingsPageRow label="Local, not signed in" hint="Connect to a server to sign in. Working locally, files stay in your folder and nothing is sent anywhere." />
    </SettingsPageSection>
  </>;
}

function ConnectedServer() {
  const [status, setStatus] = useState<{ user?: { name?: string; display_name?: string; username?: string; email?: string } | null; name?: string } | null>(null);
  const [local] = useState(() => {
    // Only this computer's own copy (a loopback address) is a place to return to.
    const given = new URLSearchParams(location.search).get("local");
    const param = given && (() => { try { const url = new URL(given); return ["127.0.0.1", "localhost", "[::1]"].includes(url.hostname) && ["http:", "https:"].includes(url.protocol) ? url.href : null; } catch { return null; } })();
    try { if (param) sessionStorage.setItem(LOCAL_KEY, param); return sessionStorage.getItem(LOCAL_KEY); } catch { return param; }
  });
  useEffect(() => { fetch("/api/status", { credentials: "same-origin" }).then(reply => reply.ok ? reply.json() : null).then(setStatus).catch(() => setStatus(null)); }, []);
  const user = status?.user;
  const signOut = async () => { await fetch("/api/logout", { method: "POST", credentials: "same-origin", headers: { "Content-Type": "application/json" }, body: "{}" }).catch(() => {}); location.reload(); };
  return <>
    <SettingsPageSection title="Files">
      <SettingsPageRow label="Where your files are" hint="On this server: Drive, sharing, version history and sync.">On the server</SettingsPageRow>
    </SettingsPageSection>
    <SettingsPageSection title="Connection">
      <SettingsPageRow label="Server" hint={status?.name ? `${status.name} · ${location.origin}` : location.origin}>Connected</SettingsPageRow>
      {local ? <SettingsPageRow label="Work on this computer" hint="Returns to this app's copy on this computer and your local folder.">
        <Button onClick={() => location.assign(local)}>Work locally</Button>
      </SettingsPageRow> : null}
    </SettingsPageSection>
    <SettingsPageSection title="Account">
      <SettingsPageRow label={user ? user.display_name || user.name || user.username || "Signed in" : "Not signed in"} hint={user?.email}>
        {user ? <Button onClick={() => void signOut()}>Sign out</Button> : <Button primary onClick={() => location.assign(`/?next=${encodeURIComponent(location.pathname + location.search)}`)}>Sign in</Button>}
      </SettingsPageRow>
    </SettingsPageSection>
  </>;
}
