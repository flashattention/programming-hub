---
title: "테스트"
summary: "node:test와 assert로 단위 테스트를 만들고, 스파이·가짜 객체·가짜 시계로 외부 의존성을 분리합니다. HTTP·DB 통합 테스트, 컴파일 단계의 타입 테스트, 불안정한 테스트를 줄이는 기준까지 다룹니다."
duration: 55
level: 중급
tags: [typescript, testing, node-test, mocking, integration-test, type-test]
requiresKey: false
objectives:
  - "node:test의 describe·it·훅과 assert로 결정적인 단위 테스트를 작성할 수 있다"
  - "스텁·스파이·가짜 객체·목의 차이를 구분하고 상황에 맞게 선택할 수 있다"
  - "가짜 시계와 의존성 주입으로 시간·네트워크·DB에 의존하지 않는 테스트를 만들 수 있다"
  - "app.request()·인메모리 SQLite로 HTTP와 저장소를 함께 검증하는 통합 테스트를 작성할 수 있다"
  - "Equal·Expect·@ts-expect-error로 타입 계약을 테스트하고 커버리지의 한계를 판단할 수 있다"
---

## 왜 필요한가요?

테스트는 "내가 만든 기능이 맞다"를 증명하는 문서가 아닙니다. **변경이 기존 동작을 깨뜨리지 않았음을 빠르게 확인하는 장치**입니다. 주문 상태 전이 규칙을 바꾸거나 검증 스키마를 조정했을 때, 30초 안에 어디가 깨졌는지 알려 주는 테스트가 없다면 확인은 사람의 기억과 수동 클릭에 의존합니다.

```ts
// 테스트 없이 "잘 되나요?"를 확인하는 방법
// 서버를 띄우고, DB를 시드하고, Postman 으로 요청을 보내고, 응답을 눈으로 본다.
```

이 방식은 느리고, 재현이 어렵고, 사람이 바쁘면 생략됩니다. 게다가 TypeScript 프로젝트에는 런타임 테스트만으로 부족한 영역이 있습니다. 타입이 `any`로 무너지거나 제네릭 추론이 잘못되어도 실행은 됩니다. 그래서 **런타임 테스트**와 **타입 테스트**를 함께 둡니다.

이번 강의는 테스트 도구를 나열하지 않습니다. 좋은 테스트의 조건(빠름·결정적·독립적)을 기준으로, 무엇을 가짜로 바꾸고 무엇을 실제로 실행할지 판단하는 법을 다룹니다.

## 핵심 개념 1: node:test와 assert

Node 22에는 `node:test`가 내장되어 있습니다. 별도 프레임워크 없이 `describe`·`it`·`beforeEach`·`mock`을 쓸 수 있습니다.

```ts
import assert from "node:assert/strict";
import { describe, it } from "node:test";

function netRevenue(orders: Array<{ amount: number; status: string }>): number {
  return orders.reduce((sum, order) => (order.status === "paid" ? sum + order.amount : sum), 0);
}

describe("netRevenue", () => {
  it("결제된 주문만 합산한다", () => {
    assert.equal(netRevenue([{ amount: 1000, status: "paid" }]), 1000);
  });

  it("빈 배열은 0 이다", () => {
    assert.equal(netRevenue([]), 0);
  });
});
```

`assert/strict`는 `assert.equal`이 `===` 비교를 하도록 만듭니다. 객체 비교는 `deepEqual`, 예외는 `throws`·`rejects`를 씁니다.

```ts
assert.deepEqual({ a: 1 }, { a: 1 });
assert.throws(() => parseAmount("abc"), RangeError);
await assert.rejects(() => fetchOrder("Z-9"), /not found/);
```

테스트 이름은 **행동과 기대 결과**로 씁니다. `"테스트 1"`보다 `"0원 주문은 RangeError 로 거부한다"`가 실패했을 때 훨씬 유용합니다.

### 훅과 독립성

`beforeEach`는 각 테스트 전에 실행됩니다. 테스트 간 상태를 공유하면 실행 순서에 따라 결과가 달라지므로, 상태는 테스트마다 새로 만듭니다.

```ts
describe("장바구니", () => {
  let items: string[];

  beforeEach(() => {
    items = [];
  });

  it("상품을 추가한다", () => {
    items.push("KB-01");
    assert.deepEqual(items, ["KB-01"]);
  });
});
```

`before`/`after`는 파일 단위 자원(DB 연결, 서버)에, `beforeEach`/`afterEach`는 테스트 단위 상태에 씁니다. `after`에서 정리하지 않으면 열린 핸들 때문에 테스트 프로세스가 끝나지 않을 수 있습니다.

### 비동기 테스트

`async` 테스트에서 Promise를 반환하면 러너가 기다립니다. `await`를 빠뜨리면 테스트가 끝난 뒤 실패가 발생해 원인을 찾기 어렵습니다.

```ts
it("주문을 저장한다", async () => {
  const order = await service.placeOrder({ amount: 1000 });
  assert.equal(order.status, "paid");
});
```

타임아웃은 기본값이 있지만, 외부 I/O가 있는 테스트는 명시적으로 짧게 두는 편이 좋습니다. 무한 대기는 CI 전체를 붙잡습니다.

## 핵심 개념 2: 테스트 더블

외부 의존성을 그대로 두면 테스트가 느리고 불안정해집니다. 대신 **대역(test double)** 을 사용합니다. 이름이 비슷하지만 역할이 다릅니다.

| 종류 | 역할 | 예 |
|---|---|---|
| 더미(dummy) | 자리만 채우고 사용되지 않음 | `notifier: { send: async () => {} }` |
| 스텁(stub) | 정해진 값을 반환 | `find: async () => order` |
| 스파이(spy) | 호출을 기록 | `calls.push(args)` |
| 가짜(fake) | 동작하는 간단한 구현 | 인메모리 저장소, 가짜 시계 |
| 목(mock) | 기대를 미리 설정하고 검증 | "save가 1번 호출되어야 함" |

실무에서는 이 경계가 흐릿합니다. 중요한 것은 **무엇을 검증할지**입니다. 반환값이 중요하면 스텁, 상호작용이 중요하면 스파이·목, 상태 변화가 중요하면 가짜를 씁니다.

```ts
function createSpy<Args extends unknown[], Result>(fn: (...args: Args) => Result) {
  const calls: Args[] = [];
  const wrapped = (...args: Args): Result => {
    calls.push(args);
    return fn(...args);
  };
  return Object.assign(wrapped, { calls });
}

const save = createSpy(async (order: Order) => {
  saved.push(order);
});
await service.placeOrder({ amount: 1000 });
assert.equal(save.calls.length, 1);
assert.deepEqual(save.calls[0]?.[0]?.amount, 1000);
```

`node:test`의 `mock.fn`도 같은 역할을 합니다.

```ts
import { mock } from "node:test";

const format = mock.fn((amount: number) => `${amount.toLocaleString("ko-KR")}원`);
format(36000);
assert.equal(format.mock.callCount(), 1);
assert.deepEqual(format.mock.calls[0]?.arguments, [36000]);
```

### 가짜 시계

`new Date()`와 `setTimeout`은 테스트를 불안정하게 만듭니다. 시간을 인자로 주입하거나 가짜 시계를 씁니다.

```ts
type Clock = { now(): Date };

function createFakeClock(iso: string): Clock & { advance(ms: number): void } {
  let current = new Date(iso);
  return {
    now: () => new Date(current),
    advance(ms) {
      current = new Date(current.getTime() + ms);
    },
  };
}
```

```ts
const clock = createFakeClock("2026-12-01T09:00:00.000Z");
const service = createOrderService({ clock, repo, notifier, nextId: () => "A-1" });
const order = await service.placeOrder({ amount: 1000 });
assert.equal(order.createdAt, "2026-12-01T09:00:00.000Z");
```

시간대(`toISOString`는 UTC)와 밀리초까지 고정하면 CI의 로캘·시간대 차이로 깨지지 않습니다.

### 의존성 주입

서비스가 `new Database()`나 `fetch`를 직접 만들면 대역을 넣을 수 없습니다. 생성자·팩토리 인자로 의존성을 받으면 테스트에서 교체할 수 있습니다.

```ts
// 테스트하기 어려운 형태
class OrderService {
  private repo = new PostgresOrderRepo();
}

// 테스트하기 쉬운 형태
function createOrderService(deps: { repo: OrderRepo; clock: Clock }) { /* ... */ }
```

과한 추상화는 피하세요. 인터페이스가 하나의 구현만 가지고, 테스트에서도 실제 구현을 써도 된다면 억지로 나누지 않아도 됩니다.

## 핵심 개념 3: 무엇을 테스트할 것인가

테스트는 많을수록 좋은 것이 아닙니다. **깨졌을 때 의미 있는 신호를 주는 테스트**가 좋은 테스트입니다. 구현 세부(내부 함수 호출 순서, private 메서드)를 검증하면 리팩터링마다 테스트가 깨집니다.

```mermaid
flowchart TB
    A["E2E: 브라우저·실서버<br/>느림·비쌈·적게"] --> B["통합: HTTP + DB<br/>중간"]
    B --> C["단위: 순수 함수·서비스<br/>빠름·많이"]
    C --> D["타입 테스트: tsc<br/>런타임 비용 없음"]
```

| 계층 | 검증 대상 | 도구 | 비중 |
|---|---|---|---|
| 단위 | 계산·상태 전이·검증 규칙 | `node:test` | 많음 |
| 통합 | 라우트 + 검증 + 저장소 | `app.request()`, 인메모리 SQLite | 중간 |
| 계약 | 외부 API 응답 모양 | 스키마 테스트 | 적음 |
| E2E | 사용자 흐름 | 브라우저 자동화 | 매우 적음 |
| 타입 | 제네릭·유니온·API 계약 | `tsc --noEmit` | 핵심 계약 |

**경계값을 테스트하세요.** 할인율 0, 1, 그 바깥, 금액 0, 음수, 최대값, 빈 배열, 항목 1개, 중복 키. 정상값 하나만 테스트하면 대부분의 버그를 놓칩니다.

**실패 경로를 테스트하세요.** 저장 실패 시 알림을 보내지 않는지, 검증 실패 시 400인지, 없는 ID가 404인지. 성공 경로만 있으면 장애 대응 코드는 검증되지 않습니다.

**구현이 아니라 결과를 검증하세요.** "save가 호출됐다"는 중요하지만, "저장된 주문의 금액이 맞다"가 더 중요합니다. 상호작용 검증은 외부 부수효과(메일 발송, 결제 승인)에 집중하세요.

## 핵심 개념 4: 통합 테스트

HTTP와 DB를 실제로 연결해 검증합니다. 서버 포트를 열 필요는 없습니다.

```ts
const app = createApp({ repo, newId: () => "A-9001" });

const res = await app.request("/orders", {
  method: "POST",
  headers: { "content-type": "application/json" },
  body: JSON.stringify({ customerId: "C-77", amount: 21000 }),
});

assert.equal(res.status, 201);
assert.equal(res.headers.get("location"), "/orders/A-9001");
```

DB는 인메모리 SQLite를 씁니다. 테스트마다 새 `DatabaseSync(":memory:")`를 만들고 마이그레이션을 실행하면, 테스트 간 상태가 섞이지 않습니다.

```ts
function createTestDb(): DatabaseSync {
  const db = new DatabaseSync(":memory:");
  db.exec("PRAGMA foreign_keys = ON");
  migrate(db);
  return db;
}

it("주문을 저장하고 다시 읽는다", () => {
  const db = createTestDb();
  const created = createOrder(db, input);
  assert.equal(getOrder(db, created.id)?.amount, input.amount);
  db.close();
});
```

통합 테스트에서 자주 하는 실수는 다음과 같습니다.

- **실제 운영 DB를 쓴다.** 테스트가 데이터를 오염시키고 병렬 실행이 불가능합니다.
- **테스트 간 시드를 공유한다.** 실행 순서에 의존하는 테스트는 CI에서 간헐적으로 실패합니다.
- **시간·랜덤을 고정하지 않는다.** `createdAt`을 현재 시각으로 비교하면 자정·시간대 경계에서 깨집니다.
- **정리하지 않는다.** DB·서버·타이머를 닫지 않으면 프로세스가 남습니다.
- **너무 많은 것을 한 테스트에서 확인한다.** 실패 원인이 하나로 좁혀지지 않습니다.

## 핵심 개념 5: 타입 테스트

TypeScript의 타입은 런타임 테스트로 검증할 수 없습니다. `tsc --noEmit`이 통과하는지 자체를 테스트로 만듭니다.

```ts
type Equal<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
type Expect<T extends true> = T;

type _Return = Expect<Equal<ReturnType<typeof parseAmount>, number>>;
type _Param = Expect<Equal<Parameters<typeof parseAmount>[0], string>>;
```

`Equal`은 단순히 `A extends B`가 아니라 **서로에게 할당 가능한지**를 함수 시그니처로 비교해, `any`나 유니온 순서 같은 미묘한 차이를 잡습니다.

부정 테스트는 `@ts-expect-error`로 씁니다.

```ts
const status: "paid" | "cancelled" = "paid";
// @ts-expect-error refunded 는 상태 유니온에 없습니다
const invalid: "paid" | "cancelled" = "refunded";
```

이 지시어는 다음 줄에 **반드시 타입 오류가 있어야** 통과합니다. 누군가 유니온에 `refunded`를 추가하면 오류가 사라지고 `tsc`가 "unused directive"로 실패합니다. 즉, 계약 변경을 알려 주는 살아 있는 문서가 됩니다.

타입 테스트는 `*.test-d.ts` 같은 파일에 모으고, CI에서 `tsc --noEmit`을 실행합니다. 라이브러리를 배포한다면 `tsd`·`expect-type` 같은 도구도 고려하세요. 중요한 것은 **공개 API의 타입 계약을 테스트하는 것**입니다.

## 핵심 개념 6: 커버리지와 불안정한 테스트

커버리지는 "실행된 줄"을 알려 줄 뿐, "검증됐다"를 보장하지 않습니다.

```ts
if (amount > 0) {
  charge(amount);   // 실행됨
}
// 테스트가 charge 의 결과를 확인하지 않아도 커버리지는 100%
```

커버리지는 **테스트하지 않은 영역을 찾는 도구**로 쓰세요. 목표 수치를 위해 의미 없는 테스트를 늘리면 유지비만 커집니다.

불안정한(flaky) 테스트의 원인은 대부분 다음입니다.

| 원인 | 해결 |
|---|---|
| 현재 시각·시간대 | 가짜 시계, UTC 고정 |
| 랜덤 | 시드 고정, ID 생성기 주입 |
| 네트워크 | 로컬 서버·인프로세스 요청·모의 응답 |
| 실행 순서 | 테스트마다 상태 초기화 |
| 타이밍 | `setTimeout` 경쟁 대신 이벤트·결과 검증 |
| 공유 DB | 인메모리·트랜잭션 롤백 |
| 병렬 포트 충돌 | 포트 0 또는 `inject()` |

타이밍 테스트는 특히 주의합니다. `setTimeout(100)` 후 값이 바뀌기를 기대하면 느린 CI에서 실패합니다. "콜백이 호출됐는가"를 Promise로 기다리는 편이 안정적입니다.

```ts
const called = new Promise<void>((resolve) => {
  emitter.once("done", resolve);
});
trigger();
await called;
```

## 실무에서는

**테스트는 제품 코드와 같은 저장소에.** 변경과 테스트가 함께 리뷰되어야 합니다. 별도 저장소는 동기화가 깨집니다.

**CI에서 타입 검사·테스트·린트를 분리.** 실패 원인을 빠르게 알 수 있고, 캐시가 효율적입니다. `tsc --noEmit`은 테스트보다 먼저 돌려 빠르게 실패하게 합니다.

**테스트 이름에 이슈 번호·도메인 용어.** `"재고 부족 시 409"`처럼 도메인 규칙을 드러냅니다.

**스냅샷은 신중하게.** 큰 HTML·JSON 스냅샷은 변경 원인을 읽기 어렵고, 무심코 갱신하면 버그를 통과시킵니다. 작은 직렬화 결과에만 쓰세요.

**외부 서비스는 계약 테스트로.** 결제·메일 API는 샌드박스가 있으면 실제로, 없으면 모의 응답으로 검증합니다. 응답 스키마가 바뀌면 테스트가 먼저 알려 줍니다.

**관측 가능성과 연결.** 테스트에서 요청 ID·에러 코드를 검증하면 로그·대시보드와 같은 언어를 쓰게 됩니다.

**테스트 실행 시간 예산.** 단위 테스트 전체는 수 초, 통합 테스트는 수십 초를 목표로 합니다. 그보다 느려지면 무엇이 느린지 측정하세요.

▶ 오른쪽 IDE의 `examples/01_node_test.ts` 를 실행해 보세요. `describe`·`it`·`beforeEach`, 경계값 테이블, 비동기 검증을 확인합니다. 이어서 `examples/02_fakes_spies.ts` 에서 스파이·가짜 시계·의존성 주입을, `examples/03_type_tests.ts` 에서 `Equal`·`Expect`·`@ts-expect-error` 기반 타입 테스트를 확인하세요.

## 정리

- 테스트의 목적은 변경이 기존 동작을 깨뜨리지 않았음을 빠르게 아는 것입니다.
- `node:test`와 `assert/strict`로 프레임워크 없이 단위 테스트를 작성할 수 있습니다.
- 더미·스텁·스파이·가짜·목은 역할이 다르며, 검증하려는 대상에 따라 선택합니다.
- 시간·랜덤·네트워크·DB는 주입하거나 가짜로 바꿔 결정적인 테스트를 만듭니다.
- HTTP는 `app.request()`·`inject()`, DB는 인메모리로 통합 테스트를 구성합니다.
- 타입 계약은 `tsc --noEmit`과 `Equal`·`@ts-expect-error`로 검증합니다.
- 커버리지는 목표가 아니라 빈 영역을 찾는 도구이며, 불안정한 테스트는 시간·순서·공유 상태에서 주로 발생합니다.

실습 과제(`exercise.ts`)에서는 `createSpy`와 `createOrderService`를 구현합니다. 스파이의 호출 기록, 검증 실패 시 부수효과 차단, 저장 실패 시 알림 미발송, 주입된 시계·ID 생성기 사용을 채점합니다.

## 다음 강의 예고

테스트로 안전망을 만들었으니, 이제 성능을 측정할 차례입니다. [성능과 워커](/courses/typescript/06-node-backend/05-performance-workers)에서는 이벤트 루프를 막는 코드를 찾아내고, `worker_threads`로 CPU 작업을 분리하며, 프로파일링과 메모리 누수 진단을 다룹니다.

## 더 읽을거리

- [Node.js — Test runner](https://nodejs.org/api/test.html)
- [Node.js — assert](https://nodejs.org/api/assert.html)
- [Node.js — Mocking](https://nodejs.org/api/test.html#mocking)
- [Vitest 문서](https://vitest.dev/)
- [Test Doubles — Martin Fowler](https://martinfowler.com/bliki/TestDouble.html)
- [TypeScript — @ts-expect-error](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-3-9.html#-ts-expect-error-comments)
