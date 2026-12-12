---
title: "유니온과 내로잉"
summary: "\"문자열 또는 숫자\", \"주문 또는 undefined\" 처럼 여러 가능성을 가진 값을 유니온 타입으로 표현하고, 조건문으로 가능성을 하나씩 걸러 내는 내로잉(narrowing)을 배웁니다. typeof·in·instanceof·동등 비교 같은 내장 검사와 직접 만드는 타입 가드·단언 함수로, 외부에서 들어온 값을 안전하게 다룰 수 있게 됩니다."
duration: 50
level: 초급
tags: [typescript, union, narrowing, type-guard, assertion-function]
requiresKey: false
objectives:
  - 리터럴 타입과 유니온으로 "가능한 값의 집합"을 표현하고, 유니온 값에서 바로 쓸 수 있는 연산이 무엇인지 설명할 수 있다
  - typeof·참/거짓 검사·동등 비교·in·instanceof·Array.isArray 로 유니온을 좁힐 수 있다
  - 참/거짓 검사가 0 과 빈 문자열을 함께 걸러 내는 함정을 피할 수 있다
  - value is T 반환 타입으로 사용자 정의 타입 가드를 작성하고, 가드가 거짓말할 때의 위험을 설명할 수 있다
  - asserts 단언 함수로 검증과 내로잉을 한 번에 처리할 수 있다
---

## 왜 필요한가요?

결제 금액을 받는 함수를 생각해 봅시다. 웹 폼에서는 `"36,000"` 같은 문자열이, 내부 시스템에서는 `36000` 같은 숫자가, 아직 입력이 안 된 경우에는 `null` 이 들어옵니다. 고객 연락처는 이메일일 수도 전화번호일 수도 있고, 결제 결과는 성공일 수도 실패일 수도 있습니다.

실제 데이터는 이렇게 **"여러 가능성 중 하나"** 인 경우가 많습니다. JavaScript 에서는 이런 값을 받아 `amount.replace(",", "")` 를 호출했다가 숫자가 들어온 날 `amount.replace is not a function` 으로 터집니다. 가능성을 모두 처리했는지 기억하는 일이 전적으로 사람에게 맡겨져 있기 때문입니다.

TypeScript 는 이 "여러 가능성"을 **유니온(union) 타입**으로 적게 하고, 코드가 `if` 로 확인할 때마다 남은 가능성을 추적합니다. 이것이 **내로잉(narrowing, 좁히기)** 입니다. 확인하지 않은 가능성이 남아 있으면 컴파일러가 막고, 확인을 마친 분기 안에서는 그 타입의 메서드를 자유롭게 쓰게 해 줍니다. 이 강의를 마치면 외부에서 들어온 "무엇인지 모르는 값"을 안전한 타입으로 바꾸는 코드를 쓸 수 있습니다.

## 핵심 개념 1: 유니온과 리터럴 타입

유니온 타입은 `|` 로 타입을 나열해 "이 중 하나"를 뜻합니다.

```ts
type AmountInput = string | number | null;
type OrderStatus = "pending" | "paid" | "shipped";   // 리터럴 타입의 유니온
type Contact = { email: string } | { phone: string };
```

[앞 강의](/courses/typescript/03-type-system-basics/01-inference-annotations)에서 본 리터럴 타입을 유니온으로 묶으면 "정해진 값들 중 하나"가 됩니다. 문자열을 아무거나 받는 `string` 보다 훨씬 정확해서, `"piad"` 같은 오타는 컴파일 단계에서 잡힙니다. 사실 [객체 타입](/courses/typescript/03-type-system-basics/02-interfaces-structural)에서 본 선택 프로퍼티의 `string | undefined` 와 `boolean`(=`true | false`)도 유니온입니다.

### 유니온 값으로 바로 할 수 있는 것은 "공통 부분"뿐

```ts
function show(input: string | number) {
  input.toString();      // 됨 — string 과 number 둘 다 toString 이 있음
  input.toUpperCase();   // 오류: Property 'toUpperCase' does not exist on type 'string | number'.
}
```

유니온 값은 **모든 가능성에서 안전한 연산만** 허용됩니다. `input` 이 실제로 숫자일 수도 있으니 `toUpperCase` 는 막힙니다. 그래서 유니온을 받은 코드는 거의 항상 "지금 어느 쪽인지" 확인하는 단계를 거칩니다. 그 확인이 내로잉입니다.

> [!NOTE]
> 유니온은 "값의 집합의 합집합"입니다. `string | number` 는 모든 문자열과 모든 숫자를 담은 집합이므로 값의 입장에서는 넓지만, **그 값으로 할 수 있는 일**은 두 집합 모두에 통하는 것으로 줄어듭니다. 타입이 넓을수록 받을 수 있는 값은 많고 할 수 있는 일은 적다는 반비례 관계를 기억해 두면, 이후의 타입 시스템 내용이 훨씬 쉽게 읽힙니다.

## 핵심 개념 2: 내장 검사로 좁히기

TypeScript 는 JavaScript 의 평범한 조건문을 읽고 분기마다 타입을 좁힙니다. 새 문법을 배우는 것이 아니라 **이미 쓰던 검사를 컴파일러가 이해한다**는 것이 핵심입니다.

```mermaid
flowchart TD
    A["input: string | number | null"] --> B{"input === null ?"}
    B -->|예| N["null → 0 을 돌려준다"]
    B -->|아니오| C["string | number"]
    C --> D{"typeof input === 'number' ?"}
    D -->|예| E["number → 그대로 사용"]
    D -->|아니오| F["string → 쉼표 제거 후 Number()"]
```

### typeof — 원시 타입 구분

```ts
function normalizeAmount(input: string | number | null): number {
  if (input === null) return 0;                 // 이후 input: string | number
  if (typeof input === "number") return input;  // 이 분기 안: number
  return Number(input.replaceAll(",", ""));     // 남은 것: string
}
```

`return` 으로 분기를 빠져나가면 그 아래 코드에서는 걸러진 가능성이 사라집니다. 이렇게 **일찍 돌려보내는(early return)** 구조가 내로잉과 잘 맞습니다. `typeof` 는 `"string"`, `"number"`, `"boolean"`, `"bigint"`, `"symbol"`, `"undefined"`, `"function"`, `"object"` 를 구분합니다.

> [!CAUTION]
> `typeof null` 은 `"object"` 입니다(JavaScript 초기의 버그가 굳어진 것). 그래서 `typeof value === "object"` 만으로는 객체라고 확신할 수 없고, TypeScript 도 그 분기에 `null` 을 남겨 둡니다. 객체인지 확인할 때는 `value !== null && typeof value === "object"` 로 씁니다.

### 참/거짓 검사와 그 함정

```ts
function greet(name: string | undefined) {
  if (name) return `안녕하세요, ${name}님`;   // name: string
  return "안녕하세요, 고객님";
}
```

`if (name)` 은 `undefined` 를 걸러 주어 편리하지만, [값과 변수](/courses/typescript/01-getting-started/02-values-variables)에서 본 "거짓 같은 값"인 빈 문자열 `""` 과 `0` 도 함께 걸러 냅니다. 수량·금액·할인율처럼 **0 이 정상 값인** 데이터에서는 버그가 됩니다.

```ts
function discountLabel(rate: number | undefined) {
  if (!rate) return "할인 정보 없음";   // rate 가 0 이어도 여기로 옵니다 — 버그
  return `${rate}% 할인`;
}
```

`null`·`undefined` 만 거르고 싶다면 `rate === undefined` 처럼 명시적으로 비교하거나, `rate ?? 기본값` 을 씁니다. 타입 검사는 두 방식 모두 통과하므로 컴파일러가 이 실수를 잡아 주지 않는다는 점이 무섭습니다.

### 동등 비교 — 리터럴 좁히기

`===`·`!==` 비교와 `switch` 도 타입을 좁힙니다. `if (status === "paid")` 안에서 `status` 는 `"paid"` 이고, `switch (typeof x)` 의 각 `case` 에서도 좁혀집니다.

### in — 프로퍼티가 있는가

모양이 다른 객체들의 유니온은 `in` 으로 구분합니다.

```ts
type Contact = { email: string } | { phone: string };

function contactLine(contact: Contact): string {
  if ("email" in contact) return `메일: ${contact.email}`;   // { email: string }
  return `전화: ${contact.phone}`;                          // { phone: string }
}
```

### instanceof 와 Array.isArray — 클래스와 배열

```ts
function toDate(value: Date | string): Date {
  return value instanceof Date ? value : new Date(value);
}

function toList(tags: string | string[]): string[] {
  return Array.isArray(tags) ? tags : [tags];
}
```

`instanceof` 는 [프로토타입과 클래스](/courses/typescript/02-javascript-core/02-prototypes-classes)에서 본 프로토타입 체인 검사이고, 클래스로 만든 값(`Date`, `Error`, 직접 만든 에러 클래스)에 씁니다. `{ email: string }` 같은 객체 타입은 실행 중에 존재하지 않으므로 `instanceof` 를 쓸 수 없습니다. 이럴 때 `in` 을 씁니다.

▶ 오른쪽 IDE의 `examples/01_builtin_narrowing.ts` 를 실행해 보세요. 금액 정규화, 연락처 표시, 날짜 변환을 내로잉으로 구현하고, 참/거짓 검사가 0 을 잘못 거르는 모습을 출력으로 확인합니다.

## 핵심 개념 3: 사용자 정의 타입 가드

내장 검사로 충분하지 않은 경우가 있습니다. 대표적인 것이 외부에서 들어온 값, 즉 JSON 응답이나 사용자 입력입니다. 이런 값의 타입은 **`unknown`** 으로 받습니다. `unknown` 은 "무엇이든 될 수 있지만 아직 확인하지 않은 값"이라는 뜻으로, 확인하기 전에는 프로퍼티 접근도 메서드 호출도 허용되지 않습니다(자세한 것은 [any·unknown·never와 단언](/courses/typescript/03-type-system-basics/06-any-unknown-never)에서 다룹니다). 문자열이 주문 상태 중 하나인지 확인하는 코드를 여러 곳에서 쓴다면 함수로 빼고 싶을 것입니다.

```ts
const ORDER_STATUSES = ["pending", "paid", "shipped"] as const;
type OrderStatus = (typeof ORDER_STATUSES)[number];

function isOrderStatus(value: unknown): value is OrderStatus {
  return typeof value === "string" && (ORDER_STATUSES as readonly string[]).includes(value);
}

function handle(raw: unknown) {
  if (isOrderStatus(raw)) {
    raw;   // OrderStatus 로 좁혀짐
  }
}
```

반환 타입 자리의 `value is OrderStatus` 를 **타입 서술어(type predicate)** 라고 하고, 이런 함수를 **타입 가드(type guard)** 라고 부릅니다. 함수가 `true` 를 돌려주면 호출한 쪽에서 인자가 `OrderStatus` 로 좁혀집니다. 반환 타입을 그냥 `boolean` 으로 적으면 결과는 같은 `true`/`false` 이지만 **좁히기 정보가 함수 경계에서 사라집니다.** 호출한 쪽의 `raw` 는 여전히 `unknown` 입니다.

> [!TIP]
> TypeScript 5.5 부터는 간단한 경우 타입 서술어를 추론해 줍니다. `orders.map(findCustomer).filter((c) => c !== undefined)` 의 결과는 `(Customer | undefined)[]` 가 아니라 `Customer[]` 입니다. 화살표 함수 `(x: string | number) => typeof x === "number"` 의 타입도 `(x: string | number) => x is number` 로 추론됩니다. 단, `filter(Boolean)` 은 여전히 좁혀지지 않으니 `c !== undefined` 처럼 비교식을 직접 쓰세요.

### 타입 가드는 거짓말할 수 있다

타입 서술어는 **컴파일러가 검증하지 않는 약속**입니다. 다음 코드는 타입 검사를 통과합니다.

```ts
function isEmail(value: unknown): value is string {
  return typeof value === "number";   // 틀린 구현이지만 오류가 나지 않습니다
}
```

컴파일러는 함수 본문이 정말로 그 타입을 확인하는지 따지지 않고, `true` 가 나오면 서술어를 믿습니다. 틀린 가드는 틀린 타입을 퍼뜨리고, 오류는 엉뚱한 곳에서 실행 중에 납니다. 그래서 타입 가드는 짧고 단순하게 쓰고, **반드시 테스트**합니다. 이번 과제의 채점이 타입뿐 아니라 실행 결과까지 여러 입력으로 확인하는 이유입니다.

## 핵심 개념 4: 단언 함수(assertion function)

타입 가드는 `if` 와 함께 쓰여 "맞으면 이쪽, 아니면 저쪽"으로 나눕니다. 그런데 검증에서 실패하면 더 진행할 이유가 없는 경우가 많습니다. 설정 값이 없으면 서버를 시작할 수 없고, 요청 본문의 필수 필드가 없으면 400 으로 끝냅니다. 이럴 때는 **실패하면 던지고, 통과하면 그 뒤 코드 전체에서 타입이 좁혀지는** 함수가 편합니다.

```ts
function assertIsString(value: unknown, name: string): asserts value is string {
  if (typeof value !== "string") {
    throw new TypeError(`${name} 은(는) 문자열이어야 합니다. 받은 값: ${String(value)}`);
  }
}

function readOrderId(body: { orderId?: unknown }) {
  assertIsString(body.orderId, "orderId");
  return body.orderId.toUpperCase();   // 이 줄부터 body.orderId 는 string
}
```

반환 타입 `asserts value is string` 은 "이 함수가 정상적으로 끝났다면 `value` 는 `string` 이다"라는 뜻입니다. 조건 하나를 단언하는 `asserts condition` 형태도 있습니다.

```ts
function invariant(condition: unknown, message: string): asserts condition {
  if (!condition) throw new Error(message);
}

const apiKey = process.env.PAYMENT_API_KEY;   // string | undefined
invariant(apiKey, "PAYMENT_API_KEY 가 설정되지 않았습니다");
apiKey.length;                                 // string
```

`node:assert` 의 `assert.ok(value)` 도 이런 단언 함수로 타입이 정의되어 있어서, 테스트 코드에서 `assert.ok(order)` 뒤에는 `order` 가 좁혀집니다.

> [!WARNING]
> 단언 함수를 화살표 함수로 만들어 `const` 에 담으면, 변수에 타입을 명시하지 않는 한 호출 지점에서 `error TS2775: Assertions require every name in the call target to be declared with an explicit type annotation.` 이 납니다. 단언 함수는 `function` 선언으로 만드는 것이 가장 간단합니다.

| | 타입 가드 `value is T` | 단언 함수 `asserts value is T` |
|---|---|---|
| 반환 | `boolean` | 없음(`void`), 실패 시 예외 |
| 쓰는 모양 | `if (isX(v)) { ... }` | `assertX(v);` 다음 줄부터 좁혀짐 |
| 어울리는 상황 | 두 경우 모두 처리할 때(필터링, 분기) | 실패하면 진행할 수 없을 때(입력 검증, 불변 조건) |

▶ `examples/02_type_guards.ts` 를 실행해 보세요. 외부 JSON 을 `unknown` 으로 받아 타입 가드로 걸러 내고, 단언 함수로 필수 값을 검증하는 흐름과, 거짓말하는 가드가 어떻게 실행 중 오류를 만드는지 확인합니다.

## 핵심 개념 5: 내로잉이 풀리는 곳

좁혀진 타입은 영원하지 않습니다. 컴파일러가 "그 사이에 값이 바뀌었을 수 있다"고 판단하면 좁히기를 버립니다. 대표적인 것이 **콜백 안에서 나중에 다시 대입되는 `let` 변수나 객체 프로퍼티를 읽는** 경우입니다.

```ts
let couponCode: string | undefined = readCoupon();

if (couponCode) {
  items.forEach(() => {
    couponCode.length;   // 오류: 'couponCode' is possibly 'undefined'.
  });
}
couponCode = undefined;  // 아래쪽 어딘가에서 다시 대입한다
```

콜백이 **언제** 실행될지 컴파일러는 알 수 없습니다. `forEach` 는 바로 실행하지만 `setTimeout` 에 넘긴 콜백이라면 맨 아래 대입이 먼저 일어날 수도 있습니다. 그래서 콜백을 만든 뒤에 다시 대입되는 변수는 좁히기를 믿지 않습니다. 반대로 TypeScript 5.4 부터는 **콜백을 만든 이후에 대입이 없는** `let` 변수와 매개변수라면 좁혀진 타입을 유지해 줍니다. 위 코드에서 마지막 줄을 지우면 오류도 사라집니다.

객체 프로퍼티(`order.memo`)는 다른 코드가 언제든 바꿀 수 있으므로 콜백 안에서는 항상 좁히기가 풀립니다. 어느 경우든 해결은 같습니다. 좁혀진 값을 `const` 에 담아 쓰면 됩니다(`const code = couponCode;`). `const` 는 다시 대입될 수 없으므로 콜백 안에서도 좁혀진 타입이 유지됩니다.

## 실무에서는

**경계에서 좁히고, 안쪽은 좁은 타입으로.** 외부에서 들어온 값(요청 본문, 환경 변수, `JSON.parse` 결과)은 `unknown` 으로 받아 입구에서 타입 가드·단언 함수로 한 번 검증하고, 그 뒤의 모든 함수는 정확한 타입만 받게 합니다. 안쪽 함수마다 `typeof` 검사를 흩뿌리는 코드는 검사가 빠진 곳이 생기기 쉽습니다. 실무에서는 이 검증을 손으로 쓰는 대신 zod 같은 스키마 라이브러리로 하는 경우가 많고, [런타임 검증](/courses/typescript/05-practical-typescript/02-runtime-validation)에서 다룹니다. 손으로 쓰는 가드의 원리를 알아야 라이브러리가 무엇을 해 주는지도 이해할 수 있습니다.

**`if (value)` 를 쓰기 전에 0 과 `""` 를 떠올리세요.** 코드 리뷰에서 가장 흔하게 발견되는 내로잉 버그입니다. 숫자·문자열 유니온에는 `!== undefined`, `!= null`(null 과 undefined 둘 다), `??` 를 씁니다.

**`as` 로 좁히지 마세요.** `(value as OrderStatus)` 는 확인 없이 "이 타입이라고 치자"는 단언입니다. 내로잉은 실제로 확인한 만큼만 좁히므로 안전하고, `as` 는 틀려도 아무도 알려 주지 않습니다. 확인이 필요하다면 타입 가드를 만드세요.

**유니온이 커지면 판별 필드를 둡니다.** `in` 으로 객체를 구분하는 방식은 프로퍼티가 겹치기 시작하면 금방 헷갈립니다. 모든 경우에 `kind: "email" | "phone"` 같은 공통 필드를 두면 `switch` 하나로 깔끔하게 나눌 수 있는데, 이것이 다음 강의의 주제입니다.

## 정리

- 유니온 `A | B` 는 "둘 중 하나"이고, 유니온 값으로는 모든 가능성에 공통인 연산만 할 수 있습니다.
- `typeof`, `===`/`switch`, `in`, `instanceof`, `Array.isArray`, 참/거짓 검사로 분기마다 타입이 좁혀집니다. `typeof null === "object"` 와, 참/거짓 검사가 `0`·`""` 를 함께 거르는 함정에 주의합니다.
- `value is T` 를 반환하는 타입 가드는 좁히기를 함수 밖으로 전달합니다. 컴파일러가 구현을 검증하지 않으므로 테스트가 필요합니다.
- `asserts value is T`·`asserts condition` 단언 함수는 실패 시 던지고, 통과하면 그 뒤 코드 전체에서 타입을 좁힙니다. `function` 선언으로 만듭니다.
- 콜백 안에서는 `let` 변수의 좁히기가 풀립니다. 좁혀진 값을 `const` 에 담아 씁니다.

실습 과제(`exercise.ts`)에서는 금액 정규화, 연락처 포맷, 주문 상태 타입 가드, 필수 값 단언 함수, 외부 JSON 목록에서 올바른 주문만 골라내는 함수를 구현합니다. 타입 테스트는 가드와 단언 함수가 **실제로 타입을 좁히는지**, 실행 테스트는 **올바르게 판정하는지**를 확인합니다.

## 다음 강의 예고

결제 상태를 `{ status: "success"; receiptId: string } | { status: "failed"; reason: string }` 처럼 모델링하면, `status` 하나만 확인해도 나머지 필드가 무엇인지 확정됩니다. 다음 강의 [판별 유니온](/courses/typescript/03-type-system-basics/04-discriminated-unions)에서는 이 패턴으로 상태를 모델링하고, `never` 를 이용해 처리하지 않은 경우를 컴파일러가 찾아 주게 만드는 방법을 배웁니다.
