---
title: "객체와 배열"
summary: "여러 값을 묶는 두 가지 기본 구조인 객체와 배열을 다룹니다. 객체 타입을 정의하고, 구조 분해와 스프레드로 값을 꺼내고 합치며, map·filter·reduce로 목록을 가공합니다. 참조가 공유되어 생기는 버그를 이해하고 원본을 바꾸지 않는 불변 업데이트를 익힙니다."
duration: 50
level: 입문
tags: [typescript, javascript, objects, arrays, destructuring, spread, immutability]
requiresKey: false
objectives:
  - 객체 리터럴과 객체 타입을 작성하고 프로퍼티를 읽고 쓸 수 있다
  - 구조 분해와 스프레드 문법으로 객체·배열에서 값을 꺼내고 합칠 수 있다
  - map·filter·reduce 등 배열 메서드를 골라 목록을 가공할 수 있다
  - 객체와 배열이 참조로 전달된다는 사실과 그로 인한 버그를 설명할 수 있다
  - 원본을 변경하지 않고 새 객체·배열을 만드는 불변 업데이트를 작성할 수 있다
---

## 왜 필요한가요?

지금까지는 가격, 수량, 이름을 각각 따로 변수에 담았습니다. 하지만 실제 프로그램이 다루는 것은 "주문"처럼 여러 값이 묶인 덩어리이고, 그런 덩어리가 수십 수천 개 모인 목록입니다. 서버가 돌려주는 주문 목록, 화면에 그릴 상품 카드들, 로그 파일의 줄들이 모두 그렇습니다.

JavaScript 에서 이것을 표현하는 구조는 두 가지입니다. 이름이 붙은 값들의 묶음인 **객체(object)**, 순서가 있는 값들의 목록인 **배열(array)** 입니다. 현업 코드의 대부분은 "객체의 배열을 받아 걸러 내고, 모양을 바꾸고, 합산하는" 일입니다. 이 강의에서 그 기본기를 다집니다.

그리고 이 구조들에는 초보자가 반드시 한 번은 겪는 버그가 숨어 있습니다. 함수에 주문 목록을 넘겼더니 원본이 바뀌어 있거나, 복사했다고 생각한 객체를 고쳤는데 원래 객체도 같이 바뀌는 문제입니다. 원인인 **참조(reference)** 와 해법인 **불변 업데이트(immutable update)** 까지 다룹니다.

## 핵심 개념 1: 객체 — 이름이 붙은 값들의 묶음

객체는 중괄호 안에 `이름: 값` 쌍을 나열해 만듭니다. 이 표기를 **객체 리터럴(object literal)** 이라 하고, 각 쌍을 **프로퍼티(property, 속성)** 라고 합니다.

```ts
const order = {
  id: "A-1001",
  customer: "김하늘",
  amount: 36000,
  paid: true,
};

console.log(order.customer);    // "김하늘" — 점(.)으로 읽기
order.amount = 39000;           // 프로퍼티 값 바꾸기
console.log(order.memo);        // 오류 TS2339: 'memo' 프로퍼티가 없습니다
```

마지막 줄을 보세요. JavaScript 는 없는 프로퍼티를 읽으면 오류 없이 `undefined` 를 돌려줍니다. 그래서 `order.cutsomer` 같은 오타가 조용히 `undefined` 가 되어 퍼져 나갑니다. TypeScript 는 객체에 어떤 프로퍼티가 있는지 알고 있어서 이런 접근을 컴파일 단계에서 막습니다.

### 객체 타입에 이름 붙이기

객체의 모양을 여러 곳에서 쓰려면 `type` 으로 이름을 붙입니다.

```ts
type Order = {
  id: string;
  customer: string;
  amount: number;
  status: "pending" | "paid" | "shipped";   // 이 세 문자열 중 하나만 가능
  memo?: string;                            // 선택 프로퍼티: 없을 수도 있음
};

const order: Order = { id: "A-1001", customer: "김하늘", amount: 36000, status: "paid" };

function summary(order: Order): string {
  return `${order.id} ${order.customer} ${order.amount}원`;
}
```

- `status` 의 타입은 문자열 값 자체를 `|` 로 이은 것입니다. `"paid"` 를 `"payed"` 로 잘못 쓰면 오류가 납니다. 정해진 몇 가지 값만 허용할 때 쓰는 TypeScript 의 대표적인 기법입니다.
- `memo?` 는 있어도 되고 없어도 되는 프로퍼티입니다. 읽으면 타입이 `string | undefined` 이므로 `order.memo ?? "메모 없음"` 처럼 처리합니다.
- 객체를 만들 때 필수 프로퍼티를 빠뜨리거나, 타입에 없는 프로퍼티를 넣으면 오류가 납니다.

객체 타입을 정의하는 문법은 `interface` 도 있습니다. 둘의 차이는 [객체 타입과 구조적 타이핑](/courses/typescript/03-type-system-basics/02-interfaces-structural)에서 다루고, 그때까지는 `type` 을 씁니다.

프로퍼티 이름이 변수에 들어 있을 때는 대괄호로 접근합니다(`order[key]`). 그리고 변수 이름과 프로퍼티 이름이 같으면 `{ id: id, amount: amount }` 를 `{ id, amount }` 로 줄여 쓸 수 있습니다. 실무 코드에서 아주 자주 보는 표기입니다.

## 핵심 개념 2: 배열 — 순서가 있는 목록

배열은 대괄호 안에 값을 나열해 만듭니다. 타입은 `요소타입[]` 으로 씁니다.

```ts
const prices: number[] = [89000, 4500, 12000];

console.log(prices[0]);        // 89000 — 위치(인덱스)는 0부터
console.log(prices.length);    // 3
console.log(prices.at(-1));    // 12000 — 뒤에서 첫 번째
prices.push(7000);             // 끝에 추가 (원본이 바뀜)

const orders: Order[] = [];    // 빈 배열은 타입을 적어 줍니다
```

배열의 범위를 벗어난 위치를 읽으면 JavaScript 는 오류 없이 `undefined` 를 돌려줍니다. 그런데 기본 설정의 TypeScript 는 `prices[10]` 의 타입을 `number` 라고 봅니다. 즉 **인덱스 접근은 타입이 지켜 주지 못하는 구멍**입니다. 그래서 인덱스로 하나씩 꺼내는 코드보다, 아래에서 배울 배열 메서드와 `for...of` 로 "있는 요소만" 다루는 코드가 안전합니다. (이 구멍을 막는 `noUncheckedIndexedAccess` 옵션은 [tsconfig와 strict](/courses/typescript/05-practical-typescript/01-tsconfig)에서 다룹니다.)

배열의 모든 요소를 차례로 다룰 때는 `for...of` 를 씁니다.

```ts
for (const price of prices) {
  console.log(price);
}
```

▶ 오른쪽 IDE의 `examples/01_objects_arrays.ts` 를 실행해 보세요. 객체와 배열을 만들고 읽고 고치는 기본 동작과, 선택 프로퍼티·범위 밖 인덱스가 `undefined` 가 되는 모습을 확인합니다.

## 핵심 개념 3: 구조 분해와 스프레드

### 구조 분해 — 꺼내기

객체나 배열에서 값을 꺼내 변수에 담는 일은 아주 흔해서 전용 문법이 있습니다. **구조 분해(destructuring)** 입니다.

```ts
// 객체: 프로퍼티 이름으로 꺼냅니다
const { id, amount } = order;                 // const id = order.id; const amount = order.amount;
const { customer: buyer } = order;            // 다른 이름(buyer)으로 받기
const { memo = "메모 없음" } = order;          // 없을 때(undefined)의 기본값

// 배열: 순서로 꺼냅니다
const [first, second] = prices;               // first = prices[0], second = prices[1]
const [cheapest, ...others] = prices;         // 나머지를 배열로 모으기
```

구조 분해는 함수의 매개변수에서 특히 유용합니다. 앞 강의에서 "매개변수가 많으면 객체 하나로 받으라"고 했는데, 그것이 이 형태입니다.

```ts
type ShippingInput = { subtotal: number; region?: string; express?: boolean };

function shippingFee({ subtotal, region = "domestic", express = false }: ShippingInput): number {
  if (subtotal >= 50000 && !express) return 0;
  return (region === "jeju" ? 6000 : 3000) + (express ? 2000 : 0);
}

shippingFee({ subtotal: 12000, express: true });   // 호출부에서 각 값의 의미가 드러납니다
```

호출하는 쪽에서 이름을 적으므로 순서를 헷갈릴 일이 없고, 선택 항목을 중간에 건너뛸 수도 있습니다.

### 스프레드 — 펼쳐서 새로 만들기

`...` 를 객체나 배열 **리터럴 안에서** 쓰면 내용을 펼쳐 넣습니다. 이것을 **스프레드(spread)** 라고 하며, 기존 값을 바탕으로 **새** 객체·배열을 만들 때 씁니다.

```ts
// 배열
const more = [...prices, 7000];               // 끝에 추가한 새 배열
const merged = [...prices, ...otherPrices];   // 두 배열 합치기
const copy = [...prices];                     // 복사

// 객체: 뒤에 쓴 프로퍼티가 앞의 것을 덮어씁니다
const shipped = { ...order, status: "shipped" };       // status 만 바뀐 새 객체
const withDefaults = { region: "domestic", ...input }; // 기본값 위에 입력을 덮기
```

`...` 는 자리에 따라 뜻이 반대입니다. 값을 **받는 자리**(매개변수, 구조 분해의 왼쪽)에서는 "나머지를 모은다", 값을 **만드는 자리**(리터럴, 함수 호출의 인자)에서는 "펼친다"입니다.

▶ `examples/02_destructuring_spread.ts` 를 실행해 보세요. 구조 분해로 값을 꺼내고 스프레드로 새 값을 만드는 여러 형태와, 그때 원본이 바뀌지 않는다는 것을 확인합니다.

## 핵심 개념 4: 배열 메서드 — map, filter, reduce

목록을 가공할 때 `for` 반복문을 직접 쓰는 대신, 앞 강의에서 배운 콜백을 넘기는 배열 메서드를 씁니다. 가장 중요한 세 가지입니다.

```ts
const orders: Order[] = [
  { id: "A-1001", customer: "김하늘", amount: 36000, status: "paid" },
  { id: "A-1002", customer: "이도윤", amount: 8500, status: "pending" },
  { id: "A-1003", customer: "김하늘", amount: 129000, status: "shipped" },
];

// map: 각 요소를 변환 → 같은 길이의 새 배열
const ids = orders.map((order) => order.id);                 // ["A-1001", "A-1002", "A-1003"]

// filter: 조건이 참인 요소만 → 길이가 같거나 짧은 새 배열
const unpaid = orders.filter((order) => order.status === "pending");

// reduce: 하나의 값으로 접기. (누적값, 요소) => 새 누적값, 그리고 초깃값
const revenue = orders.reduce((sum, order) => sum + order.amount, 0);   // 173500
```

```mermaid
flowchart LR
    A["orders<br/>(주문 3건)"] --> B["filter<br/>status !== 'pending'"]
    B --> C["주문 2건"]
    C --> D["map<br/>order => order.amount"]
    D --> E["[36000, 129000]"]
    E --> F["reduce<br/>(sum, n) => sum + n, 0"]
    F --> G["165000"]
```

세 메서드 모두 **원본을 바꾸지 않고 새 값을 돌려주므로** 위 그림처럼 이어 붙일 수 있습니다(메서드 체이닝).

```ts
const paidRevenue = orders
  .filter((order) => order.status !== "pending")
  .map((order) => order.amount)
  .reduce((sum, amount) => sum + amount, 0);
```

`reduce` 는 처음에 어렵게 느껴집니다. "누적값을 들고 배열을 왼쪽부터 한 칸씩 지나가며 갱신한다"고 읽으면 됩니다. 초깃값(두 번째 인자)은 항상 적으세요. 생략하면 빈 배열에서 오류가 나고, 누적값의 타입도 원하는 대로 추론되지 않습니다.

그 밖에 자주 쓰는 메서드를 정리합니다.

| 메서드 | 하는 일 | 돌려주는 것 | 원본 변경 |
|---|---|---|---|
| `find(fn)` | 조건에 맞는 첫 요소 | 요소 또는 `undefined` | 없음 |
| `some(fn)` / `every(fn)` | 하나라도 / 모두 조건을 만족하는가 | `boolean` | 없음 |
| `includes(v)` | 값이 들어 있는가 | `boolean` | 없음 |
| `slice(a, b)` | a 부터 b 앞까지 잘라 내기 | 새 배열 | 없음 |
| `join(", ")` | 문자열로 이어 붙이기 | `string` | 없음 |
| `toSorted(fn)` | 정렬한 새 배열 | 새 배열 | 없음 |
| `sort(fn)` | 정렬 | 같은 배열 | **있음** |
| `push` / `pop` / `splice` | 추가 / 제거 | 길이 / 요소 / 제거된 요소들 | **있음** |

`find` 의 반환 타입이 `Order | undefined` 라는 점을 눈여겨보세요. 못 찾을 수 있다는 사실이 타입에 들어 있어서, 확인 없이 `orders.find(...).amount` 라고 쓰면 오류가 납니다.

> [!WARNING]
> 정렬에는 함정이 두 가지 있습니다. 첫째, `sort()` 는 **원본 배열을 바꿉니다.** 원본을 유지하려면 `toSorted()` 를 쓰세요. 둘째, 비교 함수를 생략하면 요소를 **문자열로 바꿔** 비교합니다. `[9, 80, 100].sort()` 의 결과는 `[100, 80, 9]` 입니다. 숫자는 반드시 `(a, b) => a - b`(오름차순) 또는 `(a, b) => b - a`(내림차순)를 넘깁니다.

## 핵심 개념 5: 참조와 불변 업데이트

이 강의에서 가장 중요한 부분입니다. 숫자·문자열 같은 원시 값을 변수에 대입하면 값이 복사됩니다. 그러나 객체와 배열은 그렇지 않습니다. 변수에 담기는 것은 객체 자체가 아니라 **객체가 있는 곳을 가리키는 참조(reference)** 이고, 대입하거나 함수에 넘길 때 복사되는 것도 이 참조입니다.

```ts
const original = { id: "A-1001", amount: 36000 };
const alias = original;       // 객체가 복사된 것이 아니라, 같은 객체를 가리키는 이름이 하나 더 생김

alias.amount = 0;
console.log(original.amount); // 0 — 원본이 바뀌었습니다
```

```mermaid
flowchart LR
    subgraph 변수
      O["original"]
      A["alias"]
      C["copy"]
    end
    O --> X["{ id: 'A-1001', amount: 0 }"]
    A --> X
    C --> Y["{ id: 'A-1001', amount: 36000 }<br/>(스프레드로 만든 별개의 객체)"]
```

여기서 세 가지 결과가 따라 나옵니다.

**`const` 는 내용 변경을 막지 않습니다.** `const` 가 고정하는 것은 "이 변수가 어느 객체를 가리키는가"입니다. 가리키는 객체의 내용은 바꿀 수 있습니다.

**`===` 는 내용이 아니라 참조를 비교합니다.** `{ a: 1 } === { a: 1 }` 은 `false` 입니다. 모양이 같아도 따로 만든 두 객체이기 때문입니다. 배열도 마찬가지여서 `[1, 2] === [1, 2]` 는 `false` 입니다.

**함수에 넘긴 객체를 함수가 고치면 호출한 쪽의 객체가 바뀝니다.** 다음은 실제로 자주 나오는 버그입니다.

```ts
function applyCoupon(order: Order): Order {
  order.amount = order.amount - 3000;   // 넘겨받은 객체를 직접 수정
  return order;
}

const preview = applyCoupon(order);     // "미리보기"만 하려 했는데 order.amount 도 줄어들었습니다
```

해법은 **원본을 고치지 않고 바뀐 내용을 담은 새 값을 만드는 것**입니다. 이것을 불변 업데이트라고 합니다. 재료는 이미 다 배웠습니다. 스프레드, `map`, `filter` 입니다.

```ts
// 객체의 일부 바꾸기
const discounted = { ...order, amount: order.amount - 3000 };

// 배열에 추가 / 제거
const added = [...orders, newOrder];
const removed = orders.filter((order) => order.id !== "A-1002");

// 배열 안의 한 요소만 바꾸기: 대상이면 새 객체, 아니면 원래 객체를 그대로
const updated = orders.map((order) =>
  order.id === "A-1002" ? { ...order, status: "paid" } : order,
);
```

마지막 패턴은 실무에서 매일 씁니다. 결과는 새 배열이고, 바뀐 주문만 새 객체이며, 나머지 요소는 원래 객체를 그대로 가리킵니다. 그래서 큰 목록에서도 비용이 작고, "어느 요소가 바뀌었는가"를 `===` 한 번으로 알 수 있습니다. React 같은 UI 라이브러리가 화면을 다시 그릴지 판단하는 방식이 바로 이 참조 비교이므로, 프론트엔드에서는 불변 업데이트가 사실상 필수입니다.

> [!CAUTION]
> 스프레드는 **한 단계만** 복사합니다(얕은 복사, shallow copy). `{ ...order }` 로 복사해도 `order.items` 같은 안쪽 배열·객체는 원본과 공유됩니다. 안쪽을 바꾸려면 그 단계도 새로 만들어야 합니다: `{ ...order, items: [...order.items, newItem] }`. 통째로 독립된 복사본이 필요하면 `structuredClone(order)` 를 쓸 수 있습니다.

TypeScript 는 "고치지 않겠다"는 의도를 타입으로 적는 방법도 제공합니다. 프로퍼티 앞의 `readonly`, 배열 타입 `readonly Order[]` 를 쓰면 수정하는 코드가 컴파일 오류가 됩니다. 함수의 매개변수에 붙이면 "이 함수는 넘겨받은 배열을 바꾸지 않는다"는 약속이 됩니다. 다만 이것도 타입이므로 실행 전에 지워집니다.

▶ `examples/03_array_methods_immutable.ts` 를 실행해 보세요. 주문 목록을 `filter`·`map`·`reduce` 로 집계하고, 직접 수정하는 함수와 불변 업데이트 함수가 원본에 미치는 영향을 비교합니다.

## 실무에서는

**메서드 체인은 단계마다 이름을 붙일 수 있을 때까지만.** `filter → map → reduce` 정도는 읽기 좋지만, 다섯 단계를 넘어가면 중간 결과를 `const` 로 받아 이름을 붙이는 편이 낫습니다. 디버깅할 때 중간값을 출력하기도 쉽습니다.

**`reduce` 는 꼭 필요할 때만.** 합계처럼 값 하나로 접는 일에는 알맞지만, `map` 이나 `filter` 로 할 수 있는 일을 `reduce` 로 쓰면 읽기 어려워집니다. 분류별로 묶는 일은 최신 JavaScript 의 `Object.groupBy(orders, (o) => o.status)` 가 더 분명합니다.

**부수 효과가 목적이면 `for...of`.** `map` 은 새 배열을 만드는 도구입니다. 결과를 쓰지 않고 출력이나 저장만 하려면 `for...of`(또는 `forEach`)를 씁니다. `map` 안에서 원본 객체를 고치는 코드는 두 가지 스타일의 단점만 합친 것입니다.

**함수는 인자를 고치지 않는다는 것을 기본 규칙으로.** 넘겨받은 객체·배열을 수정하는 함수는 호출하는 쪽에 보이지 않는 영향을 줍니다. 고쳐야 한다면 새 값을 돌려주고, 팀 차원에서는 매개변수 타입에 `readonly` 를 붙여 컴파일러가 지켜 주게 합니다.

**성능 걱정은 측정한 뒤에.** 불변 업데이트는 새 배열을 만들기 때문에 느릴 것 같지만, 수천 건 규모까지는 대부분 문제가 되지 않습니다. 수십만 건을 반복해서 다루는 구간에서만 변경하는 방식(`push`, 인덱스 대입)을 함수 안쪽에 가두어 씁니다.

## 정리

- 객체는 이름으로, 배열은 순서로 값을 묶습니다. `type` 으로 객체의 모양에 이름을 붙이면 오타와 누락을 컴파일러가 잡습니다.
- 구조 분해는 꺼내는 문법, 스프레드는 펼쳐서 새로 만드는 문법입니다.
- `map`(변환), `filter`(선별), `reduce`(집계)는 원본을 바꾸지 않고 새 값을 돌려주므로 이어 붙일 수 있습니다. `sort`·`push`·`splice` 는 원본을 바꿉니다.
- 객체와 배열은 참조로 전달됩니다. `const` 는 내용 변경을 막지 않고, `===` 는 참조를 비교합니다.
- 고칠 때는 스프레드·`map`·`filter` 로 새 값을 만듭니다. 스프레드는 한 단계만 복사합니다.

실습 과제(`exercise.ts`)에서는 주문 목록을 집계하고 불변으로 갱신하는 다섯 개의 함수를 만듭니다. 채점은 결과뿐 아니라 **원본이 바뀌지 않았는지**도 확인합니다.

## 다음 강의 예고

여기까지가 TypeScript 를 쓰기 위한 기본 문법입니다. 다음 모듈 "JavaScript 핵심"에서는 코드가 실행될 때 내부에서 벌어지는 일을 다룹니다. 첫 강의 [스코프·클로저·this](/courses/typescript/02-javascript-core/01-scope-closures-this)에서는 변수가 어디까지 보이는지, 함수가 바깥 변수를 어떻게 기억하는지, 그리고 `this` 가 무엇을 가리키는지를 배웁니다.
