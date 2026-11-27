// Admin limits on agent commands. Patterns mirror the server: "*", an exact
// command id, or a family such as "drive.*" (crates/server/src/documents/agent_limits.rs).
export type AgentCommand = { id: string; title: string; writes: boolean };
export type AgentLimits = { organization: string[]; users: Record<string, string[]>; commands: AgentCommand[] };

export function isDisabled(patterns: string[], id: string): boolean {
  return patterns.some(p => p === '*' || p === id || (p.endsWith('.*') && id.startsWith(p.slice(0, -1))));
}
export function commandFamilies(commands: AgentCommand[]): [string, AgentCommand[]][] {
  const groups = new Map<string, AgentCommand[]>();
  for (const command of [...commands].sort((a, b) => a.id.localeCompare(b.id))) {
    const family = command.id.split('.')[0];
    groups.set(family, [...(groups.get(family) ?? []), command]);
  }
  return [...groups].sort(([a], [b]) => a.localeCompare(b));
}
/** Allow or disable `ids`, keeping patterns for commands not installed here.
 * A family whose every command is off is stored as "family.*". */
export function setAllowed(patterns: string[], commands: AgentCommand[], ids: string[], allowed: boolean): string[] {
  const off = new Set(commands.filter(c => isDisabled(patterns, c.id)).map(c => c.id));
  for (const id of ids) {
    if (allowed) off.delete(id); else off.add(id);
  }
  const result = new Set(patterns.filter(p => p !== '*' && !commands.some(c => isDisabled([p], c.id))));
  for (const [family, list] of commandFamilies(commands)) {
    if (list.every(c => off.has(c.id))) result.add(`${family}.*`);
    else list.filter(c => off.has(c.id)).forEach(c => result.add(c.id));
  }
  return [...result].sort();
}
