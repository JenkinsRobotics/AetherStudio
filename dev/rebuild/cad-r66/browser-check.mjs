// Only for postgres_check.py's disposable database and random-port fixture host.
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { createHash } from 'node:crypto';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { join } from 'node:path';
const { chromium, expect } = createRequire(join(process.cwd(), 'core/files/package.json'))('@playwright/test');
const origin = process.env.AETHER_TEST_ORIGIN, output = process.env.AETHER_FRONTEND_EVIDENCE;
assert.equal(new URL(origin).hostname, '127.0.0.1');
assert.notEqual(new URL(origin).port, '8780');
assert.ok(output && process.env.AETHER_TEST_MAP_DOWNLOADS);
await mkdir(output, { recursive: true });
const manifest = JSON.parse(await readFile(process.env.AETHER_TEST_MAP_DOWNLOADS, 'utf8'));
const browser = await chromium.launch({ headless: true });
const errors = [], checked = [];
try {
  const page = await browser.newPage({ viewport: { width: 1440, height: 950 } });
  page.on('pageerror', error => errors.push(error.message));
  await page.goto(origin + '/map/');
  await page.locator('input[name="username"]').fill('editor');
  await page.locator('input[name="password"]').fill('account-test-password-2026');
  await page.getByRole('button', { name: 'Sign in', exact: true }).click();
  await page.waitForURL(url => url.pathname === '/map/', { timeout: 30000 });
  await expect(page.locator('input[name="password"]')).toHaveCount(0);
  checked.push('Authenticated Map library loads');
  await page.goto(origin + '/map/index.html');
  await expect(page.getByRole('img', { name: 'Aether Map' }).first()).toBeVisible({ timeout: 30000 });
  await expect(page.getByRole('button', { name: 'Search tools, features, or help' })).toBeVisible();
  await expect(page.getByRole('tablist', { name: 'Open shows' })).toBeVisible();
  checked.push('Installed Map r23 editor renders');
  for (const mode of ['Scene', 'Show', 'Mapping']) {
    await page.getByRole('button', { name: /^Workspace: / }).click();
    await page.getByRole('menuitemradio', { name: mode, exact: true }).click();
    await expect(page.getByRole('button', { name: `Workspace: ${mode}`, exact: true })).toBeVisible();
    checked.push(`${mode} workspace renders`);
  }
  const response = await page.request.get(origin + '/api/map/app.zip');
  assert.equal(response.status(), 200);
  const data = await response.body(), expected = manifest.files['app.zip'];
  assert.equal(data.length, expected.size);
  assert.equal(createHash('sha256').update(data).digest('hex'), expected.sha256);
  checked.push('Authenticated Pi app.zip downloads and matches Map r23 SHA-256');
  assert.deepEqual(errors, []);
  await page.screenshot({ path: join(output, 'map-r23.png') });
  await writeFile(join(output, 'map-browser-check.json'), JSON.stringify({ passed: true, scope: 'Production-profile host and staged r66/Map r23 artifacts; disposable PostgreSQL and fixture account only', checked, browserErrors: errors, appZip: expected }, null, 2) + '\n');
  console.log(JSON.stringify({ passed: true, checked, browserErrors: errors.length }));
} catch (error) {
  await writeFile(join(output, 'failure.txt'), String(error)); throw error;
} finally { await browser.close(); }
