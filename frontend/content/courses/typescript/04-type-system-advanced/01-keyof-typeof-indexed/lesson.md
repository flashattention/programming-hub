---
title: "keyof·typeof·인덱스 접근 타입"
summary: "값에서 타입을 끌어내는 typeof, 객체 타입의 키를 유니온으로 만드는 keyof, 그리고 그 키로 값 타입을 꺼내는 인덱스 접근 타입을 배웁니다. 설정 객체·이벤트 맵·API 응답처럼 이미 존재하는 값과 타입을 중복 없이 연결하는 방법을 다룹니다."
duration: 55
level: 중급
tags: [typescript, keyof, typeof, indexed-access, type-operators]
requiresKey: false
objectives:
  - typeof 타입 연산자로 값에서 타입을 만들고, as const 가 리터럴 보존에 어떤 역할을 하는지 설명할 수 있다
  - keyof 로 객체 타입의 키 유니온을 만들고, 유니온 타입·인덱스 시그니처·선택적 프로퍼티에서 결과가 어떻게 달라지는지 구분할 수 있다
  - 인덱스 접근 타입 T[K]로 프로퍼티·배열 요소·튜플 요소 타입을 꺼낼 수 있다
  - keyof와 인덱스 접근을 조합해 이벤트 이름과 페이로드 타입이 연결된 API를 설계할 수 있다
  - 타입 수준의 키 정보가 런타임에는 사라진다는 점을 이해하고, 필요한 런타임 검증을 판단할 수 있다
---

## 왜 필요한가요?

주문 목록 화면에 "정렬 기준"을 고르는 기능이 있다고 합시다. 서버는 `sort=amount` 같은 쿼리를 받고, 클라이언트는 허용된 필드만 보내야 합니다. 처음에는 문자열로 처리합니다.

```ts
function sortOrders(orders: Order[], key: string): Order[] {
  return [...orders].sort((a, b) => String(a[key]) < String(b[key]) ? -1 : 1);
}

sortOrders(orders, "amout");   // 오타인데 컴파일러가 막지 못합니다
```

`key: string` 은 아무 문자열이나 받습니다. 오타는 물론이고 `"password"` 나 `"__proto__"` 같은 위험한 값도 통과합니다. 반대로 키를 유니온으로 직접 적으면 타입을 두 곳에서 관리해야 합니다. `Order` 에 필드를 추가할 때마다 유니온도 고쳐야 하고, 한쪽을 잊으면 조용히 어긋납니다.

TypeScript 는 이 문제를 위해 **값과 타입을 서로 끌어내는 연산자**를 제공합니다. `typeof` 는 값에서 타입을 만들고, `keyof` 는 타입에서 키 유니온을 만들며, `T[K]` 는 키에 해당하는 값 타입을 꺼냅니다. 이 세 가지를 조합하면 "이 객체에 실제로 존재하는 키만 받고, 그 키의 값 타입을 정확히 돌려주는" 함수를 만들 수 있습니다. 이번 강의의 도구는 이후 매핑된 타입·조건부 타입·유틸리티 타입의 기반이 되므로, 각 연산자가 정확히 무엇을 입력받고 무엇을 내놓는지 익히는 것이 중요합니다.

## 핵심 개념 1: keyof — 타입의 키를 유니온으로

`keyof T` 는 객체 타입 `T` 의 **키 이름들의 유니온**입니다.

```ts
type Order = {
  id: string;
  customerId: string;
  amount: number;
  status: "paid" | "shipped";
  note?: string;
};

type OrderKey = keyof Order;
// "id" | "customerId" | "amount" | "status" | "note"
```

문자열 리터럴 유니온이므로 배열에 담아 런타임에서도 쓸 수 있습니다. 다만 타입 검사를 통과한 배열이지, 런타임에 키가 실제로 존재하는지 검사한 것은 아닙니다.

```ts
const keys: OrderKey[] = ["id", "amount", "note"];
// @ts-expect-error — "total" 은 Order 의 키가 아닙니다
const wrong: OrderKey = "total";
```

선택적 프로퍼티 `note?` 도 키에는 포함됩니다. `keyof` 가 알려 주는 것은 "이 이름으로 접근할 수 있는가"이지 "값이 항상 있는가"가 아닙니다. 값이 항상 있는지는 인덱스 접근 타입의 결과에 `undefined` 가 붙는지로 구분합니다.

### 유니온에 적용하면 공통 키만 남습니다

`keyof (A | B)` 는 `keyof A | keyof B` 가 아니라 **교집합**입니다. 유니온 타입의 값은 `A` 일 수도 `B` 일 수도 있으므로, 안전하게 읽으려면 양쪽에 모두 있는 키여야 하기 때문입니다.

```ts
type OnlineOrder = { id: string; amount: number; courier: string };
type StoreOrder  = { id: string; amount: number; storeId: string };
type AnyOrder = OnlineOrder | StoreOrder;

type CommonKey = keyof AnyOrder;   // "id" | "amount"
// @ts-expect-error — courier 는 StoreOrder 에 없습니다
const k: CommonKey = "courier";
```

이 규칙은 판별 유니온을 다룰 때 자주 발목을 잡습니다. 공통 키가 아닌 필드에 접근하려면 먼저 `in` 이나 판별 필드로 타입을 좁혀야 합니다.

### 인덱스 시그니처와 배열

인덱스 시그니처가 있는 타입의 `keyof` 는 시그니처의 키 타입입니다. 문자열 인덱스 시그니처는 숫자 키도 문자열로 변환해 받으므로 `string | number` 가 됩니다.

```ts
type Counters = { [name: string]: number };
type CounterKey = keyof Counters;   // string | number
```

배열에 `keyof` 를 적용하면 `number` 와 `length`, `push`, `map` 같은 배열 멤버 이름이 모두 나옵니다. 요소 타입을 얻고 싶을 때 `keyof` 를 쓰는 것이 아니라 인덱스 접근 `T[number]` 를 씁니다. 이 구분은 다음 절에서 다시 봅니다.

`keyof` 는 타입 연산이므로 런타임 코드를 만들지 않습니다. `Object.keys()` 와 이름이 비슷해 보이지만, `Object.keys()` 는 실제 객체를 순회해 문자열 배열을 만들고, `keyof` 는 컴파일 시점에 타입만 계산합니다.

## 핵심 개념 2: typeof — 값에서 타입 끌어내기

타입 위치의 `typeof` 는 **값의 타입을 묻는 타입 연산자**입니다. 표현식의 값을 계산하는 런타임 `typeof` 연산자와 문법은 같지만 완전히 다른 문맥에서 동작합니다.

```ts
const settings = {
  currency: "KRW",
  locale: "ko-KR",
  vatRate: 0.1,
} as const;

type Settings = typeof settings;
// { readonly currency: "KRW"; readonly locale: "ko-KR"; readonly vatRate: 0.1 }
```

여기서 `as const` 가 결정적입니다. `as const` 가 없으면 객체의 프로퍼티가 넓혀져 `currency: string`, `vatRate: number` 가 됩니다. `as const` 는 프로퍼티를 `readonly` 로 만들고 문자열·숫자 리터럴을 그대로 유지합니다. 설정값, 상태 상수, 라우트 목록처럼 "값 자체가 계약"인 데이터에 씁니다.

`typeof` 는 변수·함수·클래스·프로퍼티 접근 같은 **값 이름(entity name)** 에 적용합니다. 함수 호출 결과나 임의의 표현식에는 쓸 수 없습니다.

```ts
type Bad = typeof getSettings();   // 오류: 표현식에는 사용할 수 없습니다
```

### keyof typeof — 런타임 객체에서 키 타입 만들기

가장 많이 쓰는 조합입니다. `typeof` 로 객체의 타입을 만들고, `keyof` 로 그 키를 꺼냅니다.

```ts
type SettingKey = keyof typeof settings;   // "currency" | "locale" | "vatRate"

function readSetting<K extends SettingKey>(key: K): (typeof settings)[K] {
  return settings[key];
}

const currency = readSetting("currency");   // "KRW"
// @ts-expect-error — 없는 키
readSetting("apiKey");
```

이 패턴은 열거형(enum) 대신 `const` 객체를 쓸 때 특히 유용합니다. 문자열 enum 은 런타임 객체를 만들고 타입과 값을 따로 관리하지만, `as const` 객체는 값 하나만 두고 `keyof typeof` 로 키 타입, `(typeof X)[K]` 로 값 타입을 얻습니다. 번들러의 트리 셰이킹에도 유리하고, `Object.values` 같은 표준 메서드와도 잘 어울립니다.

```ts
const ORDER_STATUS = { paid: "결제 완료", shipped: "배송 중", cancelled: "취소" } as const;
type OrderStatus = keyof typeof ORDER_STATUS;              // "paid" | "shipped" | "cancelled"
type OrderStatusLabel = (typeof ORDER_STATUS)[OrderStatus]; // "결제 완료" | "배송 중" | "취소"
```

`typeof` 는 클래스에도 적용됩니다. 클래스 이름에 `typeof` 를 붙이면 **생성자 함수 타입**이 되고, `InstanceType<typeof Invoice>` 로 인스턴스 타입을 꺼낼 수 있습니다. 라이브러리가 클래스 생성자를 인자로 받는 API(예: ORM 모델 등록)에서 자주 보는 형태입니다.

## 핵심 개념 3: 인덱스 접근 타입 T[K]

인덱스 접근 타입(indexed access type)은 `T[K]` 문법으로 `T` 의 `K` 키에 있는 값의 타입을 꺼냅니다. 객체의 프로퍼티 접근과 모양이 같지만, 대괄호 안에 값이 아니라 **타입**이 들어갑니다.

```ts
type OrderStatus = Order["status"];   // "paid" | "shipped"
type OrderNote   = Order["note"];     // string | undefined
type OrderId     = Order["id"];       // string
```

키에 유니온을 넣으면 값 타입의 유니온이 됩니다.

```ts
type Selected = Order["id" | "amount"];   // string | number
```

배열은 `number` 로 인덱싱해 요소 타입을 얻습니다.

```ts
type OrderList = Order[];
type OrderElement = OrderList[number];   // Order

type Matrix = number[][];
type Row = Matrix[number];               // number[]
type Cell = Matrix[number][number];      // number
```

튜플은 각 위치의 타입을 정확히 꺼냅니다.

```ts
type Pair = [orderId: string, amount: number];
type First = Pair[0];    // string
type Second = Pair[1];   // number
type Either = Pair[number]; // string | number
```

제네릭과 결합하면 키에 따라 반환 타입이 달라지는 함수를 만들 수 있습니다.

```ts
function getField<T, K extends keyof T>(object: T, key: K): T[K] {
  return object[key];
}

const amount = getField(order, "amount");   // number
const id = getField(order, "id");           // string
```

`K extends keyof T` 제약이 없으면 `object[key]` 를 읽을 수 없습니다. 제약이 있으면 컴파일러는 `key` 가 `T` 의 키 중 하나임을 알고, 반환 타입 `T[K]` 도 호출할 때 정확히 정해집니다. 이 함수는 [제네릭 기초](/courses/typescript/03-type-system-basics/05-generics-basics)에서 본 `pluck` 과 같은 원리입니다.

```mermaid
flowchart LR
    V["런타임 값 settings"] -->|"typeof"| T["타입 Settings"]
    T -->|"keyof"| K["키 유니온 currency | locale"]
    K -->|"T[K]"| P["값 타입 KRW | ko-KR"]
    P -->|"함수 반환"| R["readSetting('currency') = 'KRW'"]
```

### 선택적 프로퍼티와 undefined

`strictNullChecks` 가 켜져 있으면 선택적 프로퍼티의 인덱스 접근 결과에 `undefined` 가 포함됩니다.

```ts
type Note = Order["note"];   // string | undefined
```

그래서 `getField(order, "note")` 의 결과를 문자열 메서드에 바로 쓰면 오류가 납니다. `keyof` 에 `note` 가 포함되어 있다고 해서 값이 보장되는 것은 아니라는 점을 기억해야 합니다. 반대로 `-?` 수정자로 선택성을 제거하면 `undefined` 도 사라집니다. 이 수정자는 [매핑된 타입](/courses/typescript/04-type-system-advanced/02-mapped-types)에서 자세히 다룹니다.

### 타입 레벨 키는 런타임에 없다

가장 중요한 한계입니다. `keyof`, `typeof`, `T[K]` 는 모두 **컴파일 시점에만** 존재합니다. 실행 중에는 타입이 지워지므로 `Object.keys()` 처럼 키 목록을 얻을 수 없습니다.

```ts
function keysOf<T>(object: T): (keyof T)[] {
  return Object.keys(object) as (keyof T)[];   // 단언이 필요합니다
}
```

`Object.keys` 는 실제로 존재하는 키만 돌려주고, `keyof T` 는 타입에 선언된 키를 모두 포함합니다. 선택적 프로퍼티가 아직 없거나, 구조적 타이핑으로 여분의 필드가 섞이면 둘은 어긋납니다. 이 단언은 "객체가 T 의 모든 키를 실제로 가지고 있다"는 가정을 코드에 심는 일입니다. 런타임 데이터가 외부에서 온다면 단언 대신 검증을 해야 합니다. 이 주제는 [런타임 검증](/courses/typescript/05-practical-typescript/02-runtime-validation)에서 이어집니다.

## 핵심 개념 4: 이벤트 맵에 적용하기

`keyof` 와 인덱스 접근이 실제로 빛나는 곳은 **이름과 데이터의 연결**입니다. 이벤트 이미터를 생각해 봅시다. 이벤트 이름마다 페이로드 모양이 다릅니다.

```ts
type EventMap = {
  "order.created": { id: string; amount: number };
  "order.shipped": { id: string; trackingNumber: string };
  "coupon.used": { code: string; discount: number };
};

type Handler<K extends keyof EventMap> = (payload: EventMap[K]) => void;

function on<K extends keyof EventMap>(event: K, handler: Handler<K>): void { /* ... */ }
function emit<K extends keyof EventMap>(event: K, payload: EventMap[K]): void { /* ... */ }
```

`on("order.created", handler)` 을 호출하면 `K` 가 `"order.created"` 로 추론되고, `handler` 의 매개변수는 `EventMap["order.created"]` 가 됩니다. `emit` 의 두 번째 인자도 같은 방식으로 검사됩니다.

```ts
on("order.shipped", (payload) => {
  console.log(payload.trackingNumber);   // OK
});

// @ts-expect-error — 페이로드에 trackingNumber 가 없습니다
emit("order.shipped", { id: "A-1001" });

// @ts-expect-error — 이벤트 이름 오타
emit("order.paid", { id: "A-1001" });
```

이 설계의 장점은 이벤트를 추가할 때 `EventMap` 한 곳만 고치면 된다는 것입니다. `on`·`emit` 의 시그니처는 그대로 두어도 새 이벤트가 자동으로 타입 검사를 받습니다. 같은 패턴을 HTTP 라우트, 메시지 큐 토픽, 분석 이벤트, 폼 필드에 적용할 수 있습니다.

▶ 오른쪽 IDE의 `examples/01_keyof.ts` 를 실행해 보세요. `keyof` 가 유니온·인덱스 시그니처·배열에서 어떻게 달라지는지, `as const` 객체에서 키와 값 타입을 함께 얻는 모습을 확인합니다. 이어서 `examples/02_typeof_indexed.ts` 에서 `typeof` 와 인덱스 접근을, `examples/03_event_map.ts` 에서 이벤트 맵 설계를 실행해 보세요.

## 핵심 개념 5: 흔한 함정과 판단 기준

| 함정 | 증상 | 해결 |
|---|---|---|
| `as const` 를 빼먹음 | `keyof typeof config` 가 `string` 이 되어 키 검사가 사라짐 | 설정 객체에 `as const` 또는 `satisfies` 적용 |
| `keyof` 를 배열 요소 타입에 사용 | `keyof Order[]` 가 메서드 이름까지 포함 | `Order[number]` 사용 |
| 유니온에 `keyof` 적용 | 공통 키만 남아 특정 필드 접근이 오류 | 먼저 판별 필드로 내로잉 |
| `Object.keys` 결과를 그대로 신뢰 | 선택적 키·여분 필드와 어긋남 | 런타임 검증 또는 명시적 키 목록 |
| `T[K]` 에 `string` 을 넘김 | 인덱스 시그니처가 없으면 오류 | `K extends keyof T` 제약 |
| `any` 로 키를 받음 | 오타·위험한 키가 모두 통과 | 키를 `keyof T` 로 제한 |

`keyof` 는 **컴파일 시점의 계약**을 표현하는 도구입니다. 서버 응답처럼 런타임에 모양이 달라질 수 있는 데이터에는 `keyof` 만으로 충분하지 않습니다. 타입은 "이 코드가 기대하는 모양"이고, 검증은 "실제 데이터가 그 모양인지 확인하는 절차"입니다. 둘을 혼동하면 타입이 맞는데 실행 중에 터지는 코드가 됩니다.

또 하나의 판단 기준은 **키를 누가 소유하는가**입니다. `Order` 타입이 키의 주인이라면 `keyof Order` 를 쓰세요. UI 설정 객체가 주인이라면 `keyof typeof settings` 를 씁니다. 키 목록을 문자열 배열로 따로 적는 순간 두 개의 진실이 생기고, 언젠가 한쪽이 낡습니다.

## 실무에서는

**API 쿼리 빌더.** 정렬·필터·필드 선택 쿼리는 `keyof` 로 허용 키를 제한합니다. `sort=amount` 는 통과하고 `sort=amout` 은 컴파일 오류가 됩니다. 서버와 공유하는 타입이 있다면 [zod](/courses/typescript/05-practical-typescript/02-runtime-validation) 스키마에서 키를 검증해 런타임까지 막습니다.

**디자인 토큰과 기능 플래그.** `const tokens = { color: {...}, spacing: {...} } as const` 에서 `keyof typeof tokens` 로 토큰 이름을, `(typeof tokens)[K]` 로 값을 꺼냅니다. 토큰을 추가하면 자동으로 타입에 반영됩니다.

**ORM·스키마 타입.** Drizzle 같은 도구는 테이블 정의에서 `typeof table.$inferSelect` 같은 타입을 만들어 냅니다. 마이그레이션 없이 타입만 바꾸면 런타임과 어긋나므로, 스키마가 단일 진실이 되도록 구성합니다.

**이벤트·메시지 계약.** 프런트와 백엔드가 주고받는 이벤트 이름과 페이로드를 `EventMap` 하나로 정의하고, 양쪽에서 같은 타입을 import 합니다. 이름 오타와 페이로드 불일치가 배포 전에 잡힙니다.

**타입을 먼저 읽는 습관.** 라이브러리 함수에 마우스를 올렸을 때 `K extends keyof T` 가 보이면 "이 함수는 객체와 그 키를 함께 받고, 키에 따라 반환 타입이 달라지는구나"로 읽습니다. 이 패턴을 알아보는 것만으로 `Pick`, `Omit`, `Record`, 폼 라이브러리의 `name` prop 타입이 훨씬 빨리 이해됩니다.

## 정리

- `keyof T` 는 객체 타입의 키 이름 유니온입니다. 유니온 타입에서는 공통 키만 남고, 인덱스 시그니처에서는 `string | number` 가 됩니다.
- 타입 위치의 `typeof` 는 값에서 타입을 만듭니다. `as const` 와 함께 써야 리터럴과 `readonly` 가 보존됩니다.
- `keyof typeof obj` 는 런타임 객체의 키를 타입으로 만들고, `(typeof obj)[K]` 는 그 키의 값 타입을 꺼냅니다.
- `T[K]` 는 인덱스 접근 타입입니다. 배열 요소는 `T[number]`, 튜플 요소는 `T[0]` 처럼 꺼냅니다.
- 선택적 프로퍼티의 값 타입에는 `undefined` 가 포함됩니다. 키가 있다는 것과 값이 있다는 것은 다릅니다.
- 타입 수준 키 정보는 런타임에 지워집니다. 외부 데이터에는 별도의 검증이 필요합니다.

실습 과제(`exercise.ts`)에서는 `get`, `values`, `ValueOf`, `ElementOf`, `readSetting` 을 완성합니다. 채점은 반환 타입이 `T[K]`, `T[keyof T]`, `T[number]` 로 정확히 보존되는지와, 없는 키가 `@ts-expect-error` 로 거부되는지를 함께 확인합니다.

## 다음 강의 예고

`keyof` 로 키를 꺼냈다면, 다음 강의 [매핑된 타입](/courses/typescript/04-type-system-advanced/02-mapped-types)에서는 키를 **순회하며 새로운 객체 타입을 만드는** 방법을 배웁니다. `{ [K in keyof T]: ... }` 로 모든 프로퍼티를 `readonly`·선택적으로 바꾸고, `as` 로 키 이름 자체를 재작성하는 법을 다룹니다. 이번 강의의 `keyof` 와 인덱스 접근이 그대로 재료가 됩니다.

## 더 읽을거리

- [TypeScript Handbook — Keyof Type Operator](https://www.typescriptlang.org/docs/handbook/2/keyof-types.html)
- [TypeScript Handbook — Typeof Type Operator](https://www.typescriptlang.org/docs/handbook/2/typeof-types.html)
- [TypeScript Handbook — Indexed Access Types](https://www.typescriptlang.org/docs/handbook/2/indexed-access-types.html)
- [TypeScript 5.0 — const Type Parameters](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-5-0.html)
