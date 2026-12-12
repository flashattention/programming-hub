---
title: "판별 유니온"
summary: "공통 태그 필드 하나로 구분되는 객체 타입들의 유니온, 즉 판별 유니온으로 상태를 모델링합니다. 불리언 플래그와 선택 필드를 늘어놓는 대신 '가능한 상태만 표현할 수 있는' 타입을 설계하고, never 를 이용한 exhaustive 검사로 새 상태가 추가될 때 빠뜨린 처리를 컴파일러가 찾아내게 합니다."
duration: 50
level: 초급
tags: [typescript, union, discriminated-union, narrowing, never, state-modeling]
requiresKey: false
objectives:
  - 판별 유니온의 구성 요소(리터럴 태그, 상태별 필드)를 설명하고 직접 정의할 수 있다
  - 불리언 플래그·선택 필드 모델에서 생기는 "불가능한 상태"를 찾아 판별 유니온으로 바꿀 수 있다
  - switch 와 태그 비교로 유니온을 내로잉하고 상태별 필드에 안전하게 접근할 수 있다
  - never 를 이용한 exhaustive 검사로 처리하지 않은 경우를 컴파일 오류로 만들 수 있다
  - Extract 로 특정 상태만 받는 전이 함수를 타이핑할 수 있다
---

## 왜 필요한가요?

배송 상태를 화면에 보여 주는 코드를 생각해 봅시다. 처음에는 이렇게 시작하기 쉽습니다.

```ts
type Delivery = {
  status: "preparing" | "shipped" | "delivered" | "returned";
  trackingNo?: string;      // 발송된 뒤에만 있음
  deliveredAt?: string;     // 배송 완료 뒤에만 있음
  returnReason?: string;    // 반품됐을 때만 있음
};
```

주석에는 "발송된 뒤에만 있음"이라고 적었지만, 타입은 그 사실을 전혀 모릅니다. 그래서 다음 값들이 모두 타입 검사를 통과합니다.

```ts
const a: Delivery = { status: "preparing", trackingNo: "CJ-1234" };   // 준비 중인데 송장 번호가 있다
const b: Delivery = { status: "shipped" };                              // 발송했는데 송장 번호가 없다
const c: Delivery = { status: "delivered", returnReason: "파손" };      // 배송 완료인데 반품 사유가 있다
```

이런 값을 **불가능한 상태(impossible state)** 라고 합니다. 현실에서는 일어나면 안 되는 조합인데, 타입이 허용하니 언젠가는 코드 어딘가에서 만들어집니다. 그리고 그 값을 읽는 쪽은 매번 `delivery.trackingNo ?? "???"` 처럼 "혹시 없으면" 을 방어해야 합니다. 방어 코드가 쌓일수록 진짜 버그와 불필요한 방어가 구분되지 않습니다.

화면 상태도 같습니다. `isLoading: boolean; error?: string; data?: Order[]` 로 만들면 "로딩 중이면서 에러가 있고 데이터도 있는" 상태가 표현됩니다. 불리언이 세 개면 조합이 여덟 가지인데, 실제로 의미 있는 조합은 서너 개뿐입니다.

이 강의에서 배울 **판별 유니온(discriminated union)** 은 이 문제를 타입 설계로 없앱니다. "상태마다 가지는 데이터가 다르다"는 사실을 그대로 타입에 적어서, 불가능한 상태는 **아예 쓸 수 없게** 만듭니다. TypeScript 실무 코드에서 가장 자주 쓰이는 설계 기법 중 하나입니다.

## 핵심 개념 1: 판별 유니온의 구조

판별 유니온은 세 가지 재료로 만듭니다.

1. 여러 개의 객체 타입이 있고,
2. 모두 **같은 이름의 필드**(태그, tag)를 가지며,
3. 그 필드의 타입이 서로 다른 **리터럴 타입**입니다.

```ts
type Preparing = { status: "preparing" };
type Shipped   = { status: "shipped";   trackingNo: string; carrier: string };
type Delivered = { status: "delivered"; trackingNo: string; deliveredAt: string };
type Returned  = { status: "returned";  reason: string };

type Delivery = Preparing | Shipped | Delivered | Returned;
```

여기서 `status` 가 태그입니다. 판별자(discriminant)라고도 부릅니다. 이름은 자유지만 팀 안에서 하나로 통일하는 것이 좋습니다. `kind`, `type`, `status`, `tag` 가 흔히 쓰입니다.

리터럴 타입과 유니온, `typeof`·`in` 을 이용한 내로잉은 [유니온과 내로잉](/courses/typescript/03-type-system-basics/03-unions-narrowing)에서 배웠습니다. 판별 유니온은 그 위에 한 가지 성질을 더합니다. **태그 값을 비교하는 것만으로 유니온 전체가 한 멤버로 좁혀진다**는 것입니다.

```ts
function label(d: Delivery): string {
  if (d.status === "shipped") {
    // 여기서 d 는 Shipped 입니다. trackingNo 가 string 으로 확실히 있습니다.
    return `${d.carrier} ${d.trackingNo} 배송 중`;
  }
  // 여기서 d 는 Preparing | Delivered | Returned 입니다.
  return d.status;
}
```

이제 앞에서 본 불가능한 상태들은 오류가 됩니다.

```ts
const a: Delivery = { status: "preparing", trackingNo: "CJ-1234" };
// 오류: Object literal may only specify known properties, and 'trackingNo' does not exist in type 'Preparing'.
const b: Delivery = { status: "shipped" };
// 오류: Property 'trackingNo' is missing in type '{ status: "shipped"; }' but required in type 'Shipped'.
```

컴파일러가 `status` 값을 보고 "이 객체는 `Shipped` 가 되려는 것"이라고 판단한 뒤, 그 멤버의 규칙으로 검사한다는 점에 주목하세요. 오류 메시지도 어느 상태의 어떤 필드가 문제인지 정확히 알려 줍니다.

```mermaid
flowchart LR
    D["Delivery<br/>(유니온)"] -->|"status === 'preparing'"| P["Preparing<br/>필드 없음"]
    D -->|"status === 'shipped'"| S["Shipped<br/>trackingNo, carrier"]
    D -->|"status === 'delivered'"| V["Delivered<br/>trackingNo, deliveredAt"]
    D -->|"status === 'returned'"| R["Returned<br/>reason"]
```

### 흔한 실수: 태그가 string 으로 넓혀진다

태그는 반드시 **리터럴 타입**이어야 합니다. 함수에서 객체를 만들어 돌려줄 때 반환 타입을 적지 않으면 태그가 `string` 으로 넓혀져 유니온에 넣을 수 없게 됩니다.

```ts
function start() {
  return { status: "preparing" };          // 추론된 반환 타입: { status: string }
}
const d: Delivery = start();               // 오류: Type '{ status: string; }' is not assignable to type 'Delivery'.
```

해결책은 반환 타입을 `Delivery`(또는 `Preparing`)로 적는 것입니다. 넓히기(widening)가 일어나는 규칙과 `as const` 는 [타입 추론과 애너테이션](/courses/typescript/03-type-system-basics/01-inference-annotations)에서 다뤘습니다. 판별 유니온을 만드는 함수에는 반환 타입을 적는 습관을 들이세요.

▶ 오른쪽 IDE의 `examples/01_modeling_states.ts` 를 실행해 보세요. 불리언 플래그 모델이 허용하는 이상한 값과, 판별 유니온으로 바꾼 뒤 그 값들이 타입 오류가 되는 모습(`@ts-expect-error` 로 표시)을 확인합니다.

## 핵심 개념 2: 상태를 모델링하는 방법

판별 유니온으로 설계할 때는 순서가 중요합니다. 필드부터 나열하지 말고 **상태부터** 나열합니다.

1. 이 값이 가질 수 있는 상태를 모두 적는다. (준비 중, 발송됨, 배송 완료, 반품됨)
2. 상태마다 "이 상태일 때 반드시 있는 데이터"를 적는다.
3. 상태 하나당 객체 타입 하나를 만들고, 태그로 묶는다.

화면의 데이터 요청 상태를 이 순서로 설계하면 다음과 같습니다.

```ts
type OrdersState =
  | { status: "idle" }
  | { status: "loading"; startedAt: number }
  | { status: "success"; orders: Order[]; fetchedAt: number }
  | { status: "error"; message: string; retryable: boolean };
```

`isLoading`, `error?`, `data?` 를 가진 모델은 2 × 2 × 2 = 8가지 조합을 허용했지만, 이 타입은 정확히 4가지만 허용합니다. 그리고 `orders` 에 접근하려면 먼저 `status === "success"` 를 확인해야 하므로, "로딩이 끝나기 전에 데이터를 그린다" 같은 버그가 컴파일 단계에서 막힙니다.

```mermaid
stateDiagram-v2
    [*] --> idle
    idle --> loading: 요청 시작
    loading --> success: 응답 도착
    loading --> error: 실패
    error --> loading: 다시 시도
    success --> loading: 새로고침
```

이 도표의 상자 하나하나가 유니온의 멤버 하나에 대응합니다. 상태 도표를 그릴 수 있다면 판별 유니온으로 옮길 수 있습니다.

같은 원리로 자주 쓰는 모양이 하나 더 있습니다. 실패할 수 있는 작업의 결과입니다.

```ts
type Result =
  | { ok: true; value: number }
  | { ok: false; error: string };
```

태그가 문자열이 아니라 불리언 리터럴 `true`/`false` 여도 판별 유니온이 됩니다. `if (result.ok)` 만으로 `value` 와 `error` 중 어느 쪽이 있는지 확정됩니다. 이 모양은 [에러 처리와 브랜드 타입](/courses/typescript/05-practical-typescript/03-error-handling-branded)에서 Result 패턴으로 확장합니다. 값의 타입을 바꿔 끼울 수 있게 만드는 방법은 다음 강의인 제네릭에서 배웁니다.

> [!TIP]
> 상태마다 필드 이름이 같아도 괜찮습니다. 위의 `Shipped` 와 `Delivered` 는 둘 다 `trackingNo` 를 가집니다. 그래서 `d.status === "shipped" || d.status === "delivered"` 로 좁히면 `d.trackingNo` 를 바로 쓸 수 있습니다. 반대로 공통 필드(주문 번호 등)는 `type Base = { orderId: string }` 을 두고 `Base & { status: "shipped"; ... }` 처럼 교차 타입(`&`)으로 합쳐 반복을 줄이기도 합니다.

## 핵심 개념 3: switch 와 exhaustive 검사

상태가 여럿이면 `if` 보다 `switch` 가 읽기 좋습니다. `switch (d.status)` 의 각 `case` 안에서 `d` 는 해당 멤버로 좁혀집니다.

```ts
function describe(d: Delivery): string {
  switch (d.status) {
    case "preparing":
      return "상품을 준비하고 있습니다";
    case "shipped":
      return `${d.carrier} ${d.trackingNo} 로 발송되었습니다`;
    case "delivered":
      return `${d.deliveredAt} 에 배송 완료되었습니다`;
    case "returned":
      return `반품되었습니다 (사유: ${d.reason})`;
  }
}
```

진짜 가치는 **나중에** 드러납니다. 몇 달 뒤 누군가 `{ status: "lost"; reportedAt: string }` 상태를 추가했다고 합시다. 이 `switch` 는 `"lost"` 를 처리하지 않습니다. 코드베이스에 상태를 다루는 `switch` 가 스무 군데 있다면, 그중 어디를 고쳐야 하는지 사람이 찾아야 할까요?

컴파일러가 찾게 만들 수 있습니다. 핵심은 **`never` 타입**입니다. `never` 는 "값이 하나도 없는 타입"입니다. 유니온을 `case` 마다 하나씩 제거해 나가면, 모든 경우를 처리한 뒤 남는 타입이 `never` 가 됩니다. 이 사실을 이용합니다.

```ts
function assertNever(value: never): never {
  throw new Error(`처리하지 않은 경우입니다: ${JSON.stringify(value)}`);
}

function describe(d: Delivery): string {
  switch (d.status) {
    case "preparing": return "상품을 준비하고 있습니다";
    case "shipped":   return `${d.carrier} ${d.trackingNo} 로 발송되었습니다`;
    case "delivered": return `${d.deliveredAt} 에 배송 완료되었습니다`;
    case "returned":  return `반품되었습니다 (사유: ${d.reason})`;
    default:          return assertNever(d);   // 여기서 d 는 never 여야 합니다
  }
}
```

모든 경우를 처리했다면 `default` 에 도달한 `d` 의 타입은 `never` 이므로 `assertNever(d)` 는 문제없습니다. 그런데 `"lost"` 가 추가되면 `default` 의 `d` 는 `{ status: "lost"; ... }` 가 되고, 이것은 `never` 매개변수에 넣을 수 없으므로 **컴파일 오류**가 납니다.

```text
error TS2345: Argument of type '{ status: "lost"; reportedAt: string; }' is not assignable to parameter of type 'never'.
```

오류 메시지에 빠진 상태가 그대로 찍힙니다. 상태를 추가하는 순간 처리해야 할 모든 자리가 빨간 줄로 표시되는 것입니다. 실행 중에 혹시라도(예: 서버가 모르는 상태를 보냈을 때) `default` 에 도달하면 `assertNever` 가 예외를 던져 문제를 조용히 넘기지 않습니다.

> [!NOTE]
> 반환 타입을 `string` 으로 적어 둔 함수라면 `default` 없이도 경우가 빠졌을 때 "Function lacks ending return statement and return type does not include 'undefined'" 오류가 납니다. 하지만 반환값이 없는 함수(`void`)나 `switch` 뒤에 다른 코드가 이어지는 경우에는 이 검사가 작동하지 않습니다. `assertNever` 는 어떤 모양의 코드에서도 같은 방식으로 동작하므로 팀 규칙으로 정해 두기 좋습니다. 함수를 만들지 않고 `default: { const unreachable: never = d; throw new Error(...) }` 처럼 써도 같은 효과입니다.

### 흔한 실수: default 로 뭉뚱그리기

```ts
switch (d.status) {
  case "shipped": return "배송 중";
  default:        return "기타";      // 새 상태가 생겨도 조용히 "기타" 로 처리됩니다
}
```

`default` 에 실제 처리를 넣으면 exhaustive 검사가 사라집니다. 새 상태 `"lost"` 는 아무 경고 없이 "기타"로 표시됩니다. 정말로 나머지를 똑같이 처리해야 한다면, `case "preparing": case "delivered": case "returned":` 처럼 나머지를 명시적으로 나열하고 `default` 는 `assertNever` 에 맡기세요.

▶ `examples/02_exhaustive_check.ts` 를 실행해 보세요. `assertNever` 로 보호된 `switch` 와, 상태가 하나 추가되었을 때 어떤 오류가 나는지를 주석의 오류 메시지와 함께 확인합니다.

## 핵심 개념 4: 특정 상태만 받는 함수 — Extract

상태 모델링의 다음 단계는 **상태 전이(transition)** 입니다. "배송 완료 처리"는 발송된 배송에만 할 수 있습니다. 준비 중인 배송을 완료 처리하면 송장 번호가 없는 `Delivered` 가 만들어집니다. 이 규칙도 타입에 적을 수 있습니다.

멤버 타입에 이름을 붙여 두었다면 그대로 씁니다.

```ts
function markDelivered(d: Shipped, at: string): Delivered {
  return { status: "delivered", trackingNo: d.trackingNo, deliveredAt: at };
}
```

멤버에 따로 이름을 붙이지 않았다면 **`Extract`** 로 유니온에서 꺼낼 수 있습니다. `Extract<유니온, 조건>` 은 유니온의 멤버 중 조건에 맞는 것만 남기는 내장 유틸리티 타입입니다. 동작 원리는 [조건부 타입과 infer](/courses/typescript/04-type-system-advanced/03-conditional-infer)에서 배우고, 지금은 사용법만 익힙니다.

```ts
type ShippedDelivery = Extract<Delivery, { status: "shipped" }>;
// = { status: "shipped"; trackingNo: string; carrier: string }

type Done = Extract<Delivery, { status: "delivered" | "returned" }>;
// = Delivered | Returned
```

이제 호출하는 쪽은 먼저 상태를 확인해야만 `markDelivered` 를 부를 수 있습니다.

```ts
function complete(d: Delivery, at: string): Delivery {
  if (d.status !== "shipped") {
    throw new Error(`발송된 배송만 완료 처리할 수 있습니다 (현재: ${d.status})`);
  }
  return markDelivered(d, at);   // 여기서 d 는 Shipped 로 좁혀져 있습니다
}
```

`markDelivered` 는 **새 객체를 돌려주고 원래 객체를 고치지 않는다**는 점도 중요합니다. `d.status = "delivered"` 처럼 태그를 직접 바꾸면, 객체는 `Delivered` 인데 `deliveredAt` 이 없는 불가능한 상태가 잠깐이라도 생깁니다. 타입도 이것을 막아 줍니다. `Shipped` 의 `status` 는 `"shipped"` 리터럴이므로 `"delivered"` 를 대입할 수 없습니다. 판별 유니온과 [불변 업데이트](/courses/typescript/01-getting-started/04-objects-arrays)는 짝을 이룹니다.

### 이벤트도 판별 유니온으로

상태가 바뀌는 원인(이벤트)도 판별 유니온으로 만들면, "현재 상태 + 이벤트 → 다음 상태" 함수가 깔끔해집니다. React 의 `useReducer`, Redux 의 액션이 정확히 이 모양입니다.

```ts
type DeliveryEvent =
  | { type: "ship"; trackingNo: string; carrier: string }
  | { type: "deliver"; at: string }
  | { type: "return"; reason: string };
```

`switch (event.type)` 안에서 다시 `switch (state.status)` 로 현재 상태를 확인하고, 허용되지 않는 조합은 현재 상태를 그대로 돌려주거나 오류로 처리합니다.

▶ `examples/03_state_transitions.ts` 를 실행해 보세요. 이벤트 목록을 차례로 적용해 배송 상태가 바뀌는 과정과, 허용되지 않는 전이가 거부되는 모습을 확인합니다.

## 실무에서는

**API 응답에 판별 유니온이 숨어 있습니다.** 결제 대행사의 웹훅은 `{ "type": "payment.succeeded", ... }`, `{ "type": "payment.failed", ... }` 처럼 `type` 필드로 구분되는 이벤트를 보냅니다. 이런 데이터는 판별 유니온으로 받으면 `switch` 하나로 정리됩니다. 단, 외부에서 온 JSON 이 정말 그 모양인지는 TypeScript 가 확인해 주지 않습니다. 경계에서 검증하는 방법은 [런타임 검증](/courses/typescript/05-practical-typescript/02-runtime-validation)에서 다룹니다.

**선택 필드(`?`)가 세 개 이상 보이면 의심하세요.** "이 필드는 어떤 상황에서만 있다"는 설명이 붙은 선택 필드는 대개 숨은 상태를 뜻합니다. 그 "어떤 상황"이 태그가 되어야 합니다. 코드 리뷰에서 `if (order.cancelledAt && !order.refundedAt && order.status === "paid")` 같은 조건이 보인다면 상태 모델을 다시 볼 때입니다.

**태그 이름과 값을 일관되게.** 한 코드베이스 안에서 어떤 유니온은 `kind`, 어떤 것은 `type`, 어떤 것은 `status` 를 쓰면 읽는 사람이 매번 확인해야 합니다. 데이터의 상태는 `status`, 이벤트·메시지의 종류는 `type` 처럼 기준을 정해 두면 좋습니다. 태그 값은 직렬화(JSON, DB)되어 밖으로 나가므로 나중에 바꾸기 어렵습니다. 처음부터 신중히 정하세요.

**DB 와의 경계.** 데이터베이스 테이블은 보통 "모든 컬럼이 nullable 한 한 줄"이라서, 앞에서 본 선택 필드 모델과 같은 모양입니다. 저장소 계층에서 읽어 온 행을 판별 유니온으로 변환하는 함수를 하나 두고, 애플리케이션 안쪽에서는 유니온만 다루게 하는 구성이 흔합니다.

**exhaustive 검사는 팀 규칙으로.** 상태를 다루는 모든 `switch` 의 `default` 를 `assertNever` 로 끝내는 규칙을 두면, 상태 추가가 "컴파일러가 안내하는 작업"이 됩니다. typescript-eslint 의 `switch-exhaustiveness-check` 규칙으로 강제할 수도 있습니다([린트와 포맷](/courses/typescript/08-tooling-architecture/03-lint-format)).

## 정리

- 판별 유니온은 **같은 이름의 리터럴 태그 필드**를 가진 객체 타입들의 유니온입니다. 태그를 비교하면 유니온이 한 멤버로 좁혀집니다.
- 필드부터가 아니라 **상태부터** 나열하고, 상태마다 반드시 있는 데이터를 적습니다. 그러면 불가능한 상태는 표현할 수 없게 됩니다.
- 태그는 리터럴 타입이어야 합니다. 객체를 만드는 함수에는 반환 타입을 적어 넓히기를 막습니다.
- `switch` 의 `default` 에서 `assertNever(x: never)` 를 호출하면, 처리하지 않은 상태가 생겼을 때 컴파일 오류가 납니다. `default` 에 실제 처리를 넣으면 이 보호가 사라집니다.
- `Extract<유니온, { tag: ... }>` 로 특정 상태만 받는 함수를 만들고, 전이는 새 객체를 돌려주는 방식으로 씁니다.

실습 과제(`exercise.ts`)에서는 선택 필드로 된 배송 타입을 판별 유니온으로 다시 설계하고, exhaustive 검사가 있는 `describe`, 특정 상태만 받는 `markDelivered`, 송장 번호를 꺼내는 함수를 구현합니다. 채점은 실행 결과와 함께 "불가능한 상태가 타입 오류가 되는가"를 `@ts-expect-error` 로 검사합니다.

## 다음 강의 예고

`{ ok: true; value: number } | { ok: false; error: string }` 의 `number` 자리를 주문, 사용자, 문자열 등 무엇으로든 바꿔 끼우고 싶다면 어떻게 할까요? 다음 강의 [제네릭 기초](/courses/typescript/03-type-system-basics/05-generics-basics)에서는 타입을 매개변수로 받는 함수와 타입을 만들어, 한 번 작성한 코드를 여러 타입에 안전하게 재사용하는 방법을 배웁니다.
