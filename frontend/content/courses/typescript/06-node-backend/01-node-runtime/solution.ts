// 실습: 주문 이벤트 로그를 스트림으로 읽고 원자적으로 쓰기
//
// 아래 네 가지를 완성하세요.
//
// 1. readJsonl(filePath)
//    - createReadStream + readline 으로 한 줄씩 읽습니다(전체를 한 번에 올리지 않기).
//    - 빈 줄은 건너뜁니다.
//    - JSON 파싱에 실패하면 `${줄번호}번째 줄: JSON 파싱 실패` 메시지의 Error 를 던집니다(줄번호는 1부터).
//
// 2. summarize(events)
//    - total: 이벤트 수
//    - paid: order.paid 수, refunded: order.refunded 수
//    - netRevenue: paid 금액 합계 - refunded 금액 합계
//
// 3. writeJsonlAtomic(filePath, rows)
//    - 같은 디렉터리의 임시 파일에 먼저 쓰고 rename 으로 교체합니다.
//    - 성공하면 임시 파일이 남지 않아야 합니다.
//
// 4. firstPaid(bus)
//    - EventEmitter 에서 첫 "order.paid" 이벤트의 amount 를 Promise 로 돌려줍니다.
//    - node:events 의 once 를 사용하세요.

import assert from "node:assert/strict";
import { EventEmitter, once } from "node:events";
import { createReadStream } from "node:fs";
import { mkdtemp, readFile, readdir, rename, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import * as path from "node:path";
import { createInterface } from "node:readline";

export type OrderEvent =
  | { type: "order.paid"; orderId: string; amount: number }
  | { type: "order.refunded"; orderId: string; amount: number }
  | { type: "order.shipped"; orderId: string; carrier: string };

export async function readJsonl(filePath: string): Promise<OrderEvent[]> {
  const reader = createInterface({
    input: createReadStream(filePath, { encoding: "utf8" }),
    crlfDelay: Infinity,
  });

  const events: OrderEvent[] = [];
  let lineNumber = 0;
  for await (const line of reader) {
    lineNumber += 1;
    if (line.trim() === "") continue;
    try {
      events.push(JSON.parse(line) as OrderEvent);
    } catch {
      reader.close();
      throw new Error(`${lineNumber}번째 줄: JSON 파싱 실패`);
    }
  }
  return events;
}

export function summarize(events: OrderEvent[]): {
  total: number;
  paid: number;
  refunded: number;
  netRevenue: number;
} {
  let paid = 0;
  let refunded = 0;
  let netRevenue = 0;
  for (const event of events) {
    if (event.type === "order.paid") {
      paid += 1;
      netRevenue += event.amount;
    } else if (event.type === "order.refunded") {
      refunded += 1;
      netRevenue -= event.amount;
    }
  }
  return { total: events.length, paid, refunded, netRevenue };
}

export async function writeJsonlAtomic(filePath: string, rows: OrderEvent[]): Promise<void> {
  const tempPath = `${filePath}.${process.pid}.tmp`;
  const body = rows.map((row) => JSON.stringify(row)).join("\n") + (rows.length > 0 ? "\n" : "");
  try {
    await writeFile(tempPath, body, "utf8");
    await rename(tempPath, filePath);
  } catch (error) {
    await rm(tempPath, { force: true });
    throw error;
  }
}

export async function firstPaid(bus: EventEmitter): Promise<number> {
  const [payload] = (await once(bus, "order.paid")) as [{ amount: number }];
  return payload.amount;
}

// ---- 자가 채점 (이 아래는 수정하지 마세요)
const dir = await mkdtemp(path.join(tmpdir(), "hub-etl-"));
const logPath = path.join(dir, "events.jsonl");

const seed: OrderEvent[] = [
  { type: "order.paid", orderId: "A-1001", amount: 36000 },
  { type: "order.shipped", orderId: "A-1001", carrier: "CJ" },
  { type: "order.refunded", orderId: "A-1002", amount: 8000 },
];
await writeFile(
  logPath,
  seed.map((event) => JSON.stringify(event)).join("\n") + "\n\n",
  "utf8",
);

const events = await readJsonl(logPath);
assert.equal(events.length, 3, "빈 줄은 건너뛰고 이벤트 3개를 읽어야 합니다");
assert.equal(events[1]?.type, "order.shipped", "줄 순서를 유지해야 합니다");

const summary = summarize(events);
assert.deepEqual(
  summary,
  { total: 3, paid: 1, refunded: 1, netRevenue: 28000 },
  "집계는 total·paid·refunded·netRevenue 를 모두 계산해야 합니다",
);

const brokenPath = path.join(dir, "broken.jsonl");
await writeFile(brokenPath, '{"type":"order.paid"}\n{깨진 JSON}\n', "utf8");
await assert.rejects(
  () => readJsonl(brokenPath),
  /2번째 줄: JSON 파싱 실패/,
  "잘못된 줄은 몇 번째 줄인지 알려 주는 Error 로 실패해야 합니다",
);

const outPath = path.join(dir, "out.jsonl");
await writeJsonlAtomic(outPath, seed);
const written = (await readFile(outPath, "utf8")).trim().split("\n");
assert.equal(written.length, 3, "원자적으로 쓴 파일을 다시 읽을 수 있어야 합니다");
assert.deepEqual(
  written.map((line) => JSON.parse(line) as OrderEvent),
  seed,
  "직렬화한 이벤트가 원본과 같아야 합니다",
);
const leftovers = (await readdir(dir)).filter((name) => name.endsWith(".tmp"));
assert.deepEqual(leftovers, [], "성공 후 임시 파일(.tmp)이 남으면 안 됩니다");

const bus = new EventEmitter();
setImmediate(() => bus.emit("order.shipped", { orderId: "A-1003", carrier: "한진" }));
setImmediate(() => bus.emit("order.paid", { orderId: "A-1003", amount: 15000 }));
const amount = await firstPaid(bus);
assert.equal(amount, 15000, "다른 이벤트를 건너뛰고 첫 order.paid 금액을 돌려줘야 합니다");

await rm(dir, { recursive: true, force: true });
console.log("✅ 모든 테스트 통과!");
