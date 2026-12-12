---
title: "any·unknown·never와 단언"
summary: "타입 시스템의 맨 위와 맨 아래에 있는 특별한 타입 any·unknown·never 의 정확한 의미를 배웁니다. 외부 데이터를 unknown 으로 받아 안전하게 좁히는 법, as·non-null 단언(!)이 위험한 이유와 satisfies 로 대신하는 법, 그리고 코드 속 타입 구멍을 찾아내는 기준을 익힙니다."
duration: 55
level: 초급
tags: [typescript, any, unknown, never, type-assertion, satisfies, non-null]
requiresKey: false
objectives:
  - any 와 unknown 의 차이를 설명하고, 외부에서 들어온 값을 unknown 으로 받아 검사 후 사용할 수 있다
  - never 가 나타나는 자리(던지기만 하는 함수, exhaustive 검사, 불가능한 교차)를 설명할 수 있다
  - as 단언과 non-null 단언(!)이 검사를 생략한다는 점을 알고, 검사 코드로 바꿀 수 있다
  - satisfies 로 타입을 검사하면서 추론된 구체적인 타입을 유지할 수 있다
  - 코드에서 any·as·!·인덱스 접근 같은 타입 구멍을 찾아 위험도를 판단할 수 있다
---

## 왜 필요한가요?

결제 서버에서 다음과 같은 코드가 몇 달 동안 문제없이 돌았다고 합시다.

```ts
const body = JSON.parse(rawBody);           // body: any
const order = body as Order;
chargeCard(order.customer.cardId, order.amount);
```

어느 날 프런트엔드 팀이 `customer` 를 `customerId` 로 바꿔 보냈고, 서버는 `Cannot read properties of undefined (reading 'cardId')` 로 쓰러졌습니다. 이 코드에는 `strict` 모드가 켜져 있었고 타입 오류는 하나도 없었습니다. 어떻게 된 걸까요?

`JSON.parse` 의 반환 타입은 `any` 입니다. `any` 는 "이 값은 타입 검사를 하지 마라"는 뜻이므로, `as Order` 로 아무 타입이나 붙일 수 있었습니다. TypeScript 가 지켜 준다고 믿었던 부분에 사실은 **구멍**이 있었던 것입니다.

TypeScript 의 안전성은 "타입이 맞다면 실행 중에도 그 모양일 것"이라는 약속에 기대고 있습니다. 이 약속을 깨는 도구가 몇 가지 있습니다. `any`, `as`, `!` 가 대표적입니다. 이 강의에서는 이 도구들이 정확히 무엇을 하는지, 그리고 같은 일을 안전하게 하는 `unknown`, 내로잉, `satisfies` 를 배웁니다. 그리고 반대쪽 끝에 있는 `never` 까지 정리해, 타입 시스템의 전체 지도를 완성합니다.

## 핵심 개념 1: 타입의 위계 — 맨 위와 맨 아래

타입을 "가능한 값들의 집합"으로 보면 정리가 쉽습니다. `"paid"` 리터럴 타입은 값 하나짜리 집합이고, `string` 은 모든 문자열의 집합이며, `"paid"` 는 `string` 에 포함됩니다. 그래서 `"paid"` 는 `string` 에 대입할 수 있습니다. 이 포함 관계를 따라 올라가고 내려가면 양 끝에 특별한 타입이 있습니다.

```mermaid
flowchart TB
    U["unknown<br/>(모든 값의 집합 — 맨 위)"] --> S["string"]
    U --> N["number"]
    U --> O["{ id: string }"]
    U --> NL["null / undefined"]
    S --> P["'paid'"]
    N --> L["42"]
    O --> PR["Product"]
    P --> V["never<br/>(빈 집합 — 맨 아래)"]
    L --> V
    PR --> V
    NL --> V
```

- **`unknown`**: 모든 값을 담을 수 있는 맨 위 타입(top type). 무엇이든 `unknown` 에 대입할 수 있지만, `unknown` 은 (확인하기 전에는) 아무 데도 대입할 수 없습니다.
- **`never`**: 값이 하나도 없는 맨 아래 타입(bottom type). `never` 는 모든 타입에 대입할 수 있지만, 어떤 값도 `never` 에 대입할 수 없습니다.
- **`any`**: 위계 밖의 예외입니다. 무엇이든 `any` 에 대입할 수 있고, `any` 도 (`never` 를 빼고) 무엇에든 대입할 수 있습니다. 즉 **검사를 끄는 스위치**입니다.

| | 무엇이든 여기에 대입? | 여기서 다른 타입으로 대입? | 프로퍼티 접근·호출 |
|---|---|---|---|
| `unknown` | 가능 | 불가 (좁힌 뒤에만) | 불가 (좁힌 뒤에만) |
| `any` | 가능 | 가능 | 가능 (결과도 `any`) |
| `never` | 불가 | 가능 | (도달할 수 없는 코드) |

## 핵심 개념 2: any — 검사를 끄는 스위치

`any` 의 진짜 문제는 **번진다**는 점입니다.

```ts
const body: any = JSON.parse(rawBody);
const customer = body.customer;          // any
const cardId = customer.cardId;          // any
const fee = calculateFee(cardId);        // calculateFee 의 매개변수가 number 여도 통과
```

`any` 에서 꺼낸 프로퍼티도 `any`, 그것을 호출한 결과도 `any` 입니다. 한 곳의 `any` 가 그 값을 쓰는 모든 코드에서 타입 검사를 꺼 버립니다. 반환 타입을 적지 않은 함수가 `any` 를 돌려주면, 그 함수를 부르는 파일들까지 번집니다.

`any` 는 직접 쓰지 않아도 들어옵니다. 알아 둘 출처는 다음과 같습니다.

- `JSON.parse(...)` 의 반환값
- `fetch` 응답의 `response.json()` → `Promise<any>`
- 타입 정의가 없는 라이브러리, 타입이 엉성한 오래된 라이브러리
- `strict` 가 꺼진 프로젝트에서 타입을 적지 않은 매개변수(암시적 any)

`strict` 모드의 `noImplicitAny` 는 마지막 경우만 막아 줍니다. 앞의 것들은 명시적인 `any` 라서 오류가 나지 않습니다. 그러니 **`any` 가 들어오는 경계에서 곧바로 `unknown` 으로 바꿔 받는 습관**이 필요합니다.

## 핵심 개념 3: unknown — 안전한 "모름"

`unknown` 은 `any` 처럼 무엇이든 담을 수 있지만, 쓰기 전에 **확인하라고 강제**합니다.

```ts
const body: unknown = JSON.parse(rawBody);
body.customer;            // 오류: 'body' is of type 'unknown'.
```

확인하는 방법은 [유니온과 내로잉](/courses/typescript/03-type-system-basics/03-unions-narrowing)에서 배운 그대로입니다. `typeof`, `in`, `instanceof`, 그리고 사용자 정의 타입 가드입니다.

```ts
type Order = { id: string; amount: number };

function isOrder(value: unknown): value is Order {
  return (
    typeof value === "object" && value !== null &&
    "id" in value && typeof value.id === "string" &&
    "amount" in value && typeof value.amount === "number"
  );
}

const body: unknown = JSON.parse(rawBody);
if (!isOrder(body)) throw new Error("주문 형식이 아닙니다");
body.amount;              // 여기서 body 는 Order
```

번거로워 보이지만, 이 코드는 처음의 결제 서버 장애를 **실행 중에** 정확한 메시지로 잡아냅니다. 실무에서는 이 검사 코드를 손으로 쓰지 않고 zod 같은 스키마 라이브러리로 만듭니다([런타임 검증](/courses/typescript/05-practical-typescript/02-runtime-validation)). 원리는 같습니다. **경계에서 `unknown` 으로 받고, 검사를 통과한 값만 안쪽으로 들인다.**

### catch 의 error 는 unknown

`strict` 모드에서 `catch (error)` 의 `error` 는 `unknown` 입니다(`useUnknownInCatchVariables`). JavaScript 에서는 `throw "문자열"` 이나 `throw 42` 도 가능하므로, 잡힌 것이 `Error` 라는 보장이 없기 때문입니다.

```ts
function toErrorMessage(error: unknown): string {
  if (error instanceof Error) return error.message;
  if (typeof error === "string") return error;
  return "알 수 없는 오류";
}
```

`(error as Error).message` 로 넘어가는 코드를 자주 보지만, `throw` 된 것이 문자열이면 `undefined` 가 나옵니다. 위처럼 좁히는 함수를 하나 두고 재사용하세요. 에러 클래스와 `cause` 는 [모듈과 에러](/courses/typescript/02-javascript-core/06-modules-errors)에서 다뤘습니다.

▶ 오른쪽 IDE의 `examples/01_any_vs_unknown.ts` 를 실행해 보세요. 같은 JSON 을 `any` 로 받을 때와 `unknown` 으로 받아 검사할 때, 형식이 바뀐 데이터가 들어오면 각각 어디서 어떻게 실패하는지 비교합니다.

## 핵심 개념 4: never — 일어날 수 없는 것

`never` 는 직접 쓸 일은 적지만 여러 자리에서 저절로 나타납니다.

**1) 정상적으로 끝나지 않는 함수의 반환 타입.** 항상 예외를 던지거나 무한히 도는 함수입니다.

```ts
function fail(message: string): never {
  throw new Error(message);
}

function findCustomer(id: string): Customer {
  const found = customers.find((c) => c.id === id);
  if (!found) fail(`고객 ${id} 없음`);   // 반환 타입이 never 라서 이 뒤에서 found 는 Customer
  return found;
}
```

주의할 점이 있습니다. **함수 선언문은 던지기만 해도 반환 타입이 `void` 로 추론됩니다.** 화살표 함수 표현식은 `never` 로 추론되지만, 선언문은 그렇지 않습니다. 그리고 `void` 로 추론된 `fail` 을 호출해도 그 뒤의 코드가 "도달 불가"로 처리되지 않아 `found` 가 좁혀지지 않습니다. 던지기만 하는 함수에는 `: never` 를 직접 적으세요.

**2) 내로잉으로 모든 경우를 제거한 뒤.** [판별 유니온](/courses/typescript/03-type-system-basics/04-discriminated-unions)의 exhaustive 검사가 이것을 이용했습니다. 유니온에서 경우를 하나씩 지우고 남은 것이 `never` 입니다.

**3) 불가능한 조합.** `string & number` 처럼 동시에 만족할 수 없는 교차 타입은 `never` 가 됩니다. 타입을 조합하다가 예상치 못하게 `never` 가 나왔다면 어딘가에서 서로 모순되는 조건을 걸었다는 신호입니다. 다음 모듈에서 유니온에서 멤버를 지울 때 `never` 를 적극적으로 쓰게 됩니다.

## 핵심 개념 5: 단언 — as 와 !

**타입 단언(type assertion)** `값 as 타입` 은 "내가 컴파일러보다 이 값의 타입을 더 잘 안다"는 주장입니다. 이름과 달리 **실행 중에 아무것도 검사하거나 변환하지 않습니다.** 타입이 지워지면 `as Order` 는 흔적도 없이 사라집니다.

```ts
const input = document.querySelector("#amount") as HTMLInputElement;   // 흔하고 대체로 정당한 사용
const order = JSON.parse(raw) as Order;                                 // 검사 없이 믿기 — 위험
```

`as` 에는 최소한의 안전장치가 있습니다. 두 타입이 전혀 겹치지 않으면 거부합니다.

```ts
const n = "42" as number;
// 오류: Conversion of type 'string' to type 'number' may be a mistake ... convert the expression to 'unknown' first.
```

메시지가 알려 주는 `"42" as unknown as number` 는 이 안전장치까지 끄는 방법입니다. 코드에서 `as unknown as` 를 보면 "여기서 타입 시스템을 완전히 속였다"고 읽으면 됩니다.

**non-null 단언(`!`)** 은 `null`·`undefined` 가 아니라고 주장하는 축약입니다.

```ts
const customer = customers.find((c) => c.id === id)!;   // 못 찾으면? 실행 중에 undefined
customer.name;                                          // TypeError: Cannot read properties of undefined
```

`find` 가 `Customer | undefined` 를 돌려주는 것은 "못 찾을 수 있다"는 정보입니다. `!` 는 그 정보를 버립니다. 대신 없을 때를 직접 처리하는 코드를 씁니다(`null`·`undefined` 다루기는 [값과 변수](/courses/typescript/01-getting-started/02-values-variables) 참고).

```ts
const customer = customers.find((c) => c.id === id);
if (!customer) throw new Error(`고객 ${id} 를 찾을 수 없습니다`);
customer.name;   // Customer 로 좁혀짐. 못 찾으면 원인이 분명한 오류
```

| 단언 | 정당한 경우 | 대신 쓸 것 |
|---|---|---|
| `x as T` | DOM 요소 종류처럼 컴파일러가 알 수 없지만 코드 구조상 확실할 때 | 타입 가드, 스키마 검증, 반환 타입 명시 |
| `x!` | 바로 앞 줄에서 확인했지만 컴파일러가 따라오지 못할 때 | `if (!x) throw ...`, `??` 기본값 |
| `as unknown as T` | 테스트용 가짜 객체 정도 | 거의 없음 |

▶ `examples/02_assertions.ts` 를 실행해 보세요. `as` 와 `!` 가 실행 중에 아무것도 막지 못하는 모습과, 같은 코드를 검사 코드로 바꿨을 때 오류 메시지가 어떻게 좋아지는지 확인합니다.

## 핵심 개념 6: satisfies — 검사는 하되 넓히지 않기

설정 객체를 만들 때 흔히 이런 고민을 합니다.

```ts
type Route = { path: string; auth: boolean };

const routes: Record<string, Route> = {
  home:   { path: "/",       auth: false },
  orders: { path: "/orders", auth: true },
};
routes.ordres.path;   // 오타인데 오류 없음! 키가 string 이라 어떤 키든 허용
```

타입을 적으면(애너테이션) 값이 `Route` 모양인지는 검사되지만, 변수의 타입이 `Record<string, Route>` 로 **넓어져서** 어떤 키가 있었는지 정보를 잃습니다. 타입을 안 적으면 키 정보는 남지만 `auth: "yes"` 같은 실수를 못 잡습니다.

**`satisfies`** 연산자는 둘을 모두 얻습니다. "이 값이 이 타입을 만족하는지 검사하라. 하지만 변수의 타입은 값에서 추론한 그대로 두라."

```ts
const routes = {
  home:   { path: "/",       auth: false },
  orders: { path: "/orders", auth: true },
} satisfies Record<string, Route>;

routes.ordres;          // 오류: Property 'ordres' does not exist. 키 정보가 살아 있음
// auth: "yes" 였다면  → 오류: Type 'string' is not assignable to type 'boolean'.
```

또 다른 예는 값의 타입이 유니온인 경우입니다.

```ts
const limits = { maxItems: 50, currency: "KRW" } satisfies Record<string, string | number>;
limits.maxItems.toFixed();   // OK: maxItems 는 number 로 유지 (애너테이션이었다면 string | number)
```

세 방식을 정리하면 다음과 같습니다.

| 문법 | 값을 검사하는가 | 변수의 타입 |
|---|---|---|
| `const x: T = 값` | 예 | `T` (넓어짐) |
| `const x = 값 satisfies T` | 예 | 값에서 추론한 구체적인 타입 |
| `const x = 값 as T` | 아니오 (겹치기만 하면 통과) | `T` |

▶ `examples/03_satisfies.ts` 를 실행해 보세요. 같은 라우트 설정을 애너테이션·`satisfies`·`as` 로 각각 선언하고, 오타와 잘못된 값을 어느 방식이 잡는지 비교합니다.

## 실무에서는

**타입 구멍을 찾는 눈.** 코드 리뷰에서 다음이 보이면 멈춰서 확인합니다. 위험한 순서대로입니다.

- [ ] `as unknown as`, `@ts-ignore` — 타입 시스템을 완전히 껐습니다. `@ts-ignore` 대신 `@ts-expect-error` 를 쓰면 나중에 오류가 사라졌을 때 알려 줍니다.
- [ ] `any` (명시적이든 `JSON.parse`·`response.json()` 에서 왔든) — 경계에서 `unknown` 으로 바꾸고 검증했는가?
- [ ] 외부 데이터에 붙은 `as SomeType` — 검사 없이 믿고 있지 않은가?
- [ ] `!` — 정말로 `null` 이 불가능한가? 불가능하다면 왜 타입은 가능하다고 말하는가?
- [ ] `items[i]` 인덱스 접근 — 기본 설정에서 `Order[]` 의 `orders[10]` 은 `Order` 로 취급되지만 실제로는 `undefined` 일 수 있습니다. `noUncheckedIndexedAccess` 옵션을 켜면 `Order | undefined` 가 됩니다([tsconfig와 strict](/courses/typescript/05-practical-typescript/01-tsconfig)).

**린트로 강제합니다.** typescript-eslint 의 `no-explicit-any`, `no-unsafe-assignment`, `no-unsafe-member-access`, `no-non-null-assertion` 같은 규칙이 이 체크리스트를 자동화합니다([린트와 포맷](/courses/typescript/08-tooling-architecture/03-lint-format)).

**`any` 가 필요한 드문 경우.** 오래된 JavaScript 코드를 점진적으로 옮길 때, 타입 정의가 정말로 표현할 수 없는 동적인 코드일 때는 `any` 가 현실적인 선택입니다. 그때도 범위를 좁게 두세요. 함수 내부에서만 쓰고, 경계(반환 타입)에서는 정확한 타입을 적어 `any` 가 밖으로 새지 않게 합니다.

**테스트 코드의 단언은 비교적 괜찮습니다.** 테스트용 가짜 객체를 만들 때 `as unknown as Request` 처럼 필요한 부분만 채우는 것은 흔한 관행입니다. 제품 코드와 기준을 다르게 둬도 됩니다.

## 정리

- `unknown` 은 맨 위 타입입니다. 무엇이든 담지만, 좁힌 뒤에만 쓸 수 있습니다. 외부 데이터와 `catch` 의 `error` 는 `unknown` 으로 다룹니다.
- `any` 는 검사를 끄는 스위치이고, 프로퍼티·호출 결과로 번집니다. `JSON.parse`·`response.json()` 처럼 몰래 들어오는 출처를 기억합니다.
- `never` 는 빈 집합입니다. 던지기만 하는 함수(선언문에는 `: never` 를 직접 적기), exhaustive 검사, 모순된 교차에서 나타납니다.
- `as` 와 `!` 는 검사가 아니라 주장입니다. 실행 중에는 아무것도 막지 못하므로 타입 가드와 `if (!x) throw` 로 대신합니다.
- `satisfies` 는 값이 타입을 만족하는지 검사하면서 추론된 구체적인 타입을 유지합니다.

실습 과제(`exercise.ts`)에서는 `as` 와 `!` 로 가득한 주문 처리 코드를 고칩니다. `unknown` 을 검증하는 `parseOrder`, `!` 대신 명확한 오류를 던지는 `findCustomer`, `never` 를 돌려주는 `fail`, `unknown` 오류를 메시지로 바꾸는 `toErrorMessage`, 그리고 `satisfies` 로 선언한 설정 객체입니다.

## 다음 강의 예고

이것으로 타입 시스템의 기초를 마쳤습니다. 다음 모듈에서는 타입을 **계산**합니다. 첫 강의 [keyof·typeof·인덱스 접근 타입](/courses/typescript/04-type-system-advanced/01-keyof-typeof-indexed)에서는 이미 있는 값과 타입에서 새 타입을 끌어내는 방법, 이번 모듈에서 잠깐 만난 `keyof T` 와 `T[K]` 의 정체를 배웁니다.
