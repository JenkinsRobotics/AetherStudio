import { useCallback, useEffect, useRef, useState } from "react";
import { AppIcon, Button, SelectField } from "@aether/ui";
import { api } from "@aether/session/library/api";
import "./ApplicationReleases.css";

import { nextRelease, type AppRelease, type Catalog } from "./application-releases";
const names: Record<string, string> = { cad: "Aether CAD", map: "Aether Map", animation: "Aether Animation", sketch: "Aether Sketch", io: "Aether IO", vector: "Aether Vector", ui: "Aether UI" };
export function ApplicationReleases() {
  const [catalog, setCatalog] = useState<Catalog | null>(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const mounted = useRef(true);
  const refresh = useCallback(async () => {
    const value = await api<Catalog>("/api/admin/app-updates");
    if (mounted.current) setCatalog(value);
  }, []);
  useEffect(() => {
    mounted.current = true;
    void refresh().catch(error => { if (mounted.current) setError(String(error.message ?? error)); });
    // Discovery only: never reload an editor or activate an update automatically.
    const timer = window.setInterval(() => { void refresh().catch(() => {}); }, 30000);
    return () => { mounted.current = false; window.clearInterval(timer); };
  }, [refresh]);
  async function run(action: "activate" | "rollback", app: AppRelease, release: string, sha256?: string) {
    setBusy(true); setError(""); setNotice("");
    try {
      const result = await api<{durable?: boolean}>(`/api/admin/app-updates/${action}`, { app: app.app, release, expected_current: app.current, ...(sha256 ? { sha256 } : {}) });
      if (mounted.current && result.durable === false) setError("The release is active, but its disk synchronization could not be confirmed. Check the server storage before restarting Studio.");
      if (mounted.current) setNotice(`${names[app.app] ?? app.app} is now ${release.startsWith("bundled-") ? "the original bundled version" : release}. Open or reload that app when you are ready; other apps keep running.`);
    } catch (error) {
      if (mounted.current) setError(error instanceof Error ? error.message : String(error));
    } finally {
      await refresh().catch(() => {});
      if (mounted.current) setBusy(false);
    }
  }
  return <section className="section application-releases" aria-label="Application updates">
    <div className="section-heading"><div><h2>Application updates</h2><p>Install a staged app release without restarting Studio.</p></div>
      <Button disabled={busy} onClick={() => { setError(""); void refresh().catch(error => setError(String(error.message ?? error))); }}>Check for updates</Button>
    </div>
    {error && <p role="alert">{error}</p>}
    {notice && <p role="status">{notice}</p>}
    {!catalog && !error && <p role="status">Checking installed versions…</p>}
    {catalog && !catalog.enabled && <p>Independent app updates are not enabled on this host yet.</p>}
    {catalog?.enabled && <>
      <p className="hint">Each app has its own alpha version sequence. Open editors keep their loaded version until you reload them.</p>
      <div className="table-wrap"><table><thead><tr><th>Application</th><th>Installed</th><th>Available</th><th>Actions</th></tr></thead>
        <tbody>{catalog.apps?.map(app => <ReleaseRow key={app.app} app={app} busy={busy} run={run} />)}</tbody>
      </table></div>
    </>}
  </section>;
}
function ReleaseRow({ app, busy, run }: { app: AppRelease; busy: boolean; run: (action: "activate" | "rollback", app: AppRelease, release: string, sha256?: string) => Promise<void> }) {
  const next = nextRelease(app);
  const choices = [app.baseline, ...app.installed].filter(version => version !== app.current);
  const [restore, setRestore] = useState("");
  return <tr><td><div className="table-name"><AppIcon app={app.app} size={24} /><strong>{names[app.app] ?? app.app}</strong></div></td>
    <td><code title={app.current}>{app.current.startsWith("bundled-") ? "Bundled with Studio" : app.current}</code></td>
    <td>{next ? <><strong>{next.release}</strong><small className="release-detail">{next.worker ? "App + matching worker" : "App frontend"}{next.downloads ? " + player downloads" : ""}</small><small className="release-detail" title={next.source.commit}>Commit {next.source.commit.slice(0, 8)}</small></> : "Up to date"}</td>
    <td><div className="release-actions">{next && <Button primary disabled={busy} onClick={() => void run("activate", app, next.release, next.sha256)}>Update {names[app.app] ?? app.app}</Button>}
      {choices.length > 0 && <div className="release-restore"><SelectField aria-label={`Restore version of ${names[app.app] ?? app.app}`} value={restore} onChange={event => setRestore(event.target.value)} options={[{ value: "", label: "Previous versions…" }, ...choices.map(value => ({ value, label: value.startsWith("bundled-") ? "Original bundled version" : value }))]} />
        <Button disabled={busy || !choices.includes(restore)} title="Restore a compatible installed version without changing documents" onClick={() => void run("rollback", app, restore)}>Restore</Button></div>}
    </div></td></tr>;
}
