import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtemp, rm, mkdir, writeFile } from 'node:fs/promises';
import { tmpdir, userInfo } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawn } from 'node:child_process';
import { createInterface } from 'node:readline';
import { command, environment, loginCallback, providerFailure } from './protocol.mjs';
const cli = fileURLToPath(new URL('../tests/native_documents/official_cli_fixture.mjs', import.meta.url));
test('operator-native executable receives literal arguments without a shell', async () => {
  const root = await mkdtemp(join(tmpdir(), 'aether-native-provider-'));
  try {
    const options = await environment(root, 'claude');
    let output = '';
    await command('/bin/echo', ['$(exit 71); ${HOME}', 'two words'], options,
      { text: chunk => output += chunk });
    assert.equal(output, '$(exit 71); ${HOME} two words\n');
    await assert.rejects(command('echo', ['unexpected'], options), /Operator CLI entrypoint/);
  } finally { await rm(root, { recursive: true, force: true }); }
});
async function request(provider, action, directory, message = 'hello', callback) {
  const adapter = fileURLToPath(new URL(`./${provider}.mjs`, import.meta.url));
  const child = spawn(process.execPath, [adapter, action, directory, cli], {
    env: { HOME: directory, ANTHROPIC_API_KEY: 'must-not-be-inherited', GEMINI_API_KEY: 'must-not-be-inherited' },
    stdio: ['pipe', 'pipe', 'pipe'],
  });
  let stdout = '', stderr = '';
  const lines = createInterface({input:child.stdout});
  lines.on('line', raw=>{const event=JSON.parse(raw);if(event.type==='login' && callback) child.stdin.write(JSON.stringify({code:callback})+'\n');if(event.type==='tool_call'){assert.equal(event.name,'aether_sketch_draw');assert.deepEqual(event.arguments,{width:20});child.stdin.write(JSON.stringify({type:'tool_result',id:event.id,result:{ok:true,value:{shape_id:'rectangle-one'},images:[{mimeType:'image/png',data:'a'.repeat(100000),width:1,height:1}]}})+'\n');}});
  child.stdout.on('data', chunk => stdout += chunk); child.stderr.on('data', chunk => stderr += chunk);
  if (action === 'chat') child.stdin.write(JSON.stringify({ messages: [{ role: 'user', content: message }], model: '', instructions: 'Fixture only', ...(message==='tools'?{tools:[{name:'aether_sketch_draw',description:'Draw',inputSchema:{type:'object',properties:{width:{type:'number'}}}}]}:{}) })+'\n');
  const timer = setTimeout(() => child.kill(), 6000);
  const code = await new Promise((resolve, reject) => { child.on('close', resolve); child.on('error', reject); });
  clearTimeout(timer);
  return { code, stderr, events: stdout.trim() ? stdout.trim().split('\n').map(JSON.parse) : [] };
}
for (const provider of ['claude', 'gemini']) {
  test(`${provider}: official CLI protocol, isolated environment, subscription login/models/chat`, async () => {
    const root = await mkdtemp(join(tmpdir(), 'aether-provider-'));
    try {
      const directory = join(root, provider); await mkdir(directory, { mode: 0o700 });
      const login = await request(provider, 'login', directory);
      assert.equal(login.code, 0, login.stderr); assert.ok(login.events.some(e => e.type === 'connected'));
      assert.ok(login.events.some(e => e.type === 'login' && e.acceptsCode === true));
      const models = await request(provider, 'models', directory);
      assert.equal(models.code, 0); assert.ok(models.events.some(e => e.type === 'models' && e.models.some(m => m.id === '')));
      const chat = await request(provider, 'chat', directory);
      assert.equal(chat.code, 0); assert.ok(chat.events.some(e => e.type === 'delta')); assert.equal(chat.events.at(-1).type, 'done');
      for (const mode of ['failed', 'malformed']) {
        const failed = await request(provider, 'chat', directory, mode);
        assert.equal(failed.code, 1); assert.equal(failed.stderr, ''); assert.ok(!failed.events.some(e => e.type === 'done'));
      }
      const edited = await request(provider, 'chat', directory, 'tools');
      assert.equal(edited.code,0,edited.stderr); assert.equal(edited.events.filter(e=>e.type==='tool_call').length,1);
      assert.ok(edited.events.some(e=>e.type==='delta'&&e.text.includes('rectangle-one')));
      if (provider === 'claude') {
        const fallback = await request(provider, 'chat', directory, 'fallback');
        assert.equal(fallback.code, 0); assert.equal(fallback.events[0].text, 'Claude fallback response');
        assert.equal((await request(provider, 'chat', directory, 'huge')).code, 1);
      }
    } finally { await rm(root, { recursive: true, force: true }); }
  });
}

test('callback recovery is bound to the official loopback origin, path and state', () => {
  const auth = new URL('https://accounts.google.com/o/oauth2/auth?redirect_uri=http%3A%2F%2F127.0.0.1%3A54321%2Foauth2callback&state=private-state');
  const valid = 'http://127.0.0.1:54321/oauth2callback?state=private-state&code=local-only';
  assert.equal(loginCallback(auth, valid).href, valid);
  for (const invalid of [valid.replace('54321', '8780'), valid.replace('/oauth2callback', '/api/admin'), valid.replace('127.0.0.1', 'example.com'), valid.replace('private-state', 'foreign-state'), valid + '#fragment', valid.replace('http://', 'http://user@')]) assert.throws(() => loginCallback(auth, invalid));
  assert.throws(() => loginCallback(new URL('https://accounts.google.com/?redirect_uri=https://example.com/&state=private-state'), 'https://example.com/?code=test&state=private-state'));
});
test('provider diagnostics map only to safe public categories', () => {
  assert.equal(providerFailure('This client is no longer supported for Gemini Code Assist for individuals. secret=private').providerCode, 'client_unsupported');
  assert.equal(providerFailure('Failed to save OAuth tokens: PRIVATE').providerCode, 'credential_storage');
  assert.equal(providerFailure('token=PRIVATE').providerCode, undefined);
  assert.ok(!providerFailure('token=PRIVATE').message.includes('PRIVATE'));
});

test('Claude keeps the login pipe open until the browser code completes authentication', async () => {
  const root = await mkdtemp(join(tmpdir(), 'aether-manual-login-'));
  try {
    await writeFile(join(root, 'behavior.txt'), 'manual-login');
    const result = await request('claude', 'login', root, '', 'fixture-code#fixture-state');
    assert.equal(result.code, 0);
    assert.ok(result.events.some(e => e.type === 'connected'));
  } finally { await rm(root, { recursive: true, force: true }); }
});
test('Gemini explains an unsupported client without leaking provider diagnostics', async () => {
  const root = await mkdtemp(join(tmpdir(), 'aether-unsupported-login-'));
  try {
    await writeFile(join(root, 'behavior.txt'), 'unsupported-client');
    const result = await request('gemini', 'login', root);
    assert.equal(result.code, 1);
    assert.deepEqual(result.events, [{type:'error', code:'client_unsupported'}]);
    assert.equal(result.stderr, '');
  } finally { await rm(root, { recursive: true, force: true }); }
});

test('Claude keeps OS keychain discovery separate from per-user configuration', async () => {
  const root = await mkdtemp(join(tmpdir(), 'aether-claude-env-'));
  try {
    const a = await environment(join(root, 'alice'), 'claude');
    const b = await environment(join(root, 'bob'), 'claude');
    assert.notEqual(a.env.CLAUDE_CONFIG_DIR, b.env.CLAUDE_CONFIG_DIR);
    assert.equal(a.env.CLAUDE_CONFIG_DIR, join(root, 'alice'));
    assert.equal(a.env.XDG_CONFIG_HOME, join(root, 'alice/config'));
    assert.equal(a.work, join(root, 'alice/workspace'));
    assert.equal(a.env.HOME, process.platform === 'darwin' ? userInfo().homedir : join(root, 'alice'));
    for (const key of ['ANTHROPIC_API_KEY', 'ANTHROPIC_AUTH_TOKEN', 'CLAUDE_CODE_OAUTH_TOKEN', 'CLAUDE_SECURESTORAGE_CONFIG_DIR', 'NODE_OPTIONS']) assert.equal(a.env[key], undefined);
    const google = await environment(join(root, 'google'), 'gemini');
    assert.equal(google.env.HOME, join(root, 'google'));
  } finally { await rm(root, { recursive: true, force: true }); }
});
test('Claude logout removes its credential before a fresh process can reuse it', async () => {
  const root = await mkdtemp(join(tmpdir(), 'aether-claude-logout-'));
  try {
    const a = join(root, 'alice'), b = join(root, 'bob');
    assert.equal((await request('claude', 'login', a)).code, 0);
    assert.equal((await request('claude', 'login', b)).code, 0);
    assert.equal((await request('claude', 'logout', a)).code, 0);
    assert.equal((await request('claude', 'models', a)).code, 1);
    assert.equal((await request('claude', 'models', b)).code, 0);
  } finally { await rm(root, { recursive: true, force: true }); }
});
