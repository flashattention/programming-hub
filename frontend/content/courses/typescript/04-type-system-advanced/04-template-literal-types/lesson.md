---
title: "템플릿 리터럴 타입"
summary: "문자열 리터럴을 타입 수준에서 조립하고 분해하는 템플릿 리터럴 타입을 배웁니다. 이벤트 이름·핸들러 이름·라우트 경로·CSS 변수처럼 문자열 규칙이 중요한 API를 타입으로 강제하고, infer 와 재귀로 경로 매개변수를 추출하는 방법을 다룹니다."
duration: 60
level: 고급
tags: [typescript, template-literal-types, string-manipulation, routes, infer]
requiresKey: false
objectives:
  - "템플릿 리터럴 타입으로 문자열 리터럴 유니온을 조립하고, 조합이 어떻게 확장되는지 설명할 수 있다"
  - "Uppercase·Lowercase·Capitalize·Uncapitalize 내장 타입의 동작과 한계를 구분할 수 있다"
  - "infer 와 재귀 조건부 타입으로 문자열을 분해해 라우트 매개변수 이름을 추출할 수 있다"
  - "키 리매핑과 템플릿 리터럴을 결합해 이벤트·핸들러·API 필드 이름을 자동으로 만들 수 있다"
  - "문자열 유니온의 조합 폭발과 재귀 비용을 인식하고, 타입 대신 런타임 검증을 선택할 기준을 세울 수 있다"
---

## 왜 필요한가요?

프런트엔드 코드에는 문자열 규칙이 끊임없이 등장합니다. 이벤트 이름은 `order.created`, 핸들러는 `onOrderCreated`, 라우트는 `/orders/:orderId/items/:itemId`, CSS 변수는 `--brand-color` 입니다. 이 문자열들이 서로 어긋나면 런타임에서야 문제가 드러납니다.

```ts
emitter.on("order.created", handleCreated);
emitter.on("order.creatd", handleCreated);   // 오타인데 그냥 등록됩니다
```

라우트도 마찬가지입니다.

```ts
navigate(`/orders/${orderId}/items/${itemId}`);
navigate(`/order/${orderId}`);   // 경로가 틀려도 컴파일러는 모릅니다
```

문자열을 타입으로 만들면 이 문제를 컴파일 단계로 끌어올 수 있습니다. **템플릿 리터럴 타입(template literal type)** 은 JavaScript 템플릿 문자열과 같은 문법으로 문자열 리터럴 타입을 조립합니다.

```ts
type Route = `/orders/${string}/items/${string}`;
const ok: Route = "/orders/A-1001/items/I-2";
// @ts-expect-error — 경로 모양이 다릅니다
const bad: Route = "/order/A-1001";
```

`string` 자리에는 아무 문자열이나 들어가므로 이 예제는 모양만 검사합니다. 더 나아가 `infer` 와 재귀를 쓰면 `:orderId` 같은 이름을 뽑아낼 수 있고, 키 리매핑과 결합하면 이벤트 맵에서 핸들러 타입을 자동 생성할 수 있습니다. 이번 강의는 문자열을 타입의 재료로 다루는 방법을 다룹니다.

## 핵심 개념 1: 문자열을 조립하는 타입

템플릿 리터럴 타입은 백틱 안에 타입을 넣습니다. `${}` 안에는 `string`, `number`, `bigint`, `boolean`, `null`, `undefined` 같은 원시 타입이나 문자열·숫자 리터럴 유니온이 들어갑니다.

```ts
type EventName = "created" | "shipped" | "cancelled";
type HandlerName = `on${Capitalize<EventName>}`;
// "onCreated" | "onShipped" | "onCancelled"
```

유니온이 들어가면 **곱집합**으로 확장됩니다.

```ts
type Locale = "ko" | "en";
type Direction = "ltr" | "rtl";
type LocalizedKey = `${Locale}-${Direction}`;
// "ko-ltr" | "ko-rtl" | "en-ltr" | "en-rtl"
```

2×2 조합이 4개의 리터럴이 됩니다. 조합이 많아지면 타입도 그만큼 커집니다. 10×10 이면 100개, 100×100 이면 10,000개입니다. 이 점은 뒤에서 성능 이야기로 이어집니다.

### 내장 문자열 조작 타입

TypeScript 는 네 가지 문자열 조작 타입을 제공합니다.

| 타입 | 결과 | 예 |
|---|---|---|
| `Uppercase<S>` | 모두 대문자 | `Uppercase<"order">` → `"ORDER"` |
| `Lowercase<S>` | 모두 소문자 | `Lowercase<"ORDER">` → `"order"` |
| `Capitalize<S>` | 첫 글자만 대문자 | `Capitalize<"order">` → `"Order"` |
| `Uncapitalize<S>` | 첫 글자만 소문자 | `Uncapitalize<"Order">` → `"order"` |

이들은 **문자열 리터럴 타입에만** 동작합니다. `string` 에 적용하면 `string` 이 됩니다. `Capitalize<"order.created">` 는 `"Order.created"` 이지 `"Order.Created"` 가 아닙니다. 단어 경계를 알지 못하므로, 점·하이픈으로 나뉜 이름의 각 부분을 대문자로 만들려면 분해와 재조합이 필요합니다.

### 숫자와 불리언

```ts
type Version = `v${number}`;
type Flag = `flag-${boolean}`;

const version: Version = "v7";
const flag: Flag = "flag-true";
// @ts-expect-error — 소수점은 number 리터럴 패턴에 맞지 않습니다
const bad: Version = "v7.0";
```

`${number}` 는 숫자 리터럴의 문자열 표현을 받습니다. `"7"`, `"42"`, `"-1"` 등이 해당하고 `"7.0"` 은 숫자 리터럴이 아니므로 거부됩니다. `${boolean}` 은 `"true" | "false"` 로 확장됩니다.

### 템플릿 리터럴은 타입일 뿐

템플릿 리터럴 타입은 컴파일 시점에만 존재합니다. 런타임 문자열을 검사하지 않습니다.

```ts
function isVersion(value: string): value is `v${number}` {
  return /^v\d+$/.test(value);
}
```

타입 가드는 런타임 검사를 타입으로 연결하는 도구입니다. 외부에서 온 문자열을 `as Version` 으로 단언하면 검증 없이 타입만 믿게 됩니다. [런타임 검증](/courses/typescript/05-practical-typescript/02-runtime-validation)에서 이 주제를 더 다룹니다.

## 핵심 개념 2: 키 리매핑과 결합하기

템플릿 리터럴 타입은 매핑된 타입의 `as` 절과 만나면 강력해집니다. [매핑된 타입](/courses/typescript/04-type-system-advanced/02-mapped-types)에서 본 `Getters` 를 다시 봅시다.

```ts
type Handlers<T> = {
  [K in keyof T as `on${Capitalize<string & K>}`]: (payload: T[K]) => void;
};

type EventMap = {
  created: { orderId: string };
  shipped: { orderId: string; trackingNumber: string };
};

type OrderHandlers = Handlers<EventMap>;
// { onCreated: (p: { orderId: string }) => void;
//   onShipped: (p: { orderId: string; trackingNumber: string }) => void }
```

`string & K` 로 키를 문자열로 좁힌 뒤 템플릿에 넣습니다. 이제 이벤트를 추가하면 핸들러 타입이 자동으로 생기고, 오타는 컴파일 오류가 됩니다. 접두사에 점을 넣어 네임스페이스처럼 만들 수도 있습니다.

```ts
type Channels<T> = {
  [K in keyof T as `events.${string & K}`]: (payload: T[K]) => void;
};
```

`events.created`, `events.shipped` 처럼 점이 포함된 키도 문자열 리터럴이므로 문제없습니다. 같은 원리로 `field_${K}`, `data-${K}`, `on:${K}` 같은 규칙을 타입으로 강제할 수 있습니다.

### 이벤트 이름에서 핸들러 이름으로

실무에서는 이벤트 문자열과 핸들러 함수 이름을 함께 관리합니다.

```ts
type EventName = "order.created" | "order.shipped";
type HandlerKey = `on${Capitalize<EventName>}`;
// "onOrder.created" | "onOrder.shipped" — 점이 남습니다
```

점이 있는 이벤트 이름은 `Capitalize` 만으로 깔끔한 핸들러 이름이 되지 않습니다. 점을 기준으로 나누고 각 부분을 대문자로 만드는 헬퍼가 필요합니다.

```ts
type Split<S extends string, D extends string> = S extends `${infer Head}${D}${infer Tail}`
  ? [Head, ...Split<Tail, D>]
  : [S];

type EventParts = Split<"order.created", ".">;   // ["order", "created"]
```

점으로 나눈 조각을 각각 `Capitalize` 하고 다시 합치면 `onOrderCreated` 를 만들 수 있지만, 튜플을 다시 문자열로 합치는 헬퍼까지 필요해 타입이 빠르게 복잡해집니다. 이렇게 여러 단계를 거치면 타입이 읽기 어려워집니다. 실제로는 이벤트 이름에 점을 쓰지 않고 `orderCreated` 처럼 카멜 케이스로 통일하거나, 이벤트와 핸들러 이름을 각각 명시하는 편이 유지보수에 낫습니다. **문자열 변환 타입은 규칙이 단순할 때 가장 효과적입니다.**

```mermaid
flowchart LR
    A["EventMap 의 키 created | shipped"] --> B["as 절에서 템플릿 리터럴"]
    B --> C["on + Capitalize"]
    C --> D["onCreated | onShipped"]
    D --> E["핸들러 객체 타입"]
    E --> F["누락·오타는 컴파일 오류"]
```

## 핵심 개념 3: 문자열을 분해하는 타입

`infer` 를 템플릿 리터럴 안에 쓰면 문자열의 일부를 꺼낼 수 있습니다.

```ts
type BeforeDot<S extends string> = S extends `${infer Head}.${string}` ? Head : never;
type AfterDot<S extends string> = S extends `${string}.${infer Tail}` ? Tail : never;

type A = BeforeDot<"order.created">;   // "order"
type B = AfterDot<"order.created">;    // "created"
```

이 패턴을 재귀와 결합하면 구분자로 문자열을 나누는 `Split` 이 됩니다.

```ts
type Split<S extends string, D extends string> = S extends `${infer Head}${D}${infer Tail}`
  ? [Head, ...Split<Tail, D>]
  : [S];

type Parts = Split<"orders/A-1001/items", "/">;   // ["orders", "A-1001", "items"]
```

`Split` 은 "첫 구분자 앞부분을 Head, 뒷부분을 Tail 로" 나누고 Tail 에 다시 적용합니다. 구분자가 없으면 `[S]` 로 멈춥니다. 빈 문자열은 `[""]` 가 되므로, 경로처럼 앞에 `/` 가 붙는 문자열은 첫 요소가 `""` 가 됩니다.

### 라우트 매개변수 추출

`Split` 결과를 매핑하면서 `:이름` 형태의 조각만 키로 남깁니다.

```ts
type RouteParams<S extends string> = {
  [Part in Split<S, "/">[number] as Part extends `:${infer Name}` ? Name : never]: string;
};

type P = RouteParams<"/orders/:orderId/items/:itemId">;
// { orderId: string; itemId: string }
```

`:orderId` 조각은 `:${infer Name}` 패턴에 맞아 `Name = "orderId"` 가 되고, 나머지 조각은 `never` 가 되어 사라집니다. 이 타입을 함수와 결합하면 경로 생성이 안전해집니다.

```ts
function buildPath<const S extends string>(template: S, params: RouteParams<S>): string {
  return template.replace(/:([A-Za-z][A-Za-z0-9]*)/g, (_, name: string) =>
    (params as Record<string, string>)[name] ?? ""
  );
}

const path = buildPath("/orders/:orderId", { orderId: "A-1001" });
// "/orders/A-1001"
```

`const S` 타입 매개변수(TypeScript 5.0+)를 쓰면 `template` 의 문자열 리터럴이 유지되어 `RouteParams<S>` 가 정확히 계산됩니다. `const` 가 없으면 `S` 가 `string` 으로 넓혀져 매개변수 정보가 사라집니다.

### 문자열 치환

재귀 템플릿 리터럴로 문자열을 치환할 수도 있습니다.

```ts
type ReplaceAll<S extends string, From extends string, To extends string> = From extends ""
  ? S
  : S extends `${infer Head}${From}${infer Tail}`
    ? `${Head}${To}${ReplaceAll<Tail, From, To>}`
    : S;

type Slashed = ReplaceAll<"orders.A-1.items", ".", "/">;   // "orders/A-1/items"
```

정규식을 대신하는 것은 아닙니다. 특정 구분자의 단순 치환에는 유용하지만, 복잡한 패턴 매칭은 타입 시스템의 영역이 아닙니다. 실제 문자열 변환은 런타임에서 하고, 타입은 결과의 모양만 검사하는 편이 안전합니다.

## 핵심 개념 4: 실무 패턴

| 목적 | 타입 | 효과 |
|---|---|---|
| 이벤트 핸들러 | `{ [K in keyof E as `on${Capitalize<K>}`]: (p: E[K]) => void }` | 이벤트 추가 시 자동 생성 |
| 라우트 매개변수 | `RouteParams<"/orders/:id">` | 경로 생성·파싱 누락 방지 |
| 쿼리 키 | `` `filter.${string}` \| `sort.${string}` `` | 허용된 키 접두사 강제 |
| CSS 변수 | `` `--${string}` `` | 디자인 토큰 이름 제한 |
| API 필드 | `` `field_${keyof T}` `` | snake_case 응답 매핑 |
| 국제화 키 | `` `${Locale}.${Namespace}.${string}` `` | 로케일·네임스페이스 누락 방지 |

쿼리 키는 특히 유용합니다. 서버가 `filter.status`, `sort.amount` 같은 형식을 요구할 때, 문자열 전체를 유니온으로 나열하지 않고 접두사 규칙만 타입으로 표현할 수 있습니다. 다만 이 경우 값 부분은 여전히 `string` 이므로, 실제 허용 값은 서버 스키마나 별도 유니온으로 검증해야 합니다.

```ts
type SortKey = `sort.${"amount" | "createdAt"}`;
const sort: SortKey = "sort.amount";
// @ts-expect-error — 허용되지 않은 정렬 키
const badSort: SortKey = "sort.password";
```

▶ 오른쪽 IDE의 `examples/01_strings.ts` 를 실행해 보세요. 문자열 조합, 내장 조작 타입, 숫자·불리언 패턴, CSS 변수 제한을 확인합니다. 이어서 `examples/02_key_remapping.ts` 에서 이벤트 핸들러 이름 생성, `examples/03_routes.ts` 에서 경로 매개변수 추출과 경로 생성·파싱을 실행해 보세요.

## 핵심 개념 5: 흔한 함정과 성능

**조합 폭발.** 템플릿 리터럴에 여러 유니온을 넣으면 곱집합이 됩니다. `type T = `${A}-${B}-${C}`` 에서 각각 20개면 8,000개의 리터럴이 생깁니다. 자동 완성과 오류 메시지가 느려지고, 컴파일 시간이 늘어납니다. 조합이 큰 경우에는 문자열 전체를 유니온으로 만들지 말고, 접두사만 제한하거나 런타임 검증을 쓰세요.

**`string` 으로 넓어짐.** `const event = "created"` 는 리터럴이지만, 함수 매개변수나 객체 프로퍼티를 거치면 `string` 으로 넓어질 수 있습니다. `as const`, `const` 타입 매개변수, `satisfies` 로 리터럴을 유지해야 템플릿 타입이 의미를 가집니다.

**`Capitalize` 의 오해.** 첫 글자만 바꿉니다. `"order.created"` → `"Order.created"` 입니다. 단어별 대문자화를 기대하면 안 됩니다. 점·하이픈이 포함된 이름은 규칙을 단순화하거나 별도 헬퍼가 필요합니다.

**정규식 대체 불가.** 템플릿 리터럴 타입은 정규식이 아닙니다. `\d+`, 선택 그룹, 부정 전방 탐색 같은 표현을 쓸 수 없습니다. 복잡한 형식 검사는 런타임에서 정규식으로 하고, 타입은 "이 함수가 검증된 문자열을 받는다"는 표시로 쓰세요.

**재귀 깊이.** `Split`·`ReplaceAll` 은 문자열 길이에 비례해 재귀합니다. 아주 긴 문자열 리터럴에 적용하면 컴파일러 깊이 제한에 부딪힙니다. 경로·이벤트 이름처럼 짧고 구조적인 문자열에만 쓰는 것이 안전합니다.

**타입과 런타임의 이중 관리.** 경로 타입을 정의했더라도 실제 라우터가 그 규칙을 지키는지는 별개입니다. `buildPath` 같은 함수를 타입과 함께 제공하고, 외부 입력은 `parsePath` 에서 검증하세요.

## 실무에서는

**타입 안전한 라우팅.** React Router·Next.js 의 경로 문자열을 템플릿 타입으로 감싸면 `navigate` 호출에서 매개변수 누락을 잡을 수 있습니다. 파일 기반 라우팅은 생성된 타입을 쓰는 경우가 많지만, 원리는 같습니다.

**이벤트 버스.** `EventMap` 과 `Handlers<T>` 를 함께 두면 이벤트 추가 시 핸들러 등록 누락을 컴파일러가 알려 줍니다. [keyof·typeof·인덱스 접근 타입](/courses/typescript/04-type-system-advanced/01-keyof-typeof-indexed)의 이벤트 맵 패턴을 이름 생성까지 확장한 형태입니다.

**디자인 시스템.** `--color-brand`, `--space-4` 같은 CSS 변수 이름을 템플릿 타입으로 제한하면 오타가 빌드에서 잡힙니다. 토큰 정의를 `as const` 로 두고 `keyof typeof tokens` 와 조합하세요.

**API 클라이언트.** `` `${Method} ${Path}` `` 형태의 키로 엔드포인트 타입을 만들면 HTTP 메서드와 경로 조합을 타입으로 관리할 수 있습니다. 다만 조합이 커지지 않도록 경로를 계층적으로 나누는 설계가 필요합니다.

**국제화.** `` `${Locale}.${Namespace}.${Key}` `` 같은 키 규칙을 타입으로 만들면 번역 파일에 없는 키를 컴파일에서 잡을 수 있습니다. 번역 키가 수천 개라면 전체를 리터럴 유니온으로 만드는 대신, 네임스페이스 단위로 나누는 편이 낫습니다.

## 정리

- 템플릿 리터럴 타입은 `${}` 안에 원시 타입·리터럴 유니온을 넣어 문자열 타입을 조립합니다.
- 유니온을 넣으면 곱집합으로 확장됩니다. 조합이 크면 컴파일 비용이 급증합니다.
- `Uppercase`·`Lowercase`·`Capitalize`·`Uncapitalize` 는 첫 글자 또는 전체 대소문자만 바꿉니다.
- `infer` 와 재귀로 문자열을 분해해 `Split`, 경로 매개변수, 치환 타입을 만들 수 있습니다.
- 키 리매핑 `as` 와 결합하면 이벤트·핸들러·API 필드 이름을 자동 생성합니다.
- 템플릿 리터럴 타입은 컴파일 시점에만 존재합니다. 런타임 검증을 대체하지 않습니다.

실습 과제(`exercise.ts`)에서는 `Split`, `HandlerName`, `RouteParams`, `buildPath` 를 완성합니다. 채점은 문자열 분해 결과와 경로 매개변수 객체가 정확한지, 누락·초과 매개변수가 컴파일 오류가 되는지, 실제 경로 치환이 맞는지를 확인합니다.

## 다음 강의 예고

지금까지 `keyof`, 매핑, 조건부, `infer`, 템플릿 리터럴을 따로 배웠습니다. 다음 강의 [유틸리티 타입 직접 구현](/courses/typescript/04-type-system-advanced/05-utility-types)에서는 이 도구들을 모두 조합해 `Partial`, `Pick`, `Omit`, `Record`, `ReturnType`, `Awaited`, `NoInfer` 를 직접 만듭니다. 라이브러리 타입 정의를 읽는 힘이 한 단계 올라갑니다.

## 더 읽을거리

- [TypeScript Handbook — Template Literal Types](https://www.typescriptlang.org/docs/handbook/2/template-literal-types.html)
- [TypeScript 4.1 — Template Literal Types](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-4-1.html)
- [TypeScript 5.0 — const Type Parameters](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-5-0.html)
- [TypeScript Handbook — Intrinsic String Manipulation Types](https://www.typescriptlang.org/docs/handbook/utility-types.html#intrinsic-string-manipulation-types)
