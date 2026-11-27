import { useEffect, useState } from 'react';
import { AgentSetupGuide, Button, Checkbox, SelectField, TextField } from '@aether/ui';
import { claudeCodeCommand, localStudio, remoteStudio, setupClients, setupTestPrompt, stdioConfiguration, type SetupClient } from './agent-setup';
import './AgentConnections.css';

type Connection = { id: string; label: string; apps: string[]; can_write: boolean; can_edit_content: boolean; expires: number; active: boolean };
type App = { id: string; name: string };
type Listing = { connections: Connection[]; apps: App[]; bridge?: string; bridge_available?: boolean; saved_content_editing_available?: boolean; limits?: string[] };
async function call<T>(action: string, data = {}): Promise<T> {
  const response = await fetch(`/api/automation/connections/${action}`, {
    method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data),
  });
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || 'The agent connection could not be updated.');
  return result as T;
}
export function AgentConnections() {
  const [listing, setListing] = useState<Listing>({ connections: [], apps: [] });
  const [client, setClient] = useState<SetupClient>('claude-desktop');
  const [label, setLabel] = useState(''), [selected, setSelected] = useState<string[]>([]);
  const [access, setAccess] = useState('read'), [hours, setHours] = useState('24');
  const [busy, setBusy] = useState(false), [error, setError] = useState(''), [notice, setNotice] = useState('');
  const [verified, setVerified] = useState(false);
  const [issued, setIssued] = useState<{ id: string; token: string } | null>(null);
  const origin = location.origin, local = localStudio(origin), remote = remoteStudio(origin);
  const oauth = client === 'claude-code' || client === 'remote';
  const bridgeReady = local && listing.bridge_available === true && !!listing.bridge?.startsWith('/');
  const configuration = issued && bridgeReady ? stdioConfiguration(origin, listing.bridge!, issued.token) : '';
  useEffect(() => {
    let active = true;
    void call<Listing>('list').then(value => { if (active) setListing(value); }).catch(e => { if (active) setError(e.message); });
    return () => { active = false; };
  }, []);
  async function create() {
    setBusy(true); setError(''); setNotice(''); setVerified(false);
    try {
      const result = await call<{ connection: Connection; token: string }>('create', { label, apps: selected, can_write: access !== 'read', can_edit_content: access === 'content', lifetime_hours: Number(hours) });
      setIssued({ id: result.connection.id, token: result.token });
      setListing(current => ({ ...current, connections: [result.connection, ...current.connections] }));
    } catch (e) { setError((e as Error).message); }
    finally { setBusy(false); }
  }
  async function revoke(id: string) {
    setBusy(true); setError(''); setNotice('');
    try {
      await call('revoke', { id });
      setListing(current => ({ ...current, connections: current.connections.map(item => item.id === id ? { ...item, active: false } : item) }));
      if (issued?.id === id) { setIssued(null); setVerified(false); }
      setNotice('Agent access revoked.');
    } catch (e) { setError((e as Error).message); }
    finally { setBusy(false); }
  }
  async function copy(value: string, message: string) {
    setError('');
    try { await navigator.clipboard.writeText(value); setNotice(message); }
    catch { setError('Clipboard access is unavailable. Select the displayed text and copy it manually.'); }
  }
  function download() {
    const url = URL.createObjectURL(new Blob([configuration + '\n'], {type:'application/json'}));
    const link = document.createElement('a'); link.href = url; link.download = 'aether-mcp-config.json'; link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    setNotice('Configuration downloaded. It contains your private connection key.');
  }
  async function testAccess() {
    if (!issued) return;
    setBusy(true); setError(''); setVerified(false); setNotice('');
    try {
      const response = await fetch('/api/automation/commands/list', {method:'POST',credentials:'omit',redirect:'error',headers:{'Content-Type':'application/json',Authorization:`Bearer ${issued.token}`},body:'{}'});
      if (!response.ok) throw new Error('This connection is expired, revoked or unavailable. Create a new connection and check Studio is running.');
      const result = await response.json();
      if (!Array.isArray(result.commands) || result.commands.length === 0) throw new Error('No tools are available for this connection. Check its application permissions.');
      setVerified(true); setNotice(`Aether access verified: ${result.commands.length} tools available. Complete the test in your agent to verify its configuration.`);
    } catch (e) { setError((e as Error).message); }
    finally { setBusy(false); }
  }
  const permissions = <form onSubmit={event => { event.preventDefault(); void create(); }}>
    <p>Choose which applications this agent can access. To build or change CAD models, select Aether CAD and Edit saved documents.</p>
    <div className="agent-connections__fields">
      <label>Connection name<TextField value={label} maxLength={80} placeholder="My CAD assistant" disabled={busy || !!issued} onChange={event => setLabel(event.target.value)} required /></label>
      <label>Access<SelectField aria-label="Access" value={access} disabled={busy || !!issued} onChange={event => setAccess(event.target.value)} options={[{value:'read',label:'Read documents'},{value:'edit',label:'Read, rename and create versions'},...(listing.saved_content_editing_available === false ? [] : [{value:'content',label:'Edit saved documents'}])]} /></label>
      <label>Expires after<SelectField aria-label="Expires after" value={hours} disabled={busy || !!issued} onChange={event => setHours(event.target.value)} options={[{value:'1',label:'1 hour'},{value:'24',label:'1 day'},{value:'168',label:'7 days'}]} /></label>
    </div>
    <fieldset disabled={busy || !!issued}><legend>Applications</legend><div className="agent-connections__apps">{listing.apps.map(app => <Checkbox key={app.id} label={app.name} checked={selected.includes(app.id)} onChange={event => setSelected(current => event.target.checked ? [...current, app.id] : current.filter(id => id !== app.id))} />)}</div></fieldset>
    <Button primary type="submit" disabled={busy || !label.trim() || !selected.length || !!issued || !bridgeReady}>Create connection</Button>
    {issued && <p>Connection created. Its private key is included in the configuration below and is not saved in this browser.</p>}
    {!local && <p role="note">Open Studio on the same computer as your local agent to use this bridge. For another computer, choose Claude Code or a remote connector.</p>}
    {local && !bridgeReady && <p role="note">The local MCP bridge is not installed beside this Studio server. Ask the server administrator to install aether-agent, or choose Claude Code to connect using your Studio sign-in.</p>}
  </form>;
  const steps = oauth ? [
    {id:'connect',title:client === 'remote' ? 'Add Aether in Claude Connectors' : 'Register Aether in Claude Code',content:client === 'remote' ? <>
      <p>In Claude, open Settings → Connectors → Add custom connector. Use Aether Studio as the name.</p>
      {remote ? <><TextField aria-label="MCP server URL" value={`${origin}/mcp`} readOnly onFocus={e=>e.target.select()}/><Button onClick={()=>void copy(`${origin}/mcp`,'MCP URL copied.')}>Copy MCP URL</Button><p>This HTTPS server must be reachable from Anthropic’s servers.</p></> : <p role="note">This Studio address is local. Claude’s remote connector runs in Anthropic’s cloud and cannot reach it. Choose Claude Desktop on this computer, or use a Studio installation with a publicly reachable HTTPS address.</p>}
    </> : <><p>Open a terminal on the computer with Claude Code installed and run:</p>{(local || remote) && <><pre tabIndex={0}>{claudeCodeCommand(origin)}</pre><Button onClick={()=>void copy(claudeCodeCommand(origin),'Claude Code setup command copied.')}>Copy setup command</Button></>}<p>Start Claude Code, open <code>/mcp</code>, select Aether and choose Authenticate. If Aether already exists, review it in <code>/mcp</code> before replacing the connection.</p></>},
    {id:'authorize',title:'Choose access in Aether',content:<p>When the agent opens the Aether sign-in page, sign in as yourself. Select Aether CAD and editing access if you want it to modify models, then approve. Each user grants their own access; your provider password stays with the agent.</p>},
  ] : [
    {id:'permissions',title:'Choose access and create your connection',content:permissions},
    {id:'configure',title:'Add the prepared configuration',content:<>
      {client === 'claude-desktop' ? <><p>Open Claude Desktop → Settings → Developer → Edit Config. Add the <code>aether</code> entry below inside <code>mcpServers</code>, keeping any existing servers. Save, then fully quit and reopen Claude.</p><p>This uses the local developer configuration, not the remote Connectors dialog.</p><a href="https://modelcontextprotocol.io/docs/develop/connect-local-servers" target="_blank" rel="noopener noreferrer">Claude Desktop setup instructions</a></> : client === 'antigravity' ? <><p>In Antigravity IDE, open MCP Servers → Manage MCP Servers → View raw config. In Antigravity App or CLI, edit ~/.gemini/config/mcp_config.json. Add the <code>aether</code> entry inside <code>mcpServers</code>, keep existing servers and save. In Antigravity App, open Settings → Customizations → Installed MCP Servers and refresh; in CLI, use /mcp.</p><p>Sign in through Antigravity itself. The discontinued Gemini CLI sign-in is not needed for this connection.</p><a href="https://antigravity.google/docs/mcp" target="_blank" rel="noopener noreferrer">Google’s MCP setup instructions</a></> : <p>Open your agent’s local MCP server settings. Add the command, arguments and private environment values below as a server named Aether. Keep existing servers and restart or refresh the MCP connection.</p>}
      {configuration ? <><p>This configuration contains your private connection key. Keep it in your agent’s local settings.</p><textarea className="agent-connections__config" aria-label="MCP configuration" value={configuration} readOnly spellCheck={false}/><div className="agent-connections__actions"><Button onClick={()=>void copy(configuration,'MCP configuration copied.')}>Copy configuration</Button><Button onClick={download}>Download configuration</Button></div></> : <p>Create a connection in step 1 to generate your configuration.</p>}
    </>},
  ];
  steps.push({id:'test',title:'Verify the connection',content:<>
    {!oauth && <><Button disabled={busy || !issued} onClick={()=>void testAccess()}>{busy ? 'Checking…' : 'Test Aether access'}</Button>{verified && <p>Aether access is working. The agent-side test below confirms the remaining setup.</p>}</>}
    <p>In your agent, enable Aether’s tools and send this read-only test:</p><blockquote>{setupTestPrompt}</blockquote><Button onClick={()=>void copy(setupTestPrompt,'Test prompt copied.')}>Copy test prompt</Button>
    <p>The agent should return real document names and features. If Aether tools are missing, check the saved configuration and restart the agent. If access is denied, check the connection’s expiry and application permissions.</p>
    <p>Saved-document edits create recoverable history. To share unsaved changes and selection, open CAD’s Agent connections and enable Share this editor.</p>
    {issued && <Button disabled={busy} onClick={()=>{setIssued(null);setVerified(false);setNotice('Setup key cleared from this page. Your agent connection remains active.');}}>Done — clear key from this page</Button>}
  </>});
  return <section className="agent-connections" aria-labelledby="agent-connections-title">
    <header><h2 id="agent-connections-title">Connect an external agent</h2><p>Use your installed agent to inspect and edit Aether documents through MCP. Aether prepares the configuration; you keep control of its access.</p></header>
    <AgentSetupGuide clients={setupClients} client={client} onClientChange={value=>{setClient(value as SetupClient);setError('');setNotice('');}} description="Choose where you want to chat. These connections use your agent’s own sign-in; they are separate from the provider accounts used by chat inside Aether." steps={steps}/>
    {error && <p role="alert">{error}</p>}{notice && <p role="status">{notice}</p>}
    {!!listing.limits?.length && <p role="note">Your administrator has turned off these agent commands: {listing.limits.join(', ')}.</p>}
    <h3>Your agent connections</h3>
    <div className="agent-connections__list" aria-label="Your agent connections">{listing.connections.map(item => {
      const active = item.active && item.expires * 1000 > Date.now();
      return <article key={item.id}><div><strong>{item.label}</strong><p>{item.apps.map(id => listing.apps.find(app => app.id === id)?.name || id).join(', ')} · {item.can_edit_content ? 'Edit saved documents' : item.can_write ? 'Read, rename and create versions' : 'Read only'}</p><small>{active ? `Expires ${new Date(item.expires * 1000).toLocaleString()}` : 'Inactive'}</small></div><Button disabled={busy || !active} onClick={() => void revoke(item.id)}>Revoke</Button></article>;
    })}{!listing.connections.length && <p>No agent connections yet.</p>}</div>
  </section>;
}
