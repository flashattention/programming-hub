// 이벤트 루프를 막는 코드와 양보하기
import { setImmediate as immediate, setTimeout as delay } from "node:timers/promises";

// 1. 동기 CPU 루프는 타이머·I/O 콜백을 모두 막습니다.
const started = performance.now();
let timerFiredAt = 0;
const timerDone = delay(10).then(() => {
  timerFiredAt = performance.now();
});

let sum = 0;
for (let i = 0; i < 30_000_000; i += 1) {
  sum += i % 7;
}
await timerDone;
const blockedFor = performance.now() - started;
console.log("동기 루프 소요:", Math.round(blockedFor), "ms");
console.log("10ms 타이머가 실제로 실행된 시점:", Math.round(timerFiredAt - started), "ms (지연됨)");
console.log("합계:", sum);

// 2. 작업을 chunk 로 나누고 사이에 setImmediate 로 양보하면 다른 콜백이 실행될 틈이 생깁니다.
const log: string[] = [];
const tick = setInterval(() => log.push("timer"), 1);

async function processInChunks(total: number, chunkSize: number): Promise<number> {
  let total2 = 0;
  for (let start = 0; start < total; start += chunkSize) {
    const end = Math.min(start + chunkSize, total);
    for (let i = start; i < end; i += 1) total2 += i % 7;
    // setImmediate 는 현재 폴링 단계가 끝난 뒤 실행됩니다. 그 사이 타이머·I/O 가 처리됩니다.
    await immediate();
  }
  return total2;
}

const chunked = await processInChunks(5_000_000, 500_000);
clearInterval(tick);
console.log("chunk 처리 합계:", chunked, "| 양보 중 실행된 타이머:", log.length);

// 3. 마이크로태스크(Promise)는 타이머보다 먼저 실행됩니다.
const order: string[] = [];
setTimeout(() => order.push("timeout"), 0);
queueMicrotask(() => order.push("microtask"));
await delay(5);
console.log("실행 순서:", order.join(" → "));
