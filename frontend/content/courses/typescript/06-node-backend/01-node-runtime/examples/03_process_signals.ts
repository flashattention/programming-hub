// 프로세스 인자, 환경 변수, 시그널, 종료 코드
import { setTimeout as delay } from "node:timers/promises";

// 1. process.argv 는 [node 경로, 스크립트 경로, ...인자] 입니다.
const args = process.argv.slice(2);
const portArg = args.find((arg) => arg.startsWith("--port="));
const port = Number(portArg?.split("=")[1] ?? process.env.PORT ?? 3000);
console.log("포트:", port, "| 원본 인자:", args.length);
console.log("NODE_ENV:", process.env.NODE_ENV ?? "(설정 안 됨)");

// 2. 종료 작업을 한 곳에 모읍니다. 시그널 핸들러는 동기적으로 끝나면 안 되므로
//    비동기 정리 작업을 Promise 로 만들고 완료를 기다립니다.
let shuttingDown = false;
const cleanups: Array<() => Promise<void>> = [
  async () => {
    await delay(10);
    console.log("DB 연결 풀 종료");
  },
  async () => {
    await delay(5);
    console.log("HTTP 서버 종료");
  },
];

async function shutdown(signal: string): Promise<void> {
  if (shuttingDown) return;
  shuttingDown = true;
  console.log(`${signal} 수신 — 정리 시작`);
  for (const cleanup of cleanups.reverse()) {
    await cleanup();
  }
  console.log("정리 완료, 종료 코드 0");
}

// 3. SIGTERM 은 컨테이너 오케스트레이터가 보내는 기본 종료 신호입니다.
//    핸들러를 등록하면 기본 종료 동작이 사라지므로, 직접 exit 하거나 이벤트 루프를 비워야 합니다.
const received = new Promise<string>((resolve) => {
  process.once("SIGTERM", () => resolve("SIGTERM"));
  process.once("SIGINT", () => resolve("SIGINT"));
});

// 신호 핸들러는 libuv 가 등록한 뒤에 전달되어야 합니다. 한 틱 양보해 등록을 마칩니다.
await delay(0);

// 실제 배포에서는 외부에서 신호가 오지만, 예제에서는 자기 자신에게 보냅니다.
process.kill(process.pid, "SIGTERM");
// 신호만 기다리는 Promise 는 다른 활성 핸들이 없으면 이벤트 루프가 잠들 수 있습니다.
// 실무에서도 종료 대기에는 타임아웃을 함께 두어 무한 대기를 막습니다.
const signal = await Promise.race([received, delay(1_000).then(() => "TIMEOUT")]);
if (signal === "TIMEOUT") {
  console.log("종료 신호 대기 시간 초과");
} else {
  await shutdown(signal);
}

// 4. process.exit() 를 바로 부르면 위 정리 작업이 중간에 끊깁니다.
//    종료 코드만 정하고 이벤트 루프가 자연히 비기를 기다리는 편이 안전합니다.
process.exitCode = 0;

const memory = process.memoryUsage();
console.log("RSS(MB):", Math.round(memory.rss / 1024 / 1024));
console.log("플랫폼:", process.platform, "Node:", process.version);
