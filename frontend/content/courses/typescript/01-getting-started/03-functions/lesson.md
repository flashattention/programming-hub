---
title: "함수"
summary: "함수를 선언하는 세 가지 방법(선언문·함수 표현식·화살표 함수)과 매개변수를 다루는 방법(선택·기본값·나머지)을 익힙니다. 반환 타입을 적는 기준을 배우고, 함수 자체를 값으로 주고받을 때 필요한 함수 타입을 직접 써 봅니다."
duration: 45
level: 입문
tags: [typescript, javascript, functions, arrow-function, callback]
requiresKey: false
objectives:
  - 함수 선언문과 화살표 함수로 같은 함수를 작성하고 차이를 설명할 수 있다
  - 선택 매개변수, 기본값, 나머지 매개변수를 상황에 맞게 사용할 수 있다
  - 반환 타입을 명시해야 하는 경우와 추론에 맡겨도 되는 경우를 구분할 수 있다
  - 함수 타입을 작성해 함수를 인자로 받거나 돌려주는 함수를 만들 수 있다
  - 값을 돌려주는 함수와 부수 효과만 있는 함수(void)를 구분할 수 있다
---

## 왜 필요한가요?

배송비를 계산하는 규칙이 주문 화면, 장바구니, 관리자 페이지 세 곳에 복사되어 있다고 합시다. "5만 원 이상 무료 배송"이 "3만 원 이상"으로 바뀌는 날, 세 곳 중 한 곳을 빠뜨리면 화면마다 배송비가 다르게 나옵니다. 실제 서비스에서 아주 흔한 사고입니다.

**함수(function)** 는 계산이나 동작에 이름을 붙여 한곳에 두고, 필요한 곳에서 불러 쓰게 하는 도구입니다. 규칙이 한곳에만 있으면 바꿀 곳도 한곳입니다. 그리고 이름이 붙으므로 코드가 "무엇을 하는지"를 읽을 수 있게 됩니다. `subtotal >= 30000 ? 0 : 3000` 보다 `shippingFee(subtotal)` 이 읽기 쉽습니다.

TypeScript 에서 함수는 타입을 가장 열심히 적는 자리이기도 합니다. 함수의 매개변수와 반환 타입은 "이 함수를 이렇게 쓰세요"라는 계약서이고, 컴파일러는 모든 호출 지점이 이 계약을 지키는지 확인합니다. 이 강의에서는 JavaScript 의 함수 문법과 그 위에 얹는 타입을 함께 익힙니다.

## 핵심 개념 1: 함수를 만드는 세 가지 방법

같은 함수를 세 가지 문법으로 쓸 수 있습니다.

```ts
// 1) 함수 선언문 (function declaration)
function shippingFee(subtotal: number): number {
  return subtotal >= 30000 ? 0 : 3000;
}

// 2) 함수 표현식 (function expression) — 함수를 만들어 변수에 담는다
const shippingFee2 = function (subtotal: number): number {
  return subtotal >= 30000 ? 0 : 3000;
};

// 3) 화살표 함수 (arrow function) — 표현식의 짧은 문법
const shippingFee3 = (subtotal: number): number => {
  return subtotal >= 30000 ? 0 : 3000;
};
```

용어부터 정리합니다. 괄호 안의 `subtotal` 은 **매개변수(parameter)**, 호출할 때 넘기는 실제 값 `shippingFee(45000)` 의 `45000` 은 **인자(argument)**, `return` 뒤의 값은 **반환값(return value)** 입니다. `return` 을 만나면 함수는 그 자리에서 끝나고 값이 호출한 곳으로 돌아갑니다.

화살표 함수는 본문이 식 하나뿐이면 중괄호와 `return` 을 생략할 수 있습니다. 화살표 오른쪽의 식이 곧 반환값입니다.

```ts
const shippingFee3 = (subtotal: number): number => (subtotal >= 30000 ? 0 : 3000);
const double = (n: number) => n * 2;
```

세 방법 모두 호출하는 방식은 같습니다. 차이는 두 가지입니다.

- **선언문은 파일 어디서든 호출할 수 있습니다.** 함수 선언문은 파일이 실행되기 전에 먼저 준비되므로(호이스팅, hoisting), 선언보다 위에서 호출해도 동작합니다. `const` 에 담은 함수는 그 줄이 실행된 뒤에만 쓸 수 있습니다.
- **화살표 함수는 `this` 를 다루는 방식이 다릅니다.** 지금은 몰라도 되며 [스코프·클로저·this](/courses/typescript/02-javascript-core/01-scope-closures-this) 강의에서 자세히 다룹니다.

어느 것을 쓸지는 팀의 관례를 따르면 됩니다. 흔한 기준은 **파일의 최상위에 두는 이름 있는 함수는 선언문으로, 다른 함수에 넘기는 짧은 함수는 화살표 함수로** 쓰는 것입니다. 이 코스도 이 기준을 따릅니다.

> [!WARNING]
> 화살표 함수에서 중괄호를 쓰면 `return` 이 반드시 필요합니다. `(n: number) => { n * 2 }` 는 아무것도 돌려주지 않는 함수입니다. 중괄호가 "본문 블록"으로 해석되기 때문입니다. 중괄호 없이 `=> n * 2` 로 쓰거나, 중괄호 안에 `return n * 2;` 를 적어야 합니다.

▶ 오른쪽 IDE의 `examples/01_declaring.ts` 를 실행해 보세요. 세 가지 문법으로 만든 함수가 같은 결과를 내는 것과, 선언문만 선언보다 앞에서 호출할 수 있다는 것을 확인합니다.

## 핵심 개념 2: 매개변수 다루기

JavaScript 는 인자의 개수에 관대합니다. 인자를 덜 넘기면 빠진 매개변수는 `undefined` 가 되고, 더 넘기면 남는 것은 무시됩니다. 오류가 나지 않습니다. TypeScript 는 이것을 엄격하게 바꿉니다. **선언한 매개변수의 개수와 타입이 정확히 맞아야** 합니다.

```ts
function totalPrice(price: number, quantity: number): number {
  return price * quantity;
}

totalPrice(12000);          // 오류 TS2554: 인자 2개가 필요한데 1개만 받았습니다
totalPrice(12000, 3, 0.1);  // 오류 TS2554: 인자 2개가 필요한데 3개를 받았습니다
```

생략할 수 있는 인자가 필요하면 그 사실을 선언에 적습니다. 방법은 세 가지입니다.

### 선택 매개변수 `?`

이름 뒤에 `?` 를 붙이면 생략할 수 있는 매개변수가 됩니다. 함수 안에서 그 매개변수의 타입은 `타입 | undefined` 가 되므로, 앞 강의에서 배운 대로 없는 경우를 처리해야 쓸 수 있습니다.

```ts
function greet(name: string, title?: string): string {
  // title 의 타입은 string | undefined
  return title === undefined ? `${name}님` : `${name} ${title}님`;
}

greet("김하늘");          // "김하늘님"
greet("김하늘", "팀장");   // "김하늘 팀장님"
```

### 기본값

생략했을 때 쓸 값이 정해져 있다면 `= 값` 으로 기본값을 줍니다. 기본값이 있으면 타입은 그 값에서 추론되므로 따로 적지 않아도 되고, 함수 안에서 `undefined` 를 걱정할 필요도 없습니다.

```ts
function shippingFee(subtotal: number, freeFrom = 30000): number {
  return subtotal >= freeFrom ? 0 : 3000;
}

shippingFee(45000);          // freeFrom 은 30000
shippingFee(45000, 50000);   // freeFrom 은 50000
shippingFee(45000, undefined); // undefined 를 넘겨도 기본값 30000 이 쓰입니다
```

"없으면 이 값"이 분명한 경우에는 선택 매개변수보다 기본값이 낫습니다. 본문에서 없는 경우를 따로 처리할 필요가 없기 때문입니다. 선택 매개변수와 기본값이 있는 매개변수는 필수 매개변수 **뒤에** 둡니다.

### 나머지 매개변수 `...`

인자의 개수가 정해져 있지 않을 때는 마지막 매개변수 앞에 `...` 을 붙입니다. 넘어온 인자들이 **배열**로 모입니다. 배열은 값을 여러 개 순서대로 담는 묶음이며, `number[]` 는 "숫자의 배열"이라는 타입입니다. 배열은 [다음 강의](/courses/typescript/01-getting-started/04-objects-arrays)에서 자세히 다룹니다.

```ts
function sum(...prices: number[]): number {
  let total = 0;
  for (const price of prices) {   // 배열의 값을 하나씩 꺼내는 반복문
    total += price;
  }
  return total;
}

sum();                    // 0
sum(1500, 3000);          // 4500
sum(1500, 3000, 12000);   // 16500
```

| 문법 | 선언 | 호출할 때 | 함수 안에서의 타입 |
|---|---|---|---|
| 필수 | `name: string` | 반드시 넘긴다 | `string` |
| 선택 | `title?: string` | 생략 가능 | `string \| undefined` |
| 기본값 | `freeFrom = 30000` | 생략 가능 | `number` |
| 나머지 | `...prices: number[]` | 0개 이상 | `number[]` |

> [!TIP]
> 매개변수가 서너 개를 넘어가거나 같은 타입이 연달아 나오면(`createOrder("A-1", 3, 12000, 3000)`) 호출하는 쪽에서 순서를 헷갈리기 쉽습니다. 이럴 때는 값들을 이름이 붙은 객체 하나로 묶어 받는 것이 현업의 표준 해법입니다. 다음 강의에서 객체를 배우면서 다시 봅니다.

▶ `examples/02_parameters.ts` 를 실행해 보세요. 선택 매개변수, 기본값, 나머지 매개변수가 각각 어떤 값을 받는지 출력으로 확인합니다.

## 핵심 개념 3: 반환 타입과 void

매개변수 목록 뒤의 `: 타입` 이 반환 타입입니다. TypeScript 는 `return` 문을 보고 반환 타입을 추론할 수 있으므로 생략해도 동작합니다.

```ts
function totalPrice(price: number, quantity: number) {   // 반환 타입 number 로 추론
  return price * quantity;
}
```

그러면 언제 적어야 할까요? 반환 타입을 적으면 **함수 본문이 그 약속을 지키는지**를 컴파일러가 확인합니다. 적지 않으면 본문이 돌려주는 대로 타입이 정해지므로, 실수로 다른 것을 돌려줘도 함수 안에서는 오류가 나지 않고 멀리 떨어진 호출 지점에서 이해하기 어려운 오류로 나타납니다.

```ts
function parseQuantity(input: string): number | null {
  const value = Number(input.trim());
  if (!Number.isInteger(value)) {
    return "잘못된 입력";   // 오류: 'string' 은 'number | null' 에 넣을 수 없습니다 ← 실수가 바로 드러남
  }
  return value;
}
```

실무에서 흔한 기준은 이렇습니다. **다른 파일에서 가져다 쓰는 함수와, 분기가 여러 개인 함수는 반환 타입을 적습니다.** 한 줄짜리 화살표 함수처럼 뻔한 경우는 추론에 맡깁니다. 이 코스의 예제와 과제는 연습을 겸해 대부분 반환 타입을 적습니다.

### 값을 돌려주지 않는 함수: void

모든 함수가 값을 돌려주는 것은 아닙니다. 화면에 출력하거나, 파일에 쓰거나, 바깥 변수를 바꾸는 함수는 **동작 자체**가 목적입니다. 이렇게 함수 밖의 세계에 영향을 주는 것을 **부수 효과(side effect)** 라고 하고, 돌려줄 값이 없는 함수의 반환 타입은 `void` 로 적습니다.

```ts
function printReceipt(customer: string, total: number): void {
  console.log(`${customer}님, 결제 금액은 ${total.toLocaleString("ko-KR")}원입니다.`);
}

const result = printReceipt("김하늘", 36000);   // result 는 쓸모가 없습니다(실제 값은 undefined)
```

값을 계산해 돌려주기만 하고 바깥에 아무 영향도 주지 않는 함수를 **순수 함수(pure function)** 라고 합니다. 같은 인자를 주면 항상 같은 결과가 나오므로 테스트하기 쉽고, 어디서 불러도 안전합니다. 좋은 설계는 계산(순수 함수)과 부수 효과(출력, 저장)를 섞지 않습니다. `shippingFee` 가 계산도 하고 `console.log` 도 한다면, 값만 필요한 곳에서 쓸 때마다 원치 않는 출력이 따라옵니다. 이 코스의 과제가 "값을 돌려주는 함수"를 만들게 하고 채점 구역에서 그 반환값을 검사하는 것도 같은 이유입니다.

> [!CAUTION]
> `return` 을 빠뜨린 함수는 `undefined` 를 돌려줍니다. 반환 타입을 `number` 로 적어 두었다면 컴파일러가 "값을 반환해야 합니다"(TS2355)라고 알려 주지만, 반환 타입을 생략했다면 함수가 조용히 `void` 로 추론됩니다. 반환 타입을 적는 습관이 이 실수를 막아 줍니다.

## 핵심 개념 4: 함수도 값이다 — 함수 타입

JavaScript 에서 함수는 숫자나 문자열과 같은 **값**입니다. 변수에 담을 수 있고, 다른 함수에 인자로 넘길 수 있고, 함수의 반환값이 될 수도 있습니다. 함수 표현식과 화살표 함수가 `const` 에 담기는 것이 그 증거입니다. 이 성질이 JavaScript 프로그래밍 스타일의 중심에 있습니다.

값에는 타입이 있으므로 함수에도 타입이 있습니다. **함수 타입**은 화살표 함수와 닮은 모양으로 씁니다.

```ts
// "number 하나를 받아 number 를 돌려주는 함수"라는 타입
let discount: (price: number) => number;

discount = (price) => price * 0.9;          // 10% 할인
discount = (price) => Math.max(price - 3000, 0);   // 3000원 할인
discount = (price) => `${price}원`;         // 오류: string 을 돌려주는 함수는 넣을 수 없습니다
```

함수 타입에서 매개변수 이름(`price`)은 설명일 뿐이고, 실제로 비교되는 것은 매개변수의 타입과 반환 타입입니다. 그리고 위 코드에서 `(price) => price * 0.9` 의 `price` 에 타입을 적지 않았다는 점을 눈여겨보세요. 대입되는 자리의 타입이 이미 정해져 있으므로 TypeScript 가 `price` 가 `number` 임을 압니다. 이것을 **문맥적 타이핑(contextual typing)** 이라고 하며, 덕분에 함수를 인자로 넘길 때 타입을 다시 적지 않아도 됩니다.

같은 함수 타입을 여러 번 쓴다면 `type` 으로 이름을 붙입니다. 이것을 타입 별칭(type alias)이라고 합니다.

```ts
type DiscountRule = (price: number) => number;

function applyDiscount(price: number, rule: DiscountRule): number {
  return Math.round(rule(price));
}

applyDiscount(20000, (price) => price * 0.9);   // 18000
```

`applyDiscount` 처럼 함수를 인자로 받거나 함수를 돌려주는 함수를 **고차 함수(higher-order function)** 라고 하고, 인자로 넘기는 함수를 **콜백(callback)** 이라고 합니다. "나중에 필요할 때 불러 달라(call back)"는 뜻입니다.

```mermaid
sequenceDiagram
    participant C as 호출하는 코드
    participant A as applyDiscount
    participant R as rule (콜백)
    C->>A: applyDiscount(20000, rule)
    Note over A: 할인 방법은 모른다.<br/>언제 계산할지만 안다
    A->>R: rule(20000)
    R-->>A: 18000
    A-->>C: Math.round(18000) → 18000
```

고차 함수가 주는 이득은 **바뀌는 부분과 바뀌지 않는 부분의 분리**입니다. `applyDiscount` 는 "할인을 적용하고 반올림한다"는 틀만 알고, 구체적인 할인 방법은 밖에서 받습니다. 새 할인 정책이 생겨도 `applyDiscount` 는 고칠 필요가 없습니다. 다음 강의에서 배울 배열의 `map`·`filter` 가 모두 이 방식으로 동작합니다.

함수를 **돌려주는** 함수도 자주 씁니다. 설정을 받아 그 설정이 적용된 함수를 만들어 주는 식입니다.

```ts
function percentOff(percent: number): DiscountRule {
  return (price) => price * (1 - percent / 100);
}

const memberDiscount = percentOff(10);   // "10% 할인" 함수가 만들어졌다
memberDiscount(20000);                   // 18000
applyDiscount(15000, percentOff(20));    // 12000
```

돌려준 함수가 바깥 함수의 `percent` 를 계속 기억하고 있다는 점이 신기해 보일 수 있습니다. 이것이 클로저(closure)이며, 원리는 [스코프·클로저·this](/courses/typescript/02-javascript-core/01-scope-closures-this)에서 설명합니다.

> [!IMPORTANT]
> 함수를 **넘기는 것**과 **호출한 결과를 넘기는 것**을 구분하세요. `applyDiscount(20000, memberDiscount)` 는 함수 자체를 넘깁니다. `applyDiscount(20000, memberDiscount(20000))` 는 함수를 먼저 호출해 나온 숫자 18000 을 넘기는 것이므로 타입 오류가 납니다. 괄호 `()` 가 붙으면 "지금 호출"입니다.

▶ `examples/03_function_types.ts` 를 실행해 보세요. 할인 규칙을 함수로 주고받으면서, 같은 틀에 서로 다른 규칙을 끼워 넣는 모습을 확인합니다.

## 실무에서는

**함수 하나는 한 가지 일만 합니다.** 이름을 붙이기 어렵거나 이름에 "그리고"가 들어간다면(`validateAndSaveOrder`) 나눌 때입니다. 계산하는 함수와 저장·출력하는 함수를 나누면 계산 부분은 입력과 출력만으로 테스트할 수 있습니다.

**매개변수 타입은 반드시, 반환 타입은 경계에서.** 엄격 모드에서는 매개변수 타입을 생략하면 오류(TS7006, 암묵적 `any`)가 납니다. 추론할 근거가 없기 때문입니다. 단, 콜백처럼 문맥에서 타입이 정해지는 자리는 예외입니다. 반환 타입은 모듈 밖으로 내보내는 함수에 적어 두면 구현을 고치다 실수로 계약을 바꾸는 일을 막고, 큰 프로젝트에서는 타입 검사 속도에도 도움이 됩니다.

**불리언 매개변수는 호출부를 읽기 어렵게 만듭니다.** `createOrder(cart, true, false)` 는 선언을 찾아보지 않으면 뜻을 알 수 없습니다. 의미가 드러나는 문자열 값(`"express"`)이나 이름이 붙은 객체로 받는 편이 낫습니다.

**기본값은 호출하는 쪽을 단순하게 만들 때만 씁니다.** 대부분의 호출이 같은 값을 쓰는 경우에 적합합니다. 반대로 "생략하면 위험한 값"(예: 결제 통화, 삭제 여부)에 기본값을 주면 실수로 생략한 호출이 조용히 통과합니다. 그런 값은 필수로 둡니다.

**인자를 직접 바꾸지 않습니다.** 원시 값은 함수 안에서 바꿔도 밖에 영향이 없지만, 객체와 배열은 함수 안에서 고치면 호출한 쪽의 값도 바뀝니다. 다음 강의에서 이 문제와 해법(불변 업데이트)을 다룹니다.

## 정리

- 함수는 선언문, 함수 표현식, 화살표 함수로 만들 수 있습니다. 최상위 함수는 선언문, 콜백은 화살표 함수가 흔한 관례입니다.
- TypeScript 는 인자의 개수와 타입을 정확히 맞추도록 요구합니다. 생략을 허용하려면 `?`(선택), `= 값`(기본값), `...`(나머지)로 선언에 드러냅니다.
- 반환 타입을 적으면 본문이 약속을 지키는지 검사됩니다. 돌려줄 값이 없으면 `void` 입니다.
- 함수는 값입니다. `(price: number) => number` 같은 함수 타입으로 함수를 받거나 돌려주는 고차 함수를 만들 수 있습니다.
- 계산(순수 함수)과 부수 효과를 분리하면 테스트와 재사용이 쉬워집니다.

실습 과제(`exercise.ts`)에서는 배송비 계산, 인사말 만들기, 합계, 할인 규칙 적용, 규칙을 만들어 주는 함수까지 다섯 개의 함수를 완성합니다.

## 다음 강의 예고

다음 강의 [객체와 배열](/courses/typescript/01-getting-started/04-objects-arrays)에서는 여러 값을 하나로 묶는 두 가지 방법을 배웁니다. 주문 하나를 객체로, 주문 목록을 배열로 표현하고, 오늘 배운 콜백을 `map`·`filter`·`reduce` 에 넘겨 데이터를 가공합니다.
