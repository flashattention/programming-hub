---
title: "에러 처리와 브랜드 타입"
summary: "예상된 실패를 예외 대신 값으로 표현하는 Result 패턴과, 검증된 값을 도메인 타입으로 승격하는 브랜드 타입을 배웁니다. 오류 분류·cause 보존·HTTP 매핑, 브랜드의 한계와 스마트 생성자, Result 를 남용하지 않는 기준을 다룹니다."
duration: 60
level: 중급
tags: [typescript, error-handling, result, branded-types, domain-modeling]
requiresKey: false
objectives:
  - "예외를 던질 실패와 Result 로 돌려줄 실패를 구분해 설계할 수 있다"
  - "Result<T, E> 와 map·flatMap·unwrapOr·match 를 구현하고 체이닝할 수 있다"
  - "브랜드 타입과 스마트 생성자로 검증된 문자열·금액을 도메인 타입으로 승격할 수 있다"
  - "AppError 계층과 cause 로 오류를 분류하고 HTTP 응답으로 안전하게 매핑할 수 있다"
  - "Result·브랜드 타입을 남용하지 않고, 로그·보안·사용자 메시지 관점에서 판단할 수 있다"
---

## 왜 필요한가요?

주문을 조회하는 함수가 실패하는 경우는 다양합니다. 주문이 없을 수도 있고, 데이터베이스 연결이 끊겼을 수도 있으며, 입력 ID 형식이 틀렸을 수도 있습니다. 모두 `throw` 로 처리하면 호출자는 어떤 실패가 **예상된 것**이고 어떤 것이 **버그**인지 구분하기 어렵습니다.

```ts
async function getOrder(id: string): Promise<Order> {
  if (!id.startsWith("A-")) throw new Error("잘못된 ID");
  const order = await db.findOrder(id);
  if (!order) throw new Error("없음");
  return order;
}
```

호출하는 쪽은 `try/catch` 로 모든 것을 한 덩어리로 잡습니다. "없음"은 정상적인 비즈니스 흐름인데도 예외가 되고, 타입 시스템은 이 함수가 어떤 이유로 실패하는지 알려 주지 않습니다. 반면 검증되지 않은 문자열이 `orderId` 자리에 들어가는 문제는 컴파일러가 막아 주지 않습니다.

이번 강의는 두 가지 도구를 다룹니다. **Result 패턴**은 예상된 실패를 값으로 만들어 호출자가 명시적으로 처리하게 하고, **브랜드 타입**은 "검증을 통과한 값"을 타입으로 표시해 잘못된 값이 도메인 깊숙이 들어오는 것을 막습니다. 둘을 함께 쓰면 "검증 → 도메인 타입 → 실패 값"의 흐름을 타입으로 표현할 수 있습니다.

## 핵심 개념 1: 예외와 Result

예외는 **프로그래머의 실수나 복구할 수 없는 상황**에 적합합니다. 배열 범위를 벗어난 접근, 필수 의존성 누락, 불변 조건 위반처럼 "이 상황이 발생하면 코드를 고쳐야 하는" 경우입니다.

Result 는 **예상된 실패**에 적합합니다. 주문 없음, 재고 부족, 결제 거절, 유효성 검사 실패처럼 정상적인 비즈니스 흐름의 일부인 경우입니다.

| 실패 유형 | 예 | 표현 |
|---|---|---|
| 예상된 실패 | 없음·검증·충돌·한도 초과 | `Result<T, E>` |
| 프로그래머 오류 | 잘못된 인자·불변 조건 위반 | `throw` |
| 인프라 오류 | DB 연결 끊김·타임아웃 | `throw` 후 상위에서 재시도/변환 |
| 취소 | `AbortSignal` | `throw` 또는 Result |

```ts
type Result<T, E> = { ok: true; value: T } | { ok: false; error: E };

function ok<T>(value: T): Result<T, never> {
  return { ok: true, value };
}
function err<E>(error: E): Result<never, E> {
  return { ok: false, error };
}
```

`Result` 는 판별 유니온입니다. `result.ok` 로 좁히면 `value` 또는 `error` 에만 접근할 수 있습니다.

```ts
function parseQuantity(input: string): Result<number, "not_a_number" | "negative" | "too_many"> {
  const value = Number(input);
  if (!Number.isFinite(value)) return err("not_a_number");
  if (value < 0) return err("negative");
  return ok(value);
}

const result = parseQuantity("21");
if (result.ok) {
  console.log(result.value * 2);
} else {
  console.log(result.error);
}
```

### 체이닝

Result 를 계속 `if` 로 풀면 코드가 중첩됩니다. `map`·`flatMap`·`unwrapOr`·`match` 같은 조합기를 쓰면 흐름이 평평해집니다.

```ts
function map<T, U, E>(result: Result<T, E>, fn: (value: T) => U): Result<U, E> {
  return result.ok ? ok(fn(result.value)) : result;
}
function flatMap<T, U, E>(result: Result<T, E>, fn: (value: T) => Result<U, E>): Result<U, E> {
  return result.ok ? fn(result.value) : result;
}
function unwrapOr<T, E>(result: Result<T, E>, fallback: T): T {
  return result.ok ? result.value : fallback;
}
```

`map` 은 성공 값만 변환하고, `flatMap` 은 Result 를 돌려주는 함수를 이어 줍니다. 실패는 자동으로 단락(short-circuit)됩니다.

```ts
const quantity = parseQuantity("50");
const checked = flatMap(quantity, (value) =>
  value > 30 ? err("too_many" as const) : ok(value),
);
```

이 패턴을 **철도 지향 프로그래밍(railway oriented programming)** 이라고 부르기도 합니다. 성공 선로와 실패 선로가 있고, 실패는 분기 없이 끝까지 전달됩니다.

```mermaid
flowchart LR
    A["입력"] --> B{"검증 1"}
    B -->|"성공"| C{"검증 2"}
    B -->|"실패"| E["Result.err"]
    C -->|"성공"| D["Result.ok"]
    C -->|"실패"| E
    D --> F["다음 단계"]
    E --> G["호출자가 명시적으로 처리"]
```

### 비동기 Result

Promise 와 결합할 때는 `Promise<Result<T, E>>` 를 씁니다. 예외를 던지는 `async` 함수와 달리, 실패가 반환 타입에 드러납니다.

```ts
async function loadStock(sku: string): Promise<Result<number, "not_found" | "timeout">> {
  if (sku === "XX-0000") return err("not_found");
  return ok(12);
}
```

`Promise.all` 로 여러 Result 를 모을 때는 실패를 모으는 정책을 정해야 합니다. 첫 실패에서 멈출지, 모든 실패를 모을지에 따라 구현이 달라집니다.

## 핵심 개념 2: 브랜드 타입

TypeScript 는 구조적 타입 시스템이라 `string` 과 `UserId` 가 서로 대입 가능합니다.

```ts
type UserId = string;
type OrderId = string;

function cancelOrder(userId: UserId, orderId: OrderId) {}
cancelOrder(orderId, userId);   // 컴파일러가 막지 못합니다
```

브랜드 타입(branded type)은 `string` 에 고유한 표식을 붙여 구분합니다.

```ts
declare const brand: unique symbol;
type Brand<T, B extends string> = T & { readonly [brand]: B };

type UserId = Brand<string, "UserId">;
type OrderId = Brand<string, "OrderId">;
```

이제 `UserId` 는 `string` 에 대입할 수 있지만, 일반 `string` 은 `UserId` 에 대입할 수 없습니다.

```ts
// @ts-expect-error — 검증되지 않은 문자열은 UserId 가 아닙니다
const raw: UserId = "U-1001";
```

### 스마트 생성자

브랜드 타입은 아무 문자열이나 단언으로 만들 수 있으므로, **생성자를 하나만** 두고 검증을 통과한 값만 브랜드로 만듭니다.

```ts
function asUserId(input: string): Result<UserId, string> {
  if (!/^U-\d{4,}$/.test(input)) return err("사용자 ID 형식이 아닙니다");
  return ok(input as UserId);
}
```

이 함수가 유일한 입구라면, 도메인 내부의 `UserId` 는 검증되었다고 믿을 수 있습니다. [런타임 검증](/courses/typescript/05-practical-typescript/02-runtime-validation)의 스키마와 결합하면 경계에서 검증하고 브랜드로 승격하는 흐름이 됩니다.

```ts
type Email = Brand<string, "Email">;
function asEmail(input: string): Result<Email, string> {
  const normalized = input.trim().toLowerCase();
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(normalized)) return err("이메일 형식이 아닙니다");
  return ok(normalized as Email);
}
```

브랜드는 문자열뿐 아니라 숫자에도 쓸 수 있습니다. `Cents = Brand<number, "Cents">` 로 단위를 구분하면 "원"과 "센트"를 섞는 실수를 막을 수 있습니다.

```ts
type Cents = Brand<number, "Cents">;
function addCents(a: Cents, b: Cents): Cents {
  return (a + b) as Cents;
}
```

### 브랜드의 한계

- **런타임에 흔적이 없습니다.** `UserId` 는 실행 중 그냥 문자열입니다. `typeof` 로 구분할 수 없습니다.
- **단언으로 우회할 수 있습니다.** `value as UserId` 는 검증을 대체하지 않습니다. 코드 리뷰와 린트로 단언을 제한하세요.
- **직렬화·역직렬화 경계에서 다시 검증해야 합니다.** JSON 을 파싱한 값은 브랜드가 아닙니다.
- **과하면 복잡해집니다.** 모든 문자열을 브랜드로 만들면 코드가 시끄러워집니다. ID·이메일·금액·SKU 처럼 **섞이면 실제 버그가 나는 값**에만 쓰세요.

## 핵심 개념 3: 오류 분류와 cause

예외를 쓸 때는 오류를 분류해 상위에서 일관되게 처리합니다.

```ts
type ErrorCode = "NOT_FOUND" | "VALIDATION" | "CONFLICT" | "INTERNAL";

class AppError extends Error {
  readonly code: ErrorCode;
  readonly status: number;
  readonly details?: unknown;

  constructor(message: string, options: { code: ErrorCode; status: number; details?: unknown; cause?: unknown }) {
    super(message, { cause: options.cause });
    this.name = new.target.name;
    this.code = options.code;
    this.status = options.status;
    this.details = options.details;
  }
}
```

`cause` 는 원래 오류를 보존합니다. 로그와 디버깅에 중요합니다.

```ts
try {
  await db.query(sql);
} catch (cause) {
  throw new AppError("주문 조회에 실패했습니다", {
    code: "INTERNAL",
    status: 500,
    cause,
  });
}
```

`catch` 변수는 `unknown` 이므로 좁혀야 합니다.

```ts
function toHttpResponse(error: unknown) {
  if (error instanceof AppError) {
    return { status: error.status, body: { code: error.code, message: error.message } };
  }
  return { status: 500, body: { code: "INTERNAL", message: "서버 오류가 발생했습니다" } };
}
```

내부 오류 메시지와 스택을 클라이언트에 그대로 보내지 않습니다. SQL·파일 경로·토큰이 노출될 수 있습니다. 사용자에게는 안전한 메시지를, 로그에는 상세 정보와 `cause` 를 남깁니다.

### 도메인 오류를 값으로

HTTP 경계에서는 예외를 매핑하지만, 도메인 내부에서는 오류를 판별 유니온으로 표현할 수 있습니다.

```ts
type DomainError =
  | { type: "not_found"; id: string }
  | { type: "validation"; field: string; message: string }
  | { type: "conflict"; currentVersion: number };
```

이렇게 하면 호출자가 `switch` 로 빠짐없이 처리하게 만들 수 있고, 오류에 필요한 데이터를 타입으로 실을 수 있습니다. 예외는 경계에서 한 번 변환하고, 내부는 값으로 다루는 설계가 일관적입니다.

## 핵심 개념 4: Result와 브랜드의 결합

두 도구를 결합하면 "검증 실패는 Result, 성공 값은 브랜드"라는 흐름이 됩니다.

```ts
type UserId = Brand<string, "UserId">;
type UserIdError = "empty" | "format";

function parseUserId(input: string): Result<UserId, UserIdError> {
  if (input.trim() === "") return err("empty");
  if (!/^U-\d{4,}$/.test(input)) return err("format");
  return ok(input as UserId);
}

function findUser(id: UserId) { /* 검증된 ID 만 받습니다 */ }
```

호출자는 `parseUserId` 의 결과를 확인한 뒤에만 `findUser` 를 호출할 수 있습니다. `findUser` 내부에서는 다시 형식을 검사할 필요가 없습니다. 검증이 경계로 밀려나고, 도메인 코드가 단순해집니다.

```mermaid
flowchart LR
    A["외부 문자열"] --> B["스키마/스마트 생성자"]
    B -->|"실패"| C["Result.err"]
    B -->|"성공"| D["브랜드 타입 UserId"]
    D --> E["도메인 함수"]
    E -->|"예상된 실패"| C
    E -->|"성공"| F["Result.ok"]
```

## 핵심 개념 5: 남용하지 않는 기준

Result 와 브랜드 타입은 강력하지만, 모든 곳에 쓰면 코드가 무거워집니다.

| 상황 | 권장 |
|---|---|
| 주문 없음·재고 부족·결제 거절 | `Result` |
| 잘못된 인자·불변 조건 위반 | `throw` |
| 모든 함수의 반환을 Result 로 | 지양. 경계와 도메인 실패에만 |
| 모든 문자열을 브랜드로 | 지양. 섞이면 버그가 나는 값만 |
| 내부 오류 메시지 그대로 노출 | 지양. 안전한 메시지 + 로그 |
| `as UserId` 남발 | 지양. 스마트 생성자만 허용 |

**Result 를 쓰면 호출자가 매번 분기해야 합니다.** 이는 의도된 비용입니다. 실패를 무시할 수 없게 만들기 때문입니다. 하지만 정말 예외적인 상황까지 Result 로 만들면 코드가 장황해집니다. "호출자가 복구해야 하는 실패"에만 쓰세요.

**브랜드 타입은 문서화 효과도 있습니다.** `findUser(id: UserId)` 는 "이 함수는 검증된 ID 를 받는다"는 계약을 시그니처에 드러냅니다. 주석보다 강하고, 컴파일러가 강제합니다.

**로그와 관측성.** Result 실패를 로그로 남길 때는 오류 코드·경로·요청 ID를 구조화해 남깁니다. 사용자 메시지와 운영 로그를 분리하세요. 민감 정보는 마스킹합니다.

**테스트.** Result 는 성공·실패 양쪽을 테스트하기 쉽습니다. 브랜드는 스마트 생성자의 경계값(빈 문자열, 형식 오류, 정상)을 테이블로 검증하세요.

▶ 오른쪽 IDE의 `examples/01_result.ts` 를 실행해 보세요. `map`·`flatMap`·`unwrapOr`·`match` 와 비동기 Result, 실패 수집을 확인합니다. 이어서 `examples/02_branded.ts` 에서 UserId·Email·Cents 스마트 생성자를, `examples/03_errors.ts` 에서 AppError 분류와 HTTP 매핑을 실행해 보세요.

## 실무에서는

**API 경계.** 요청 본문은 스키마로 검증하고, 도메인 오류는 Result 로, 인프라 오류는 예외로 다룹니다. 최상위 에러 핸들러에서 AppError 를 HTTP 응답으로 변환합니다.

**결제·재고.** 결제 거절, 잔액 부족, 재고 부족은 예외가 아니라 정상적인 결과입니다. Result 로 표현하면 UI 가 각 경우에 맞는 안내를 보여 줄 수 있습니다.

**ID 혼동 방지.** `UserId`·`OrderId`·`Sku` 를 브랜드로 구분하면 함수 인자 순서를 바꿔 호출하는 실수를 컴파일에서 잡습니다.

**마이그레이션.** 기존 예외 기반 코드를 한 번에 Result 로 바꾸지 않습니다. 경계에서 예외를 Result 로 변환하는 어댑터를 두고, 점진적으로 도메인 내부를 옮깁니다.

**관측성.** 오류 코드를 대시보드 지표로 사용합니다. `NOT_FOUND` 급증은 데이터 문제, `INTERNAL` 급증은 인프라 문제일 수 있습니다. 코드가 곧 운영 신호가 됩니다.

## 정리

- 예상된 실패는 `Result<T, E>` 로, 프로그래머 오류·인프라 오류는 예외로 다룹니다.
- Result 는 판별 유니온이며 `map`·`flatMap`·`unwrapOr`·`match` 로 체이닝합니다.
- `flatMap` 은 실패에서 함수를 호출하지 않아 자동으로 단락됩니다.
- 브랜드 타입은 `string`·`number` 에 고유 표식을 붙여 도메인 값을 구분합니다.
- 스마트 생성자 하나만 브랜드를 만들게 하고, 검증을 통과한 값만 승격합니다.
- 브랜드는 런타임에 사라지고 단언으로 우회할 수 있으므로 경계 검증과 함께 씁니다.
- `AppError` 계층과 `cause` 로 오류를 분류하고, HTTP 응답에는 안전한 메시지만 보냅니다.
- Result·브랜드는 경계와 도메인 실패에 집중하고, 모든 함수에 기계적으로 적용하지 않습니다.

실습 과제(`exercise.ts`)에서는 `map`·`flatMap`·`unwrapOr`, `asUserId` 스마트 생성자, `toHttpError` 매핑을 완성합니다. 채점은 성공·실패 전달, 브랜드 검증, 오류 분류를 확인합니다.

## 다음 강의 예고

이제 값과 오류를 타입으로 다루는 법을 익혔습니다. 다음 강의 [클래스 실무](/courses/typescript/05-practical-typescript/04-classes-decorators-di)에서는 클래스의 접근 제한자·추상 클래스·표준 데코레이터와 의존성 주입을 다룹니다. 이번 강의의 Result·브랜드 타입을 서비스 계층에 적용하는 방법도 이어집니다.

## 더 읽을거리

- [TypeScript Handbook — Discriminated Unions](https://www.typescriptlang.org/docs/handbook/2/narrowing.html#discriminated-unions)
- [TypeScript Handbook — Branded Types](https://www.typescriptlang.org/docs/handbook/2/narrowing.html)
- [MDN — Error cause](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Error/cause)
- [Node.js — Error handling](https://nodejs.org/api/errors.html)
