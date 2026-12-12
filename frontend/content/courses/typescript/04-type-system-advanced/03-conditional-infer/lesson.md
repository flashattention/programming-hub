---
title: "조건부 타입과 infer"
summary: "타입 수준의 if 문인 조건부 타입과, 패턴 안에서 타입을 꺼내는 infer 를 배웁니다. 유니온이 갈라지는 분배 법칙, [T] extends [U] 로 분배를 막는 법, 함수 반환 타입·매개변수·Promise·튜플 요소를 추출하는 패턴, 재귀 조건부 타입의 한계를 다룹니다."
duration: 60
level: 고급
tags: [typescript, conditional-types, infer, distributive, recursion]
requiresKey: false
objectives:
  - "T extends U ? X : Y 조건부 타입을 작성하고, extends 가 동등성이 아니라 할당 가능성 검사임을 설명할 수 있다"
  - "naked 타입 매개변수에서 유니온이 분배되는 규칙과 [T] extends [U] 로 분배를 막는 방법을 구분할 수 있다"
  - "infer 로 함수 반환 타입·매개변수·배열 요소·Promise 값·튜플의 앞뒤 요소를 추출할 수 있다"
  - "재귀 조건부 타입으로 중첩 Promise나 객체를 평탄화하고, 컴파일러 깊이 한계를 고려할 수 있다"
  - "any·never·unknown 이 조건부 타입에서 만드는 특수한 결과를 알고, 과한 타입 계산을 피하는 기준을 세울 수 있다"
---

## 왜 필요한가요?

API 응답을 감싸는 공통 타입이 있다고 합시다.

```ts
type ApiResponse<T> =
  | { ok: true; data: T; requestId: string }
  | { ok: false; error: { code: string; message: string } };
```

화면 코드는 `response.ok` 로 분기한 뒤 `response.data` 를 씁니다. 그런데 응답을 한 번 더 감싸는 계층이 생기면 타입이 길어집니다.

```ts
type OrderResponse = ApiResponse<Order>;
type Wrapped = Promise<ApiResponse<Order>>;
```

`Wrapped` 에서 실제 주문 타입 `Order` 를 꺼내고 싶습니다. `Promise` 를 벗기고, `ApiResponse` 의 성공 쪽 `data` 를 꺼내는 일은 타입마다 반복됩니다. 이때 필요한 것이 **조건부 타입(conditional type)** 입니다.

```ts
type Unwrap<T> = T extends Promise<infer U>
  ? U extends { ok: true; data: infer D }
    ? D
    : never
  : never;

type OrderData = Unwrap<Wrapped>;   // Order
```

`extends` 로 모양을 검사하고, `infer` 로 그 안의 타입을 꺼냅니다. 라이브러리의 `ReturnType`, `Parameters`, `Awaited`, `Exclude`, `Extract` 가 모두 이 두 도구로 만들어집니다. 이번 강의에서는 조건부 타입이 유니온을 어떻게 다루는지, `infer` 를 어디에 놓을 수 있는지, 재귀가 어디까지 허용되는지를 차례로 봅니다. 이 도구는 [템플릿 리터럴 타입](/courses/typescript/04-type-system-advanced/04-template-literal-types)과 결합하면 문자열까지 분해하는 타입이 됩니다.

## 핵심 개념 1: 조건부 타입의 문법과 의미

조건부 타입은 `T extends U ? X : Y` 입니다. `T` 가 `U` 에 **할당 가능하면** `X`, 아니면 `Y` 가 됩니다.

```ts
type IsString<T> = T extends string ? true : false;

type A = IsString<"paid">;   // true
type B = IsString<42>;       // false
type C = IsString<string>;   // true
```

여기서 `extends` 는 클래스 상속이 아니라 "`T` 를 `U` 자리에 넣을 수 있는가"입니다. `"paid"` 는 `string` 에 들어가므로 true 입니다. 그래서 조건부 타입은 **동등성 검사가 아니라 할당 가능성 검사**입니다.

```ts
type IsExactlyString<T> = T extends string ? true : false;

type D = IsExactlyString<"paid" | 42>;   // boolean
```

`"paid" | 42` 는 `string` 에 통째로 들어갈 수 없지만, 결과가 `false` 하나가 아니라 `boolean` 이 되었습니다. 이유는 다음 절의 분배 법칙입니다.

### 리터럴과 넓은 타입

```ts
type IsLiteral<T> = string extends T ? true : false;
type E = IsLiteral<"paid">;   // false ("paid" 는 string 보다 좁음)
type F = IsLiteral<string>;   // true
```

조건의 방향을 바꾸면 의미가 달라집니다. `T extends string` 은 "T 가 문자열 계열인가", `string extends T` 는 "T 가 모든 문자열을 받을 수 있을 만큼 넓은가"입니다.

### 조건부 타입은 지연 평가됩니다

제네릭 함수 안에서 조건부 타입을 쓰면, 타입 매개변수가 아직 구체화되지 않았을 때 컴파일러는 결과를 미룹니다. 그래서 함수 본문에서 조건부 타입 결과를 다루기가 까다로울 수 있습니다.

```ts
function firstOrNull<T>(items: T[]): T extends never ? null : T | null {
  return (items[0] ?? null) as T extends never ? null : T | null;
}
```

이런 코드는 단언이 필요해지기 쉽습니다. 조건부 타입은 **호출자에게 정확한 타입을 알려 주는 데** 강하고, 함수 내부 구현을 단순하게 만드는 도구는 아닙니다. 내부 구현에는 단순한 제네릭을 쓰고, 공개 시그니처에만 조건부 타입을 쓰는 편이 안전합니다.

## 핵심 개념 2: 분배 법칙

조건부 타입의 `T` 가 **naked 타입 매개변수**(다른 타입으로 감싸지 않은 `T`)이고 실제 타입이 유니온이면, 조건은 각 멤버에 따로 적용된 뒤 결과가 다시 유니온으로 합쳐집니다.

```ts
type ToArray<T> = T extends unknown ? T[] : never;

type G = ToArray<string | number>;
// string[] | number[]   ( (string | number)[] 가 아닙니다 )
```

`string | number` 가 `string` 과 `number` 로 갈라져 각각 `string[]`, `number[]` 가 되고, 다시 합쳐집니다. 이 규칙 덕분에 `Exclude` 와 `Extract` 가 동작합니다.

```ts
type MyExclude<T, U> = T extends U ? never : T;
type MyExtract<T, U> = T extends U ? T : never;

type Status = "paid" | "shipped" | "cancelled";
type Active = MyExclude<Status, "cancelled">;   // "paid" | "shipped"
```

`never` 는 빈 유니온이므로 분배할 멤버가 없어 결과도 `never` 입니다. 이것은 "아무것도 남지 않았다"를 표현하는 정상 동작입니다.

### 분배를 막는 방법

유니온 전체를 하나의 타입으로 비교하고 싶다면 `T` 를 대괄호로 감쌉니다.

```ts
type IsStringUnion<T> = T extends string ? true : false;      // 분배
type IsStringWhole<T> = [T] extends [string] ? true : false;  // 분배 안 함

type H = IsStringUnion<"a" | "b">;   // true (각 멤버가 string)
type I = IsStringWhole<"a" | "b">;   // true ("a"|"b" 전체가 string 에 들어감)
type J = IsStringWhole<"a" | 1>;     // false
```

`[T]` 는 튜플로 감싸 `T` 를 naked 가 아니게 만듭니다. "유니온 전체가 조건을 만족하는가"를 물을 때 필수입니다. `NonNullable<T>` 구현도 `T extends null | undefined ? never : T` 로 분배를 이용합니다.

### any, unknown, never, boolean

| 입력 | `T extends string ? true : false` | 이유 |
|---|---|---|
| `any` | `boolean` | any 는 모든 타입에 할당 가능하므로 두 갈래가 모두 된다 |
| `unknown` | `false` | unknown 은 string 에 할당할 수 없다 |
| `never` | `never` | 빈 유니온이라 분배할 멤버가 없다 |
| `true \| false` | `boolean` | boolean 은 true 와 false 의 유니온이다 |

`any` 가 `boolean` 이 되는 것은 특히 위험합니다. `any` 가 섞이면 조건부 타입이 "둘 다"가 되어 검사가 무력화됩니다. `IsAny<T>` 같은 별도 검사를 쓰지 않는 한, `any` 는 조건부 타입의 결과를 예측하기 어렵게 만듭니다.

```mermaid
flowchart TD
    A["T = string | number"] --> B{"T 가 naked 타입 매개변수인가"}
    B -->|"예"| C["string 에 조건 적용"]
    B -->|"예"| D["number 에 조건 적용"]
    C --> E["결과 A"]
    D --> F["결과 B"]
    E --> G["A | B"]
    F --> G
    B -->|"아니오 ([T])"| H["유니온 전체에 한 번 적용"]
```

## 핵심 개념 3: infer 로 타입 꺼내기

`infer` 는 조건부 타입의 패턴 안에서 새로운 타입 변수를 선언합니다. `T extends Promise<infer U>` 는 "T 가 Promise 모양이면 그 안의 타입을 U 라고 부르겠다"는 뜻입니다.

```ts
type MyReturnType<T> = T extends (...args: any[]) => infer R ? R : never;
type MyParameters<T> = T extends (...args: infer P) => any ? P : never;

type R = MyReturnType<typeof createOrder>;   // { id: string; ... }
type P = MyParameters<typeof createOrder>;   // [customerId: string, amount: number]
```

`infer` 는 여러 위치에 놓을 수 있습니다.

```ts
type ElementOf<T> = T extends readonly (infer U)[] ? U : never;
type AwaitedOne<T> = T extends PromiseLike<infer U> ? U : T;

type Head<T extends readonly unknown[]> = T extends readonly [infer H, ...unknown[]] ? H : never;
type Tail<T extends readonly unknown[]> = T extends readonly [unknown, ...infer R] ? R : never;
type Last<T extends readonly unknown[]> = T extends readonly [...unknown[], infer L] ? L : never;
```

`readonly` 와 `...` 를 패턴에 포함하면 readonly 배열과 튜플을 구분해 다룰 수 있습니다. `Last` 는 "앞쪽은 무엇이든, 마지막 하나를 L 로"라는 패턴입니다. 빈 튜플 `[]` 는 마지막 요소가 없으므로 조건이 false 가 되어 `never` 가 됩니다.

### 같은 이름으로 여러 번 infer 하면

`infer` 한 변수가 패턴 안에서 여러 번 나오면 후보가 하나로 정해지지 않을 수 있습니다. 공변 위치(프로퍼티 값)에서는 후보들의 유니온, 반공변 위치(함수 매개변수)에서는 교집합이 됩니다.

```ts
type ValueOf<T> = T extends { a: infer U; b: infer U } ? U : never;
type V = ValueOf<{ a: string; b: number }>;   // string | number

type ParamOf<T> = T extends { (x: infer U): void; (y: infer U): void } ? U : never;
type W = ParamOf<{ (x: string): void; (y: number): void }>;   // string & number = never
```

두 번째 결과가 `never` 인 이유는 두 후보가 반공변 위치에서 교집합으로 합쳐지기 때문입니다. 반대로 프로퍼티 값처럼 공변 위치에서 같은 이름을 쓰면 유니온이 됩니다. 이처럼 `infer` 의 결과는 위치와 분배에 따라 달라지므로, 복잡한 패턴은 타입 테스트로 결과를 고정해야 합니다.

### infer 제약(TypeScript 4.7+)

`infer U extends string` 처럼 `infer` 변수에 제약을 걸 수 있습니다.

```ts
type FirstString<T> = T extends readonly [infer S extends string, ...unknown[]] ? S : never;
type K = FirstString<["paid", 1]>;   // "paid"
type L = FirstString<[1, "paid"]>;   // never
```

제약을 만족하지 않으면 조건 전체가 false 가 됩니다. 패턴을 더 정밀하게 표현할 수 있지만, 읽기 어려워지므로 필요한 곳에만 씁니다.

## 핵심 개념 4: 재귀 조건부 타입

조건부 타입은 자기 자신을 참조할 수 있습니다. 중첩된 Promise 나 객체를 끝까지 벗길 때 씁니다.

```ts
type DeepAwaited<T> = T extends PromiseLike<infer U> ? DeepAwaited<U> : T;

type M = DeepAwaited<Promise<Promise<Promise<number>>>>;   // number
```

`Awaited<T>` 는 라이브러리에 이미 있지만, 직접 만들어 보면 재귀의 기본형을 이해할 수 있습니다. 객체를 재귀적으로 읽기 전용으로 만드는 타입도 같은 구조입니다.

```ts
type DeepReadonly<T> = T extends (...args: any[]) => unknown
  ? T
  : T extends object
    ? { readonly [K in keyof T]: DeepReadonly<T[K]> }
    : T;
```

함수를 먼저 처리하는 이유는 함수도 `object` 이기 때문입니다. 함수를 객체로 매핑하면 호출 가능한 타입이 깨집니다. 배열은 동형 매핑 덕분에 `readonly` 배열로 유지됩니다.

```mermaid
flowchart TD
    A["DeepReadonly<T>"] --> B{"T 가 함수인가"}
    B -->|"예"| C["T 그대로"]
    B -->|"아니오"| D{"T 가 object 인가"}
    D -->|"아니오"| E["T 그대로 (원시 타입)"]
    D -->|"예"| F["각 키를 readonly 로 매핑"]
    F --> G["값에 DeepReadonly 재귀 적용"]
```

### 재귀의 한계

컴파일러는 타입 인스턴스화 깊이에 제한을 둡니다. 깊은 재귀는 결국 `Type instantiation is excessively deep and possibly infinite` 같은 오류로 이어집니다. 재귀를 멈추는 조건을 반드시 두고, 깊이 제한을 두는 편이 안전합니다.

깊이를 세는 타입은 튜플 길이를 이용해 구현할 수 있지만, 코드가 급격히 복잡해집니다. 실무에서는 "3단계까지만" 같은 단순한 제한을 두거나, 라이브러리의 검증된 타입을 쓰는 것이 낫습니다. 타입 성능과 한계는 [타입 레벨 프로그래밍과 한계](/courses/typescript/04-type-system-advanced/06-type-level-programming)에서 더 다룹니다.

▶ 오른쪽 IDE의 `examples/01_distribution.ts` 를 실행해 보세요. 유니온이 분배되는 모습과 `[T] extends [U]` 로 분배를 막는 차이를 확인합니다. 이어서 `examples/02_infer.ts` 에서 반환 타입·매개변수·튜플·Promise 추출을, `examples/03_api_result.ts` 에서 API 응답과 `DeepReadonly` 를 실행해 보세요.

## 핵심 개념 5: 흔한 함정과 판단 기준

| 함정 | 증상 | 해결 |
|---|---|---|
| 분배를 의도하지 않음 | 유니온 전체 검사가 멤버별 검사가 됨 | `[T] extends [U]` |
| `any` 가 섞임 | 결과가 `boolean` 이나 양쪽 유니온이 됨 | `unknown` 으로 받고 검증 |
| `never` 를 잊음 | 빈 유니온에서 결과가 `never` 인데 오류로 오해 | `never` 는 정상적인 "없음" |
| 함수를 객체로 재귀 | 호출 시그니처가 사라짐 | 함수를 먼저 분기 |
| 깊은 재귀 | 컴파일러 깊이 초과, 편집기 느려짐 | 깊이 제한 또는 단순한 타입 |
| `infer` 남용 | 오류 메시지가 읽기 어려움 | 공개 API 에서는 단순한 제네릭 |

조건부 타입을 쓸지 판단하는 기준은 **호출자가 타입을 예측할 수 있는가**입니다. `ReturnType`·`Awaited` 처럼 결과가 명확한 도구는 좋습니다. 여러 겹의 조건과 재귀가 얽힌 타입은 작성자만 이해하고, 오류가 났을 때 해결하기 어렵습니다. 그런 타입은 런타임 검증이나 코드 생성으로 푸는 편이 유지보수에 유리할 수 있습니다.

## 실무에서는

**API 래퍼 타입.** `ApiResponse<T>`, `Paginated<T>`, `Result<T, E>` 같은 공통 래퍼에서 성공 데이터만 꺼내는 타입을 조건부로 정의합니다. 서버 응답을 컴포넌트 props 로 넘길 때 중첩을 풀어 주는 데 유용합니다.

**라이브러리 타입 읽기.** `ReturnType`, `Parameters`, `Awaited`, `Exclude`, `Extract`, `NonNullable` 은 모두 이번 강의의 도구로 구현됩니다. React 의 `ComponentProps<T>`, TanStack Query 의 `inferData`, ORM 의 `$inferSelect` 도 같은 원리입니다.

**상태 머신.** 판별 유니온에서 `never` 를 이용한 exhaustive 검사는 조건부 타입과 함께 쓰입니다. 모든 상태를 처리했는지 컴파일러가 확인하게 만들 수 있습니다.

**점진적 마이그레이션.** 레거시 API 의 반환 타입이 `any` 라면, 조건부 타입으로 감싸기보다 먼저 `unknown` 으로 바꾸고 런타임 검증을 붙입니다. `any` 위에 세운 조건부 타입은 겉보기만 정교하고 실제 검사는 하지 않습니다.

**타입 테스트.** 조건부 타입은 결과가 눈에 보이지 않으므로 `Expect<Equal<...>>` 로 의도를 고정합니다. 여러 입력(유니온, `never`, `any`, 빈 튜플)을 넣어 경계 동작을 확인하세요.

## 정리

- `T extends U ? X : Y` 는 할당 가능성을 검사합니다. 동등성 검사가 아닙니다.
- naked 타입 매개변수에 유니온이 들어오면 분배됩니다. `[T] extends [U]` 로 분배를 막습니다.
- `any` 는 두 갈래를 모두, `unknown` 은 false 쪽, `never` 는 빈 결과를 만듭니다.
- `infer` 로 함수 반환·매개변수·배열 요소·Promise 값·튜플 앞뒤를 꺼냅니다.
- 재귀 조건부 타입으로 중첩을 평탄화할 수 있지만 깊이 제한과 성능을 고려해야 합니다.
- 조건부 타입은 공개 시그니처에 강하고, 함수 내부 구현에는 단순한 제네릭이 낫습니다.

실습 과제(`exercise.ts`)에서는 `MyExclude`, `MyExtract`, `MyReturnType`, `MyParameters`, `MyAwaited`, `Last` 와 런타임 `unwrap` 을 완성합니다. 채점은 유니온 분배, `never`, 중첩 Promise, 빈 튜플 같은 경계를 타입 테스트로 확인하고, 성공·실패 응답의 런타임 동작도 검사합니다.

## 다음 강의 예고

조건부 타입은 타입의 **모양**을 분해했습니다. 다음 강의 [템플릿 리터럴 타입](/courses/typescript/04-type-system-advanced/04-template-literal-types)에서는 문자열 리터럴을 분해하고 조립합니다. `on${Capitalize<K>}` 같은 이벤트 이름, `/orders/:id` 같은 라우트 경로에서 매개변수를 추출하는 타입, 문자열 유니온의 조합 폭발을 다룹니다.

## 더 읽을거리

- [TypeScript Handbook — Conditional Types](https://www.typescriptlang.org/docs/handbook/2/conditional-types.html)
- [TypeScript Handbook — Distributive Conditional Types](https://www.typescriptlang.org/docs/handbook/2/conditional-types.html#distributive-conditional-types)
- [TypeScript 4.7 — infer Type Constraints](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-4-7.html)
- [TypeScript Handbook — Awaited](https://www.typescriptlang.org/docs/handbook/utility-types.html#awaitedtype)
