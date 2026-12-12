// 실습: worker_threads 작업 실행기와 동시성 제한 풀
//
// 아래 두 함수를 완성하세요.
//
// 1. runInWorker<Input, Output>(code, input)
//    - new Worker(code, { eval: true, workerData: { input } }) 로 워커를 만듭니다.
//    - 워커는 parentPort.postMessage(...) 로 결과를 한 번 보냅니다.
//    - 결과 메시지를 Output 으로 돌려주고, 워커를 반드시 종료합니다.
//    - 워커에서 예외가 나면 Promise 를 reject 합니다(오류 메시지 유지).
//
// 2. mapInPool<Input, Output>(items, code, limit)
//    - 최대 limit 개의 워커만 동시에 실행합니다(1 이상의 정수).
//    - 결과는 입력 순서를 유지한 배열입니다.
//    - 빈 배열은 워커를 만들지 않고 [] 를 돌려줍니다.
//    - limit 이 1 미만이거나 정수가 아니면 Error("limit 은 1 이상의 정수여야 합니다").
//    - 어떤 작업이 실패하면 전체 Promise 를 reject 합니다.

import assert from "node:assert/strict";
import { Worker } from "node:worker_threads";

export async function runInWorker<Input, Output>(code: string, input: Input): Promise<Output> {
  return new Promise<Output>((resolve, reject) => {
    const worker = new Worker(code, { eval: true, workerData: { input } });
    let settled = false;

    const finish = (settle: () => void): void => {
      if (settled) return;
      settled = true;
      settle();
      void worker.terminate();
    };

    worker.once("message", (message: unknown) => {
      finish(() => resolve(message as Output));
    });
    worker.once("error", (error: Error) => {
      finish(() => reject(error));
    });
    worker.once("exit", (code: number) => {
      if (code !== 0) finish(() => reject(new Error(`워커가 코드 ${code} 로 종료되었습니다`)));
    });
  });
}

export async function mapInPool<Input, Output>(
  items: Input[],
  code: string,
  limit: number,
): Promise<Output[]> {
  if (!Number.isInteger(limit) || limit < 1) {
    throw new Error("limit 은 1 이상의 정수여야 합니다");
  }
  if (items.length === 0) return [];

  const results = new Array<Output>(items.length);
  let nextIndex = 0;

  await new Promise<void>((resolve, reject) => {
    let active = 0;

    const launch = (): void => {
      if (nextIndex >= items.length && active === 0) {
        resolve();
        return;
      }
      while (active < limit && nextIndex < items.length) {
        const index = nextIndex;
        nextIndex += 1;
        active += 1;
        runInWorker<Input, Output>(code, items[index] as Input).then(
          (value) => {
            results[index] = value;
            active -= 1;
            launch();
          },
          (error: unknown) => {
            reject(error);
          },
        );
      }
    };

    launch();
  });

  return results;
}

// ---- 자가 채점 (이 아래는 수정하지 마세요)
const squareCode = `
  const { parentPort, workerData } = require("node:worker_threads");
  const { n } = workerData.input;
  parentPort.postMessage(n * n);
`;
assert.equal(await runInWorker<{ n: number }, number>(squareCode, { n: 7 }), 49, "워커 결과 49 를 받아야 합니다");
assert.equal(await runInWorker<{ n: number }, number>(squareCode, { n: 12 }), 144, "두 번째 워커도 실행되어야 합니다");

const brokenCode = `throw new Error("boom");`;
await assert.rejects(() => runInWorker(brokenCode, {}), /boom/, "워커 예외는 reject 되어야 합니다");

const trackedCode = `
  const { parentPort, workerData } = require("node:worker_threads");
  const { n, sab } = workerData.input;
  const counter = new Int32Array(sab);
  const active = Atomics.add(counter, 0, 1) + 1;
  const seenMax = Atomics.load(counter, 1);
  if (active > seenMax) Atomics.store(counter, 1, active);
  Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, 5);
  Atomics.sub(counter, 0, 1);
  parentPort.postMessage(n * 10);
`;

const sab = new SharedArrayBuffer(8);
const inputs = [1, 2, 3, 4, 5, 6].map((n) => ({ n, sab }));
const results = await mapInPool<{ n: number; sab: SharedArrayBuffer }, number>(inputs, trackedCode, 2);
assert.deepEqual(results, [10, 20, 30, 40, 50, 60], "결과는 입력 순서를 유지해야 합니다");

const counter = new Int32Array(sab);
assert.ok(counter[1] >= 1, "작업이 최소 한 번은 실행되어야 합니다");
assert.ok(counter[1] <= 2, `동시에 실행되는 워커는 limit(2) 이하여야 합니다. 실제: ${counter[1]}`);
assert.equal(counter[0], 0, "모든 워커가 종료되면 활성 카운터는 0 이어야 합니다");

assert.deepEqual(await mapInPool([], squareCode, 2), [], "빈 배열은 빈 배열을 돌려줘야 합니다");
await assert.rejects(() => mapInPool([], squareCode, 0), /limit/, "limit 0 은 거부해야 합니다");

console.log("✅ 모든 테스트 통과!");
