---
title: "객체 타입과 구조적 타이핑"
summary: "객체의 모양을 interface 와 type 으로 정의하고 둘 중 무엇을 고를지 판단합니다. 선택(?)·읽기 전용(readonly) 프로퍼티와 인덱스 시그니처로 실제 데이터의 모양을 정확히 표현하고, TypeScript 가 이름이 아니라 모양으로 타입을 비교한다는 구조적 타이핑과 그 예외인 초과 프로퍼티 검사를 이해합니다."
duration: 45
level: 초급
tags: [typescript, interface, type-alias, structural-typing, readonly, index-signature]
requiresKey: false
objectives:
  - interface 와 type 으로 객체 타입을 정의하고, 확장(extends·&)과 선언 병합의 차이를 설명할 수 있다
  - 선택 프로퍼티(?)와 readonly 를 써서 데이터의 실제 제약을 타입으로 표현할 수 있다
  - 구조적 타이핑 규칙에 따라 어떤 값이 어떤 타입 자리에 들어갈 수 있는지 판단할 수 있다
  - 초과 프로퍼티 검사가 언제 일어나고 언제 일어나지 않는지 설명할 수 있다
  - 인덱스 시그니처와 Record 로 키가 정해지지 않은 사전을 타이핑하고 그 위험을 다룰 수 있다
---

## 왜 필요한가요?

주문 API 에서 받은 데이터를 화면에 그린다고 합시다. 응답에는 주문 번호, 고객, 금액이 항상 있고, 배송 메모는 있을 때도 없을 때도 있습니다. 주문 번호는 한 번 정해지면 절대 바뀌면 안 됩니다. 상품별 재고는 `{ "KB-0087": 12, "MS-0031": 0 }` 처럼 키가 상품 코드인 사전으로 옵니다.

이 세 가지 사실, 즉 **"없을 수도 있다", "바뀌면 안 된다", "키가 정해져 있지 않다"** 를 타입에 적지 않으면 어떻게 될까요? 배송 메모가 없는 주문에서 `memo.trim()` 이 터지고, 누군가 정렬하다가 주문 번호를 덮어쓰고, 재고 사전에서 없는 상품을 읽어 `undefined + 1` 이 `NaN` 이 됩니다. 모두 실제로 자주 나는 버그입니다.

이 강의에서는 객체의 모양을 정확히 기술하는 문법을 배웁니다. 그리고 그 모양이 어떻게 비교되는지, 즉 TypeScript 가 **"이 값이 이 타입인가?"를 무엇으로 판단하는지** 배웁니다. 이 판단 규칙인 구조적 타이핑을 이해하면 "왜 이게 통과되지?"와 "왜 이게 막히지?"라는 질문 대부분에 스스로 답할 수 있습니다.

## 핵심 개념 1: interface 와 type

[객체와 배열](/courses/typescript/01-getting-started/04-objects-arrays)에서는 객체 타입을 `type` 으로 정의했습니다. 같은 일을 `interface` 로도 할 수 있습니다.

```ts
type Customer = {
  id: string;
  name: string;
};

interface Product {
  sku: string;
  name: string;
  price: number;
}
```

`type` 은 **타입 별칭(type alias)**, 즉 어떤 타입에든 이름을 붙이는 문법이고, `interface` 는 **객체의 모양을 선언하는** 전용 문법입니다. 객체 타입 하나를 정의하는 용도로는 둘이 거의 같고, 차이는 확장하는 방식과 할 수 있는 일의 범위에서 나옵니다.

### 확장: extends 와 &

```ts
interface DigitalProduct extends Product {
  downloadUrl: string;
}

type VipCustomer = Customer & { tier: "gold" | "platinum" };
```

`interface` 는 `extends` 로 다른 객체 타입의 프로퍼티를 물려받습니다. `type` 은 `&`(교차 타입, intersection)로 "둘 다 만족하는" 타입을 만듭니다. 결과는 비슷하지만 **충돌을 다루는 방식**이 다릅니다.

```ts
interface Base { id: string }
interface Wrong extends Base { id: number }
// error TS2430: Interface 'Wrong' incorrectly extends interface 'Base'.
//   Types of property 'id' are incompatible.

type Merged = { id: string } & { id: number };
const x: Merged = { id: "A-1" };
// error TS2322: Type 'string' is not assignable to type 'never'.
```

`extends` 는 충돌하는 그 자리에서 오류를 냅니다. `&` 는 조용히 `id` 를 "string 이면서 number 인 것", 즉 존재할 수 없는 타입 `never` 로 만들고, 오류는 나중에 값을 넣을 때 엉뚱한 곳에서 납니다. 객체 타입을 계층적으로 확장할 때 `extends` 가 오류 메시지 면에서 더 친절합니다.

### type 만 할 수 있는 것, interface 만 할 수 있는 것

`type` 은 객체가 아닌 것에도 이름을 붙일 수 있습니다. `type OrderStatus = "pending" | "paid"` 같은 유니온, `type Pair = [string, number]` 같은 튜플, 함수 타입이 그렇습니다. `interface` 로는 유니온을 표현할 수 없습니다.

`interface` 만 하는 일은 **선언 병합(declaration merging)** 입니다. 같은 이름의 `interface` 를 두 번 선언하면 하나로 합쳐집니다.

```ts
interface Settings { theme: string }
interface Settings { locale: string }
// Settings = { theme: string; locale: string }
```

같은 파일에서 일부러 쓸 일은 거의 없지만, 라이브러리가 제공하는 타입에 프로퍼티를 덧붙일 때(예: Express 의 `Request` 에 `user` 추가) 이 성질을 씁니다. [선언 파일](/courses/typescript/05-practical-typescript/05-declaration-files)에서 다룹니다. 반대로 말하면, 실수로 같은 이름을 두 번 쓰면 오류 대신 병합이 일어난다는 뜻이기도 합니다.

| | `interface` | `type` |
|---|---|---|
| 객체 모양 정의 | 됨 | 됨 |
| 유니온·튜플·함수 타입·리터럴 | 안 됨 | 됨 |
| 확장 | `extends` (충돌 시 즉시 오류) | `&` (충돌 시 never) |
| 같은 이름 재선언 | 병합됨 | 오류 |

**실무 판단 기준**: 팀의 규칙이 있으면 따르고, 없으면 "객체 모양에는 `interface`, 그 밖의 모든 것에는 `type`"이 무난합니다. 이 코스에서는 유니온과 조합이 많아 `type` 을 주로 쓰고, 확장 계층이 있는 객체에는 `interface` 를 씁니다. 어느 쪽이든 한 프로젝트 안에서 일관되게 쓰는 것이 둘 사이의 미세한 차이보다 중요합니다.

## 핵심 개념 2: 선택 프로퍼티와 readonly

### ? — 없을 수도 있다

프로퍼티 이름 뒤의 `?` 는 "이 프로퍼티는 없을 수 있다"는 뜻입니다. 읽을 때의 타입에는 자동으로 `undefined` 가 더해집니다.

```ts
interface Order {
  id: string;
  amount: number;
  memo?: string;        // 읽으면 string | undefined
}

function printMemo(order: Order) {
  order.memo.trim();    // error TS18048: 'order.memo' is possibly 'undefined'.
  order.memo?.trim();   // 됨 — 없으면 undefined
}
```

[값과 변수](/courses/typescript/01-getting-started/02-values-variables)에서 배운 `?.` 와 `??` 가 바로 이런 자리를 위해 있습니다. 컴파일러가 "없을 수 있다"는 사실을 잊지 않고 매번 확인하게 만든다는 점이 핵심입니다.

> [!NOTE]
> `memo?: string` 과 `memo: string | undefined` 는 다릅니다. 앞의 것은 프로퍼티를 **아예 빼도** 되지만, 뒤의 것은 `memo: undefined` 라고 **반드시 적어야** 합니다. "필드는 항상 있어야 하되 값이 비어 있을 수 있다"(예: DB 의 nullable 컬럼)는 뒤의 것, "주는 쪽이 생략할 수 있다"(예: 함수 옵션)는 앞의 것이 맞습니다.

`?` 를 남발하는 것도 흔한 실수입니다. 모든 필드에 `?` 를 붙이면 타입이 아무것도 보장하지 않게 되어, 쓰는 쪽마다 존재 확인 코드가 넘쳐납니다. "정말로 없을 수 있는가?"를 데이터 출처에 비추어 판단하세요.

### readonly — 바뀌면 안 된다

```ts
interface Order {
  readonly id: string;
  amount: number;
}

const order: Order = { id: "A-1001", amount: 36000 };
order.amount = 40000;   // 됨
order.id = "A-9999";    // error TS2540: Cannot assign to 'id' because it is a read-only property.
```

`readonly` 에는 두 가지 한계가 있습니다. [앞 강의](/courses/typescript/03-type-system-basics/01-inference-annotations)의 `as const` 처럼 **타입 검사에서만** 효과가 있고, **얕습니다**. `readonly tags: string[]` 은 `tags` 에 다른 배열을 대입하는 것만 막을 뿐 `order.tags.push("x")` 는 막지 않습니다. 배열 내용까지 막으려면 `readonly tags: readonly string[]` 처럼 배열 타입에도 붙입니다.

> [!TIP]
> 한 타입의 모든 프로퍼티를 읽기 전용으로 만든 버전이 필요하면 내장 유틸리티 타입 `Readonly<Order>` 를 씁니다. 함수가 넘겨받은 객체를 고치지 않는다는 약속을 매개변수 타입으로 적을 때 유용합니다(`function render(order: Readonly<Order>)`). 이런 유틸리티 타입을 손으로 만드는 법은 [유틸리티 타입 직접 구현](/courses/typescript/04-type-system-advanced/05-utility-types)에서 배웁니다.

## 핵심 개념 3: 구조적 타이핑

Java·C# 같은 언어에서는 `class Dog implements Animal` 처럼 **이름으로 관계를 선언해야** 그 타입으로 인정받습니다(명목적 타이핑, nominal typing). TypeScript 는 다릅니다. **필요한 프로퍼티를 필요한 타입으로 가지고 있으면, 이름과 상관없이 그 타입으로 인정합니다.** 이것을 **구조적 타이핑(structural typing)** 이라고 합니다.

```ts
interface Labeled {
  sku: string;
  name: string;
}

function printLabel(item: Labeled) {
  return `[${item.sku}] ${item.name}`;
}

const keyboard = { sku: "KB-0087", name: "무선 키보드", price: 59000, stock: 12 };
printLabel(keyboard);   // 됨 — sku, name 을 가지고 있으니 Labeled 입니다
```

`keyboard` 는 `Labeled` 와 아무 관계도 선언하지 않았고, 심지어 프로퍼티가 더 많습니다. 그래도 됩니다. `printLabel` 이 쓰는 것은 `sku` 와 `name` 뿐이므로 나머지가 더 있어도 안전하기 때문입니다.

```mermaid
flowchart TB
    L["Labeled<br/>{ sku, name }"]
    P["Product<br/>{ sku, name, price }"]
    K["keyboard 값<br/>{ sku, name, price, stock }"]
    D["DigitalProduct<br/>{ sku, name, price, downloadUrl }"]
    P -->|"넣을 수 있음"| L
    K -->|"넣을 수 있음"| P
    D -->|"넣을 수 있음"| P
    L -.->|"넣을 수 없음: price 없음"| P
```

규칙을 정리하면, **A 를 B 자리에 넣을 수 있으려면 B 가 요구하는 모든 프로퍼티를 A 가 호환되는 타입으로 가지고 있어야 합니다.** 프로퍼티가 많은 쪽이 적은 쪽 자리에 들어갑니다. 그래서 "더 많은 것을 요구하는 타입"이 더 좁은(구체적인) 타입입니다. 처음에는 직관과 반대로 느껴지지만, 타입을 "값의 집합"으로 보면 자연스럽습니다. 조건을 많이 붙일수록 그 조건을 만족하는 값은 적어집니다.

이 성질 덕분에 테스트에서 진짜 객체 대신 필요한 메서드만 가진 가짜 객체를 쉽게 넘길 수 있고, 서로 다른 라이브러리의 타입이 모양만 같으면 섞어 쓸 수 있습니다. [프로토타입과 클래스](/courses/typescript/02-javascript-core/02-prototypes-classes)에서 본 것처럼 클래스 타입도 구조로 비교됩니다.

> [!WARNING]
> 구조적 타이핑의 대가도 있습니다. `type UserId = string` 과 `type OrderId = string` 은 둘 다 그냥 `string` 이라서, 주문 ID 자리에 사용자 ID 를 넣어도 막지 못합니다. 모양이 같은 서로 다른 개념을 구분하는 기법(브랜드 타입)은 [에러 처리와 브랜드 타입](/courses/typescript/05-practical-typescript/03-error-handling-branded)에서 배웁니다.

▶ 오른쪽 IDE의 `examples/01_interface_vs_type.ts` 와 `examples/02_structural_typing.ts` 를 차례로 실행해 보세요. 확장 방식의 차이, `?`·`readonly` 의 효과, 이름이 다른 타입끼리 모양만으로 호환되는 모습을 확인합니다.

## 핵심 개념 4: 초과 프로퍼티 검사

구조적 타이핑대로라면 다음 코드도 통과해야 합니다. `phnoe` 는 남는 프로퍼티일 뿐이니까요. 그런데 오류가 납니다.

```ts
interface Customer { name: string; phone?: string }

const c: Customer = { name: "김하늘", phnoe: "010-1234-5678" };
// error TS2353: Object literal may only specify known properties,
//   and 'phnoe' does not exist in type 'Customer'.
```

이것이 **초과 프로퍼티 검사(excess property checking)** 입니다. **객체 리터럴을 타입이 정해진 자리에 바로 쓸 때만** 일어나는 추가 검사로, 오타를 잡으려고 만들어졌습니다. 위 예에서 `phnoe` 는 `phone` 의 오타인데, `phone` 이 선택 프로퍼티라서 구조적으로는 아무 문제가 없습니다. 이 검사가 없으면 전화번호는 조용히 사라집니다.

"바로 쓸 때만"이 중요합니다. 같은 객체를 변수에 먼저 담았다가 넘기면 검사가 일어나지 않습니다.

```ts
const input = { name: "김하늘", phnoe: "010-1234-5678" };
const c2: Customer = input;   // 오류 없음 — 이미 만들어진 값은 구조적 규칙만 적용
```

변수에 담긴 값은 다른 곳에서도 쓰일 수 있으니 프로퍼티가 더 있는 것이 정상일 수 있다고 보는 것입니다. 반면 그 자리에서 새로 쓴 리터럴에 모르는 프로퍼티가 있다면 실수일 가능성이 높습니다.

| 상황 | 초과 프로퍼티 검사 |
|---|---|
| `const c: Customer = { ... }` | 일어남 |
| `save({ ... })` (매개변수가 `Customer`) | 일어남 |
| `return { ... }` (반환 타입이 적혀 있음) | 일어남 |
| `const tmp = { ... }; save(tmp)` | 일어나지 않음 |
| `{ ...other }` 로 펼친 프로퍼티 | 펼쳐 들어온 것은 검사하지 않음 |

이 표가 앞 강의의 "공개 함수에는 반환 타입을 적는다"는 조언의 또 다른 근거입니다. 반환 타입을 적으면 반환하는 객체 리터럴의 오타까지 잡힙니다.

## 핵심 개념 5: 인덱스 시그니처와 Record

필드 이름이 미리 정해진 레코드가 아니라, 키가 데이터인 사전은 **인덱스 시그니처(index signature)** 로 표현합니다.

```ts
type Inventory = {
  [sku: string]: number;   // 어떤 문자열 키든, 값은 number
};

const inventory: Inventory = { "KB-0087": 12, "MS-0031": 0 };
inventory["HD-0001"] = 5;   // 됨
```

`[sku: string]` 의 `sku` 는 읽는 사람을 위한 이름일 뿐 의미는 없습니다. 같은 타입을 내장 유틸리티 `Record<string, number>` 로도 쓸 수 있고, 실무에서는 이쪽이 더 흔합니다. `Record<"standard" | "express", number>` 처럼 키를 리터럴 유니온으로 주면 "이 키들이 **전부** 있어야 하는" 객체가 되어, 배송 방식별 요금표처럼 빠짐없이 채워야 하는 표에 좋습니다.

### 함정: 없는 키도 있다고 믿는다

```ts
const stock = inventory["XX-0000"];   // 타입: number   실제 값: undefined
stock.toFixed();                      // 타입 검사는 통과, 실행 중 TypeError
```

인덱스 시그니처는 "**모든** 문자열 키에 number 가 있다"고 약속하므로, 컴파일러는 없는 키를 읽어도 `number` 라고 봅니다. 이 실습 환경도 그렇습니다. 이것을 막는 컴파일러 옵션 `noUncheckedIndexedAccess` 를 켜면 인덱스로 읽은 값이 `number | undefined` 가 됩니다. 이 옵션은 [tsconfig와 strict](/courses/typescript/05-practical-typescript/01-tsconfig)에서 다룹니다. 옵션이 꺼져 있는 환경에서는 직접 `?? 0` 처럼 기본값을 주거나 `key in inventory` 로 확인하세요.

또 하나, 인덱스 시그니처와 고정 프로퍼티를 섞을 때는 고정 프로퍼티의 타입도 인덱스 시그니처를 따라야 합니다. `{ [k: string]: number; updatedAt: string }` 은 `updatedAt` 도 문자열 키이므로 오류입니다(TS2411). 이럴 때는 `{ updatedAt: string; items: Record<string, number> }` 처럼 사전을 한 단계 안쪽으로 분리하는 것이 깔끔합니다.

> [!TIP]
> 실행 중에 키가 자주 추가·삭제되는 사전이라면 객체 대신 `Map<string, number>` 를 고려하세요. `get` 의 반환 타입이 처음부터 `number | undefined` 라서 위 함정이 없습니다. [이터레이터와 컬렉션](/courses/typescript/02-javascript-core/03-iterators-collections)의 판단 기준이 그대로 적용됩니다. JSON 으로 주고받는 데이터처럼 객체여야 하는 경우에 `Record` 를 씁니다.

▶ `examples/03_excess_and_index.ts` 를 실행해 보세요. 초과 프로퍼티 검사가 언제 일어나는지, 인덱스 시그니처에서 없는 키를 읽을 때 무슨 일이 생기는지, 안전하게 읽는 방법을 확인합니다.

## 실무에서는

**API 응답 타입은 "들어오는 그대로" 적습니다.** 서버가 필드를 빼고 보낼 수 있으면 `?`, `null` 로 보내면 `| null` 입니다. 희망을 타입에 적으면(모든 필드 필수) 타입은 통과하고 운영에서 터집니다. 실제로 들어온 값이 타입과 맞는지는 타입만으로 보장할 수 없고, [런타임 검증](/courses/typescript/05-practical-typescript/02-runtime-validation)이 필요합니다.

**ID·생성 시각처럼 만들어진 뒤 바뀌지 않는 필드에는 `readonly`.** 비용이 거의 없고, 정렬·병합 코드에서 실수로 덮어쓰는 버그를 막습니다.

**타입을 넓게 받고 좁게 돌려줍니다.** 함수가 `sku` 와 `name` 만 쓴다면 매개변수를 `Product` 전체가 아니라 `{ sku: string; name: string }`(또는 `Pick<Product, "sku" | "name">`)로 받으면, 구조적 타이핑 덕분에 더 많은 곳에서 그 함수를 재사용할 수 있고 테스트도 쉬워집니다.

**초과 프로퍼티 검사를 피하려고 중간 변수를 만들지 마세요.** 오류가 귀찮아서 `const tmp = {...}` 로 우회하면 오타 검사만 잃습니다. 정말 추가 필드가 필요하다면 타입에 그 필드를 넣는 것이 맞습니다.

## 정리

- `interface` 와 `type` 은 객체 모양 정의에서 거의 같습니다. 유니온·튜플·함수에는 `type`, 확장 계층에는 충돌을 즉시 알려 주는 `interface extends` 가 편합니다. `interface` 는 같은 이름끼리 병합됩니다.
- `?` 는 "없을 수 있음"(읽으면 `| undefined`), `readonly` 는 "대입 금지"입니다. `readonly` 는 얕고 타입 검사에서만 효과가 있습니다.
- TypeScript 는 이름이 아니라 모양으로 비교합니다. 필요한 프로퍼티를 다 가진 값은 더 많이 가졌어도 들어갑니다.
- 단, 객체 리터럴을 타입이 정해진 자리에 바로 쓰면 초과 프로퍼티 검사로 모르는 프로퍼티(대개 오타)를 막습니다.
- 인덱스 시그니처와 `Record` 는 키가 데이터인 사전을 표현합니다. 없는 키도 값이 있다고 보므로 읽을 때 기본값이나 존재 확인이 필요합니다.

실습 과제(`exercise.ts`)에서는 상품·디지털 상품 타입에 `readonly`·`?`·`extends` 를 알맞게 붙이고, 재고 사전을 인덱스 시그니처로 정의해 입고·품절 조회 함수를 구현합니다.

## 다음 강의 예고

`memo?: string` 을 읽으면 `string | undefined` 가 되고, `?.` 로 확인해야 했습니다. 이 "둘 중 하나인 타입"이 유니온이고, 확인을 거쳐 타입이 좁아지는 과정이 내로잉입니다. 다음 강의 [유니온과 내로잉](/courses/typescript/03-type-system-basics/03-unions-narrowing)에서 `typeof`·`in`·`instanceof` 와 직접 만드는 타입 가드로 유니온을 안전하게 다루는 법을 배웁니다.
