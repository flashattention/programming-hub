---
title: "Node 런타임"
summary: "TypeScript 백엔드는 Node 런타임 위에서 실행됩니다. 내장 모듈(fs·path·events), 스트림과 백프레셔, 프로세스와 시그널, Node의 TypeScript 직접 실행까지 실제 서버 코드를 지탱하는 기반을 다룹니다."
duration: 55
level: 중급
tags: [typescript, node, fs, streams, events, process]
requiresKey: false
objectives:
  - "Node의 이벤트 루프와 libuv 스레드 풀이 파일 I/O·네트워크·CPU 작업을 어떻게 나누는지 설명할 수 있다"
  - "fs/promises와 path로 파일을 안전하게 읽고 원자적으로 교체하며 임시 자원을 정리할 수 있다"
  - "EventEmitter의 구독·해제·에러 이벤트 규칙을 이해하고 누수를 피하는 코드를 작성할 수 있다"
  - "스트림의 highWaterMark와 pipeline으로 백프레셔를 지키는 처리 파이프라인을 만들 수 있다"
  - "SIGTERM을 받아 진행 중인 작업을 정리하는 종료 절차를 설계하고 종료 코드를 올바르게 남길 수 있다"
---

## 왜 필요한가요?

브라우저에서 돌던 TypeScript가 서버로 오면 사용할 수 있는 API가 완전히 달라집니다. `document`도 `localStorage`도 없고, 대신 파일 시스템·네트워크 소켓·프로세스 신호·환경 변수가 있습니다. "타입이 맞으니 실행도 되겠지"라고 생각하면 다음 코드에서 바로 막힙니다.

```ts
import { readFile } from "node:fs";

// 콜백 기반 API 입니다. Promise 가 아닙니다.
const text = readFile("orders.json", "utf8");
console.log(text);   // 파일 내용이 아니라 undefined
```

Node의 내장 모듈은 오래된 콜백 API와 현대적인 Promise API를 함께 제공합니다. 또한 서버는 한 번 시작하면 몇 주씩 떠 있고, 파일 디스크립터·리스너·타이머 같은 자원이 조금씩 쌓입니다. 이번 강의는 문법이 아니라 **런타임의 규칙**을 다룹니다. 파일을 어떻게 안전하게 쓰는지, 왜 스트림에서 백프레셔가 필요한지, 종료 신호를 받았을 때 무엇을 정리해야 하는지가 주제입니다. 이 기반 위에 다음 강의의 HTTP 서버와 데이터베이스가 올라갑니다.

## 핵심 개념 1: Node 런타임의 구조

Node는 V8(JavaScript 엔진)과 libuv(비동기 I/O 라이브러리)를 결합한 런타임입니다. JavaScript 코드는 **단일 스레드**에서 실행되지만, 파일 읽기·DNS 조회·암호화처럼 블로킹되는 작업은 libuv의 스레드 풀(기본 4개)로 넘어갑니다. 네트워크 소켓은 운영체제의 비동기 I/O(epoll, kqueue, IOCP)를 사용합니다.

```mermaid
flowchart LR
    A["JavaScript 콜 스택<br/>단일 스레드"] --> B["이벤트 루프"]
    B --> C["마이크로태스크<br/>Promise·queueMicrotask"]
    B --> D["타이머·I/O 콜백"]
    B --> E["libuv 스레드 풀<br/>fs·crypto·dns"]
    E --> B
    D --> B
```

중요한 결과가 두 가지 있습니다.

첫째, **CPU를 오래 쓰는 동기 코드는 모든 요청을 멈춥니다.** `while` 루프로 1초를 계산하면 그동안 다른 연결의 콜백도 실행되지 않습니다. 이 문제는 06-05 성능과 워커 강의에서 자세히 다룹니다.

둘째, **비동기 함수라고 해서 자동으로 병렬인 것은 아닙니다.** `await`는 콜 스택을 양보할 뿐이고, 실제 동시성은 I/O가 얼마나 겹치느냐에 달려 있습니다.

브라우저와 Node의 차이를 정리하면 다음과 같습니다.

| 영역 | 브라우저 | Node |
|---|---|---|
| 전역 객체 | `window`, `document` | `globalThis`, `process` |
| 파일 | File API(사용자 선택) | `node:fs`, `node:fs/promises` |
| 네트워크 | `fetch`(CORS 제약) | `fetch`, `node:http`, 소켓 |
| 모듈 해석 | 번들러 | ESM·`node_modules` |
| 수명 | 탭이 닫히면 종료 | 시그널·크래시 전까지 계속 실행 |
| 타이머 | 탭 스로틀링 | 이벤트 루프가 바쁘면 지연 |

Node 22는 `fetch`·`Response`·`AbortController`·`URL` 같은 웹 표준 API를 전역으로 제공합니다. 그래서 브라우저와 서버가 같은 코드를 공유할 수 있는 범위가 넓어졌지만, 파일·프로세스·시그널은 여전히 Node 전용입니다.

## 핵심 개념 2: fs와 path

파일 작업은 `node:fs/promises`를 사용합니다. 콜백 API보다 읽기 쉽고, `async/await`와 자연스럽게 결합됩니다.

```ts
import { readFile, writeFile } from "node:fs/promises";
import * as path from "node:path";

const configPath = path.join(process.cwd(), "config", "app.json");
const raw = await readFile(configPath, "utf8");
const config = JSON.parse(raw) as { port: number };
```

`readFile`에 인코딩을 넘기지 않으면 `Buffer`가 반환됩니다. JSON·텍스트라면 `"utf8"`을 명시하세요. 바이너리라면 Buffer를 그대로 다루는 편이 맞습니다.

경로는 문자열 연결 대신 `path` 모듈을 씁니다. Windows의 구분자, 중복 슬래시, `..` 해석을 직접 처리하지 않아도 됩니다.

```ts
path.join("orders", "2026", "12.jsonl");   // orders/2026/12.jsonl
path.resolve("data", "orders.json");        // /현재/작업/디렉터리/data/orders.json
path.parse("/srv/app/orders.jsonl");        // { dir, base, ext, name }
```

`join`은 상대 경로를 이어 붙이고, `resolve`는 절대 경로로 만듭니다. 사용자 입력으로 경로를 만들 때는 `path.resolve` 결과가 허용된 디렉터리 안에 있는지 반드시 확인해야 합니다. `../../etc/passwd` 같은 경로 탈출(path traversal)을 막지 않으면 보안 사고가 됩니다.

```ts
function safeJoin(root: string, untrusted: string): string {
  const target = path.resolve(root, untrusted);
  const relative = path.relative(root, target);
  if (relative.startsWith("..") || path.isAbsolute(relative)) {
    throw new Error("허용된 디렉터리 밖의 경로입니다");
  }
  return target;
}
```

### 원자적 쓰기

설정 파일이나 캐시를 갱신할 때 `writeFile`로 직접 덮어쓰면, 쓰는 도중 프로세스가 죽었을 때 **반쯤 쓰인 파일**이 남습니다. 읽는 쪽은 JSON 파싱 오류를 겪습니다. 그래서 같은 디렉터리에 임시 파일을 쓰고 `rename`으로 교체합니다.

```ts
import { rename, rm, writeFile } from "node:fs/promises";

async function writeJsonAtomic(filePath: string, value: unknown): Promise<void> {
  const tempPath = `${filePath}.${process.pid}.tmp`;
  try {
    await writeFile(tempPath, JSON.stringify(value, null, 2), "utf8");
    await rename(tempPath, filePath);   // 같은 파일 시스템이면 원자적
  } catch (error) {
    await rm(tempPath, { force: true });
    throw error;
  }
}
```

`rename`은 같은 파일 시스템 안에서 원자적입니다. 임시 파일을 `/tmp`에 만들고 다른 볼륨으로 옮기면 원자성이 깨질 수 있으므로 **대상과 같은 디렉터리**에 만들어야 합니다. 실패 시 임시 파일을 지우는 `catch`도 잊지 마세요.

### 임시 디렉터리와 정리

테스트나 일회성 작업은 `mkdtemp`로 고유한 디렉터리를 만들고 `rm`으로 정리합니다.

```ts
import { mkdtemp, rm } from "node:fs/promises";
import { tmpdir } from "node:os";

const dir = await mkdtemp(path.join(tmpdir(), "hub-"));
try {
  await doWork(dir);
} finally {
  await rm(dir, { recursive: true, force: true });
}
```

`finally`를 쓰면 작업이 실패해도 임시 파일이 남지 않습니다. 서버 프로세스가 오래 살수록 이런 정리가 중요해집니다.

## 핵심 개념 3: EventEmitter

Node의 많은 내장 객체가 `EventEmitter`를 상속합니다. HTTP 서버의 `request`, 스트림의 `data`·`end`, 프로세스의 `SIGTERM`이 모두 이벤트입니다.

```ts
import { EventEmitter } from "node:events";

const bus = new EventEmitter();
const onPaid = (payload: { orderId: string; amount: number }) => {
  console.log("결제", payload.orderId);
};

bus.on("order.paid", onPaid);
bus.emit("order.paid", { orderId: "A-1001", amount: 36000 });
bus.off("order.paid", onPaid);
```

타입을 붙이려면 이벤트 이름과 payload를 매핑하는 인터페이스를 두고 얇은 래퍼를 만드는 편이 안전합니다. `EventEmitter` 자체는 이벤트 이름이 `string | symbol`이라 오타를 컴파일러가 잡지 못합니다.

```ts
type Events = {
  "order.paid": { orderId: string; amount: number };
  "order.shipped": { orderId: string; carrier: string };
};

class TypedBus {
  private emitter = new EventEmitter();
  on<K extends keyof Events>(event: K, fn: (payload: Events[K]) => void): () => void {
    this.emitter.on(event, fn);
    return () => this.emitter.off(event, fn);
  }
  emit<K extends keyof Events>(event: K, payload: Events[K]): boolean {
    return this.emitter.emit(event, payload);
  }
}
```

구독 해제 함수를 반환하는 패턴은 React의 `useEffect` 정리, 서버의 요청 단위 리스너에서 유용합니다. `once`는 첫 이벤트 후 자동으로 해제됩니다.

```ts
import { once } from "node:events";
const [payload] = await once(bus, "order.paid");
```

주의할 점이 세 가지 있습니다.

- **`error` 이벤트는 특별합니다.** 리스너가 없으면 `EventEmitter`가 예외를 던지고 프로세스가 죽습니다. 오류를 이벤트로 전달하는 API라면 반드시 `error` 리스너를 등록하세요.
- **리스너는 참조를 붙잡습니다.** 요청마다 `bus.on(...)`을 등록하고 해제하지 않으면 리스너 배열이 무한히 자라고, 클로저가 참조하는 객체도 GC되지 않습니다. `emitter.listenerCount()`와 `setMaxListeners()`로 관찰하세요.
- **동기 실행입니다.** `emit`은 리스너를 즉시 호출합니다. 리스너 안에서 던진 예외는 `emit` 호출자에게 전파됩니다. 무거운 작업은 큐로 넘기세요.

## 핵심 개념 4: 스트림과 백프레셔

파일 전체를 `readFile`로 읽으면 파일 크기만큼 메모리를 씁니다. 10GB 로그를 읽으면 프로세스가 죽습니다. 스트림은 데이터를 **작은 chunk 단위**로 흘려보내 메모리 사용을 일정하게 유지합니다.

문제는 생산자와 소비자의 속도가 다르다는 것입니다. 생산자가 초당 1,000개를 만들고 소비자가 100개를 처리하면, 중간 버퍼가 무한히 커집니다. 이를 막는 장치가 **백프레셔(backpressure)** 입니다.

```mermaid
flowchart LR
    A["Readable<br/>생산자"] -->|"push"| B["내부 버퍼<br/>highWaterMark"]
    B -->|"read"| C["Writable<br/>소비자"]
    C -->|"write() false"| D["생산자 일시 정지"]
    D -->|"drain"| A
```

`Writable.write()`는 버퍼가 `highWaterMark`를 넘으면 `false`를 돌려줍니다. 이때 생산자는 쓰기를 멈추고 `drain` 이벤트를 기다려야 합니다. `pipeline`은 이 과정을 자동으로 처리합니다.

```ts
import { createReadStream, createWriteStream } from "node:fs";
import { createGzip } from "node:zlib";
import { pipeline } from "node:stream/promises";

await pipeline(
  createReadStream("orders.jsonl"),
  createGzip(),
  createWriteStream("orders.jsonl.gz"),
);
```

`pipeline`은 어느 단계에서 오류가 나도 나머지 스트림을 정리하고 Promise를 reject합니다. `pipe()`를 직접 연결하면 오류 전파와 정리를 직접 해야 하므로, 특별한 이유가 없다면 `pipeline`을 쓰세요.

Object mode에서는 JSON 객체를 그대로 흘려보낼 수 있습니다.

```ts
import { Readable, Transform, Writable } from "node:stream";
import { pipeline } from "node:stream/promises";

const parse = new Transform({
  objectMode: true,
  transform(line: string, _enc, callback) {
    try {
      callback(null, JSON.parse(line));
    } catch (error) {
      callback(error as Error);
    }
  },
});
```

`highWaterMark`는 처리량과 지연의 균형입니다. 너무 작으면 시스템 콜이 잦아지고, 너무 크면 메모리와 지연이 늘어납니다. 기본값(바이너리 16KB, object mode 16개)에서 시작해 측정으로 조정하세요.

`for await (const chunk of stream)`은 async iteration으로 스트림을 읽습니다. 루프 본문이 느리면 다음 chunk를 당겨오지 않으므로 자연스럽게 백프레셔가 걸립니다.

```ts
for await (const chunk of createReadStream("access.log")) {
  await indexLine(String(chunk));   // 처리하는 동안 읽기를 멈춤
}
```

한 가지 함정은 `data` 이벤트와 async iteration을 **섞지 않는 것**입니다. `data`를 붙이는 순간 flowing mode로 바뀌어 소비 속도를 제어하기 어려워집니다.

## 핵심 개념 5: 프로세스, 시그널, 정상 종료

서버는 `SIGTERM`을 받으면 새 연결을 받지 않고, 진행 중인 요청을 마무리한 뒤 종료해야 합니다. 이 절차를 graceful shutdown이라고 합니다.

```ts
let shuttingDown = false;

async function shutdown(signal: string): Promise<void> {
  if (shuttingDown) return;
  shuttingDown = true;
  console.log(`${signal} 수신`);
  await server.close();        // 새 연결 중단, 기존 연결 완료 대기
  await db.end();
  process.exitCode = 0;
}

process.once("SIGTERM", () => void shutdown("SIGTERM"));
process.once("SIGINT", () => void shutdown("SIGINT"));
```

핵심은 `process.exit()`를 바로 부르지 않는 것입니다. `exit`는 대기 중인 비동기 정리 작업을 중간에 끊습니다. 종료 코드만 설정하고 이벤트 루프가 비기를 기다리면, 열린 핸들이 모두 닫힌 뒤 자연스럽게 종료됩니다.

정리 작업에는 다음이 포함됩니다.

| 자원 | 정리 방법 |
|---|---|
| HTTP 서버 | `server.close()` 또는 `closeAllConnections()` |
| DB 연결 | 풀의 `end()`·`destroy()` |
| 타이머 | `clearInterval`·`AbortController.abort()` |
| 파일 핸들 | 스트림 종료·`filehandle.close()` |
| 메시지 큐 | consumer 취소 후 채널 닫기 |

강제 종료가 필요한 경우를 대비해 타임아웃을 둡니다.

```ts
const forceExit = setTimeout(() => {
  console.error("정리 시간 초과 — 강제 종료");
  process.exit(1);
}, 10_000);
forceExit.unref();   // 타이머가 프로세스를 붙잡지 않게
```

`unref()`는 해당 핸들이 이벤트 루프를 유지하지 않게 합니다. 정리 작업이 먼저 끝나면 타이머가 남아 있어도 프로세스가 종료됩니다.

환경 변수와 인자는 `process.env`, `process.argv`로 읽습니다. 값은 항상 문자열이거나 `undefined`이므로 숫자 변환과 검증이 필요합니다. 이 검증은 05-02 런타임 검증에서 zod로 다뤘습니다.

## 핵심 개념 6: Node의 TypeScript 직접 실행

Node 22.18 이후에는 TypeScript의 **타입 지우기(type stripping)** 가 기본으로 켜져 있어, 별도 빌드 없이 `.ts` 파일을 실행할 수 있습니다. Node는 타입만 제거하고 코드는 그대로 실행합니다.

```bash
node src/server.ts
```

다만 Node의 타입 지우기는 **문법만 지울 수 있는 TypeScript**로 제한됩니다. `enum`, `namespace`, 생성자 매개변수 프로퍼티(`constructor(private x: number)`), 레거시 데코레이터는 런타임 코드를 만들어 내므로 그대로는 실행되지 않습니다. `import type`과 `export type`을 명시하고, `tsconfig`의 `erasableSyntaxOnly`를 켜면 이런 문법을 컴파일 단계에서 막을 수 있습니다.

개발 중에는 `tsx`가 여전히 편리합니다. 타입 검사 없이 TS를 즉시 실행하고, `--watch`로 재시작합니다.

```bash
tsx watch src/server.ts
```

역할을 분리하는 것이 좋습니다.

| 단계 | 도구 | 하는 일 |
|---|---|---|
| 개발 실행 | `tsx watch` | 빠른 재시작, 타입 검사 생략 |
| 타입 검사 | `tsc --noEmit` | strict 검사, CI 필수 |
| 프로덕션 실행 | `node dist/server.js` 또는 `node src/server.ts` | 빌드 결과 또는 타입 지우기 |

타입 검사를 실행과 분리하면, 타입 오류가 있어도 서버가 뜨는 상황을 막을 수 있습니다. CI에서 `tsc --noEmit`을 반드시 돌리세요.

## 실무에서는

**로그는 stdout으로, 구조화해서.** 컨테이너 환경에서는 파일에 직접 쓰기보다 JSON 한 줄 로그를 stdout으로 보내고 수집기가 처리합니다. 요청 ID, 사용자 ID, 지연 시간을 필드로 넣으면 추적이 쉬워집니다.

**파일 업로드는 스트림으로.** `request` 본문을 메모리에 모은 뒤 저장하면 큰 파일에서 OOM이 납니다. 스트림을 임시 파일로 흘리고, 크기 제한과 MIME 검사를 함께 두세요.

**파일 디스크립터 누수 확인.** `lsof -p <pid>`로 열린 파일 수를 봅니다. 스트림을 만들고 소비하지 않거나, `createReadStream` 오류 후 정리하지 않으면 FD가 쌓여 결국 `EMFILE`이 납니다.

**리스너 누수 확인.** `process.on("warning")`에서 `MaxListenersExceededWarning`을 로그로 남기고, 요청 단위 리스너는 `AbortSignal`로 정리합니다.

**타임아웃은 모든 외부 호출에.** 파일·DB·HTTP 어디에도 영원히 기다리는 호출을 남기지 마세요. `AbortSignal.timeout(ms)`를 전달하면 취소와 정리가 한 번에 됩니다.

**개발 환경과 프로덕션의 차이.** `NODE_ENV=production`에서 개발용 상세 오류·소스맵 노출을 끄고, `--enable-source-maps`는 필요할 때만 켭니다.

▶ 오른쪽 IDE의 `examples/01_fs_path.ts` 를 실행해 보세요. 임시 디렉터리에 JSONL을 쓰고, 경로를 분해하고, 원자적으로 교체한 뒤 정리하는 흐름을 볼 수 있습니다. 이어서 `examples/02_events_streams.ts` 에서 타입 있는 EventEmitter와 200개 행을 처리하는 스트림 백프레셔를, `examples/03_process_signals.ts` 에서 SIGTERM 정리 절차를 확인하세요.

## 정리

- Node는 단일 스레드 JavaScript와 libuv 스레드 풀을 결합하며, 동기 CPU 작업은 모든 요청을 막습니다.
- 파일은 `fs/promises`로 다루고, 경로는 `path`로 결합하며, 사용자 입력 경로는 루트 밖으로 나가지 않는지 검사합니다.
- 설정·캐시 파일은 임시 파일 + `rename`으로 원자적으로 교체하고 실패 시 임시 파일을 지웁니다.
- `EventEmitter`는 동기 실행이며, `error` 리스너가 없으면 예외가 납니다. 요청 단위 리스너는 반드시 해제합니다.
- 스트림은 메모리를 일정하게 유지하고, `pipeline`과 `highWaterMark`가 백프레셔를 처리합니다.
- `SIGTERM`을 받으면 새 작업을 막고 자원을 정리한 뒤 `process.exitCode`만 설정합니다.
- Node는 타입 지우기로 TS를 직접 실행할 수 있지만, 지울 수 없는 문법은 피하고 타입 검사는 CI에서 따로 수행합니다.

실습 과제(`exercise.ts`)에서는 JSONL 주문 로그를 readline 스트림으로 읽고, 이벤트를 집계하고, 임시 파일 + rename으로 원자적으로 쓰고, `once`로 첫 결제 이벤트를 기다립니다. 채점은 빈 줄 처리, 줄 번호가 포함된 파싱 오류, 집계 값, 임시 파일 잔존 여부를 확인합니다.

## 다음 강의 예고

런타임 기반을 갖췄으니 이제 네트워크 너머로 노출할 차례입니다. [HTTP 서버](/courses/typescript/06-node-backend/02-http-server)에서는 Hono와 Fastify로 라우팅·미들웨어·요청 검증·에러 응답을 구성합니다. 서버를 띄우지 않고도 `app.request()`와 `inject()`로 테스트하는 방법도 함께 다룹니다.

## 더 읽을거리

- [Node.js — File system](https://nodejs.org/api/fs.html)
- [Node.js — Stream](https://nodejs.org/api/stream.html)
- [Node.js — Events](https://nodejs.org/api/events.html)
- [Node.js — Process](https://nodejs.org/api/process.html)
- [Node.js — Type stripping](https://nodejs.org/api/typescript.html)
- [Node.js — Don't block the event loop](https://nodejs.org/en/learn/asynchronous-work/dont-block-the-event-loop)
