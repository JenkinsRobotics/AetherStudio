import { afterEach, beforeEach, expect, test, vi } from 'vitest';
import { AutosaveSession, recoveryKey, SaveError } from './autosave';
import { listRecoveryBackups, removeRecoveryBackup, storeRecoveryBackup } from './autosave-recovery';

const sessions: AutosaveSession<number>[] = [];
const key = recoveryKey('map', 'one', 'file:Main');
function session(save = vi.fn(async (_text: string, base: number) => base + 1)) {
  const value = new AutosaveSession({ key, base: 1, text: 'saved', persistentRecovery: true, save });
  sessions.push(value); return value;
}
beforeEach(() => { localStorage.clear(); sessionStorage.clear(); vi.useFakeTimers(); });
afterEach(() => { sessions.splice(0).forEach(s => s.dispose()); vi.restoreAllMocks(); vi.useRealTimers(); });
test('drafts survive tab storage loss and remain isolated by account, document, branch and writer', () => {
  const a = session(), b = session(); a.write('newer'); b.write('older tab edits');
  sessionStorage.clear();
  expect(listRecoveryBackups(key).map(x => x.record.text).sort()).toEqual(['newer', 'older tab edits']);
  for (const other of [recoveryKey('map', 'two', 'file:Main'), recoveryKey('map', 'one', 'other:Main'), recoveryKey('map', 'one', 'file:branch')])
    expect(listRecoveryBackups(other)).toEqual([]);
});
test('one writer saving never clears another writer’s backup', async () => {
  const a = session(), b = session(); a.write('A'); b.write('B'); await a.flush();
  expect(listRecoveryBackups(key).map(x => x.record.text)).toEqual(['B']);
});
test('confirmation cannot remove a backup changed by its original writer', () => {
  const a = session(); a.write('first'); const old = listRecoveryBackups(key)[0];
  a.write('second'); removeRecoveryBackup(key, old.id, old);
  expect(listRecoveryBackups(key)[0].record.text).toBe('second');
});
test('an expired session resumes only against a verified unchanged revision', async () => {
  const save = vi.fn().mockRejectedValueOnce(new SaveError('Sign in', 401)).mockResolvedValue(2);
  const a = session(save); a.write('moved surface'); await expect(a.flush()).rejects.toThrow('Sign in');
  expect(a.state.status).toBe(401); expect(a.state.backedUp).toBe(true);
  a.write('moved surface and new surface');
  expect(a.reconcile(1, 'saved', true)).toBe(true); await a.flush();
  expect(save).toHaveBeenLastCalledWith('moved surface and new surface', 1);
  expect(a.state.phase).toBe('saved'); expect(listRecoveryBackups(key)).toEqual([]);
});
test('reconnection never rebases divergent edits onto the latest server revision', async () => {
  const save = vi.fn(async () => 3), a = session(save); a.write('old tab draft');
  expect(a.reconcile(2, 'new tab saved changes', false)).toBe(false);
  expect(a.base).toBe(1); expect(a.text).toBe('old tab draft'); expect(a.state.status).toBe(409);
  await expect(a.flush()).rejects.toThrow(); expect(save).not.toHaveBeenCalled();
  expect(listRecoveryBackups(key)[0].record.text).toBe('old tab draft');
});
test('identical server content confirms an interrupted save without creating another revision', () => {
  const a = session(); a.write('edit'); a.block('Lost reply');
  expect(a.reconcile(2, 'edit', false)).toBe(true);
  expect(a.dirty).toBe(false); expect(a.base).toBe(2); expect(listRecoveryBackups(key)).toEqual([]);
});
test('reconciliation cannot race a save in flight', async () => {
  let resolve!: (n: number) => void;
  const a = session(vi.fn(() => new Promise<number>(r => { resolve = r; })));
  a.write('first'); const pending = a.flush(); a.write('latest');
  expect(a.reconcile(1, 'saved', true)).toBe(false); resolve(2); await pending;
  expect(listRecoveryBackups<number>(key)[0].record).toEqual({ text: 'latest', base: 2 });
});
test('closing warns for every unconfirmed edit, including locally backed-up drafts', async () => {
  const a = session(); a.write('work');
  const closing = new Event('beforeunload', { cancelable: true }); window.dispatchEvent(closing);
  expect(closing.defaultPrevented).toBe(true);
  await a.flush(); const saved = new Event('beforeunload', { cancelable: true }); window.dispatchEvent(saved);
  expect(saved.defaultPrevented).toBe(false);
});
test('quota failures report missing durable backup and retain the previous backup', () => {
  const a = session(); a.write('first');
  vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => { throw new Error('quota'); });
  a.write('newest'); expect(a.state.backedUp).toBe(false); expect(a.state.durable).toBe(false);
  expect(listRecoveryBackups(key)[0].record.text).toBe('first'); expect(a.text).toBe('newest');
});
test('malformed entries do not hide intact drafts', () => {
  storeRecoveryBackup({ id: 'ok', key, updated: 1, record: { base: 1, text: 'work' } });
  localStorage.setItem(`aether.recovery.backup.v1:${encodeURIComponent(key)}:broken`, '{');
  expect(listRecoveryBackups(key)).toHaveLength(1);
});
