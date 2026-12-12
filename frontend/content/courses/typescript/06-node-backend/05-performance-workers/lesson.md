---
title: "성능과 워커"
summary: "이벤트 루프를 막는 코드를 찾아 측정하고, worker_threads로 CPU 작업을 분리합니다. 프로파일링, 워커 풀과 데이터 전송 비용, 메모리 누수 진단까지 Node 성능의 실전 도구를 다룹니다."
duration: 60
level: 고급
tags: [typescript, node, performance, worker-threads, profiling, memory]
requiresKey: false
objectives:
  - "이벤트 루프 지연이 발생하는 코드를 식별하고 지연 시간을 측정할 수 있다"
  - "worker_threads로 CPU-bound 작업을 분리하고 메인 스레드의 응답성을 유지할 수 있다"
  - "워커 풀에서 데이터 전송 비용과 동시성 제한을 고려해 구조를 설계할 수 있다"
  - "프로파일링과 힙 스냅샷으로 CPU 병목과 메모리 누수의 원인을 좁힐 수 있다"
  - "캐시·스트리밍·페이지네이션으로 지연과 처리량을 함께 개선하는 판단을 할 수 있다"
---

## 왜 필요한가요?

Node 서버가 느려지는 원인은 대부분 두 가지입니다. **이벤트 루프가 막혀서** 응답이 늦거나, **메모리가 계속 늘어서** 결국 프로세스가 죽는 경우입니다. 둘 다 코드 한 줄에서 시작하지만, 증상은 "가끔 느려요" 또는 "새벽에 한 번씩 재시작해요"처럼 모호하게 나타납니다.

```ts
app.get("/report", (c) => {
  const rows = loadAllOrders();          // 100만 행을 동기로 읽음
  const summary = rows.map(expensive);   // CPU 2초
  return c.json(summary);
});
```

이 핸들러가 실행되는 동안 다른 요청은 대기합니다. p99 지연이 치솟고, 헬스체크가 실패해 오케스트레이터가 프로세스를 재시작합니다. 재시작하면 캐시가 비고, 다시 트래픽이 몰려 같은 일이 반복됩니다.

이번 강의는 최적화 요령을 나열하지 않습니다. **측정 → 원인 분리 → 이동 또는 축소 → 재측정**의 순서를 익히는 것이 목표입니다. CPU 작업은 워커로 옮기고, 메모리는 참조 그래프를 보고, I/O는 스트리밍과 페이지네이션으로 나눕니다.

## 핵심 개념 1: 지연과 처리량

성능 지표는 두 축입니다.

- **지연(latency)**: 요청 하나가 끝나기까지 걸리는 시간. p50·p95·p99로 봅니다.
- **처리량(throughput)**: 초당 처리하는 요청 수.
- **포화(saturation)**: CPU·메모리·커넥션 풀·이벤트 루프 지연처럼 여유가 얼마나 남았는지.

평균만 보면 위험합니다. 요청 100개 중 99개가 10ms이고 1개가 2초라면 평균은 30ms지만, 사용자는 2초를 기다립니다. **p99와 이벤트 루프 지연**을 함께 보세요.

```mermaid
flowchart LR
    A["요청 도착"] --> B["이벤트 루프 큐"]
    B --> C{"동기 CPU 작업?"}
    C -->|"예"| D["모든 요청 대기<br/>p99 상승"]
    C -->|"아니오"| E["I/O 대기 동안<br/>다른 요청 처리"]
    D --> F["워커·청크·캐시로 분리"]
    F --> G["지연 재측정"]
```

Node의 이벤트 루프는 단일 스레드입니다. `await`는 콜 스택을 양보하지만, 동기 루프·큰 `JSON.parse`·정규식 폭주·동기 암호화는 양보하지 않습니다. 100ms 이상 걸리는 동기 작업은 서비스 지연에 직접 영향을 줍니다.

## 핵심 개념 2: 이벤트 루프 지연 측정

가장 간단한 측정은 타이머 지연입니다. 10ms 타이머를 걸고 동기 작업을 실행하면, 타이머가 얼마나 늦게 실행되는지로 블로킹을 알 수 있습니다.

```ts
const started = performance.now();
const timerDone = delay(10).then(() => performance.now());

let sum = 0;
for (let i = 0; i < 30_000_000; i += 1) sum += i % 7;
await timerDone;

console.log("지연:", Math.round(performance.now() - started), "ms");
```

운영에서는 `perf_hooks.monitorEventLoopDelay()`로 히스토그램을 수집합니다.

```ts
import { monitorEventLoopDelay } from "node:perf_hooks";

const histogram = monitorEventLoopDelay({ resolution: 20 });
histogram.enable();

setInterval(() => {
  console.log("p99 이벤트 루프 지연(ms):", (histogram.percentile(99) / 1e6).toFixed(1));
}, 10_000).unref();
```

값이 수백 ms로 튀면 동기 작업을 찾아야 합니다. 로그·APM에 함께 남기면 배포 후 변화도 볼 수 있습니다.

### 양보하기

긴 작업을 chunk로 나누고 사이에 `setImmediate`로 양보하면 다른 요청이 처리될 틈이 생깁니다.

```ts
async function processInChunks(total: number, chunkSize: number): Promise<void> {
  for (let start = 0; start < total; start += chunkSize) {
    const end = Math.min(start + chunkSize, total);
    for (let i = start; i < end; i += 1) doWork(i);
    await new Promise<void>((resolve) => setImmediate(resolve));
  }
}
```

chunk 크기는 "한 chunk가 10~50ms 안에 끝나는가"를 기준으로 잡습니다. 너무 작으면 양보 오버헤드가 커집니다.

`queueMicrotask`와 Promise는 타이머보다 먼저 실행되지만, **이벤트 루프를 양보하지 않습니다.** 마이크로태스크 큐가 비워질 때까지 다음 매크로태스크로 넘어가지 않으므로, 재귀 Promise로 작업을 쪼개면 오히려 기아 상태가 될 수 있습니다.

## 핵심 개념 3: worker_threads

CPU-bound 작업은 워커 스레드로 옮깁니다. 워커는 별도의 V8 isolate와 이벤트 루프를 가지므로 메인 스레드를 막지 않습니다.

```ts
import { Worker } from "node:worker_threads";

const worker = new Worker(new URL("./hash-worker.js", import.meta.url), {
  workerData: { filePath: "/data/orders.csv" },
});

worker.on("message", (result) => { /* ... */ });
worker.on("error", (error) => { /* ... */ });
worker.on("exit", (code) => { /* ... */ });
```

워커 안에서는 `parentPort`로 메시지를 주고받습니다.

```js
// hash-worker.js
import { parentPort, workerData } from "node:worker_threads";
import { createHash } from "node:crypto";
import { createReadStream } from "node:fs";

const hash = createHash("sha256");
for await (const chunk of createReadStream(workerData.filePath)) hash.update(chunk);
parentPort.postMessage({ digest: hash.digest("hex") });
```

메시지는 **구조적 복제(structured clone)** 로 복사됩니다. 큰 객체를 주고받으면 복사 비용과 메모리가 두 배가 됩니다. `ArrayBuffer`는 `transferList`로 소유권을 넘겨 복사를 피할 수 있습니다.

```ts
worker.postMessage({ buffer }, [buffer]);
// 이 시점부터 메인 스레드의 buffer 는 비어 있습니다(detached).
```

여러 워커가 같은 메모리를 읽고 써야 하면 `SharedArrayBuffer`와 `Atomics`를 씁니다. 다만 동기화 버그가 생기기 쉬우므로, 특수한 경우가 아니면 메시지 전달이 안전합니다.

### 워커 풀

요청마다 워커를 만들면 스레드 생성 비용이 큽니다. 워커를 미리 만들고 작업 큐로 재사용합니다.

```mermaid
flowchart LR
    A["작업 큐"] --> B["워커 1"]
    A --> C["워커 2"]
    A --> D["워커 3"]
    B --> E["결과 큐"]
    C --> E
    D --> E
    E --> F["요청에 응답"]
```

풀 크기는 보통 CPU 코어 수 이하로 둡니다. CPU-bound 작업은 코어를 모두 쓰므로, 코어 수를 넘기면 컨텍스트 스위칭만 늘어납니다. I/O가 섞인 작업이라면 조금 더 둘 수 있습니다.

```ts
const pool = new WorkerPool(size, workerScript);
const result = await pool.run({ orderId: "A-1001" });
```

`piscina` 같은 라이브러리가 풀·큐·취소·전송을 제공합니다. 직접 만든다면 다음을 꼭 넣으세요.

- 작업 큐와 동시 실행 수 제한
- 워커 오류 시 해당 작업 reject, 워커 교체
- 타임아웃과 취소
- 종료 시 모든 워커 `terminate()`

### 워커 취소와 타임아웃

워커에 맡긴 작업도 사용자가 페이지를 떠나면 의미가 없어질 수 있습니다. `AbortSignal`을 함께 받아 취소를 전파합니다.

```ts
async function runWithTimeout<T>(task: Promise<T>, ms: number): Promise<T> {
  const timeout = new Promise<never>((_, reject) => {
    const timer = setTimeout(() => reject(new Error("작업 시간 초과")), ms);
    task.finally(() => clearTimeout(timer));
  });
  return Promise.race([task, timeout]);
}
```

타임아웃이 나면 워커를 `terminate()`해 CPU를 계속 점유하지 않게 해야 합니다. 워커 풀이라면 해당 워커를 풀에서 제거하고 새 워커로 교체합니다. 그렇지 않으면 느린 작업이 풀의 슬롯을 영구히 차지합니다.

## 핵심 개념 4: 프로파일링

어디가 느린지 모르면 최적화는 추측입니다. Node는 내장 프로파일러를 제공합니다.

```bash
node --cpu-prof --cpu-prof-dir=./profiles dist/server.js
```

생성된 `.cpuprofile`은 Chrome DevTools의 Performance 패널에서 열 수 있습니다.플레임 그래프(flame graph)에서 넓은 막대가 시간을 많이 쓴 함수입니다.

```bash
node --prof dist/server.js
node --prof-process isolate-*.log > profile.txt
```

`--prof`는 V8 로그를 만들고, `--prof-process`가 사람이 읽을 수 있는 요약을 만듭니다. 어떤 함수가 self time을 많이 쓰는지 확인하세요.

| 도구 | 보는 것 | 사용 시점 |
|---|---|---|
| `--cpu-prof` | CPU 샘플·호출 스택 | 로컬 재현 |
| `--prof` | V8 틱·최적화 정보 | 함수 단위 분석 |
| `perf_hooks` | 이벤트 루프 지연, GC | 운영 지표 |
| `process.memoryUsage()` | 힙·RSS 추세 | 누수 의심 |
| 힙 스냅샷 | 객체 참조 그래프 | 메모리 증가 |
| `clinic`·`0x` | 시각화 | 복잡한 흐름 |

프로파일링은 **재현 가능한 부하**에서 해야 합니다. 로컬에서 `autocannon`·`k6`로 요청을 보내며 측정하세요. 실제 트래픽과 다른 분포로 측정하면 엉뚱한 곳을 최적화합니다.

## 핵심 개념 5: 메모리 누수

Node의 GC는 도달 가능한 객체를 회수합니다. 누수는 대부분 **의도치 않은 참조**가 남아 있는 것입니다.

| 원인 | 예 | 해결 |
|---|---|---|
| 전역 캐시 | `Map`에 키를 무제한 추가 | LRU·TTL·크기 제한 |
| 리스너 | 요청마다 `on` 등록 | 해제 함수·`AbortSignal` |
| 타이머 | `setInterval` 정리 누락 | `clearInterval`, `unref` |
| 클로저 | 큰 객체를 붙잡는 콜백 | 필요한 값만 캡처 |
| 큐 | 소비자보다 빠른 생산 | 백프레셔·상한 |
| 심볼/모듈 | 동적 모듈 캐시 | 캐시 정책 |

`process.memoryUsage().heapUsed`는 참고 지표입니다. GC 타이밍에 따라 출렁이므로, **여러 번 측정한 추세**를 보세요.

힙 스냅샷은 두 시점을 비교해 새로 남은 객체를 찾습니다.

```bash
node --inspect dist/server.js
# Chrome DevTools → Memory → Take heap snapshot → 비교
```

또는 코드에서 `v8.writeHeapSnapshot()`을 호출합니다. 스냅샷은 프로세스를 잠시 멈추므로 운영에서 남용하지 마세요.

```ts
import { writeHeapSnapshot } from "node:v8";
writeHeapSnapshot("/tmp/heap.heapsnapshot");
```

스냅샷 비교에서 **Retained Size**가 큰 객체와 그를 참조하는 경로(Retainers)를 봅니다. "왜 이 객체가 살아 있는가"를 추적하면 범인을 찾을 수 있습니다.

가짜 누수도 있습니다. 캐시가 워밍업되며 늘어나는 것은 정상입니다. 상한이 있는지, 일정 시간 후 안정되는지 확인하세요.

## 핵심 개념 6: 지연을 줄이는 다른 방법

워커가 만능은 아닙니다. 데이터 전송 비용이 크거나 작업이 짧으면 메인 스레드에서 처리하는 편이 낫습니다.

**캐시.** 같은 계산을 반복한다면 결과를 저장합니다. 키 설계, TTL, 무효화가 핵심입니다. 캐시 히트율이 낮으면 메모리만 씁니다.

**스트리밍.** 큰 응답을 한 번에 만들지 않고 chunk로 보냅니다. 첫 바이트까지의 시간(TTFB)이 줄고 메모리 사용이 일정해집니다.

```ts
return c.body(
  new ReadableStream({
    start(controller) {
      for (const row of rows) controller.enqueue(JSON.stringify(row) + "\n");
      controller.close();
    },
  }),
  200,
  { "content-type": "application/x-ndjson" },
);
```

**페이지네이션.** `LIMIT/OFFSET` 대신 키셋 페이지네이션으로 앞부분을 건너뛰지 않습니다.

**압축·직렬화.** JSON이 큰 응답은 gzip/brotli로 줄입니다. 다만 CPU를 쓰므로 작은 응답에는 역효과입니다.

**DB 쿼리.** 인덱스·조인·집계를 DB로 내리고, N+1을 제거합니다. 애플리케이션 최적화보다 쿼리 하나가 더 큰 차이를 만듭니다.

**동시성 제한.** 외부 API·DB 커넥션을 무제한으로 동시에 호출하면 지연이 폭발합니다. 세마포어로 상한을 둡니다.

```ts
async function mapLimit<T, R>(items: T[], limit: number, fn: (item: T) => Promise<R>): Promise<R[]> {
  const results = new Array<R>(items.length);
  let next = 0;
  const workers = Array.from({ length: Math.min(limit, items.length) }, async () => {
    while (next < items.length) {
      const index = next++;
      results[index] = await fn(items[index] as T);
    }
  });
  await Promise.all(workers);
  return results;
}
```

## 실무에서는

**최적화 전에 목표를 정한다.** "p99 300ms 이하"처럼 측정 가능한 목표를 세우고, 달성하지 못하면 범위를 좁힙니다.

**부하 테스트는 실제 시나리오로.** 로그인 → 목록 → 상세 → 주문처럼 사용자 흐름을 재현합니다. 단일 엔드포인트만 때리면 캐시 효과를 과대평가합니다.

**워커는 CPU-bound에만.** 네트워크 I/O는 이미 비동기입니다. 워커로 옮기면 복사 비용만 늘어납니다.

**풀 크기와 메모리.** 워커마다 V8 isolate가 생겨 수십 MB를 씁니다. 컨테이너 메모리 제한을 계산에 넣으세요.

**GC와 지연.** 큰 힙은 GC pause를 키웁니다. `--max-old-space-size`를 컨테이너 한도에 맞추고, 과도한 객체 생성을 줄입니다.

**배포 후 관찰.** CPU·힙·이벤트 루프 지연·p99를 대시보드에 두고, 배포 전후를 비교합니다. 최적화는 배포 후 검증까지가 한 세트입니다.

**롤백 계획.** 성능 변경은 예상치 못한 동작 차이를 만들 수 있습니다. 기능 플래그와 롤백 경로를 준비하세요.

▶ 오른쪽 IDE의 `examples/01_event_loop.ts` 를 실행해 보세요. 동기 루프가 타이머를 얼마나 지연시키는지, chunk 처리와 `setImmediate` 양보가 어떤 차이를 만드는지 확인합니다. 이어서 `examples/02_worker.ts` 에서 워커 실행·오류 처리·재사용을, `examples/03_memory_leaks.ts` 에서 리스너 누수와 LRU 캐시 상한을 확인하세요.

## 정리

- 성능은 지연·처리량·포화를 함께 봐야 하며, 평균보다 p99와 이벤트 루프 지연이 중요합니다.
- 동기 CPU 작업은 이벤트 루프를 막으므로 chunk 양보 또는 워커로 분리합니다.
- `worker_threads`는 별도 isolate에서 실행되며, 메시지는 구조적 복제되므로 전송 비용을 고려합니다.
- 워커 풀은 생성 비용을 줄이고 동시성을 제한하며, 오류·타임아웃·종료 처리가 필요합니다.
- `--cpu-prof`·`--prof`·`perf_hooks`로 병목을 측정하고, 힙 스냅샷으로 참조 경로를 추적합니다.
- 누수는 전역 캐시·리스너·타이머·클로저·무제한 큐에서 주로 발생합니다.
- 캐시·스트리밍·페이지네이션·쿼리 개선·동시성 제한이 워커보다 나은 경우도 많습니다.

실습 과제(`exercise.ts`)에서는 `runInWorker`와 `mapInPool`을 구현합니다. 워커 결과·오류 전파, 입력 순서 보존, `limit` 준수, 종료 후 활성 카운터 0을 채점합니다.

## 다음 강의 예고

백엔드의 기반을 모두 다뤘습니다. 이제 무대를 브라우저로 돌립니다. [브라우저와 DOM](/courses/typescript/07-frontend/01-browser-dom)에서는 렌더링 파이프라인, 이벤트 전파, `fetch`와 웹 표준 API의 타입을 다루고, DOM을 직접 조작하지 않아도 되는 설계를 살펴봅니다.

## 더 읽을거리

- [Node.js — Worker threads](https://nodejs.org/api/worker_threads.html)
- [Node.js — Performance measurement APIs](https://nodejs.org/api/perf_hooks.html)
- [Node.js — Don't block the event loop](https://nodejs.org/en/learn/asynchronous-work/dont-block-the-event-loop)
- [V8 — Memory management](https://v8.dev/blog/memory)
- [Chrome DevTools — Performance](https://developer.chrome.com/docs/devtools/performance)
- [piscina](https://github.com/piscinajs/piscina)
