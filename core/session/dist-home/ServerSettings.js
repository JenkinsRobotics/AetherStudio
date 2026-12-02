import { Fragment, jsx, jsxs } from "react/jsx-runtime";
import { useEffect, useState } from "react";
import { Button, SettingsPageRow, SettingsPageSection, TextField } from "@aether/ui";
import { chooseLocalFolder } from "../local-documents";
const SERVER_KEY = "aether.studio-server";
const LOCAL_KEY = "aether.local-app";
const CANDIDATES = ["https://aetherstudio.local:8780", "https://localhost:8780", "http://localhost:8780"];
const remembered = () => {
  try {
    return localStorage.getItem(SERVER_KEY) ?? "";
  } catch {
    return "";
  }
};
async function reachable(origin) {
  const controller = new AbortController(), timer = setTimeout(() => controller.abort(), 2500);
  try {
    await fetch(`${origin}/`, { mode: "no-cors", cache: "no-store", signal: controller.signal });
    return true;
  } catch {
    return false;
  } finally {
    clearTimeout(timer);
  }
}
function studioServerAddress(value) {
  const url = new URL(value.trim());
  if (!["https:", "http:"].includes(url.protocol) || url.username || url.password || url.pathname !== "/" || url.search || url.hash)
    throw new Error("Enter the Studio server address, for example https://aetherstudio.local:8780.");
  return url.origin;
}
function ServerSettings({ app, hosted }) {
  return hosted ? /* @__PURE__ */ jsx(ConnectedServer, {}) : /* @__PURE__ */ jsx(FindServer, { app });
}
function FindServer({ app }) {
  const [address, setAddress] = useState(remembered), [found, setFound] = useState(null);
  const [searching, setSearching] = useState(false), [error, setError] = useState("");
  const search = async () => {
    setSearching(true);
    setFound(null);
    for (const origin of [...new Set([remembered(), ...CANDIDATES].filter(Boolean))]) if (await reachable(origin)) {
      setFound(origin);
      if (!address) setAddress(origin);
      break;
    }
    setSearching(false);
  };
  useEffect(() => {
    void search();
  }, []);
  const connect = (value) => {
    try {
      const origin = studioServerAddress(value);
      try {
        localStorage.setItem(SERVER_KEY, origin);
      } catch {
      }
      location.assign(`${origin}/${app}/?local=${encodeURIComponent(location.origin + location.pathname)}`);
    } catch (problem) {
      setError(problem.message);
    }
  };
  const [folder, setFolder] = useState(""), [folderError, setFolderError] = useState("");
  const pickFolder = async () => {
    try {
      setFolder(await chooseLocalFolder(app));
      setFolderError("");
      window.dispatchEvent(new Event("aether-local-folder"));
    } catch (problem) {
      setFolderError(problem.message);
    }
  };
  return /* @__PURE__ */ jsxs(Fragment, { children: [
    /* @__PURE__ */ jsxs(SettingsPageSection, { title: "Files", children: [
      /* @__PURE__ */ jsx(SettingsPageRow, { label: "Where your files are", hint: "A Studio server that is found or connected is used by default; without one, a folder on this computer.", children: "On this computer" }),
      /* @__PURE__ */ jsx(SettingsPageRow, { label: "Local folder", hint: folderError || (folder ? `Using ${folder}.` : "The folder that holds your documents, for example Documents/Aether."), children: /* @__PURE__ */ jsx(Button, { onClick: () => void pickFolder(), children: "Choose local folder" }) })
    ] }),
    /* @__PURE__ */ jsxs(SettingsPageSection, { title: "Aether Studio server", children: [
      /* @__PURE__ */ jsx(SettingsPageRow, { label: "Status", hint: searching ? "Looking for an Aether Studio server\u2026" : found ? `Aether Studio answered at ${found}.` : "No Aether Studio server answered. Enter its address below. On a Mac, the app needs Local Network access: System Settings \u203A Privacy & Security \u203A Local Network.", children: searching ? "Searching" : found ? "Server found" : "Not connected" }),
      found ? /* @__PURE__ */ jsx(SettingsPageRow, { label: "Connect and sign in", hint: "Opens this app on the server, where you sign in. Your account, Drive, sync, sharing and version history are the server's.", children: /* @__PURE__ */ jsx(Button, { primary: true, onClick: () => connect(found), children: "Connect" }) }) : null,
      /* @__PURE__ */ jsx(SettingsPageRow, { label: "Server address", hint: "The address your administrator gave you, for example https://aetherstudio.local:8780.", children: /* @__PURE__ */ jsx(TextField, { "aria-label": "Studio server address", placeholder: "https://aetherstudio.local:8780", value: address, onChange: (event) => {
        setAddress(event.target.value);
        setError("");
      } }) }),
      /* @__PURE__ */ jsxs(SettingsPageRow, { label: "", hint: error || void 0, children: [
        /* @__PURE__ */ jsx(Button, { onClick: () => void search(), disabled: searching, children: "Search again" }),
        /* @__PURE__ */ jsx(Button, { onClick: () => connect(address), disabled: !address.trim(), children: "Connect to this address" })
      ] })
    ] }),
    /* @__PURE__ */ jsx(SettingsPageSection, { title: "Account", children: /* @__PURE__ */ jsx(SettingsPageRow, { label: "Local, not signed in", hint: "Connect to a server to sign in. Working locally, files stay in your folder and nothing is sent anywhere." }) })
  ] });
}
function ConnectedServer() {
  const [status, setStatus] = useState(null);
  const [local] = useState(() => {
    const given = new URLSearchParams(location.search).get("local");
    const param = given && (() => {
      try {
        const url = new URL(given);
        return ["127.0.0.1", "localhost", "[::1]"].includes(url.hostname) && ["http:", "https:"].includes(url.protocol) ? url.href : null;
      } catch {
        return null;
      }
    })();
    try {
      if (param) sessionStorage.setItem(LOCAL_KEY, param);
      return sessionStorage.getItem(LOCAL_KEY);
    } catch {
      return param;
    }
  });
  useEffect(() => {
    fetch("/api/status", { credentials: "same-origin" }).then((reply) => reply.ok ? reply.json() : null).then(setStatus).catch(() => setStatus(null));
  }, []);
  const user = status?.user;
  const signOut = async () => {
    await fetch("/api/logout", { method: "POST", credentials: "same-origin", headers: { "Content-Type": "application/json" }, body: "{}" }).catch(() => {
    });
    location.reload();
  };
  return /* @__PURE__ */ jsxs(Fragment, { children: [
    /* @__PURE__ */ jsx(SettingsPageSection, { title: "Files", children: /* @__PURE__ */ jsx(SettingsPageRow, { label: "Where your files are", hint: "On this server: Drive, sharing, version history and sync.", children: "On the server" }) }),
    /* @__PURE__ */ jsxs(SettingsPageSection, { title: "Connection", children: [
      /* @__PURE__ */ jsx(SettingsPageRow, { label: "Server", hint: status?.name ? `${status.name} \xB7 ${location.origin}` : location.origin, children: "Connected" }),
      local ? /* @__PURE__ */ jsx(SettingsPageRow, { label: "Work on this computer", hint: "Returns to this app's copy on this computer and your local folder.", children: /* @__PURE__ */ jsx(Button, { onClick: () => location.assign(local), children: "Work locally" }) }) : null
    ] }),
    /* @__PURE__ */ jsx(SettingsPageSection, { title: "Account", children: /* @__PURE__ */ jsx(SettingsPageRow, { label: user ? user.display_name || user.name || user.username || "Signed in" : "Not signed in", hint: user?.email, children: user ? /* @__PURE__ */ jsx(Button, { onClick: () => void signOut(), children: "Sign out" }) : /* @__PURE__ */ jsx(Button, { primary: true, onClick: () => location.assign(`/?next=${encodeURIComponent(location.pathname + location.search)}`), children: "Sign in" }) }) })
  ] });
}
export {
  ServerSettings,
  studioServerAddress
};
