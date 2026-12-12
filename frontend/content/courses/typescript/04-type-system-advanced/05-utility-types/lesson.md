---
title: "유틸리티 타입 직접 구현"
summary: "Partial·Required·Readonly·Pick·Omit·Record·ReturnType·Awaited·NoInfer 를 매핑된 타입과 조건부 타입으로 직접 구현합니다. 내장 타입의 정의를 읽고, 유니온에서 Omit 이 분배되지 않는 함정과 DTO 파생의 판단 기준까지 다룹니다."
duration: 60
level: 고급
tags: [typescript, utility-types, partial, pick, omit, awaited, noinfer]
requiresKey: false
objectives:
  - "매핑된 타입으로 Partial·Required·Readonly 를 구현하고 수정자 보존 규칙을 설명할 수 있다"
  - "Pick·Omit·Record 의 키 제약과 Omit 이 유니온에서 분배되지 않는 문제를 진단할 수 있다"
  - "Exclude·Extract·NonNullable 을 분배 조건부 타입으로 구현할 수 있다"
  - "ReturnType·Parameters·ConstructorParameters·InstanceType·Awaited 를 infer 로 구현하고 오버로드 동작을 설명할 수 있다"
  - "NoInfer 로 추론에 끼어들지 않는 자리를 만들고, 유틸리티 타입 남용을 피하는 기준을 세울 수 있다"
---

## 왜 필요한가요?

서버에서 받은 `Order` 하나로 화면·API·수정 요청·캐시 키를 모두 만들어야 한다고 합시다.

```ts
type Order = {
  id: string;
  customerId: string;
  amount: number;
  status: "paid" | "shipped";
  internalNote: string;
  createdAt: string;
};

type PublicOrder = { id: string; customerId: string; amount: number; status: "paid" | "shipped"; createdAt: string };
type OrderSummary = { id: string; amount: number; status: "paid" | "shipped" };
type UpdateOrder = { amount?: number; status?: "paid" | "shipped" };
```

세 타입 모두 `Order` 의 부분집합이지만 손으로 썼습니다. `status` 유니온을 바꾸면 세 곳을 고쳐야 하고, `customerId` 를 추가할 때 `PublicOrder` 에 넣을지 판단하는 것도 사람입니다. TypeScript 의 내장 유틸리티 타입은 이 반복을 줄입니다.

```ts
type PublicOrder = Omit<Order, "internalNote">;
type OrderSummary = Pick<Order, "id" | "amount" | "status">;
type UpdateOrder = Partial<Pick<Order, "amount" | "status">>;
```

이번 강의에서는 이 타입들을 **직접 구현**합니다. `Partial` 이 왜 `?` 를 붙이는지, `Omit` 이 왜 유니온에서 예상과 다르게 동작하는지, `ReturnType` 이 오버로드에서 어떤 시그니처를 고르는지 이해하면 라이브러리 타입 정의를 읽고 필요한 변형을 스스로 만들 수 있습니다. 이미 [매핑된 타입](/courses/typescript/04-type-system-advanced/02-mapped-types)과 [조건부 타입과 infer](/courses/typescript/04-type-system-advanced/03-conditional-infer)를 배웠으므로, 이번 강의는 그 도구들의 종합 실습입니다.

## 핵심 개념 1: Partial, Required, Readonly

세 타입은 모두 동형 매핑입니다.

```ts
type MyPartial<T> = { [K in keyof T]?: T[K] };
type MyRequired<T> = { [K in keyof T]-?: T[K] };
type MyReadonly<T> = { readonly [K in keyof T]: T[K] };
```

| 내장 타입 | 구현 | 효과 |
|---|---|---|
| `Partial<T>` | `{ [K in keyof T]?: T[K] }` | 모든 키를 선택적으로 |
| `Required<T>` | `{ [K in keyof T]-?: T[K] }` | 모든 키를 필수로 |
| `Readonly<T>` | `{ readonly [K in keyof T]: T[K] }` | 모든 키를 읽기 전용으로 |

`[K in keyof T]` 는 원본의 수정자를 보존합니다. 그래서 `Partial<Order>` 는 이미 `readonly` 인 `createdAt` 을 `readonly createdAt?` 로 유지합니다. `Required<Order>` 도 `readonly` 를 유지한 채 선택성과 `undefined` 만 제거합니다.

```ts
type Draft = { id?: string; note?: string };
type Full = Required<Draft>;
// { id: string; note: string }   (note: string | undefined 가 아닙니다)
```

`-?` 가 값 타입의 `undefined` 까지 제거한다는 점은 [매핑된 타입](/courses/typescript/04-type-system-advanced/02-mapped-types)에서 강조했습니다. `exactOptionalPropertyTypes` 를 켜면 `?` 와 `| undefined` 의 차이가 더 분명해집니다.

### 얕은 적용

세 타입 모두 최상위 키에만 적용됩니다. 중첩 객체는 그대로입니다.

```ts
type Nested = { customer: { id: string; name: string } };
type Patch = Partial<Nested>;
// { customer?: { id: string; name: string } }
```

`Patch` 의 `customer` 를 `{ id }` 만으로 채우면 오류가 납니다. 깊은 Partial 이 필요하면 재귀 매핑을 쓰되, 배열과 함수 처리에 주의해야 합니다.

## 핵심 개념 2: Pick, Omit, Record

`Pick` 은 키 유니온을 골라 새 객체 타입을 만듭니다.

```ts
type MyPick<T, K extends keyof T> = { [P in K]: T[P] };

type Summary = MyPick<Order, "id" | "amount">;
// { id: string; amount: number }
```

`K extends keyof T` 제약이 핵심입니다. 없는 키를 넘기면 컴파일 오류가 나고, 반환 타입은 고른 키의 값 타입을 정확히 유지합니다. `Pick` 은 원본의 `readonly`·`?` 도 보존합니다.

`Omit` 은 반대로 키를 제거합니다. 내장 구현은 `Pick` 과 `Exclude` 의 조합입니다.

```ts
type MyOmit<T, K extends keyof any> = MyPick<T, Exclude<keyof T, K>>;

type PublicOrder = MyOmit<Order, "internalNote">;
// internalNote 만 빠진 나머지 전부
```

`K extends keyof any` 인 이유는 `Omit<T, "없는키">` 도 허용하기 위해서입니다. `Pick` 처럼 `keyof T` 로 제한하면 오타가 오류가 되지만, `Omit` 은 "있으면 지우고 없으면 무시"하는 편의성을 택했습니다. 팀 규칙에 따라 엄격한 `Omit` 을 직접 만들어 쓰기도 합니다.

### Omit 과 유니온

`Omit` 의 가장 흔한 함정은 **유니온에 분배되지 않는다**는 점입니다.

```ts
type A = { kind: "a"; a: string; shared: string };
type B = { kind: "b"; b: number; shared: string };
type AB = A | B;

type Omitted = Omit<AB, "shared">;
// { kind: "a" | "b" }  — A | B 가 아닙니다
```

`keyof (A | B)` 가 공통 키만 남기므로, `Omit` 은 공통 키에서 `shared` 를 뺀 `{ kind }` 를 만듭니다. `a` 와 `b` 는 사라집니다. 유니온의 각 멤버에서 키를 제거하려면 분배형 헬퍼가 필요합니다.

```ts
type DistributiveOmit<T, K extends keyof any> = T extends unknown ? Omit<T, K> : never;
type Distributed = DistributiveOmit<AB, "shared">;
// { kind: "a"; a: string } | { kind: "b"; b: number }
```

판별 유니온에서 `Omit` 을 쓸 때는 거의 항상 이 함정을 만납니다. `kind` 같은 판별 필드를 남기고 나머지를 제거하려는 의도라면, 분배형 헬퍼를 쓰거나 `Pick` 으로 필요한 키를 명시하세요.

### Record

`Record<K, T>` 는 `K` 의 모든 키를 `T` 값으로 갖는 객체입니다.

```ts
type MyRecord<K extends keyof any, T> = { [P in K]: T };

type StatusCounts = MyRecord<"paid" | "shipped" | "cancelled", number>;
// { paid: number; shipped: number; cancelled: number }
```

키 유니온을 모두 요구하므로 **빠짐없이 채운 객체**를 만들 때 유용합니다. 상태별 인덱스, 기능 플래그, 에러 코드 맵이 대표적입니다.

```ts
const counts: StatusCounts = { paid: 12, shipped: 5, cancelled: 1 };
// @ts-expect-error — cancelled 가 빠졌습니다
const incomplete: StatusCounts = { paid: 12, shipped: 5 };
```

`Record<string, T>` 는 문자열 인덱스 시그니처가 되어 아무 문자열 키나 허용합니다. 키를 제한하고 싶다면 리터럴 유니온을 쓰세요. `Record<PropertyKey, T>` 는 `string | number | symbol` 키를 모두 받습니다.

```mermaid
flowchart LR
    A["Order"] --> B["Pick (키 선택)"]
    A --> C["Omit (키 제외)"]
    A --> D["Partial (선택화)"]
    B --> E["OrderSummary"]
    C --> F["PublicOrder"]
    D --> G["UpdateOrder"]
    B --> H["Partial<Pick<...>>"]
    H --> G
```

## 핵심 개념 3: Exclude, Extract, NonNullable

이 세 타입은 조건부 타입의 분배 법칙으로 유니온을 걸러 냅니다.

```ts
type MyExclude<T, U> = T extends U ? never : T;
type MyExtract<T, U> = T extends U ? T : never;
type MyNonNullable<T> = T extends null | undefined ? never : T;

type Status = "paid" | "shipped" | "cancelled";
type Active = MyExclude<Status, "cancelled">;       // "paid" | "shipped"
type Cancelled = MyExtract<Status, "cancelled">;    // "cancelled"
type Defined = MyNonNullable<string | null | undefined>;  // string
```

`T` 가 naked 타입 매개변수이므로 유니온의 각 멤버에 조건이 적용됩니다. `never` 가 된 멤버는 결과 유니온에서 사라집니다. `Exclude` 는 `Omit` 의 재료로, `NonNullable` 은 옵셔널 체이닝 결과를 다룰 때 자주 쓰입니다.

`Exclude` 는 **할당 가능성**으로 거릅니다. `"paid"` 가 `string` 에 할당 가능하므로 `Exclude<"paid" | 1, string>` 은 `1` 입니다. 리터럴 동등성 비교가 아니라는 점을 기억하세요.

## 핵심 개념 4: 함수와 Promise 유틸리티

`ReturnType` 과 `Parameters` 는 `infer` 로 함수 시그니처를 분해합니다.

```ts
type MyReturnType<T> = T extends (...args: any[]) => infer R ? R : never;
type MyParameters<T> = T extends (...args: infer P) => any ? P : never;

function createOrder(customerId: string, amount: number) {
  return { id: "A-1001", customerId, amount };
}

type Created = MyReturnType<typeof createOrder>;
// { id: string; customerId: string; amount: number }
type Args = MyParameters<typeof createOrder>;
// [customerId: string, amount: number]
```

생성자에는 `ConstructorParameters` 와 `InstanceType` 이 있습니다.

```ts
type MyConstructorParameters<T> = T extends abstract new (...args: infer P) => any ? P : never;
type MyInstanceType<T> = T extends abstract new (...args: any[]) => infer I ? I : never;

class Invoice {
  constructor(readonly id: string, readonly total: number) {}
}
type InvoiceArgs = MyConstructorParameters<typeof Invoice>;  // [id: string, total: number]
type InvoiceInstance = MyInstanceType<typeof Invoice>;        // Invoice
```

`abstract new` 를 쓰면 추상 클래스의 생성자 타입도 받을 수 있습니다. `InstanceType` 은 팩터리 함수나 ORM 모델 등록처럼 "클래스 자체"를 인자로 받는 API 에서 자주 등장합니다.

### 오버로드에서는 마지막 시그니처

함수에 오버로드가 여러 개면 `Parameters` 와 `ReturnType` 은 **마지막 시그니처**를 기준으로 추론합니다.

```ts
function format(value: string): string;
function format(value: number): string;
function format(value: string | number): string { return String(value); }

type P = Parameters<typeof format>;   // [value: number]
```

구현 시그니처가 아니라 공개 오버로드 중 마지막입니다. 오버로드가 많은 라이브러리 함수에 `Parameters` 를 적용하면 기대와 다른 결과가 나올 수 있으므로, 실제 타입을 확인해야 합니다.

### Awaited

`Awaited<T>` 는 `Promise` 를 재귀적으로 벗깁니다.

```ts
type MyAwaited<T> = T extends PromiseLike<infer U> ? MyAwaited<U> : T;

type A = MyAwaited<Promise<Promise<number>>>;   // number
type B = MyAwaited<string>;                     // string
type C = MyAwaited<Promise<{ id: string }>>;    // { id: string }
```

`PromiseLike` 를 쓰면 `then` 만 구현한 thenable 도 처리합니다. 내장 `Awaited` 는 `null | undefined` 와 thenable 의 `then` 시그니처까지 고려해 더 정교하지만, 기본 원리는 이 재귀 조건부 타입과 같습니다.

## 핵심 개념 5: NoInfer 와 판단 기준

`NoInfer<T>`(TypeScript 5.4+)는 타입 추론에 **참여하지 않고** 검사만 받는 자리를 만듭니다. 제네릭 함수에서 여러 인자가 같은 타입 매개변수를 공유할 때 유용합니다.

```ts
function pickOne<T extends string>(allowed: readonly T[], value: NoInfer<T>): T {
  if (!allowed.includes(value)) throw new Error(`허용되지 않은 값: ${value}`);
  return value;
}

const allowed = ["paid", "shipped"] as const;
pickOne(allowed, "paid");        // OK, T = "paid" | "shipped"
// @ts-expect-error — cancelled 는 allowed 에 없습니다
pickOne(allowed, "cancelled");
```

`NoInfer` 가 없으면 `value` 도 `T` 추론에 참여해 `T` 가 `"paid" | "shipped" | "cancelled"` 로 넓어지고, 오류가 사라집니다. `NoInfer` 는 "이 인자는 검사만 하고 추론의 근거로 쓰지 마라"는 표시입니다. 내장 `NoInfer` 는 컴파일러 내장 타입이라 사용자 정의로 완전히 같게 재현할 수는 없습니다. TypeScript 5.4 이전에는 `[T][T extends any ? 0 : never]` 같은 우회 표현이 쓰이기도 했지만, 지금은 내장 타입을 쓰는 것이 안전합니다.

### 유틸리티 타입을 쓰는 판단 기준

| 상황 | 권장 | 이유 |
|---|---|---|
| 공개 응답에서 민감 필드 제거 | `Omit` + 명시적 키 | 의도가 분명하고 필드 추가 시 검토 가능 |
| 판별 유니온에서 키 제거 | `DistributiveOmit` 또는 `Pick` | 기본 `Omit` 은 유니온을 합칩니다 |
| 모든 상태를 빠짐없이 매핑 | `Record<Status, T>` | 키 누락을 컴파일에서 잡음 |
| 일부 필드 수정 요청 | `Partial<Pick<T, K>>` | 허용 필드를 좁게 유지 |
| 함수 반환 타입 재사용 | `ReturnType<typeof fn>` | 구현과 타입이 어긋나지 않음 |
| 라이브러리 함수 타입 복사 | `Parameters`·`ReturnType` | 오버로드 주의 |

유틸리티 타입은 편리하지만 **의도를 숨깁니다**. `Omit<Order, "internalNote">` 는 `internalNote` 가 왜 빠지는지 설명하지 않습니다. 공개 API 라면 타입 옆에 주석을 달거나, `PublicOrder` 라는 이름을 붙여 의미를 드러내세요. 또한 `Partial<T>` 로 모든 필드를 선택적으로 만들면 "아무 필드나 수정 가능"이라는 느슨한 계약이 됩니다. 정말 허용할 필드만 `Pick` 하세요.

▶ 오른쪽 IDE의 `examples/01_object_utilities.ts` 를 실행해 보세요. `Partial`·`Pick`·`Omit`·`Record` 를 직접 구현하고 내장 타입과 비교합니다. 이어서 `examples/02_function_utilities.ts` 에서 `ReturnType`·`Awaited`·`NoInfer` 를, `examples/03_dto.ts` 에서 DTO 파생을 실행해 보세요.

## 실무에서는

**DTO 파생.** 서버 스키마에서 `PublicOrder`, `OrderSummary`, `UpdateOrderRequest` 를 파생합니다. 필드 추가가 한 곳에서 끝나고, 민감 필드 제거가 명시적입니다.

**캐시 키와 인덱스.** `Record<Status, OrderSummary[]>` 로 상태별 인덱스를 만들면 상태가 추가될 때 초기화 누락을 컴파일러가 잡습니다. `reduce` 의 초기값도 같은 타입으로 검사됩니다.

**함수 래퍼.** `ReturnType<typeof handler>` 로 기존 핸들러의 반환 타입을 재사용하면 구현을 바꿔도 래퍼 타입이 자동으로 따라옵니다. 테스트 더블을 만들 때도 유용합니다.

**라이브러리 타입 읽기.** `Pick`·`Omit`·`Partial` 이 보이면 "어떤 키를 남기고 무엇을 선택적으로 만드는가"를 먼저 확인하세요. 라이브러리가 제공하는 `ComponentProps<T>`, `inferData<T>` 도 같은 도구의 조합입니다.

**과한 추상화 피하기.** 유틸리티 타입을 여러 겹 쌓으면 오류 메시지에서 원본 타입을 찾기 어려워집니다. `Omit<Partial<Pick<...>>>` 같은 중첩은 중간 타입에 이름을 붙여 읽기 쉽게 만드세요.

## 정리

- `Partial`·`Required`·`Readonly` 는 동형 매핑으로 수정자를 더하거나 뺍니다.
- `Pick` 은 `K extends keyof T` 로 키를 고르고, `Omit` 은 `Exclude` 로 키를 제거합니다.
- `Omit` 은 유니온에 분배되지 않습니다. 판별 유니온에는 분배형 헬퍼나 `Pick` 을 씁니다.
- `Record<K, T>` 는 키 유니온을 모두 요구해 빠짐없는 맵을 만듭니다.
- `Exclude`·`Extract`·`NonNullable` 은 분배 조건부 타입입니다.
- `ReturnType`·`Parameters`·`Awaited` 는 `infer` 로 함수·Promise 를 분해하고, 오버로드는 마지막 시그니처를 씁니다.
- `NoInfer` 는 추론에서 제외할 자리를 표시합니다.
- 유틸리티 타입은 의도를 숨길 수 있으므로 이름과 주석으로 의미를 드러냅니다.

실습 과제(`exercise.ts`)에서는 `MyPartial`, `MyRequired`, `MyPick`, `MyOmit`, `MyRecord`, `MyReturnType`, `MyAwaited` 를 구현합니다. 채점은 각 타입이 내장 타입과 동일한 결과를 내는지, DTO 파생과 누락 키 검사가 맞는지 확인합니다.

## 다음 강의 예고

지금까지 타입을 조립하고 분해하는 도구를 익혔습니다. 다음 강의 [타입 레벨 프로그래밍과 한계](/courses/typescript/04-type-system-advanced/06-type-level-programming)에서는 이 도구들을 조합해 타입 수준에서 계산을 하고, 변성(variance)·재귀 깊이·유니온 폭발·컴파일 성능 같은 한계를 다룹니다. "어디까지 타입으로 풀고, 어디서 런타임 검증으로 넘어갈 것인가"라는 판단 기준을 세우는 강의입니다.

## 더 읽을거리

- [TypeScript Handbook — Utility Types](https://www.typescriptlang.org/docs/handbook/utility-types.html)
- [TypeScript Handbook — Mapped Types](https://www.typescriptlang.org/docs/handbook/2/mapped-types.html)
- [TypeScript 5.4 — NoInfer Utility Type](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-5-4.html)
- [TypeScript 2.8 — Conditional Types](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-2-8.html)
