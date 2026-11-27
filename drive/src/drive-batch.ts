/** Outcome per item: true once the server accepted it, otherwise the last error. */
export type BatchOutcome = Record<string, true | string>;

/**
 * Run one guarded Drive write per item, each with an operation ID that stays fixed
 * for the whole dialog. Items already accepted are skipped, so a retry sends only
 * the failures and the server replays (rather than repeats) any write that actually
 * committed before its reply was lost. Every item is attempted; nothing stops early.
 */
export async function runBatch<T extends { id: string }>(
  items: readonly T[],
  operations: ReadonlyMap<string, string>,
  previous: BatchOutcome,
  send: (item: T, operationId: string) => Promise<unknown>,
  report?: (outcome: BatchOutcome) => void,
): Promise<BatchOutcome> {
  const outcome: BatchOutcome = { ...previous };
  for (const item of items) {
    if (outcome[item.id] === true) continue;
    const operationId = operations.get(item.id);
    if (!operationId) throw new Error(`No operation ID for ${item.id}`);
    try {
      await send(item, operationId);
      outcome[item.id] = true;
    } catch (error) {
      outcome[item.id] = error instanceof Error ? error.message : String(error);
    }
    report?.({ ...outcome });
  }
  return outcome;
}

export const failedItems = <T extends { id: string }>(items: readonly T[], outcome: BatchOutcome) =>
  items.filter((item) => outcome[item.id] !== undefined && outcome[item.id] !== true);
