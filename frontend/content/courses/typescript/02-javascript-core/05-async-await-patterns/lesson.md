---
title: "async/await와 동시성 패턴: 실패·순서·취소를 다루기"
summary: "async/await의 에러 처리, Promise.all·allSettled·race·any의 차이, 동시성 제한(mapLimit), AbortController로 취소를 전파하는 법, 타임아웃과 재시도를 결정적으로 테스트하는 패턴을 배웁니다. 이벤트 루프를 막지 않는 비동기 코드 설계를 다룹니다."
duration: 60
level: 중급
tags: [typescript, async, await, promise, allsettled, concurrency, abortcontroller, timeout]
requiresKey: false
objectives:
  - async/await에서 try/catch와 Promise 에러 전파를 설명할 수 있다
  - Promise.all·allSettled·race·any의 동작 차이를 상황에 맞게 고를 수 있다
  - 동시성 제한(mapLimit)을 구현해 순서와 자원 사용을 제어할 수 있다
  - AbortController로 취소를 전파하고 타임아웃을 구현할 수 있다
  - 시간 의존 없이 비동기 실패·취소를 테스트할 수 있다
---

## 왜 필요한가요?

`async/await`는 비동기 코드를 동기 코드처럼 읽히게 하지만, 실패·순서·취소를 자동으로 해결하지는 않습니다. `Promise.all`은 하나가 실패하면 전체가 거부되고, `forEach` 안의 async 함수는 끝날 때까지 기다리지 않습니다. 수백 개 요청을 한꺼번에 보내면 상대 API와 우리 소켓이 버티지 못합니다.

실무에서는 "모두 성공해야 하는가", "일부 실패를 허용하는가", "먼저 끝난 것만 쓰는가", "취소할 수 있는가"를 먼저 정해야 합니다. 이 강의는 그 결정을 코드로 옮기는 패턴을 다룹니다.

## 핵심 개념 1: async/await와 에러

```ts
async function loadOrder(id: string): Promise<{ id: string }> {
  if (!id) throw new Error("id가 없습니다");
  return { id };
}

async function main(): Promise<void> {
  try {
    const order = await loadOrder("HB-1");
    console.log(order.id);
  } catch (error) {
    console.error("실패:", error instanceof Error ? error.message : error);
  }
}
```

- `async` 함수는 항상 Promise를 반환합니다.
- `throw`는 거부된 Promise로 바뀝니다.
- `await`는 거부 시 예외를 던집니다. `try/catch`로 잡습니다.
- `catch`의 값은 `unknown`이므로 `instanceof Error`로 좁힙니다.
- `return await`는 불필요한 경우가 많지만, `try/catch` 안에서 스택을 보존하려면 쓸 수 있습니다.

### forEach의 함정

```ts
async function bad(items: string[]): Promise<void> {
  items.forEach(async (item) => {
    await loadOrder(item); // 기다리지 않음
  });
}
```

`forEach`는 반환된 Promise를 무시합니다. 순차 처리는 `for...of`, 병렬은 `Promise.all`을 씁니다.

## 핵심 개념 2: Promise 조합

```ts
const results = await Promise.all([loadOrder("HB-1"), loadOrder("HB-2")]);

const settled = await Promise.allSettled([loadOrder("HB-1"), Promise.reject(new Error("x"))]);

const first = await Promise.race([loadOrder("HB-1"), loadOrder("HB-2")]);

const any = await Promise.any([Promise.reject(new Error("x")), loadOrder("HB-1")]);
```

| API | 성공 | 실패 | 용도 |
|---|---|---|---|
| `all` | 모두 성공 시 배열 | 하나라도 실패 시 거부 | 전부 필요 |
| `allSettled` | 항상 성공 | 각 결과에 상태 | 부분 실패 허용 |
| `race` | 가장 먼저 완료 | 가장 먼저 거부 | 타임아웃·경쟁 |
| `any` | 하나라도 성공 | 모두 실패 시 AggregateError | 대체 경로 |

- `all`은 입력 순서를 유지합니다.
- `allSettled`는 `{status, value|reason}` 배열을 반환합니다.
- `race`는 성공·실패 중 먼저 온 것을 그대로 반영합니다.
- `any`는 첫 성공을 기다리고, 모두 실패하면 `AggregateError`를 던집니다.

## 핵심 개념 3: 동시성 제한

```ts
async function mapLimit<T, R>(
  items: readonly T[],
  limit: number,
  fn: (item: T) => Promise<R>,
): Promise<R[]> {
  if (limit <= 0) throw new RangeError("limit > 0");
  const results = new Array<R>(items.length);
  let next = 0;

  async function worker(): Promise<void> {
    while (true) {
      const index = next++;
      if (index >= items.length) return;
      results[index] = await fn(items[index]!);
    }
  }

  await Promise.all(Array.from({ length: Math.min(limit, items.length) }, worker));
  return results;
}
```

- 입력 순서를 유지합니다.
- 동시에 실행되는 작업 수를 `limit`로 제한합니다.
- 작업 하나가 실패하면 `Promise.all`이 거부되어 전체가 중단됩니다. 부분 허용이 필요하면 `allSettled`를 조합합니다.
- `limit`가 0 이하이면 즉시 오류를 냅니다.
- 큰 배치는 페이지·청크로 나눠 백프레셔를 겁니다.

## 핵심 개념 4: AbortController

```ts
async function fetchWithSignal(signal: AbortSignal): Promise<string> {
  if (signal.aborted) throw new DOMException("aborted", "AbortError");
  return "ok";
}

const controller = new AbortController();
const promise = fetchWithSignal(controller.signal);
controller.abort();
```

- `AbortController`는 취소 신호를 전달합니다.
- `signal.aborted`로 즉시 확인하고, 작업 중에도 `abort` 이벤트를 구독합니다.
- `fetch`·DB 드라이버·스케줄러가 신호를 지원하면 연결을 정리합니다.
- 취소는 `AbortError`로 구분합니다.
- 취소 후 자원 정리(`finally`)를 보장합니다.

```ts
async function withTimeout<T>(task: Promise<T>, ms: number): Promise<T> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), ms);
  try {
    return await Promise.race([
      task,
      new Promise<never>((_, reject) => {
        controller.signal.addEventListener("abort", () =>
          reject(new DOMException("timeout", "TimeoutError")),
        );
      }),
    ]);
  } finally {
    clearTimeout(timer);
  }
}
```

- 타임아웃은 `race` + `AbortController`로 구현합니다.
- 타이머는 `finally`에서 정리합니다.
- 원본 작업이 취소를 지원하면 `signal`을 넘겨 실제 작업도 중단합니다.
- 타임아웃과 취소를 구분해 로깅합니다.

## 핵심 개념 5: 재시도와 백오프

```ts
async function retry<T>(fn: () => Promise<T>, attempts = 3): Promise<T> {
  let last: unknown;
  for (let i = 0; i < attempts; i++) {
    try {
      return await fn();
    } catch (error) {
      last = error;
      if (i === attempts - 1) break;
      await new Promise((resolve) => setTimeout(resolve, 10 * 2 ** i));
    }
  }
  throw last;
}
```

- 재시도는 멱등 작업에만.
- 429·5xx·네트워크 오류만 재시도합니다.
- 지수 백오프·지터로 동시 재시도를 분산합니다.
- 최대 시도·전체 시간 예산을 정합니다.
- 취소 신호를 존중합니다.

## 핵심 개념 6: 이벤트 루프를 막지 않기

- CPU 집약 작업은 `await`로 해결되지 않습니다. 이벤트 루프를 점유합니다.
- Node에서는 `worker_threads`, 브라우저에서는 Web Worker로 분리합니다.
- 큰 JSON 파싱·압축·암호화도 블로킹일 수 있습니다.
- 스트리밍·청크 처리로 한 번에 처리하는 양을 줄입니다.
- `await`는 I/O 대기에서 다른 작업이 실행되게 할 뿐, CPU를 나눠 쓰지 않습니다.

## 핵심 개념 7: 결정적 테스트

- 실제 타이머에 의존하면 불안정합니다.
- 즉시 resolve/reject하는 Promise로 성공·실패를 검증합니다.
- 타임아웃은 `Promise.race`의 거부 경로를 직접 테스트하거나, 가짜 타이머를 씁니다.
- 동시성 제한은 "동시에 실행 중인 최대 수"를 카운터로 확인합니다.
- 취소는 `signal.aborted`와 `AbortError`를 확인합니다.
- 순서는 결과 배열로 검증합니다.

## 핵심 개념 8: Promise 상태와 체이닝

Promise는 `pending` → `fulfilled` 또는 `rejected`로 한 번만 전이합니다.

- `then`은 새 Promise를 반환합니다.
- `catch`는 거부를 처리하고, 반환값으로 복구할 수 있습니다.
- `finally`는 성공·실패와 무관하게 실행되며 값을 바꾸지 않습니다.
- 이미 정착한 Promise에 `then`을 붙여도 즉시(마이크로태스크) 실행됩니다.
- 거부된 Promise를 처리하지 않으면 unhandled rejection이 됩니다.

```ts
const value = await Promise.resolve(1)
  .then((n) => n + 1)
  .finally(() => console.log("done"));
```

## 핵심 개념 9: async 이터레이터와 스트리밍

```ts
async function* pages(total: number): AsyncGenerator<number> {
  for (let i = 1; i <= total; i++) {
    await Promise.resolve();
    yield i;
  }
}

for await (const page of pages(3)) {
  console.log(page);
}
```

- `for await...of`로 비동기 스트림을 순차 처리합니다.
- 페이지·청크 단위로 처리해 메모리를 제한합니다.
- 소비자가 느리면 생산자도 await에 묶여 백프레셔가 생깁니다.
- 스트림 오류는 `try/catch/finally`로 정리합니다.
- `ReadableStream`·Node 스트림과 연결할 수 있습니다.

## 핵심 개념 10: 우선순위와 이벤트 루프

```mermaid
flowchart LR
    A["콜 스택"] --> B["마이크로태스크<br/>Promise·queueMicrotask"]
    B --> C["매크로태스크<br/>타이머·I/O"]
    C --> D["렌더링/다음 루프"]
```

- 마이크로태스크(Promise 콜백)는 매크로태스크(타이머)보다 먼저 실행됩니다.
- `await` 뒤 코드는 마이크로태스크로 이어집니다.
- `setTimeout(0)`은 즉시가 아니라 다음 매크로태스크입니다.
- 무한 마이크로태스크는 이벤트 루프를 굶깁니다.
- CPU 작업은 `await`로 해결되지 않습니다.

## 핵심 개념 11: 취소 전파 실제

```ts
async function readAll(signal: AbortSignal): Promise<string[]> {
  const chunks: string[] = [];
  for (let i = 0; i < 3; i++) {
    if (signal.aborted) throw new DOMException("aborted", "AbortError");
    chunks.push(`chunk-${i}`);
    await Promise.resolve();
  }
  return chunks;
}

const controller = new AbortController();
const result = readAll(controller.signal);
controller.abort();
try {
  await result;
} catch (error) {
  console.log(error instanceof DOMException ? error.name : error);
}
```

- 취소 신호를 작업 내부에서 확인합니다.
- 장기 작업은 단계마다 `signal.aborted`를 봅니다.
- 정리(`finally`)에서 연결·파일·락을 해제합니다.
- 취소와 실패를 구분해 로깅합니다.
- 상위에서 하위로 신호를 전달합니다.

## 핵심 개념 12: 가짜 타이머와 결정적 테스트

- 실제 `setTimeout`은 테스트를 느리고 불안정하게 만듭니다.
- 테스트 러너의 가짜 타이머로 시간을 전진시킵니다.
- 즉시 resolve/reject하는 Promise로 성공·실패 경로를 검증합니다.
- 동시성 제한은 최대 동시 실행 수를 카운터로 확인합니다.
- 취소는 `AbortError`와 정리 호출을 확인합니다.
- 네트워크는 `MockTransport`·가짜 클라이언트로 대체합니다.

## 핵심 개념 13: 관측과 제한

- 요청 수·성공률·재시도·동시성·지연을 메트릭으로 남깁니다.
- `AbortController` 취소 사유를 기록합니다.
- 큐 길이·백프레셔를 관측합니다.
- 타임아웃 비율이 높으면 상대 지연·동시성 설정을 점검합니다.
- 재시도 폭주를 막기 위해 지터·회로 차단기를 검토합니다.

### 중복 요청 합치기

같은 키의 요청이 동시에 여러 번 들어오면 하나로 합칠 수 있습니다.

```ts
const inflight = new Map<string, Promise<unknown>>();

function dedupe<T>(key: string, load: () => Promise<T>): Promise<T> {
  const existing = inflight.get(key) as Promise<T> | undefined;
  if (existing) return existing;
  const promise = load().finally(() => inflight.delete(key));
  inflight.set(key, promise);
  return promise;
}
```

- 동시 요청을 하나로 합쳐 상대 부하를 줄입니다.
- 실패 시 캐시를 제거해 다음 요청이 재시도하게 합니다.
- 성공 결과를 캐시할지 TTL을 둘지 별도로 정합니다.
- 키에 사용자·권한 컨텍스트를 포함해 정보가 섞이지 않게 합니다.

## 실무에서는

**실패 정책을 먼저 정합니다.** 전부 성공이 필요한지, 부분 허용인지에 따라 `all`·`allSettled`를 고릅니다.

**동시성을 제한합니다.** 상대 API·연결 풀·메모리 한도 안에서 `mapLimit`·큐를 씁니다.

**취소를 전파합니다.** 요청 타임아웃·사용자 취소·서버 종료 시 `AbortController`로 작업을 정리합니다.

**타이머를 정리합니다.** `finally`에서 `clearTimeout`합니다.

**결정적으로 테스트합니다.** 실제 시간·네트워크에 의존하지 않습니다.

**흔한 실수**를 정리합니다.

- `forEach`에서 async를 기다립니다.
- `Promise.all`에 무제한 요청을 넣습니다.
- `race`의 거부를 성공으로 착각합니다.
- 타임아웃 후 원본 작업을 정리하지 않습니다.
- `catch`에서 `unknown`을 좁히지 않습니다.
- CPU 작업을 async로 감싸 이벤트 루프를 막습니다.

## 정리

- async/await는 Promise를 읽기 쉽게 하지만 실패·순서·취소는 직접 설계해야 합니다.
- `all`·`allSettled`·`race`·`any`는 성공·실패 정책이 다릅니다.
- `mapLimit`으로 동시성을 제한하고 입력 순서를 유지합니다.
- `AbortController`로 취소·타임아웃을 전파하고 자원을 정리합니다.
- 재시도는 멱등 작업에 제한적으로, 백오프·시간 예산과 함께 씁니다.
- 테스트는 실제 시간에 의존하지 않고 결과·횟수·순서로 검증합니다. 동시성·취소·타임아웃을 각각 독립적으로 테스트합니다.

## 다음 강의 예고

다음 강의 [모듈과 에러](/courses/typescript/02-javascript-core/06-modules-errors)에서는 ESM과 CommonJS, `import/export`, Error 서브클래스와 `cause`, `using`을 다룹니다.

## 더 읽을거리

- [MDN — Promise](https://developer.mozilla.org/docs/Web/JavaScript/Reference/Global_Objects/Promise)
- [MDN — AbortController](https://developer.mozilla.org/docs/Web/API/AbortController)
- [MDN — async function](https://developer.mozilla.org/docs/Web/JavaScript/Reference/Statements/async_function)
- [Node.js — Event loop](https://nodejs.org/en/learn/asynchronous-work/event-loop-timers-and-nexttick)
