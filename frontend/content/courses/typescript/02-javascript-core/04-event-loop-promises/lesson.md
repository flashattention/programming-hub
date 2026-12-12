---
title: "이벤트 루프와 Promise"
summary: "JavaScript 가 스레드 하나로 네트워크·타이머 같은 '나중에 끝나는 일'을 처리하는 원리인 이벤트 루프를 배웁니다. 콜 스택·태스크 큐·마이크로태스크 큐로 코드의 실행 순서를 예측하고, Promise 의 상태와 then 체이닝, 에러 전파를 익혀 콜백 API 를 Promise 로 감쌀 수 있게 됩니다."
duration: 50
level: 초급
tags: [javascript, typescript, event-loop, promise, async]
requiresKey: false
objectives:
  - 콜 스택·태스크 큐·마이크로태스크 큐의 역할을 설명하고 코드의 출력 순서를 예측할 수 있다
  - 동기 코드가 이벤트 루프를 막으면 어떤 일이 생기는지 설명할 수 있다
  - Promise 의 세 상태(pending·fulfilled·rejected)와 '한 번만 정해진다'는 성질을 설명할 수 있다
  - 콜백 스타일 API 를 new Promise 로 감쌀 수 있다
  - then·catch·finally 체인에서 값과 에러가 어떻게 전달되는지 추적할 수 있다
---

## 왜 필요한가요?

온라인 쇼핑몰의 주문 API 를 생각해 봅시다. 요청 하나를 처리하려면 데이터베이스에서 주문을 읽고, 결제 서버에 확인을 보내고, 재고 서버에 차감을 요청해야 합니다. 각각 수십~수백 밀리초가 걸립니다. 그동안 서버가 아무것도 못 하고 기다리면, 동시에 들어온 다른 고객의 요청은 줄을 서야 합니다.

Java 나 Python 의 전통적인 서버는 요청마다 스레드를 하나씩 배정해 이 문제를 풉니다. JavaScript 는 다른 길을 택했습니다. **코드를 실행하는 스레드는 하나뿐**이고, 기다려야 하는 일은 "끝나면 이 함수를 불러 줘"라고 맡겨 둔 채 다음 일을 합니다. 이 구조를 돌리는 장치가 **이벤트 루프(event loop)** 입니다. Node 서버 하나가 수천 개의 연결을 동시에 다룰 수 있는 이유이자, 반대로 무거운 계산 한 번이 서버 전체를 멈추게 하는 이유이기도 합니다.

비동기 코드에서 생기는 버그의 상당수는 "이 줄이 저 줄보다 먼저 실행될 줄 알았다"는 착각에서 나옵니다. 이 강의의 목표는 **코드를 보고 실행 순서를 정확히 예측하는 것**, 그리고 그 위에서 동작하는 **Promise** 를 제대로 다루는 것입니다. 다음 강의의 `async`/`await` 도 결국 Promise 와 이벤트 루프 위에 얹힌 문법입니다.

## 핵심 개념 1: 콜 스택 — 지금 실행 중인 일

**콜 스택(call stack)** 은 "지금 실행 중인 함수들"의 목록입니다. 함수를 호출하면 위에 쌓이고, 끝나면 빠집니다. JavaScript 엔진은 콜 스택 맨 위의 함수만 실행합니다.

```ts
function calcTax(amount: number): number {
  return Math.round(amount * 0.1);
}
function checkout(amount: number): number {
  return amount + calcTax(amount);   // checkout 위에 calcTax 가 쌓였다가 빠집니다
}
console.log(checkout(36000));        // 스택: [main] → [main, checkout] → [main, checkout, calcTax] → ...
```

스레드가 하나라는 것은 **콜 스택도 하나**라는 뜻입니다. 어떤 함수가 실행 중이면 그 함수가 끝날 때까지 다른 JavaScript 코드는 한 줄도 끼어들 수 없습니다. 이것을 **실행 완료 보장(run-to-completion)** 이라고 합니다. 덕분에 "두 스레드가 같은 변수를 동시에 고치는" 경쟁 조건은 생기지 않지만, 한 함수가 오래 걸리면 모두가 기다립니다.

그러면 `setTimeout` 이나 네트워크 요청은 어떻게 "기다리면서도 다른 일을" 할까요? 기다리는 일 자체는 JavaScript 가 하지 않습니다. 타이머를 재고 소켓에서 데이터를 받는 일은 런타임(브라우저나 Node 의 libuv 라는 C 라이브러리)이 바깥에서 처리하고, 끝나면 **"이 콜백을 실행해 달라"는 작업을 큐에 넣습니다.**

## 핵심 개념 2: 태스크 큐와 마이크로태스크 큐

큐는 두 종류입니다.

- **태스크 큐(task queue, 매크로태스크 큐라고도 함)**: 타이머(`setTimeout`, `setInterval`), I/O 완료(파일·네트워크), 사용자 이벤트 같은 "바깥에서 온" 작업.
- **마이크로태스크 큐(microtask queue)**: Promise 의 `then`/`catch`/`finally` 콜백과 `queueMicrotask` 로 넣은 작업. "지금 하던 일의 바로 뒷정리"에 해당합니다.

이벤트 루프의 규칙은 단순합니다.

```mermaid
flowchart TD
    A[태스크 하나 실행<br/>처음에는 스크립트 전체] --> B{콜 스택이 비었나?}
    B -- 아니요 --> A
    B -- 예 --> C{마이크로태스크 큐에<br/>작업이 있나?}
    C -- 예 --> D[마이크로태스크 하나 실행]
    D --> C
    C -- 아니요 --> E[태스크 큐에서<br/>다음 태스크 꺼내기]
    E --> A
```

1. 태스크 **하나**를 실행합니다(맨 처음 태스크는 스크립트 전체입니다).
2. 콜 스택이 비면 **마이크로태스크 큐가 빌 때까지 전부** 실행합니다. 실행 도중 새로 생긴 마이크로태스크도 이번에 함께 처리합니다.
3. 다음 태스크를 꺼내 1로 돌아갑니다.

이 규칙 하나로 대부분의 순서 문제를 풀 수 있습니다.

```ts
console.log("1 주문 접수");
setTimeout(() => console.log("2 영수증 메일"), 0);          // 태스크 큐로
Promise.resolve().then(() => console.log("3 재고 차감"));   // 마이크로태스크 큐로
console.log("4 응답 전송");
// 출력: 1 → 4 → 3 → 2
```

`setTimeout(..., 0)` 은 "0ms 뒤에 실행"이 아니라 **"최소 0ms 가 지난 뒤, 다음 태스크로 실행"** 입니다. 스크립트(첫 태스크)가 끝나고, 마이크로태스크(3)가 모두 끝난 뒤에야 차례가 옵니다.

체인으로 이어진 `then` 은 앞 단계가 끝나야 큐에 들어갑니다. `.then(A).then(B)` 에서 B 는 A 가 실행을 마친 순간 마이크로태스크 큐의 **맨 뒤**에 붙습니다. 그 사이에 이미 큐에 있던 다른 마이크로태스크가 먼저 실행될 수 있다는 뜻입니다.

> [!WARNING]
> 마이크로태스크는 큐가 빌 때까지 계속 실행되므로, 마이크로태스크가 끝없이 새 마이크로태스크를 만들면 타이머와 I/O 가 영원히 실행되지 못합니다(starvation, 기아 상태). 재귀적으로 `then` 을 이어 가는 코드에서 드물게 생기는 문제입니다.

▶ 오른쪽 IDE의 `examples/01_call_stack_queues.ts` 를 실행해 보세요. 동기 코드·마이크로태스크·타이머의 순서, 그리고 150ms 동안 콜 스택을 붙잡는 동기 계산이 10ms 타이머를 얼마나 늦추는지 숫자로 확인합니다.

### Node 에만 있는 것: nextTick 과 setImmediate

Node 에는 `process.nextTick(fn)` 과 `setImmediate(fn)` 도 있습니다. `nextTick` 은 마이크로태스크와 비슷한 별도 큐이고, `setImmediate` 는 "I/O 처리 직후에 실행되는 태스크"입니다. 둘의 상대적 순서는 **어디서 호출했는가**에 따라 달라집니다. 예를 들어 ESM 모듈의 최상위에서는 `Promise.then` 이 `nextTick` 보다 먼저 실행되지만, 타이머 콜백 안에서는 반대입니다. `setTimeout(fn, 0)` 과 `setImmediate` 의 순서도 메인 모듈에서는 보장되지 않습니다.

실무 결론은 하나입니다. **이 미세한 순서에 의존하는 코드를 쓰지 마세요.** 순서가 중요하면 Promise 체인이나 `await` 로 명시적으로 연결합니다. Node 의 이벤트 루프 단계는 [Node 런타임](/courses/typescript/06-node-backend/01-node-runtime)에서 더 자세히 다룹니다.

## 핵심 개념 3: 이벤트 루프를 막지 마라

이벤트 루프가 다음 태스크를 꺼내려면 콜 스택이 비어야 합니다. 그래서 동기 코드가 오래 실행되면 그동안 **모든 것이 멈춥니다.** 타이머는 늦게 울리고, 서버는 다른 요청에 응답하지 못하고, 브라우저라면 화면이 굳어 클릭이 먹지 않습니다.

이벤트 루프를 막는 대표적인 코드는 다음과 같습니다.

| 막는 코드 | 대안 |
|---|---|
| 수 MB 짜리 JSON 을 `JSON.parse`/`stringify` | 크기를 줄이거나 스트리밍 파서, 워커 |
| 큰 배열의 정렬·중첩 반복문 | 알고리즘 개선(`Map` 인덱스 등), 작업 분할, 워커 |
| `fs.readFileSync` 같은 `*Sync` API (서버 요청 처리 중) | `fs.promises.readFile` 등 비동기 API |
| 동기 암호화·압축(`crypto.pbkdf2Sync`) | 비동기 버전 사용(내부적으로 스레드 풀에서 처리) |

"비동기 함수로 감싸면 안 막는다"는 것은 오해입니다. `new Promise((resolve) => { 무거운계산(); resolve(); })` 의 executor 는 **즉시, 동기로** 실행되므로 똑같이 막습니다. 계산 자체를 다른 스레드로 보내야 하며, 이것은 [성능과 워커](/courses/typescript/06-node-backend/05-performance-workers)에서 다룹니다.

## 핵심 개념 4: Promise — 미래의 값을 담는 객체

콜백만으로 비동기를 다루면, 단계가 이어질수록 콜백 안에 콜백이 들어가 코드가 오른쪽으로 깊어지고(콜백 지옥), 에러 처리를 단계마다 반복해야 합니다. **Promise** 는 "아직 없지만 나중에 생길 값"을 **객체로** 만들어, 변수에 담고 함수에서 돌려주고 이어 붙일 수 있게 합니다.

Promise 는 세 상태 중 하나입니다.

```mermaid
stateDiagram-v2
    [*] --> pending: new Promise(...)
    pending --> fulfilled: resolve(값)
    pending --> rejected: reject(에러) 또는 throw
    fulfilled --> [*]
    rejected --> [*]
```

- **pending(대기)**: 아직 결과가 없음.
- **fulfilled(이행)**: 값과 함께 성공.
- **rejected(거부)**: 이유(보통 `Error`)와 함께 실패.

fulfilled 나 rejected 가 되면 **settled(확정)** 되었다고 하고, 그 뒤로는 절대 바뀌지 않습니다. 두 번째 `resolve`, 늦게 온 `reject` 는 조용히 무시됩니다. 콜백을 두 번 부르는 버그("응답을 두 번 보냈습니다")가 Promise 에서는 구조적으로 생기지 않는 이유입니다.

### 콜백 API 를 Promise 로 감싸기

Node 의 오래된 API 와 많은 라이브러리는 **에러 우선 콜백(error-first callback)** 을 씁니다. 콜백의 첫 인자가 에러(없으면 `null`), 둘째가 결과입니다. 이것을 Promise 로 바꾸는 방법은 정해져 있습니다.

```ts
function readStock(sku: string, callback: (error: Error | null, quantity?: number) => void): void { /* ... */ }

function readStockAsync(sku: string): Promise<number> {
  return new Promise((resolve, reject) => {     // executor: 즉시 실행됩니다
    readStock(sku, (error, quantity) => {
      if (error) reject(error);                 // 실패 → rejected
      else resolve(quantity ?? 0);              // 성공 → fulfilled
    });
  });
}
```

`Promise<number>` 는 "끝나면 `number` 를 주는 Promise"라는 타입입니다. `new Promise` 에 넘기는 함수를 **executor** 라고 하며, `resolve` 와 `reject` 두 함수를 받습니다. executor 는 `new Promise` 를 호출하는 순간 동기로 실행되고, `then` 콜백은 항상 마이크로태스크로 나중에 실행됩니다.

자주 쓰는 지름길도 있습니다.

- `Promise.resolve(값)` / `Promise.reject(에러)`: 이미 정해진 Promise.
- `new Promise((resolve) => setTimeout(resolve, ms))`: ms 뒤에 끝나는 Promise. Node 는 같은 일을 하는 `setTimeout` 을 `node:timers/promises` 에서 제공합니다.
- `Promise.withResolvers()`: `{ promise, resolve, reject }` 를 한 번에 만들어 resolve 를 바깥에서 부를 수 있게 합니다. 이벤트("결제 완료 웹훅이 오면")를 Promise 로 바꿀 때 편합니다.

Node 내장 모듈 대부분은 이미 Promise 버전(`node:fs/promises` 등)이 있고, `node:util` 의 `promisify` 로 에러 우선 콜백 함수를 자동 변환할 수도 있습니다. 직접 감싸는 일은 그것이 안 될 때만 합니다.

▶ `examples/02_promise_states.ts` 를 실행해 보세요. executor 가 동기로 실행되는 순서, 두 번째 `resolve` 가 무시되는 것, 고객 조회 콜백 API 를 Promise 로 감싸는 과정을 확인합니다.

## 핵심 개념 5: then 체이닝과 에러 전파

`then` 은 콜백을 등록하고 **새 Promise 를 돌려줍니다.** 그 새 Promise 의 결과는 콜백이 무엇을 했는지로 정해집니다.

| then 콜백이 한 일 | then 이 돌려준 Promise |
|---|---|
| 값을 return | 그 값으로 fulfilled |
| Promise 를 return | 그 Promise 가 끝날 때까지 기다렸다가 같은 결과 |
| 아무것도 return 하지 않음 | `undefined` 로 즉시 fulfilled |
| 예외를 throw | 그 에러로 rejected |

그래서 단계를 위에서 아래로 이어 쓸 수 있습니다.

```ts
function checkoutTotal(id: string): Promise<number | null> {
  return fetchOrder(id)
    .then((order) => {
      if (order.status === "cancelled") throw new Error("취소된 주문");   // → rejected
      return fetchShippingFee(order.amount)                               // Promise 를 return → 기다림
        .then((fee) => order.amount + fee);
    })
    .catch((error: unknown) => {                // 위의 어느 단계에서 실패해도 여기로
      console.error(error);
      return null;                              // 값을 돌려주면 체인은 다시 '성공' 경로
    })
    .finally(() => console.log("결제 계산 끝")); // 성공·실패와 상관없이 실행, 결과는 그대로 통과
}
```

rejected 상태는 `catch`(또는 두 번째 인자가 있는 `then`)를 만날 때까지 중간의 성공 콜백을 **모두 건너뜁니다.** 동기 코드의 `try`/`catch` 와 같은 구조입니다. `catch` 가 값을 돌려주면 그 뒤는 다시 정상 흐름이므로, **`catch` 의 위치가 "어디까지 복구할지"를 정합니다.**

### 흔한 실수 1: return 을 빼먹기

```ts
fetchOrder(id)
  .then((order) => {
    saveHistory(order);          // Promise 를 돌려주는 함수인데 return 이 없습니다
  })
  .then(() => console.log("완료"));   // saveHistory 가 끝나기 전에 '완료'
```

return 이 없으면 then 의 Promise 는 `undefined` 로 즉시 fulfilled 됩니다. 순서가 뒤집힐 뿐 아니라 `saveHistory` 가 실패해도 체인의 `catch` 가 잡지 못합니다. 이렇게 아무도 기다리지 않는 Promise 를 **떠다니는 Promise(floating promise)** 라고 부르며, 린터(typescript-eslint 의 `no-floating-promises`)로 잡는 대표적인 버그입니다.

### 흔한 실수 2: then 안에 then 을 중첩하기

`then` 안에서 또 `then` 을 중첩하면 콜백 지옥이 그대로 돌아옵니다. 다음 단계에 앞의 값이 필요 없다면 Promise 를 return 하고 바깥에서 평평하게 이어 씁니다. 위 예처럼 앞 단계의 값(`order`)이 필요한 경우에는 짧게 중첩하는 것도 괜찮습니다. 이 불편함을 근본적으로 해결하는 것이 다음 강의의 `await` 입니다.

### 흔한 실수 3: 거부를 처리하지 않기

아무도 `catch` 하지 않은 rejected Promise 를 **처리되지 않은 거부(unhandled rejection)** 라고 합니다. Node 15 이상에서는 기본 설정으로 이것이 발생하면 **프로세스가 종료됩니다.** 서버라면 요청 하나의 실패가 서버 전체를 죽이는 셈입니다. 체인의 끝에는 항상 `catch` 를 두거나, 그 Promise 를 호출자에게 돌려주어 호출자가 처리하게 합니다.

> [!TIP]
> `then(성공, 실패)` 처럼 두 번째 인자로 실패를 처리할 수도 있지만, 이 방식은 **같은 then 의 성공 콜백에서 던진 에러는 잡지 못합니다.** 특별한 이유가 없다면 `.then(성공).catch(실패)` 로 나눠 쓰는 편이 안전합니다.

▶ `examples/03_chaining_errors.ts` 를 실행해 보세요. 주문 → 배송비 체인에서 에러가 `catch` 로 건너뛰는 모습, return 을 빼먹었을 때 순서가 뒤집히는 모습, 처리되지 않은 거부를 확인합니다.

## 실무에서는

**새 코드는 `async`/`await` 로, 하지만 원리는 Promise 로 이해합니다.** 현업 코드에서 `.then` 체인을 길게 쓰는 일은 줄었습니다. 그러나 `await` 는 "Promise 가 settled 될 때까지 이 함수를 멈추고, 나머지를 마이크로태스크로 이어서 실행"하는 문법이므로, 실행 순서 문제를 디버깅할 때는 결국 이 강의의 모델로 돌아옵니다.

**타이밍에 기대는 코드를 쓰지 않습니다.** "`setTimeout(fn, 100)` 이면 그때쯤 데이터가 와 있겠지" 같은 코드는 느린 환경에서 반드시 깨집니다. 순서가 필요하면 Promise 로 연결하고, 테스트에서 시간이 필요하면 가짜 타이머를 씁니다([테스트](/courses/typescript/06-node-backend/04-testing)).

**콜백 API 는 경계에서 한 번만 감쌉니다.** 콜백 기반 라이브러리를 써야 한다면, 얇은 Promise 래퍼 함수를 하나 만들고 나머지 코드는 그 래퍼만 쓰게 합니다. 먼저 `node:util` 의 `promisify` 나 라이브러리의 Promise 버전이 있는지 확인합니다.

**rejected 의 이유는 항상 `Error` 로.** `reject("실패")` 처럼 문자열을 넘기면 스택 트레이스가 남지 않아 어디서 실패했는지 찾기 어렵습니다. `reject(new Error("..."))` 로 통일합니다. 에러 클래스 설계는 [모듈과 에러](/courses/typescript/02-javascript-core/06-modules-errors)에서 다룹니다.

**CPU 를 오래 쓰는 일은 이벤트 루프 밖으로.** 응답 지연이 들쭉날쭉한 Node 서버를 조사해 보면, 원인이 느린 데이터베이스가 아니라 요청 처리 중의 거대한 동기 작업인 경우가 많습니다. 이벤트 루프 지연(event loop lag) 지표를 모니터링하는 팀이 많은 이유입니다.

## 정리

- JavaScript 는 콜 스택 하나로 실행됩니다. 기다리는 일은 런타임이 바깥에서 처리하고, 끝나면 콜백을 큐에 넣습니다.
- 이벤트 루프는 태스크 하나 → 마이크로태스크 전부 → 다음 태스크 순서로 돕니다. 동기 코드 → `then`/`queueMicrotask` → `setTimeout` 순으로 실행된다고 예측할 수 있습니다.
- 동기 코드가 길면 모든 콜백이 늦어집니다. Promise 로 감싸도 executor 는 동기로 실행됩니다.
- Promise 는 pending 에서 fulfilled/rejected 로 한 번만 바뀝니다. 콜백 API 는 `new Promise((resolve, reject) => ...)` 로 감쌉니다.
- `then` 은 새 Promise 를 돌려주며, 콜백의 return·throw 가 다음 단계를 결정합니다. Promise 를 return 하지 않으면 기다리지 않고, rejected 는 `catch` 까지 건너뜁니다.

실습 과제(`exercise.ts`)에서는 두 시나리오의 출력 순서를 예측하고, `delay`, 콜백 API 래퍼, 쿠폰 할인이 들어간 결제 금액 체인을 구현합니다. 예측 문제는 실행해 보기 전에 먼저 답을 적어 보세요.

## 다음 강의 예고

`then` 체인은 동작하지만 단계가 많아지면 읽기 어렵고, 중간 값을 다음 단계로 넘기기도 번거롭습니다. 다음 강의 [async/await와 동시성 패턴](/courses/typescript/02-javascript-core/05-async-await-patterns)에서는 비동기 코드를 동기 코드처럼 쓰는 `async`/`await`, 여러 요청을 동시에 보내는 `Promise.all` 계열, 동시 실행 개수 제한, `AbortController` 를 이용한 취소를 배웁니다.
