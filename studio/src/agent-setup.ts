export type SetupClient = 'claude-desktop' | 'claude-code' | 'antigravity' | 'remote' | 'other';
export const setupClients = [
  { value: 'claude-desktop', label: 'Claude Desktop · on this computer' },
  { value: 'claude-code', label: 'Claude Code · terminal' },
  { value: 'antigravity', label: 'Google Antigravity · on this computer' },
  { value: 'remote', label: 'Claude · web / remote connector' },
  { value: 'other', label: 'Another local MCP app' },
];
export function localStudio(origin: string): boolean {
  try { const url = new URL(origin); return url.protocol === 'http:' && ['localhost', '127.0.0.1'].includes(url.hostname) && !!url.port; } catch { return false; }
}
export function remoteStudio(origin: string): boolean {
  try { const url = new URL(origin); return url.protocol === 'https:' && !['localhost','127.0.0.1','[::1]'].includes(url.hostname); } catch { return false; }
}
export function stdioConfiguration(origin: string, bridge: string, token: string) {
  if (!localStudio(origin) || !bridge.startsWith('/') || !/^aether_(agent|sa)_[a-zA-Z0-9_-]+$/.test(token)) throw new Error('A local Studio installation and a new connection key are required.');
  return JSON.stringify({ mcpServers: { aether: { command: bridge, args: ['mcp'], env: { AETHER_SERVER_URL: origin, AETHER_AUTOMATION_TOKEN: token } } } }, null, 2);
}
export function claudeCodeCommand(origin: string) {
  const url = new URL(origin);
  if ((!localStudio(origin) && !remoteStudio(origin)) || url.username || url.password || url.pathname !== '/' || url.search || url.hash) throw new Error('Use the Studio server address.');
  // Single-quote shell escaping, never JSON-as-shell quoting.
  return `claude mcp add --transport http --scope user aether '${`${url.origin}/mcp`.replaceAll("'", "'\\''")}'`;
}
export const setupTestPrompt = 'Use Aether to list the CAD documents I can access and inspect the feature tree of one document. Report what you actually found. Do not edit anything.';
