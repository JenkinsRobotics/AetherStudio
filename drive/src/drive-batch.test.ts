import { expect, test } from "vitest";
import { failedItems, runBatch } from "./drive-batch";

test("a partial batch records every outcome and a retry resends only failures with the same IDs", async () => {
  const items = [{ id: "a" }, { id: "b" }, { id: "c" }];
  const operations = new Map(items.map((item) => [item.id, `op-${item.id}`]));
  const sent: string[] = [];
  let bFails = true;
  const send = async (item: { id: string }, operationId: string) => {
    sent.push(`${item.id}:${operationId}`);
    if (item.id === "b" && bFails) throw new Error("Connection lost");
  };
  const first = await runBatch(items, operations, {}, send);
  expect(first).toEqual({ a: true, b: "Connection lost", c: true });
  expect(failedItems(items, first).map((item) => item.id)).toEqual(["b"]);
  bFails = false;
  const second = await runBatch(items, operations, first, send);
  expect(second).toEqual({ a: true, b: true, c: true });
  expect(sent).toEqual(["a:op-a", "b:op-b", "c:op-c", "b:op-b"]);
});
