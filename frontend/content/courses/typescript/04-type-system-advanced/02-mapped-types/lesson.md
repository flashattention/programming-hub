---
title: "매핑된 타입"
summary: "기존 타입의 키를 순회해 새로운 객체 타입을 만드는 매핑된 타입을 배웁니다. 선택성·readonly 수정자를 더하고 빼는 법, as 로 키 이름을 재작성하는 법, 동형 매핑이 배열·튜플·유니온에서 어떻게 동작하는지, 그리고 실무에서 DTO·폼 상태·이벤트 핸들러를 중복 없이 파생하는 방법을 다룹니다."
duration: 60
level: 중급
tags: [typescript, mapped-types, modifiers, key-remapping, homomorphic]
requiresKey: false
objectives:
  - "{ [K in keyof T]: ... } 문법으로 기존 타입의 모든 키를 순회하는 타입을 작성할 수 있다"
  - "?와 readonly 수정자를 +, - 로 더하고 제거하며 값 타입의 undefined까지 고려할 수 있다"
  - "as 절로 키 이름을 재작성하고 never 로 불필요한 키를 제외할 수 있다"
  - "동형 매핑이 배열·튜플·유니온에서 구조를 보존하는 방식과 그 한계를 설명할 수 있다"
  - "Partial·Readonly·Pick 같은 유틸리티 타입이 매핑으로 어떻게 구현되는지 읽고, 남용을 피하는 기준을 세울 수 있다"
---

## 왜 필요한가요?

주문 API 는 같은 데이터를 여러 모양으로 요구합니다. 생성 요청에는 `id` 가 없고, 수정 요청에는 일부 필드만 있어야 하며, 응답에는 서버가 만든 `createdAt` 이 있습니다. 타입을 각각 손으로 쓰면 금방 어긋납니다.

```ts
type Order = {
  id: string;
  customerId: string;
  amount: number;
  status: "paid" | "shipped";
  createdAt: string;
};

type CreateOrderRequest = {
  customerId: string;
  amount: number;
};

type UpdateOrderRequest = {
  customerId?: string;
  amount?: number;
  status?: "paid" | "shipped";
};
```

필드를 하나 추가할 때 세 곳을 고쳐야 하고, 한 곳을 잊으면 컴파일러는 아무 말도 하지 않습니다. `UpdateOrderRequest` 의 `status` 유니온을 `Order` 와 똑같이 유지하는 것도 사람의 몫입니다. 이 중복을 없애는 것이 **매핑된 타입(mapped type)** 입니다.

```ts
type UpdateOrderRequest = Partial<Pick<Order, "customerId" | "amount" | "status">>;
```

한 줄로 "`Order` 에서 세 필드를 고르고, 모두 선택적으로"라는 뜻이 됩니다. `Partial` 과 `Pick` 은 라이브러리가 제공하는 마법이 아니라, 이번 강의에서 배울 매핑된 타입으로 만들어진 평범한 타입 별칭입니다. 원리를 알면 필요한 변형을 직접 정의할 수 있고, 라이브러리의 타입이 왜 그렇게 생겼는지도 읽을 수 있습니다.

## 핵심 개념 1: 키를 순회하는 문법

매핑된 타입은 `{ [K in keyof T]: ... }` 형태입니다. `keyof T` 가 키의 유니온을 만들고, `K` 가 그 유니온을 하나씩 순회합니다.

```ts
type MyPartial<T> = {
  [K in keyof T]?: T[K];
};

type Patch = MyPartial<Order>;
// { id?: string; customerId?: string; amount?: number; status?: ...; createdAt?: string }
```

읽는 법은 "`T` 의 각 키 `K` 에 대해, 선택적 프로퍼티 `K` 를 만들고 그 값 타입은 `T[K]` 로 한다"입니다. 여기서 `keyof` 와 인덱스 접근이 그대로 재료로 쓰입니다. [keyof·typeof·인덱스 접근 타입](/courses/typescript/04-type-system-advanced/01-keyof-typeof-indexed)을 먼저 읽었다면 낯설지 않을 것입니다.

`K` 는 타입 변수이고, `in` 은 유니온을 순회한다는 표시입니다. `keyof` 없이 문자열 유니온을 직접 순회할 수도 있습니다.

```ts
type Flags = { [K in "loading" | "error" | "empty"]: boolean };
// { loading: boolean; error: boolean; empty: boolean }
```

이 형태는 `Record<"loading" | "error" | "empty", boolean>` 와 같습니다. 실제로 `Record` 는 `{ [P in K]: T }` 로 정의되어 있습니다.

### 동형(homomorphic) 매핑

`[K in keyof T]` 처럼 **타입 매개변수의 keyof** 를 순회하는 매핑을 동형(homomorphic) 매핑이라고 부릅니다. 이 형태는 단순히 키를 나열하는 것과 다르게 동작합니다.

1. 원본의 `?` 와 `readonly` 수정자를 자동으로 보존합니다.
2. 배열과 튜플에 적용하면 배열·튜플 구조를 유지합니다.
3. 유니온 타입에 적용하면 각 멤버에 분배됩니다.

```ts
type Wrapped<T> = { [K in keyof T]: T[K] };

type A = Wrapped<string[]>;          // string[]
type B = Wrapped<[string, number]>;  // [string, number]

type Boxed<T> = { [K in keyof T]: { value: T[K] } };
type C = Boxed<{ a: string } | { b: number }>;
// { a: { value: string } } | { b: { value: number } }
```

`Wrapped<string[]>` 가 `{ [n: number]: string; length: number; ... }` 같은 객체로 변하지 않는 이유가 동형 매핑입니다. 라이브러리에서 `Readonly<T>` 가 배열에 적용되어도 `readonly string[]` 이 되는 것은 이 규칙 덕분입니다.

```mermaid
flowchart LR
    A["원본 타입 T"] --> B["keyof T 로 키 유니온"]
    B --> C["K in ... 로 각 키 순회"]
    C --> D["수정자 적용 +? -? +readonly -readonly"]
    D --> E["T[K] 로 값 타입 유지"]
    E --> F["새 객체 타입"]
```

## 핵심 개념 2: 수정자 더하기와 빼기

매핑된 타입의 프로퍼티 앞에는 `?` 와 `readonly` 를 붙일 수 있고, `+`·`-` 로 명시적으로 더하거나 뺄 수 있습니다.

| 문법 | 의미 | 예 |
|---|---|---|
| `[K in keyof T]` | 원본 수정자 유지 | 동형 매핑 |
| `[K in keyof T]?` | 모두 선택적으로 (`+?` 와 같음) | `Partial<T>` |
| `[K in keyof T]-?` | 모두 필수로 | `Required<T>` |
| `readonly [K in keyof T]` | 모두 읽기 전용 (`+readonly`) | `Readonly<T>` |
| `-readonly [K in keyof T]` | 읽기 전용 제거 | `Mutable<T>` |

```ts
type MyRequired<T> = { [K in keyof T]-?: T[K] };
type MyReadonly<T> = { readonly [K in keyof T]: T[K] };
type MyMutable<T> = { -readonly [K in keyof T]: T[K] };
```

`-?` 는 선택성만 제거하는 것이 아닙니다. `strictNullChecks` 아래에서 선택적 프로퍼티의 값 타입에는 `undefined` 가 포함되어 있으므로, `-?` 는 그 `undefined` 도 제거합니다.

```ts
type Draft = { note?: string };
type Note = Draft["note"];              // string | undefined
type RequiredNote = MyRequired<Draft>["note"];  // string
```

`exactOptionalPropertyTypes` 옵션을 켜면 `note?: string` 에 `undefined` 를 명시적으로 대입하는 것도 막힙니다. 이 옵션은 [tsconfig](/courses/typescript/05-practical-typescript/01-tsconfig)에서 다룹니다. 수정자를 다룰 때는 "선택성"과 "값 타입에 포함된 undefined"를 구분해야 합니다.

### 수정자는 얕게 적용됩니다

`Partial<T>` 는 최상위 프로퍼티만 선택적으로 만듭니다. 중첩 객체는 그대로입니다.

```ts
type Nested = { customer: { id: string; name: string }; total: number };
type Shallow = Partial<Nested>;
// { customer?: { id: string; name: string }; total?: number }

const bad: Shallow = { customer: { id: "C-1" } };  // 오류: name 이 없습니다
```

중첩까지 선택적으로 만들려면 재귀 매핑이 필요합니다.

```ts
type DeepPartial<T> = {
  [K in keyof T]?: T[K] extends object ? DeepPartial<T[K]> : T[K];
};
```

다만 배열도 `object` 이므로 `DeepPartial<Order[]>` 는 배열이 아니라 인덱스 시그니처를 가진 객체 비슷한 타입이 됩니다. 실무에서는 배열을 예외 처리하거나, 깊은 Partial 이 정말 필요한지 먼저 따져 보는 편이 좋습니다. 재귀 타입은 [조건부 타입과 infer](/courses/typescript/04-type-system-advanced/03-conditional-infer)에서 더 자세히 다룹니다.

## 핵심 개념 3: as 로 키 재작성하기

`as` 절을 쓰면 순회하는 키를 다른 이름으로 바꿀 수 있습니다. 이를 **키 리매핑(key remapping)** 이라고 합니다.

```ts
type Getters<T> = {
  [K in keyof T as `get${Capitalize<string & K>}`]: () => T[K];
};

type OrderGetters = Getters<{ id: string; amount: number }>;
// { getId: () => string; getAmount: () => number }
```

`K` 가 `string | number | symbol` 일 수 있으므로 템플릿 리터럴에 넣기 전에 `string & K` 로 좁힙니다. `Capitalize` 는 문자열 리터럴 타입의 첫 글자를 대문자로 바꾸는 내장 타입입니다. 템플릿 리터럴 타입 자체는 [템플릿 리터럴 타입](/courses/typescript/04-type-system-advanced/04-template-literal-types)에서 깊게 다룹니다.

`as` 의 결과가 `never` 이면 그 키는 결과 타입에서 사라집니다. 이것을 키 필터로 사용합니다.

```ts
type PickByValue<T, V> = {
  [K in keyof T as T[K] extends V ? K : never]: T[K];
};

type NumericFields = PickByValue<Order, number>;  // { amount: number }
```

값이 `V` 에 할당 가능한 키만 남습니다. `OmitByValue` 는 조건의 두 갈래를 뒤집으면 됩니다. 이 기법은 "문자열 필드만", "함수 필드만", "optional 필드만" 같은 변형을 만들 때 유용합니다.

```ts
type OmitByValue<T, V> = {
  [K in keyof T as T[K] extends V ? never : K]: T[K];
};
```

키에 접두사·접미사를 붙이는 것도 같은 방식입니다.

```ts
type Prefixed<T, P extends string> = {
  [K in keyof T as `${P}${string & K}`]: T[K];
};

type ApiRow = Prefixed<Pick<Order, "id" | "amount">, "order_">;
// { order_id: string; order_amount: number }
```

키 리매핑은 편리하지만 **원본 키와 결과 키의 대응을 컴파일러가 검사하지 않는다**는 점을 기억해야 합니다. `Capitalize` 를 잘못 조합하면 런타임 코드가 기대하는 이름과 타입이 어긋날 수 있습니다. 키 이름을 바꾸는 순간 객체를 실제로 만드는 코드도 함께 바꿔야 합니다.

## 핵심 개념 4: 조합과 실전 패턴

매핑된 타입은 다른 타입 연산과 자유롭게 조합됩니다. 실무에서 자주 쓰는 형태를 정리하면 다음과 같습니다.

| 목적 | 타입 | 결과 |
|---|---|---|
| 수정 요청 | `Partial<Pick<T, K>>` | 일부 필드만 선택적으로 |
| 응답 DTO | `Omit<T, "password" \| "internalNote">` | 민감 필드 제거 |
| 폼 상태 | `{ [K in keyof T]: { value: T[K]; error: string \| null } }` | 필드마다 같은 구조 |
| 이벤트 핸들러 | `{ [K in keyof T as `on${Capitalize<string & K>}`]: (p: T[K]) => void }` | `onCreated`, `onShipped` |
| 읽기 전용 뷰 | `Readonly<Pick<T, K>>` | 공개 API 표면 |
| 키-값 사전 | `Record<Union, T>` | 유니온을 빠짐없이 채운 객체 |

세 번째 패턴은 폼 라이브러리에서 특히 자주 보입니다. 필드가 늘어도 상태 타입을 다시 쓰지 않아도 되고, `setField` 같은 함수가 `K extends keyof T` 로 필드 이름과 값 타입을 함께 검사할 수 있습니다.

```ts
type FieldState<T> = {
  [K in keyof T]: { value: T[K]; error: string | null; touched: boolean };
};

function setField<T, K extends keyof T>(state: FieldState<T>, key: K, value: T[K]): void {
  state[key] = { ...state[key], value, touched: true };
}
```

▶ 오른쪽 IDE의 `examples/01_mapped_basics.ts` 를 실행해 보세요. `Partial`·`Required`·`Readonly`·`Mutable` 을 직접 정의하고 내장 타입과 비교합니다. 이어서 `examples/02_key_remapping.ts` 에서 게터·이벤트 핸들러·값 조건 필터를, `examples/03_form_state.ts` 에서 폼 상태 모델링을 확인하세요.

## 핵심 개념 5: 흔한 함정

**수정자를 잃는 매핑.** `[K in keyof T]` 대신 키를 직접 나열하거나 `as` 로 키 집합을 바꾸면, 원본의 `?`·`readonly` 가 자동으로 보존된다고 기대할 수 없습니다. 수정자를 명시적으로 다시 붙이세요.

**`keyof` 가 유니온에서 교집합이 되는 문제.** `keyof (A | B)` 는 공통 키만 남깁니다. 유니온의 각 멤버를 따로 매핑하고 싶다면 동형 매핑을 사용하되, 결과가 유니온으로 분배된다는 점을 이해해야 합니다. `A | B` 의 모든 키를 합치고 싶다면 `keyof A | keyof B` 를 직접 쓰거나 별도 헬퍼가 필요합니다.

**인덱스 시그니처와 `string` 키.** `{ [key: string]: number }` 에 매핑을 적용하면 `K` 가 `string | number` 가 되어 템플릿 리터럴 키를 만들기 어렵습니다. `string & K` 로 좁히거나, 가능하면 구체적인 키 유니온을 가진 타입을 먼저 정의하세요.

**`any` 에 매핑.** `T` 가 `any` 이면 `keyof any` 가 `string | number | symbol` 이 되어 결과가 거의 모든 키를 받는 타입이 됩니다. 매핑된 타입은 `T` 가 구체적일 때만 의미가 있습니다.

**과한 키 변환.** `get`·`set`·`on` 접두사를 타입으로 자동 생성하면 편리하지만, IDE 자동 완성과 오류 메시지에서 원본 키를 찾기 어려워질 수 있습니다. 팀이 그 규칙을 알고 있을 때만 쓰세요.

**타입과 런타임의 분리.** 매핑된 타입은 컴파일 시점에만 존재합니다. `Getters<Order>` 타입을 선언해도 실제 게터 함수는 누군가 만들어야 합니다. 타입이 런타임 객체 생성을 대신하지 않는다는 점은 [런타임 검증](/courses/typescript/05-practical-typescript/02-runtime-validation)에서 다시 강조합니다.

## 실무에서는

**API 계약의 파생.** 서버의 `Order` 스키마에서 `CreateOrderRequest`, `UpdateOrderRequest`, `OrderSummary` 를 파생하면 필드 추가가 한 곳에서 끝납니다. 다만 공개 API 는 내부 타입을 그대로 노출하지 말고, `Pick`·`Omit` 으로 의도한 표면만 골라 내세요.

**폼과 상태 관리.** 필드별 `value`·`error`·`touched` 구조를 매핑으로 만들면 필드 추가 시 상태 타입과 렌더링 루프가 자동으로 맞습니다. React Hook Form 같은 라이브러리도 `FieldPath<T>` 같은 매핑·조건부 타입으로 필드 이름을 제한합니다.

**ORM 과 스키마.** Drizzle 같은 도구는 테이블 정의에서 `$inferSelect`·`$inferInsert` 를 파생합니다. 내부적으로 인덱스 접근과 매핑이 쓰이며, `Partial` 로 insert 타입을 만드는 식입니다. 생성된 타입을 직접 수정하지 말고 원본 스키마를 고쳐야 하는 이유가 여기에 있습니다.

**읽기 전용 경계.** 공개 함수의 반환 타입에 `Readonly<...>` 를 붙이면 호출자가 내부 상태를 바꾸지 못합니다. 런타임 `Object.freeze` 와는 별개이므로, 정말 필요한 곳에서만 조합하세요.

**타입 테스트.** 매핑된 타입은 결과가 눈에 보이지 않으므로 `Expect<Equal<...>>` 같은 타입 테스트로 의도를 고정합니다. [타입 추론과 애너테이션](/courses/typescript/03-type-system-basics/01-inference-annotations)에서 소개한 패턴을 그대로 씁니다.

## 정리

- 매핑된 타입은 `{ [K in keyof T]: ... }` 로 기존 타입의 키를 순회해 새 객체 타입을 만듭니다.
- `[K in keyof T]` 형태는 동형 매핑으로, 수정자를 보존하고 배열·튜플·유니온 구조를 유지합니다.
- `?`, `readonly` 앞에 `+`·`-` 를 붙여 수정자를 더하거나 뺍니다. `-?` 는 값 타입의 `undefined` 도 제거합니다.
- `as` 로 키 이름을 재작성하고, 결과를 `never` 로 만들면 키를 제외할 수 있습니다.
- `Partial`·`Required`·`Readonly`·`Record`·`Pick` 은 모두 매핑된 타입으로 구현됩니다.
- 매핑은 얕게 적용됩니다. 깊은 변형은 재귀가 필요하고, 배열·유니온에서의 동작을 반드시 확인해야 합니다.
- 타입은 런타임 객체를 만들지 않습니다. 키를 바꾸면 실제 데이터를 만드는 코드도 함께 바꿉니다.

실습 과제(`exercise.ts`)에서는 `MyPartial`, `MyRequired`, `MyReadonly`, `MyMutable`, `Getters`, `PickByValue` 를 직접 구현합니다. 채점은 수정자와 키 이름이 정확히 변환되었는지 타입 수준에서 확인하고, readonly 위반과 없는 키 접근이 거부되는지도 검사합니다.

## 다음 강의 예고

매핑된 타입은 키를 순회하지만, 값 타입에 따라 다른 결과를 만들려면 조건이 필요합니다. 다음 강의 [조건부 타입과 infer](/courses/typescript/04-type-system-advanced/03-conditional-infer)에서는 `T extends U ? X : Y` 의 분배 법칙, `infer` 로 함수 반환 타입·배열 요소·Promise 값을 추출하는 법, 그리고 재귀 조건부 타입의 한계를 배웁니다. 이번 강의의 `PickByValue` 도 사실 조건부 타입의 한 형태입니다.

## 더 읽을거리

- [TypeScript Handbook — Mapped Types](https://www.typescriptlang.org/docs/handbook/2/mapped-types.html)
- [TypeScript Handbook — Utility Types](https://www.typescriptlang.org/docs/handbook/utility-types.html)
- [TypeScript 4.1 — Key Remapping in Mapped Types](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-4-1.html)
- [TypeScript 2.8 — Conditional Types](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-2-8.html)
