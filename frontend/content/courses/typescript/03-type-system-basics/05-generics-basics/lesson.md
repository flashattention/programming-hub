---
title: "제네릭 기초"
summary: "타입을 매개변수로 받는 제네릭으로, 한 번 작성한 함수·타입·클래스를 여러 타입에 안전하게 재사용합니다. 타입 매개변수가 입력과 출력을 잇는 원리, extends 로 거는 제약, 기본값, 그리고 any 로 때우거나 쓸데없이 제네릭을 만드는 흔한 실수를 다룹니다."
duration: 55
level: 초급
tags: [typescript, generics, type-parameters, constraints, keyof]
requiresKey: false
objectives:
  - 타입 매개변수를 가진 제네릭 함수를 작성하고, 호출할 때 타입이 어떻게 추론되는지 설명할 수 있다
  - extends 제약으로 타입 매개변수가 가져야 할 최소 조건을 걸고, 제약과 일반 매개변수 타입의 차이를 설명할 수 있다
  - K extends keyof T 패턴으로 객체와 키를 함께 받는 함수를 타입 안전하게 만들 수 있다
  - 제네릭 타입 별칭·인터페이스·클래스를 정의하고 기본 타입 매개변수를 지정할 수 있다
  - 타입 매개변수가 필요 없는 경우와 any 로 대신하면 안 되는 이유를 판단할 수 있다
---

## 왜 필요한가요?

주문 목록에서 마지막 항목을 꺼내는 함수를 만든다고 합시다.

```ts
function lastOrder(items: Order[]): Order | undefined {
  return items[items.length - 1];
}
```

곧 상품 목록, 고객 목록, 로그 목록에도 같은 함수가 필요해집니다. 타입만 다르고 본문은 똑같은 함수를 `lastProduct`, `lastCustomer` 로 복사할 수는 없습니다. 그렇다고 `any` 로 받으면 어떻게 될까요?

```ts
function last(items: any[]): any {
  return items[items.length - 1];
}

const order = last(orders);
order.amout.toFixed();   // 오타(amout)인데 컴파일러가 아무 말도 하지 않습니다 → 실행 중 TypeError
```

`any` 는 타입 검사를 끄는 것이라서, 반환값에서 타입 정보가 사라집니다. 들어간 것이 `Order[]` 였다는 사실을 나오는 쪽이 모릅니다.

우리가 원하는 것은 "**어떤 타입의 배열이 들어오든, 그 타입의 요소가 나온다**"는 관계입니다. 이 관계를 표현하려면 타입 자체를 변수처럼 다룰 수 있어야 합니다. 이것이 **제네릭(generic)** 입니다. `Array<T>`, `Map<K, V>`, `Promise<T>`, `Iterable<T>` 처럼 지금까지 써 온 꺾쇠 표기가 모두 제네릭이었습니다. 이 강의에서는 그것을 직접 만드는 방법을 배웁니다.

## 핵심 개념 1: 타입 매개변수

함수 이름 뒤 꺾쇠 안에 **타입 매개변수(type parameter)** 를 선언합니다. 관례상 `T`(Type)부터 씁니다.

```ts
function last<T>(items: readonly T[]): T | undefined {
  return items[items.length - 1];
}
```

읽는 법은 이렇습니다. "`last` 는 어떤 타입 `T` 에 대해, `T` 의 배열을 받아 `T` 또는 `undefined` 를 돌려준다." 일반 매개변수가 값의 자리라면, 타입 매개변수는 타입의 자리입니다. 함수를 **호출할 때** 그 자리에 실제 타입이 채워집니다.

```ts
const o = last(orders);          // T = Order   → o: Order | undefined
const n = last([3, 1, 4]);       // T = number  → n: number | undefined
const s = last(["a", "b"]);      // T = string  → s: string | undefined
const x = last<string>([1]);     // 명시적으로 T 를 지정할 수도 있습니다 → 오류: number 는 string 이 아님
```

대부분은 `<Order>` 를 직접 쓰지 않습니다. 컴파일러가 **인자로부터 `T` 를 추론**하기 때문입니다. `orders` 가 `Order[]` 이므로 `readonly T[]` 자리에 맞춰 보면 `T` 는 `Order` 입니다. 이제 `o.amout` 같은 오타는 컴파일 오류가 됩니다.

```mermaid
flowchart LR
    A["호출: last(orders)"] --> B["인자 타입 Order[] 을<br/>매개변수 readonly T[] 에 맞춰 봄"]
    B --> C["T = Order 로 결정"]
    C --> D["반환 타입 T | undefined<br/>→ Order | undefined"]
```

### 타입 매개변수는 "연결"하려고 쓴다

제네릭의 본질은 **입력과 출력(또는 입력과 입력)을 같은 타입으로 묶는 것**입니다. 그래서 좋은 타입 매개변수는 시그니처 안에서 **두 번 이상** 나타납니다.

```ts
function pair<T>(a: T, b: T): [T, T] { return [a, b]; }
pair(1, 2);        // [number, number]
pair(1, "2");      // 오류: Argument of type 'string' is not assignable to parameter of type 'number'.
```

`pair` 의 `T` 는 두 인자가 같은 타입이어야 한다는 규칙을 표현합니다. 첫 인자로 `T` 가 `number` 로 정해지면 두 번째 인자도 `number` 여야 합니다.

반대로 한 번만 나타나는 타입 매개변수는 대개 필요 없습니다.

```ts
function logId<T extends string>(id: T): void { console.log(id); }   // T 가 연결하는 것이 없음
function logId(id: string): void { console.log(id); }                 // 같은 뜻, 더 단순
```

화살표 함수에서는 매개변수 목록 앞에 씁니다. `const last = <T>(items: readonly T[]): T | undefined => items.at(-1);` `.tsx` 파일에서는 JSX 태그와 헷갈리지 않도록 `<T,>` 처럼 쉼표를 붙이기도 합니다.

▶ 오른쪽 IDE의 `examples/01_generic_functions.ts` 를 실행해 보세요. `any` 버전과 제네릭 버전을 나란히 놓고, 호출마다 `T` 가 무엇으로 추론되는지와 `any` 가 오타를 놓치는 모습을 확인합니다.

## 핵심 개념 2: 제약 — extends

아무 타입이나 받는 `T` 에 대해서는 할 수 있는 일이 거의 없습니다. `T` 가 무엇인지 모르니 `.id` 를 읽을 수도 없습니다.

```ts
function indexById<T>(items: readonly T[]): Map<string, T> {
  return new Map(items.map((item) => [item.id, item]));   // 오류: Property 'id' does not exist on type 'T'.
}
```

`T` 에 **제약(constraint)** 을 걸면 됩니다. `T extends { id: string }` 은 "`T` 는 적어도 `id: string` 을 가진 타입이어야 한다"는 뜻입니다. 여기서 `extends` 는 클래스 상속이 아니라 "~에 대입할 수 있는"이라는 의미입니다.

```ts
function indexById<T extends { id: string }>(items: readonly T[]): Map<string, T> {
  return new Map(items.map((item) => [item.id, item]));   // 이제 item.id 를 읽을 수 있습니다
}

indexById(products);            // Map<string, Product>
indexById([{ name: "키보드" }]); // 오류: id 가 없습니다
```

[구조적 타이핑](/courses/typescript/03-type-system-basics/02-interfaces-structural) 덕분에 `Product` 가 `{ id: string }` 을 따로 선언하지 않아도, `id: string` 필드만 있으면 제약을 만족합니다.

### 제약 vs 그냥 매개변수 타입

"그냥 `items: { id: string }[]` 로 받으면 되지 않나?" 하는 의문이 들 수 있습니다. 차이는 **반환 타입**에서 드러납니다.

```ts
function findA(items: { id: string }[], id: string) { return items.find((i) => i.id === id); }
function findB<T extends { id: string }>(items: readonly T[], id: string) { return items.find((i) => i.id === id); }

findA(products, "P-1")?.price;   // 오류: '{ id: string; }' 에는 price 가 없습니다
findB(products, "P-1")?.price;   // OK: 반환 타입이 Product | undefined
```

`findA` 는 들어온 값을 `{ id: string }` 으로만 기억하므로 나머지 필드 정보를 잃습니다. `findB` 는 `T` 가 `Product` 로 추론되어 그대로 돌려줍니다. **제약은 최소 조건만 요구하고, 실제 타입은 보존합니다.** 받은 것을 돌려주거나 담아 두는 함수라면 제네릭과 제약을, 정말로 그 필드만 쓰고 버리는 함수라면 그냥 매개변수 타입을 씁니다.

### K extends keyof T — 객체와 그 키를 함께 받기

가장 자주 쓰이는 제약 패턴입니다. `keyof T` 는 "`T` 의 키 이름들의 유니온"입니다(자세한 것은 [keyof·typeof·인덱스 접근 타입](/courses/typescript/04-type-system-advanced/01-keyof-typeof-indexed)에서). `T[K]` 는 "`T` 의 `K` 키에 있는 값의 타입"입니다.

```ts
function pluck<T, K extends keyof T>(items: readonly T[], key: K): T[K][] {
  return items.map((item) => item[key]);
}

const prices = pluck(products, "price");   // number[]
const names  = pluck(products, "name");    // string[]
pluck(products, "prise");                  // 오류: '"prise"' is not assignable to parameter of type '"id" | "name" | "price"'.
```

키 이름 오타가 컴파일 오류가 되고, 반환 타입이 키에 따라 정확히 정해집니다. 정렬 기준, 그룹화 기준, 폼 필드 이름처럼 "객체의 키를 문자열로 넘기는" API 는 거의 모두 이 패턴으로 타이핑됩니다.

▶ `examples/02_constraints.ts` 를 실행해 보세요. 제약이 없을 때의 오류, 제약과 일반 매개변수 타입의 반환 타입 차이, `pluck`·`sortBy` 가 키 오타를 막는 모습을 확인합니다.

## 핵심 개념 3: 제네릭 타입·인터페이스·클래스

함수뿐 아니라 타입에도 매개변수를 붙일 수 있습니다. [판별 유니온](/courses/typescript/03-type-system-basics/04-discriminated-unions)에서 본 결과 타입을 일반화해 봅시다.

```ts
type ApiResult<T> =
  | { ok: true; data: T }
  | { ok: false; error: string };

type OrderResult = ApiResult<Order>;          // data: Order
type ListResult  = ApiResult<Order[]>;        // data: Order[]
```

`interface` 도 같습니다.

```ts
interface Page<T> {
  items: T[];
  nextCursor: string | null;
}
const page: Page<Product> = { items: products, nextCursor: null };
```

### 기본 타입 매개변수

함수의 기본값처럼 타입 매개변수에도 기본값을 줄 수 있습니다. 대부분은 같은 타입을 쓰지만 가끔 바꿔야 하는 자리에 씁니다.

```ts
type Result<T, E = string> =
  | { ok: true; value: T }
  | { ok: false; error: E };

type A = Result<number>;                          // error: string
type B = Result<number, { code: number }>;        // error: { code: number }
```

기본값이 있는 매개변수는 기본값이 없는 매개변수 뒤에 와야 합니다. 함수의 선택 매개변수와 같은 규칙입니다.

### 제네릭 클래스

클래스는 인스턴스가 **상태를 담아 두기** 때문에 제네릭이 특히 잘 맞습니다. 한번 `new Queue<Job>()` 으로 만들면 그 큐에는 `Job` 만 들어가고 `Job` 만 나옵니다.

```ts
class Queue<T> {
  #items: T[] = [];

  enqueue(item: T): void { this.#items.push(item); }
  dequeue(): T | undefined { return this.#items.shift(); }
  get size(): number { return this.#items.length; }
}

const jobs = new Queue<{ id: string; retries: number }>();
jobs.enqueue({ id: "send-mail", retries: 0 });
jobs.enqueue("send-mail");     // 오류: string 은 큐의 요소 타입이 아님
```

생성자 인자가 있으면 `new Box(3)` 처럼 꺾쇠 없이도 추론되지만, 빈 컬렉션을 만들 때는 추론할 재료가 없으므로 `new Queue<Job>()` 처럼 명시합니다. `new Map()` 을 타입 없이 만들면 `Map<any, any>` 가 되어 버리는 것도 같은 이유입니다.

▶ `examples/03_generic_types_classes.ts` 를 실행해 보세요. `ApiResult<T>` 로 서로 다른 API 응답을 다루는 함수, 기본 타입 매개변수, 제약이 있는 제네릭 클래스(`Repository<T extends { id: string }>`)를 확인합니다.

## 핵심 개념 4: 추론의 동작과 흔한 실수

### 리터럴이 언제 유지되는가

```ts
function identity<T>(value: T): T { return value; }
const a = identity("paid");    // T = "paid"   (const 변수라 리터럴 유지)
let b = identity("paid");      // b: string    (let 이라 넓혀짐)
```

넓히기 규칙은 [타입 추론과 애너테이션](/courses/typescript/03-type-system-basics/01-inference-annotations)에서 본 것과 같습니다. 배열이나 객체 인자에서 리터럴을 지키고 싶다면 타입 매개변수 앞에 `const` 를 붙입니다(TypeScript 5.0+).

```ts
function routes<const T extends readonly string[]>(...paths: T): T { return paths; }
const r = routes("/orders", "/products");   // readonly ["/orders", "/products"]
```

### 추론할 재료가 없으면 unknown

```ts
function emptyList<T>(): T[] { return []; }
const list = emptyList();        // unknown[] — 무엇을 넣을지 알 수 없음
const ok = emptyList<Order>();   // Order[]
```

인자가 없어 추론할 수 없을 때 `T` 는 `unknown` 이 됩니다. 이럴 때는 명시하세요.

### 추론에서 빼고 싶을 때: NoInfer

여러 인자가 같은 `T` 를 쓰면 모든 인자가 추론의 재료가 됩니다. 기본값 인자가 `T` 를 넓혀 버리는 경우가 있습니다.

```ts
function pickStatus<T extends string>(allowed: T[], fallback: NoInfer<T>): T { /* ... */ }
pickStatus(["paid", "shipped"], "cancelled");   // 오류: "cancelled" 는 "paid" | "shipped" 가 아님
```

`NoInfer<T>`(TypeScript 5.4+)로 감싼 자리는 `T` 를 정하는 데 쓰이지 않고 검사만 받습니다. `NoInfer` 가 없으면 `T` 가 `"paid" | "shipped" | "cancelled"` 로 추론되어 오류가 나지 않습니다.

### 흔한 실수

| 실수 | 문제 | 대신 |
|---|---|---|
| `function f(x: any): any` | 들어간 타입과 나온 타입의 관계가 사라짐 | `function f<T>(x: T): T` |
| 한 번만 쓰이는 `T` | 읽기만 어렵고 얻는 것이 없음 | 일반 매개변수 타입 |
| `return {} as T` | 컴파일러를 속여 실제와 다른 타입을 만듦 | 실제로 `T` 를 만들 수 있는 재료(인자)를 받기 |
| 제약 없이 `T` 의 필드 접근 | 컴파일 오류 | `T extends { 필요한 필드 }` |
| 타입 매개변수 5개 이상 | 호출하는 쪽에서 읽을 수 없음 | 함수를 나누거나 객체 타입 하나로 묶기 |

`as T` 는 특히 조심해야 합니다. `function parse<T>(json: string): T { return JSON.parse(json) as T; }` 는 편리해 보이지만, 실제로는 아무것도 검사하지 않고 호출자가 원하는 타입이라고 **주장**만 합니다. 이런 함수를 "거짓말하는 제네릭"이라고 부르며, [any·unknown·never와 단언](/courses/typescript/03-type-system-basics/06-any-unknown-never)에서 다시 봅니다.

## 실무에서는

**라이브러리 API 를 읽을 수 있게 됩니다.** `useState<T>`, `Promise.all`, `z.infer<typeof schema>`, `Map.groupBy` 의 타입 정의는 모두 제네릭입니다. 에디터에서 함수에 마우스를 올렸을 때 `<T extends ...>` 가 보이면 "무엇이 무엇과 연결되는가"를 먼저 찾으세요. 그것이 그 API 를 이해하는 가장 빠른 길입니다.

**먼저 구체적으로, 반복이 보이면 제네릭으로.** 처음부터 모든 것을 제네릭으로 만들면 읽기 어려운 코드가 됩니다. `Order` 용 함수를 먼저 쓰고, 같은 본문이 두세 번 반복될 때 타입 매개변수로 뽑아내는 순서가 안전합니다.

**제약은 최소한으로.** `T extends Order` 처럼 구체적인 타입 전체를 요구하면 재사용 범위가 좁아집니다. 함수가 실제로 쓰는 필드만 요구하세요(`T extends { id: string; createdAt: Date }`). 테스트용 가짜 객체를 만들기도 쉬워집니다.

**이름 짓기.** 하나뿐이면 `T`, 역할이 분명하면 `TItem`, `TKey` 또는 그냥 `Item`, `Key` 처럼 의미 있는 이름을 씁니다. `Map<K, V>`, `Record<K, V>` 의 `K`·`V` 처럼 널리 퍼진 관례는 그대로 따릅니다.

**타입 레벨에서 너무 똑똑해지지 마세요.** 제네릭은 다음 모듈의 매핑된 타입·조건부 타입과 합쳐지면 매우 강력해지지만, 오류 메시지가 수십 줄이 되고 컴파일이 느려지는 코드도 쉽게 만들어집니다. 그 판단 기준은 [타입 레벨 프로그래밍과 한계](/courses/typescript/04-type-system-advanced/06-type-level-programming)에서 다룹니다.

## 정리

- 타입 매개변수 `<T>` 는 타입의 자리입니다. 호출할 때 인자로부터 추론되거나 `<Order>` 처럼 명시됩니다.
- 제네릭의 목적은 입력과 출력의 타입을 **연결**하는 것입니다. 한 번만 쓰이는 타입 매개변수는 필요 없습니다.
- `T extends 조건` 은 최소 조건을 걸면서 실제 타입을 보존합니다. `K extends keyof T` 와 `T[K]` 로 객체와 키를 함께 안전하게 받습니다.
- 타입 별칭·인터페이스·클래스도 제네릭이 될 수 있고, `<T, E = string>` 처럼 기본값을 줄 수 있습니다.
- 추론할 재료가 없으면 `unknown` 이 되므로 명시합니다. `const` 타입 매개변수는 리터럴을, `NoInfer` 는 추론 제외를 담당합니다.
- `any` 로 때우거나 `as T` 로 거짓 타입을 만들지 않습니다.

실습 과제(`exercise.ts`)에서는 `any` 로 된 유틸리티들을 제네릭으로 바꿉니다. `last`, `indexById`, `pluck`, `ApiResult<T>` 와 `ok`/`fail`, 그리고 제네릭 `Queue<T>` 클래스입니다. 채점은 실행 결과와 함께 `Expect<Equal<…>>` 로 반환 타입이 정확히 보존되는지, `@ts-expect-error` 로 잘못된 입력이 거부되는지를 검사합니다([타입 추론과 애너테이션](/courses/typescript/03-type-system-basics/01-inference-annotations)에서 소개한 채점 방식입니다).

## 다음 강의 예고

이번 강의에서 `any` 는 "피해야 할 것"으로만 등장했습니다. 다음 강의 [any·unknown·never와 단언](/courses/typescript/03-type-system-basics/06-any-unknown-never)에서는 타입 시스템의 맨 위와 맨 아래에 있는 특별한 타입들을 정확히 이해하고, `as`·`!`·`satisfies` 를 언제 써도 되는지, 코드 속 타입 구멍을 어떻게 찾는지 배웁니다.
