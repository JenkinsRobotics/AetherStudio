import { expect, test } from 'vitest';
import { claudeCodeCommand, localStudio, remoteStudio, stdioConfiguration } from './agent-setup';
test('local and remote connectors cannot be confused', () => {
  expect(localStudio('http://localhost:8780')).toBe(true);
  expect(localStudio('https://studio.example.com')).toBe(false);
  expect(remoteStudio('http://localhost:8780')).toBe(false);
  expect(remoteStudio('https://localhost')).toBe(false);
  expect(remoteStudio('https://studio.example.com')).toBe(true);
});
test('generated config contains only the requested private connection and handles spaces', () => {
  const config = JSON.parse(stdioConfiguration('http://localhost:8780', '/Applications/Aether Studio/bin/aether-agent', 'aether_agent_private'));
  expect(config.mcpServers.aether).toEqual({ command: '/Applications/Aether Studio/bin/aether-agent', args: ['mcp'], env: { AETHER_SERVER_URL: 'http://localhost:8780', AETHER_AUTOMATION_TOKEN: 'aether_agent_private' } });
  expect(() => stdioConfiguration('https://server.example', '/bin/agent', 'aether_agent_private')).toThrow();
  expect(() => stdioConfiguration('http://localhost:8780', 'aether-agent', 'aether_agent_private')).toThrow();
});
test('Claude Code setup uses OAuth without a secret in the command', () => {
  expect(claudeCodeCommand('http://localhost:8780')).toBe("claude mcp add --transport http --scope user aether 'http://localhost:8780/mcp'");
  for (const origin of ['https://user:secret@example.com','http://example.com','https://example.com/other?command=x']) expect(() => claudeCodeCommand(origin)).toThrow();
});
