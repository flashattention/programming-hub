---
title: "타입 추론과 애너테이션"
summary: "TypeScript 가 타입을 스스로 알아내는 규칙(추론)과, 사람이 직접 타입을 적어야 하는 자리(애너테이션)를 구분합니다. 리터럴 타입이 string 으로 넓어지는 넓히기(widening)를 이해하고 as const 로 막는 법을 익히며, 이 모듈의 과제 채점 방식인 타입 테스트(Expect<Equal<…>>, @ts-expect-error)를 읽고 쓸 수 있게 됩니다."
duration: 45
level: 초급
tags: [typescript, type-inference, annotation, widening, as-const]
requiresKey: false
objectives:
  - 변수·반환 값·콜백 매개변수에서 TypeScript 가 타입을 어떻게 추론하는지 설명할 수 있다
  - 애너테이션이 꼭 필요한 자리(함수 매개변수, 공개 함수의 반환, 나중에 채우는 변수)와 생략해도 되는 자리를 구분할 수 있다
  - let 과 객체 프로퍼티에서 리터럴 타입이 넓어지는 이유를 설명하고 as const 로 좁은 타입을 유지할 수 있다
  - as const 배열에서 유니온 타입을 끌어내 값과 타입을 한 곳에서 관리할 수 있다
  - Expect<Equal<…>> 와 @ts-expect-error 로 작성된 타입 테스트를 읽고 실패 메시지를 해석할 수 있다
---

## 왜 필요한가요?

TypeScript 를 처음 쓰는 팀의 코드는 보통 두 극단 중 하나로 흐릅니다. 하나는 모든 변수에 타입을 적는 코드입니다.

```ts
const count: number = 0;
const names: string[] = orders.map((order: Order): string => order.customer);
```

틀린 곳은 없지만 읽는 사람은 같은 정보를 두 번 봐야 하고, `Order` 의 `customer` 가 다른 타입으로 바뀌면 고칠 곳이 늘어납니다. 다른 극단은 타입을 거의 적지 않는 코드입니다. 대부분은 잘 돌아가지만, 어느 날 `"GET"` 만 받아야 하는 자리에 `string` 이 들어간다는 이해하기 어려운 오류를 만나거나, 반대로 함수 매개변수가 조용히 `any` 가 되어 검사가 통째로 빠집니다.

현업 TypeScript 의 기준은 분명합니다. **컴파일러가 알아낼 수 있는 것은 맡기고, 경계(함수의 입구와 출구, 외부에서 들어오는 값)에는 사람이 적는다.** 이 기준을 지키려면 컴파일러가 무엇을, 어디까지 알아내는지 알아야 합니다. 이 강의는 그 규칙인 **타입 추론(type inference)** 과, 추론 결과가 생각보다 넓어지는 **넓히기(widening)**, 그리고 그것을 막는 `as const` 를 다룹니다. 마지막으로 이 모듈의 모든 과제에서 쓰는 **타입 테스트** 읽는 법을 배웁니다.

## 핵심 개념 1: 추론은 어디서 일어나는가

**애너테이션(annotation)** 은 `: number` 처럼 사람이 직접 붙이는 타입 표기입니다. 애너테이션이 없으면 TypeScript 는 주변 코드에서 타입을 알아냅니다. 추론이 일어나는 대표적인 자리는 네 곳입니다.

**1) 초기값이 있는 변수.** 오른쪽 값의 타입이 변수의 타입이 됩니다. [값과 변수](/courses/typescript/01-getting-started/02-values-variables)에서 본 대로 한 번 정해진 타입은 바뀌지 않습니다.

```ts
let total = 0;            // number
const customer = "김하늘"; // "김하늘" (const 는 뒤에서 설명)
total = "0원";            // 오류: Type 'string' is not assignable to type 'number'.
```

**2) 함수의 반환 값.** 반환 타입을 적지 않으면 `return` 문들의 타입을 모아 반환 타입을 정합니다.

```ts
function sumAmounts(orders: { amount: number }[]) {
  return orders.reduce((sum, order) => sum + order.amount, 0);   // 반환 타입: number
}
```

**3) 배열 리터럴.** 요소들의 타입을 모두 담을 수 있는 타입이 됩니다. `[1, "a"]` 는 `(string | number)[]` 입니다. `|` 는 "둘 중 하나"를 뜻하는 유니온(union) 타입으로 [유니온과 내로잉](/courses/typescript/03-type-system-basics/03-unions-narrowing)에서 자세히 다룹니다.

**4) 문맥 타입(contextual typing).** 앞의 셋은 값에서 타입이 "흘러나오는" 방향이었습니다. 반대로 **자리에서 값으로** 타입이 흘러드는 경우가 있습니다. 콜백이 대표적입니다.

```ts
const prices = [1500, 3000];
prices.map((price) => price.toFixed(0));   // price 에 타입을 적지 않아도 number
```

`map` 이 "배열 요소 하나를 받는 함수"를 기대한다는 것을 알기 때문에, 화살표 함수의 `price` 는 적지 않아도 `number` 가 됩니다. 이벤트 핸들러, `reduce` 의 누적값, `sort` 의 비교 함수가 모두 이 방식으로 타입을 얻습니다. 그래서 콜백 매개변수에 타입을 다시 적는 것은 대부분 군더더기입니다.

```mermaid
flowchart LR
    A["값 → 변수<br/>let total = 0"] --> T((추론))
    B["return 문 → 반환 타입"] --> T
    C["요소들 → 배열 타입"] --> T
    D["기대하는 자리 → 콜백 매개변수<br/>(문맥 타입)"] --> T
    T --> R["편집기에 마우스를 올리면 보이는 타입"]
```

추론된 타입은 편집기에서 변수에 마우스를 올리면 볼 수 있습니다. "이 변수의 타입이 뭐지?"라는 질문이 생기면 짐작하지 말고 확인하는 습관을 들이세요.

▶ 오른쪽 IDE의 `examples/01_inference.ts` 를 실행해 보세요. 네 가지 추론 자리와, 추론에 맡긴 코드가 실제로 어떻게 검사되는지 주석과 출력으로 확인합니다.

## 핵심 개념 2: 애너테이션이 필요한 자리

추론이 강력하다고 해서 아무 데도 적지 않아도 되는 것은 아닙니다. 다음 세 자리에는 사람이 적어야 합니다.

### 함수 매개변수 — 반드시

매개변수는 호출하는 쪽에서 값이 들어오므로, 함수 선언만 보고는 타입을 알 수 없습니다. 적지 않으면 `any`(무엇이든 허용, 검사 없음)가 되는데, 엄격 모드(`strict`)는 이것을 오류로 막습니다.

```ts
function total(price, quantity: number) {
  return price * quantity;
}
// error TS7006: Parameter 'price' implicitly has an 'any' type.
```

콜백처럼 문맥 타입이 있는 경우만 예외입니다. 이 실습 환경은 `strict` 가 켜져 있으므로 매개변수를 빠뜨리면 바로 알려 줍니다.

### 공개 함수의 반환 타입 — 권장

반환 타입은 추론되지만, 다른 파일에서 쓰는 함수라면 적어 두는 편이 좋습니다. 이유는 두 가지입니다.

첫째, **오류가 생기는 위치가 달라집니다.** 반환 타입을 적지 않은 함수에서 실수로 한 분기가 `string` 을 돌려주면, 함수 자체는 문제없이 `number | string` 을 반환한다고 추론되고, 오류는 이 함수를 **쓰는 쪽** 수십 군데에서 납니다. 반환 타입을 적어 두면 오류는 실수한 `return` 줄 한 곳에서 납니다.

둘째, **의도가 문서가 됩니다.** `function findOrder(id: string): Order | undefined` 는 본문을 읽지 않아도 "못 찾을 수 있다"는 것을 알려 줍니다.

```ts
function shippingFee(amount: number): number {
  if (amount >= 50000) return 0;
  return "3000";   // 오류가 바로 여기서 납니다: Type 'string' is not assignable to type 'number'.
}
```

### 초기값이 없거나, 초기값보다 넓은 타입이 필요한 변수

```ts
let lastError: string | undefined;          // 나중에 채울 변수
const retryDelays: number[] = [];           // 빈 배열 — 무엇이 들어갈지 알려 준다
let status: "pending" | "paid" = "pending"; // 초기값 "pending" 보다 넓은 집합을 허용
```

빈 배열 `[]` 는 요소가 없으니 추론할 근거가 없습니다. TypeScript 는 같은 함수 안에서 `push` 되는 값을 보고 타입을 키워 가는 방식으로 어느 정도 처리하지만, 그 배열을 `return` 하거나 다른 함수로 넘기면 `implicitly has an 'any[]' type` 오류가 납니다. 빈 배열에는 처음부터 요소 타입을 적는 것이 가장 단순합니다.

> [!TIP]
> 판단 기준을 한 줄로 줄이면 이렇습니다. **"이 타입을 컴파일러가 코드 한 줄만 보고 알 수 있는가?"** 알 수 있으면(초기값, 콜백) 생략하고, 알 수 없거나(매개변수, 빈 배열) 알아낸 결과가 의도와 다르면(넓은 상태 집합, 공개 API 의 약속) 적습니다.

### 흔한 실수: 애너테이션이 정보를 지우는 경우

애너테이션은 추론보다 우선합니다. 그래서 넓은 타입을 적으면 추론이 알아낼 수 있었던 더 정확한 정보가 사라집니다.

```ts
const config: { mode: string } = { mode: "strict" };
// config.mode 는 이제 string. "strict" 라는 사실은 타입에서 사라졌습니다.
```

"타입을 많이 적을수록 안전하다"는 직관은 틀렸습니다. 부정확한 애너테이션은 추론만 못합니다.

## 핵심 개념 3: 넓히기(widening)와 리터럴 타입

TypeScript 에는 `string` 같은 넓은 타입뿐 아니라 **값 하나만 허용하는 타입**도 있습니다. `"paid"` 라는 타입은 문자열 `"paid"` 만 허용합니다. 이것을 **리터럴 타입(literal type)** 이라고 합니다. `"GET" | "POST"` 처럼 리터럴 타입을 유니온으로 묶으면 "정해진 값들 중 하나"를 표현할 수 있어, 실무에서 상태·종류·HTTP 메서드를 나타낼 때 쓰입니다.

문제는 추론이 리터럴 타입을 언제 유지하고 언제 넓히는가입니다.

```ts
const method = "GET";    // 타입: "GET"   — const 는 바뀔 수 없으니 그 값 그대로
let verb = "GET";        // 타입: string  — let 은 나중에 다른 문자열이 들어올 수 있으니 넓힘
```

`let` 은 재할당될 수 있으므로 `"GET"` 하나로 묶어 두면 `verb = "POST"` 조차 오류가 됩니다. 그래서 TypeScript 는 **바뀔 수 있는 자리에서는 리터럴을 기본 타입으로 넓힙니다.** 이것이 넓히기입니다. 합리적인 규칙이지만, 객체 프로퍼티에서 자주 사람을 놀라게 합니다.

```ts
function send(url: string, method: "GET" | "POST") { /* ... */ }

const request = { url: "/orders", method: "GET" };
send(request.url, request.method);
// error TS2345: Argument of type 'string' is not assignable to parameter of type '"GET" | "POST"'.
```

`request` 는 `const` 이지만 **객체의 프로퍼티는 바꿀 수 있습니다**(`request.method = "DELETE"` 가 허용됩니다). 그래서 프로퍼티 `method` 는 `string` 으로 넓혀지고, `"GET" | "POST"` 자리에 들어가지 못합니다. `const` 는 변수 이름이 다른 값을 가리키지 못하게 할 뿐, 객체 안쪽을 얼리지 않는다는 [객체와 배열](/courses/typescript/01-getting-started/04-objects-arrays)의 내용이 타입에서도 그대로 나타나는 셈입니다.

해결 방법은 세 가지이고, 상황에 따라 고릅니다.

| 방법 | 코드 | 언제 |
|---|---|---|
| 변수에 타입을 적는다 | `const request: { url: string; method: "GET" \| "POST" } = …` | 이 객체가 정해진 모양을 따라야 할 때 |
| 그 프로퍼티만 고정한다 | `{ url: "/orders", method: "GET" as const }` | 한두 개 프로퍼티만 리터럴로 남기면 될 때 |
| 객체 전체를 고정한다 | `{ url: "/orders", method: "GET" } as const` | 바뀌지 않는 설정·상수 객체일 때 |

반환 값도 넓혀집니다. `function defaultMethod() { return "GET"; }` 의 반환 타입은 `string` 입니다. 리터럴을 지키고 싶다면 반환 타입을 `"GET" | "POST"` 로 적습니다. 핵심 개념 2의 "추론 결과가 의도와 다르면 적는다"에 해당하는 경우입니다.

## 핵심 개념 4: as const

`as const` 는 값 뒤에 붙여 "이 값은 절대 바뀌지 않는다"고 선언하는 표기입니다. **const 단언(const assertion)** 이라고 부르며, 세 가지 효과가 있습니다.

1. 모든 리터럴이 넓혀지지 않고 리터럴 타입으로 남습니다.
2. 객체의 모든 프로퍼티가 `readonly`(읽기 전용)가 됩니다. 안쪽 객체까지 전부.
3. 배열은 `readonly` **튜플(tuple)**, 즉 길이와 각 위치의 타입이 정해진 배열이 됩니다.

```ts
const RETRY = { maxAttempts: 3, backoff: "exponential" } as const;
// 타입: { readonly maxAttempts: 3; readonly backoff: "exponential" }

RETRY.maxAttempts = 5;   // 오류: Cannot assign to 'maxAttempts' because it is a read-only property.

const pair = [1, "a"] as const;   // 타입: readonly [1, "a"]   (그냥 쓰면 (string | number)[])
```

`readonly` 는 **타입 검사에서만** 지켜진다는 점을 기억하세요. 실행 중에 값을 얼리지는 않습니다(타입은 지워지므로). 실행 중에도 막으려면 `Object.freeze` 를 함께 씁니다.

### 값 목록에서 유니온 타입 끌어내기

`as const` 가 실무에서 가장 빛나는 곳은 "허용되는 값 목록"을 한 곳에서 관리할 때입니다. 주문 상태 목록이 화면의 드롭다운에도, 검증 코드에도, 타입에도 필요하다고 합시다. 따로 적으면 셋이 어긋나기 쉽습니다.

```ts
const ORDER_STATUSES = ["pending", "paid", "shipped"] as const;
//    타입: readonly ["pending", "paid", "shipped"]

type OrderStatus = (typeof ORDER_STATUSES)[number];
//    = "pending" | "paid" | "shipped"
```

`typeof 값` 은 타입 자리에서 쓰면 "그 값의 타입"을 뜻합니다. 거기에 `[number]` 를 붙이면 "숫자 인덱스로 꺼낸 요소의 타입", 즉 모든 요소 타입의 유니온이 됩니다. 이 두 문법은 [keyof·typeof·인덱스 접근 타입](/courses/typescript/04-type-system-advanced/01-keyof-typeof-indexed)에서 제대로 배우고, 지금은 "배열에서 유니온을 뽑는 관용구"로 외워 두면 충분합니다. 이제 상태를 하나 추가할 때는 배열 한 곳만 고치면 타입도 따라옵니다. `as const` 를 빼면 배열 타입이 `string[]` 이 되어 `OrderStatus` 도 그냥 `string` 이 됩니다.

> [!WARNING]
> `as const` 는 **리터럴 값에만** 붙일 수 있습니다. `const xs = getStatuses() as const` 처럼 함수 호출 결과에 붙이면 오류입니다. 또 `as const` 로 만든 `readonly` 배열은 `string[]` 매개변수에 바로 넘길 수 없습니다(그 함수가 배열을 고칠 수도 있으니까요). 받는 쪽 매개변수를 `readonly string[]` 로 선언하는 것이 올바른 해결입니다.

▶ `examples/02_widening_as_const.ts` 를 실행해 보세요. 같은 객체가 넓혀질 때와 `as const` 일 때 어떤 호출이 허용되는지, 상태 목록 하나로 유니온 타입과 실행 중 검증을 함께 만드는 모습을 확인합니다.

## 핵심 개념 5: 타입 테스트 읽기 — 이 모듈의 채점 방식

이 모듈부터는 과제의 정답 조건에 "실행 결과"뿐 아니라 **"타입이 정확히 이것이어야 한다"** 가 들어갑니다. 타입은 실행 중에 존재하지 않으므로 `assert` 로는 검사할 수 없습니다. 대신 **타입 검사를 통과하면 정답**이 되도록 만든 테스트를 씁니다. 과제 파일 맨 아래에 다음 두 줄이 있습니다.

```ts
type Equal<X, Y> = (<T>() => T extends X ? 1 : 2) extends (<T>() => T extends Y ? 1 : 2) ? true : false;
type Expect<T extends true> = T;
```

첫 줄의 원리는 [조건부 타입과 infer](/courses/typescript/04-type-system-advanced/03-conditional-infer) 이후에 이해할 수 있으니 지금은 결과만 알면 됩니다. **`Equal<X, Y>` 는 두 타입이 정확히 같으면 `true`, 아니면 `false` 라는 타입이 됩니다.** `Expect<T extends true>` 는 `true` 만 받습니다. 그래서 다음 줄은

```ts
type _t1 = Expect<Equal<OrderStatus, "pending" | "paid" | "shipped">>;
```

`OrderStatus` 가 정확히 그 유니온일 때만 타입 검사를 통과합니다. 아직 `as const` 를 빼먹어 `OrderStatus` 가 `string` 이라면 이런 오류가 납니다.

```text
exercise.ts(40,19): error TS2344: Type 'false' does not satisfy the constraint 'true'.
```

"`Expect` 에 `false` 가 들어왔다"는 뜻입니다. 줄 번호로 어떤 테스트가 실패했는지 찾고, 그 줄의 주석에서 무엇을 기대하는지 읽으면 됩니다. 실습 환경은 타입 검사가 실패하면 실행하지 않으므로, 이 오류가 남아 있는 동안에는 아래의 `assert` 도 돌지 않습니다.

### @ts-expect-error — "여기는 오류가 나야 한다"

반대 방향의 검사도 필요합니다. "읽기 전용이어야 하니 **대입하면 오류가 나야** 한다" 같은 조건입니다. 이때는 줄 위에 `// @ts-expect-error` 주석을 붙입니다.

```ts
// @ts-expect-error  RETRY 는 읽기 전용이어야 합니다
RETRY.maxAttempts = 5;
```

이 주석은 "다음 줄에 타입 오류가 **있을 것**"을 약속합니다. 방향을 헷갈리지 않도록 표로 정리합니다.

| 다음 줄의 상태 | 결과 |
|---|---|
| 타입 오류가 있다 (정답: 읽기 전용이 맞게 선언됨) | 오류가 가려지고 **통과** |
| 타입 오류가 없다 (아직 고치지 않음: 대입이 허용됨) | `error TS2578: Unused '@ts-expect-error' directive.` 로 **실패** |

즉 과제에서 `Unused '@ts-expect-error' directive` 를 보면 "막혀야 할 코드가 아직 허용되고 있다"는 뜻입니다. `@ts-expect-error` 줄을 지우는 것이 아니라, 위쪽 타입 선언을 고쳐서 그 줄이 오류가 되게 만들어야 합니다.

> [!CAUTION]
> 비슷한 `// @ts-ignore` 는 오류가 있든 없든 조용히 넘어갑니다. 테스트가 아닌 일반 코드에서 오류를 감추는 데 쓰면 나중에 진짜 버그가 생겨도 알 수 없게 됩니다. 꼭 오류를 눌러야 한다면 `@ts-expect-error` 를 쓰세요. 원인이 고쳐지는 순간 "이제 필요 없다"고 알려 줍니다.

▶ `examples/03_type_tests.ts` 를 실행해 보세요. 통과하는 타입 테스트들이 들어 있습니다. 주석의 안내대로 한 줄을 바꿔 실행해 보면 TS2344, TS2578 오류가 어떻게 나오는지 직접 볼 수 있습니다.

## 실무에서는

**지역 변수는 추론에, 경계는 애너테이션에.** 함수 안의 `const subtotal = ...` 에 타입을 적는 코드 리뷰 지적은 "불필요"로 끝나지만, 매개변수와 export 하는 함수의 반환 타입이 빠진 것은 고치라는 지적을 받습니다. 많은 팀이 typescript-eslint 규칙(`explicit-module-boundary-types` 등)으로 이것을 강제합니다.

**"타입이 너무 넓다" 오류는 대개 넓히기입니다.** `Type 'string' is not assignable to type '"GET" | "POST"'` 처럼 넓은 타입이 좁은 리터럴 유니온 자리에 못 들어간다는 메시지를 보면, 값이 어디서 넓혀졌는지(객체 프로퍼티? `let`? 함수 반환?) 거슬러 올라가세요. 대부분 변수에 타입을 적거나 `as const` 로 해결됩니다.

**`as const` 는 상수 테이블의 기본값으로.** 권한 목록, 상태 목록, 에러 코드 표, 라우트 표처럼 코드에 박혀 있고 바뀌지 않는 데이터에는 습관적으로 `as const` 를 붙입니다. 리터럴 타입을 얻고 실수로 고치는 것도 막습니다. 반대로 실행 중에 바뀌는 상태 객체에는 붙이지 않습니다.

**`as Type` 과 `as const` 는 다릅니다.** `as const` 는 더 좁고 정확한 타입을 요청하는 안전한 표기이지만, `value as Order` 같은 **타입 단언**은 "내가 컴파일러보다 잘 안다"며 검사를 건너뛰는 위험한 표기입니다. 단언의 위험과 대안은 [any·unknown·never와 단언](/courses/typescript/03-type-system-basics/06-any-unknown-never)에서 다룹니다. 객체가 어떤 타입을 만족하는지 검사하면서도 좁은 추론을 유지하는 `satisfies` 도 그 강의에서 배웁니다.

## 정리

- 추론은 초기값, `return` 문, 배열 요소, 그리고 기대되는 자리(문맥 타입)에서 일어납니다. 콜백 매개변수는 대부분 적지 않아도 됩니다.
- 함수 매개변수는 반드시, 공개 함수의 반환 타입과 빈 배열·나중에 채우는 변수는 직접 적습니다. 부정확한 애너테이션은 추론만 못합니다.
- `const` 변수는 리터럴 타입을 유지하지만, `let`·객체 프로퍼티·함수 반환은 기본 타입으로 넓혀집니다.
- `as const` 는 리터럴을 유지하고 전부 `readonly`(배열은 튜플)로 만듭니다. `(typeof ARR)[number]` 로 값 목록에서 유니온 타입을 끌어냅니다.
- `Expect<Equal<A, B>>` 는 두 타입이 정확히 같아야 통과하고(실패 시 TS2344), `@ts-expect-error` 는 다음 줄이 오류여야 통과합니다(오류가 없으면 TS2578).

실습 과제(`exercise.ts`)에서는 주문 상태 목록과 결제 설정을 `as const` 로 고정하고, 넓혀진 반환 타입을 바로잡고, 상태 전이·합계 함수를 구현합니다. 타입 테스트와 실행 테스트를 모두 통과해야 합니다.

## 다음 강의 예고

지금까지는 객체 타입을 `type Order = { ... }` 로만 적었습니다. 다음 강의 [객체 타입과 구조적 타이핑](/courses/typescript/03-type-system-basics/02-interfaces-structural)에서는 `interface` 와 `type` 의 차이, 선택·읽기 전용 프로퍼티, "이름이 아니라 모양으로 비교한다"는 구조적 타이핑과 그 예외인 초과 프로퍼티 검사를 배웁니다.
