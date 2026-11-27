import { expect, test } from 'vitest';
import { commandFamilies, isDisabled, setAllowed } from './agent-limits';

const commands = ['drive.inspect', 'drive.move', 'drive.recycle', 'document.list', 'editor.invoke']
  .map(id => ({ id, title: id, writes: id !== 'drive.inspect' }));

test('patterns match the server: exact, family and everything', () => {
  expect(isDisabled(['drive.recycle'], 'drive.recycle')).toBe(true);
  expect(isDisabled(['drive.recycle'], 'drive.move')).toBe(false);
  expect(isDisabled(['drive.*'], 'drive.move')).toBe(true);
  expect(isDisabled(['drive.*'], 'drivex.move')).toBe(false);
  expect(isDisabled(['*'], 'editor.invoke')).toBe(true);
  expect(commandFamilies(commands).map(([family]) => family)).toEqual(['document', 'drive', 'editor']);
});

test('toggling commands compacts whole families and keeps uninstalled patterns', () => {
  let limits = setAllowed(['cad.*'], commands, ['drive.recycle'], false);
  expect(limits).toEqual(['cad.*', 'drive.recycle']);
  limits = setAllowed(limits, commands, ['drive.inspect', 'drive.move'], false);
  expect(limits).toEqual(['cad.*', 'drive.*']);
  // Re-allowing one command of a disabled family lists the rest explicitly.
  limits = setAllowed(limits, commands, ['drive.inspect'], true);
  expect(limits).toEqual(['cad.*', 'drive.move', 'drive.recycle']);
  expect(setAllowed(['*'], commands, ['document.list'], true)).toEqual(['drive.*', 'editor.*']);
  expect(setAllowed(limits, commands, commands.map(c => c.id), true)).toEqual(['cad.*']);
});
