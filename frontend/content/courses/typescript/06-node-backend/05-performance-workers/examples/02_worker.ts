// worker_threads 로 CPU 작업을 별도 스레드에 맡기기
import { once } from "node:events";
import { Worker } from "node:worker_threads";

// 1. 워커 코드는 문자열로 넘길 수 있습니다(eval: true).
//    실제 프로젝트에서는 별도 .js 파일을 new URL('./worker.js', import.meta.url) 로 지정합니다.
const workerCode = `
  const { parentPort, workerData } = require("node:worker_threads");

  function countPrimes(limit) {
    let count = 0;
    for (let n = 2; n <= limit; n += 1) {
      let prime = true;
      for (let d = 2; d * d <= n; d += 1) {
        if (n % d === 0) { prime = false; break; }
      }
      if (prime) count += 1;
    }
    return count;
  }

  parentPort.postMessage({ count: countPrimes(workerData.limit), limit: workerData.limit });
`;

async function run(limit: number): Promise<{ count: number; limit: number }> {
  const worker = new Worker(workerCode, { eval: true, workerData: { limit } });
  try {
    const [message] = await once(worker, "message");
    return message as { count: number; limit: number };
  } finally {
    await worker.terminate();
  }
}

// 2. 워커가 도는 동안 메인 스레드는 다른 일을 할 수 있습니다.
let ticks = 0;
const interval = setInterval(() => {
  ticks += 1;
}, 1);

const result = await run(200_000);
clearInterval(interval);
console.log("소수 개수:", result.count, "| 워커 실행 중 메인 타이머:", ticks);

// 3. 워커 안에서 예외가 나면 'error' 이벤트로 전달됩니다. 그대로 두면 프로세스가 죽습니다.
const broken = new Worker(
  `const { parentPort } = require("node:worker_threads"); throw new Error("워커 내부 실패");`,
  { eval: true },
);
try {
  await once(broken, "error");
  console.log("워커 오류를 메인에서 처리했습니다");
} finally {
  await broken.terminate();
}

// 4. 워커 생성 비용은 작지 않습니다. 같은 작업을 여러 번 한다면 워커를 재사용하는 풀이 낫습니다.
const worker = new Worker(
  `const { parentPort } = require("node:worker_threads");
   parentPort.on("message", (value) => parentPort.postMessage(value * 2));`,
  { eval: true },
);
worker.postMessage(21);
const [doubled] = await once(worker, "message");
console.log("재사용 워커 응답:", doubled);
await worker.terminate();

// 5. 워커 종료 코드로 비정상 종료를 확인할 수 있습니다.
console.log("메인 스레드 계속 실행:", true);
