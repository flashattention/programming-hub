---
title: "라이브러리 API 설계"
summary: "외부에 공개하는 TypeScript 라이브러리의 API 표면을 설계합니다. exports 맵과 선언 파일, 브랜드 타입·판별 유니온으로 계약을 표현하는 법, breaking change를 분류해 semver를 정하는 법, 타입 테스트와 문서화 전략을 다룹니다."
duration: 60
level: 고급
tags: [typescript, library, api-design, semver, exports, declaration-files]
requiresKey: false
objectives:
  - "공개 API 표면을 최소화하고 내부 구현과 분리하는 기준을 설명할 수 있다"
  - "exports 맵과 선언 파일로 소비자의 모듈 해석과 타입 해석을 모두 만족시킬 수 있다"
  - "브랜드 타입·판별 유니온·readonly로 잘못된 사용을 타입 수준에서 막을 수 있다"
  - "API 변경을 breaking·non-breaking으로 분류하고 semver 버전을 계산할 수 있다"
  - "타입 테스트와 deprecation 정책으로 공개 계약을 유지보수할 수 있다"
---

## 왜 필요한가요?

라이브러리의 공개 API는 한 번 배포하면 쉽게 바꿀 수 없습니다. 소비자의 코드가 그 위에 쌓이기 때문입니다. 함수 이름을 바꾸거나 매개변수를 추가하면, 겉보기에는 작은 변경이 수백 개 프로젝트의 빌드를 깨뜨릴 수 있습니다.

특히 TypeScript 라이브러리에서는 **타입도 API**입니다. 런타임 동작이 같아도 타입 시그니처가 바뀌면 소비자의 컴파일이 실패합니다. 다음은 모두 breaking change 후보입니다.

- 필수 필드를 추가한 인터페이스
- 함수 매개변수의 타입을 좁힌 변경
- 반환 타입을 넓힌 변경
- 제네릭 제약을 강화한 변경
- `readonly` 를 제거하거나 추가한 변경

이번 강의에서는 "무엇을 공개할 것인가"부터 "어떻게 버전을 올릴 것인가"까지, 라이브러리를 하나의 **계약**으로 설계하는 방법을 다룹니다.

## 핵심 개념 1: 공개 API 표면

좋은 라이브러리는 공개 API가 작고 명확합니다. 공개 표면(public surface)이 커질수록 유지보수 비용과 breaking change 위험이 커집니다. 내부 구현은 자유롭게 바꿀 수 있어야 합니다.

```ts
// src/index.ts — 공개 API만 내보낸다
export { createOrder, cancelOrder } from "./orders.js";
export type { Order, OrderStatus, CreateOrderInput } from "./orders.js";
export { parseAmount } from "./money.js";
export type { Currency } from "./money.js";
```

```ts
// src/internal/repository.ts — 공개하지 않는다
export class OrderRepository {
  // 구현 세부 사항
}
```

공개 API를 설계할 때 던지는 질문은 다음과 같습니다.

| 질문 | 공개 | 비공개 |
|---|---|---|
| 소비자가 직접 호출해야 하는가? | 함수·클래스 | 내부 헬퍼 |
| 소비자가 타입을 참조해야 하는가? | 입력·출력 타입 | 내부 구현 타입 |
| 구현이 바뀌면 소비자 코드가 깨지는가? | 최소화 | 자유롭게 변경 |
| 문서에 설명할 가치가 있는가? | 예 | 아니요 |

배럴 파일(`index.ts`)에서 `export *` 를 쓰면 내부 모듈의 모든 export가 공개될 수 있습니다. 편리하지만 API 표면이 통제 불가능하게 커집니다. `export *` 대신 명시적인 이름을 나열하세요.

> [!TIP]
> "공개 API는 문서에 적힌 것"이 아니라 "소비자가 import할 수 있는 것"입니다. `dist` 에 파일이 있고 `exports` 맵이 열려 있으면, 문서에 없어도 소비자는 사용할 수 있습니다. 의도하지 않은 경로는 `exports` 로 닫아야 합니다.

## 핵심 개념 2: exports 맵과 패키지 경계

`package.json` 의 `exports` 는 패키지의 **공개 경계**를 정의합니다. 여기에 없는 하위 경로는 import할 수 없습니다.

```json
{
  "name": "@shop/orders",
  "type": "module",
  "exports": {
    ".": {
      "types": "./dist/index.d.ts",
      "import": "./dist/index.mjs",
      "require": "./dist/index.cjs",
      "default": "./dist/index.js"
    },
    "./schema": {
      "types": "./dist/schema.d.ts",
      "import": "./dist/schema.mjs"
    },
    "./package.json": "./package.json"
  },
  "files": ["dist"],
  "sideEffects": false
}
```

설계 원칙은 다음과 같습니다.

1. **타입을 가장 먼저** 둡니다. TypeScript가 `import` 보다 `types` 를 먼저 선택하게 합니다.
2. **공개할 하위 경로만** 연다. `./internal/*` 같은 경로는 열지 않습니다.
3. **`package.json` 은 필요할 때만** 공개합니다. 도구가 패키지 메타데이터를 읽어야 하는 경우가 있습니다.
4. **`files` 로 배포 범위**를 제한합니다. `src`, 테스트, 설정 파일을 포함하지 않습니다.

`exports` 를 도입하면 기존의 깊은 import(`@shop/orders/dist/internal.js`)가 막힙니다. 이는 의도된 변화지만 소비자에게는 breaking change입니다. 메이저 버전에서 도입하고, 마이그레이션 가이드를 제공하세요.

예전에는 `typesVersions` 로 TypeScript 버전별 선언 파일을 분기했습니다. 지금은 `exports` 의 `types` 조건이 우선이지만, 아주 오래된 TypeScript나 특수한 해석기를 지원해야 한다면 `typesVersions` 를 함께 둘 수 있습니다. 두 설정이 서로 다른 파일을 가리키면 "에디터와 CI의 타입이 다르다"는 문제가 생기므로, 실제 해석 결과를 도구로 확인해야 합니다.

```mermaid
flowchart TD
    A["소비자 import"] --> B{"exports 맵에 있는가?"}
    B -->|예| C["조건 해석"]
    B -->|아니요| D["ERR_PACKAGE_PATH_NOT_EXPORTED"]
    C --> E{"types 조건"}
    E -->|예| F["dist/*.d.ts"]
    C --> G{"import / require"}
    G --> H["ESM 또는 CJS 번들"]
```

선언 파일은 `types` 조건과 `types` 필드가 같은 파일을 가리키도록 맞춥니다. `tsc --emitDeclarationOnly` 로 생성하거나, `isolatedDeclarations` 를 켜서 선언 출력을 빠르게 만들 수 있습니다. 선언 파일이 없으면 소비자는 `any` 로 추론하거나 패키지를 찾지 못합니다.

## 핵심 개념 3: 타입으로 계약 표현하기

공개 API의 타입은 **소비자가 지켜야 할 규칙**을 표현합니다. 주석으로 "이 ID는 주문 ID입니다"라고 쓰는 대신 타입으로 강제할 수 있습니다.

### 브랜드 타입

```ts
type Brand<T, Name extends string> = T & { readonly __brand: Name };
export type UserId = Brand<string, "UserId">;
export type OrderId = Brand<string, "OrderId">;

export function asUserId(value: string): UserId {
  if (!value.startsWith("user_")) throw new Error("잘못된 userId");
  return value as UserId;
}
```

`UserId` 와 `OrderId` 는 둘 다 `string` 이지만 서로 대입할 수 없습니다. ID 혼용 버그를 컴파일 단계에서 막습니다. 브랜드 타입은 런타임에 존재하지 않으므로, 생성 함수에서 실제 검증을 해야 합니다.

### 판별 유니온

```ts
export type Payment =
  | { kind: "card"; last4: string }
  | { kind: "transfer"; bank: string };

export function describePayment(payment: Payment): string {
  switch (payment.kind) {
    case "card":
      return `카드 ****${payment.last4}`;
    case "transfer":
      return `계좌 이체 ${payment.bank}`;
    default: {
      const exhaustive: never = payment;
      return exhaustive;
    }
  }
}
```

`never` 검사는 새 상태를 추가했을 때 처리 누락을 컴파일 오류로 만듭니다. 공개 타입에 상태를 추가하는 것은 소비자의 `switch` 를 깨뜨릴 수 있으므로 breaking change로 취급해야 합니다.

### readonly와 불변성

```ts
export type Order = {
  readonly id: OrderId;
  readonly amount: number;
  readonly status: "paid" | "shipped" | "cancelled";
};

export function createOrder(input: CreateOrderInput): Order {
  return Object.freeze({ ... });
}
```

`readonly` 는 컴파일 시점의 약속이고, `Object.freeze` 는 런타임의 방어입니다. 라이브러리가 반환한 객체를 소비자가 수정해 내부 상태를 바꾸는 사고를 막습니다. 다만 깊은 객체는 얕은 freeze만으로 부족하므로, 중첩 구조를 불변으로 설계하거나 복사본을 반환합니다.

### 과한 타입은 피하기

타입으로 모든 것을 표현할 수 있다고 해서 표현해야 하는 것은 아닙니다. 지나치게 복잡한 조건부 타입은 오류 메시지를 읽기 어렵게 하고, 컴파일 시간을 늘립니다. 소비자가 타입을 이해하고 사용할 수 있어야 합니다. "틀린 사용을 막는 최소한의 타입"을 목표로 하세요.

## 핵심 개념 4: 버전 관리와 breaking change

semver는 `MAJOR.MINOR.PATCH` 입니다. 라이브러리 API에서는 다음과 같이 판단합니다.

| 변경 | 분류 | 버전 |
|---|---|---|
| 공개 export 제거 | breaking | major |
| 필수 매개변수 추가 | breaking | major |
| 선택 매개변수 추가 | non-breaking | minor |
| 새 export 추가 | non-breaking | minor |
| 반환 타입 변경 | 대개 breaking | major |
| 타입만 변경(소비자 컴파일 영향) | 영향에 따라 | major/minor |
| 문서·내부 구현 변경 | non-breaking | patch |

```mermaid
flowchart TD
    A["API 변경"] --> B{"공개 export 제거?"}
    B -->|예| M["major"]
    B -->|아니요| C{"시그니처 변경?"}
    C -->|예| M
    C -->|아니요| D{"새 export 추가?"}
    D -->|예| N["minor"]
    D -->|아니요| P["patch"]
    M --> Z{"현재 major = 0?"}
    Z -->|예| Q["0.x 에서는 minor 증가"]
    Z -->|아니요| R["major 증가"]
```

0.x 버전은 "아직 안정적이지 않다"는 신호입니다. 많은 라이브러리가 0.x에서 breaking change를 마이너로 올립니다. 1.0.0은 공개 API를 안정화하겠다는 약속이므로, 그 전에 표면을 충분히 다듬으세요.

버전 결정은 CHANGELOG와 함께 자동화하는 편이 좋습니다. Changesets 같은 도구는 변경 파일에 `major`·`minor`·`patch` 를 기록하게 하고, 릴리스 PR에서 버전과 CHANGELOG를 생성합니다. 사람이 릴리스마다 버전을 기억하지 않아도 되고, 리뷰어가 변경의 성격을 미리 볼 수 있습니다. 모노레포에서 독립 버전을 쓴다면 패키지별 변경 기록이 특히 중요합니다.

### deprecation

바로 제거하지 않고 예고하는 방법도 있습니다.

```ts
/**
 * @deprecated formatPrice 대신 formatCurrency 를 사용하세요.
 * @see formatCurrency
 */
export function formatPrice(amount: number): string {
  return formatCurrency(amount, "KRW");
}
```

`@deprecated` 는 에디터에서 취소선으로 표시됩니다. 다음 메이저까지 유지하고, 문서와 CHANGELOG에 제거 일정을 적습니다. deprecated API도 테스트 대상입니다. 내부 구현이 바뀌어 조용히 깨지지 않도록 하세요.

### 변경 감지

API 변경은 사람이 놓치기 쉽습니다. API Extractor나 자체 스크립트로 공개 표면을 추출하고, 이전 릴리스와 비교해 리포트를 만듭니다. 변경이 breaking이면 major가 아니면 CI를 실패시키는 규칙도 가능합니다.

▶ `examples/02_api_surface.ts` 에서 축소 파서로 API 표면을 추출하고, 제거·시그니처 변경·추가를 분류해 다음 버전을 계산합니다.

## 핵심 개념 5: 문서화와 타입 테스트

문서와 타입은 서로를 보완합니다. README에는 "왜 이 라이브러리를 쓰는가"와 빠른 시작을, JSDoc에는 "이 함수가 무엇을 보장하는가"를 적습니다.

```ts
/**
 * 주문을 생성합니다.
 *
 * @param input - 고객 ID와 0보다 큰 정수 금액
 * @returns 동결된 주문 객체
 * @throws amount 가 0 이하이거나 정수가 아닐 때
 */
export function createOrder(input: CreateOrderInput): Order {
  // ...
}
```

JSDoc의 `@throws` 는 타입 시스템이 표현하지 못하는 계약입니다. 소비자가 오류 처리를 계획할 수 있게 합니다. 다만 실제로 던지는 오류와 문서가 어긋나지 않도록 테스트하세요.

### 타입 테스트

타입은 리팩터링으로 조용히 바뀔 수 있습니다. 타입 테스트는 공개 시그니처를 고정합니다.

```ts
type Equal<X, Y> = (<T>() => T extends X ? 1 : 2) extends <T>() => T extends Y ? 1 : 2 ? true : false;
type Expect<T extends true> = T;

type _t1 = Expect<Equal<ReturnType<typeof createOrder>, Order>>;
type _t2 = Expect<Equal<Parameters<typeof createOrder>[0], CreateOrderInput>>;

// @ts-expect-error 일반 string 은 UserId 가 아닙니다
const id: UserId = "user_1";
```

`@ts-expect-error` 는 "이 코드는 반드시 오류여야 한다"는 테스트입니다. 오류가 사라지면 `tsc` 가 unused directive로 실패합니다. `tsd` 나 `expect-type` 같은 도구를 쓰면 더 읽기 쉬운 타입 테스트를 작성할 수 있습니다.

▶ `examples/03_type_tests.ts` 에서 브랜드 타입, 판별 유니온, `Equal`/`Expect`, `@ts-expect-error` 를 함께 실행해 보세요.

### 패키지 해석 테스트

타입 테스트와 별도로, 실제 소비자 환경에서 패키지가 해석되는지 확인해야 합니다. `arethetypeswrong` 같은 도구는 ESM/CJS 조건별로 타입이 올바르게 잡히는지 검사합니다. `npm pack` 으로 만든 tarball을 설치해 보는 통합 테스트도 유용합니다.

## 실무에서는

**1.0 전에 표면을 줄이세요.** 공개 API가 많을수록 약속이 많아집니다. 내부 모듈은 `exports` 로 닫고, 정말 필요한 것만 노출합니다. "나중에 공개하자"는 쉽지만, "나중에 비공개로 하자"는 breaking change입니다.

**타입 변경도 리뷰 대상입니다.** 런타임 테스트만 통과했다고 끝내지 말고, `.d.ts` diff를 확인합니다. CI에서 API 리포트를 아티팩트로 남기면 리뷰어가 변경을 놓치지 않습니다.

**exports 맵은 처음부터.** 나중에 도입하면 깊은 import를 쓰던 소비자가 깨집니다. 새 라이브러리라면 처음부터 `exports` 를 쓰고, 하위 경로는 명시적으로 설계합니다.

**dual package는 신중하게.** ESM과 CJS를 동시에 제공하면 편리하지만, 이중 패키지 위험과 빌드 복잡성이 생깁니다. 소비자층이 CJS에 크게 의존하지 않는다면 ESM 우선으로 시작하고, 필요할 때 CJS를 추가합니다.

**deprecation에는 일정을.** "언젠가 제거"는 영원히 남습니다. 다음 메이저 버전, 최소 유지 기간, 대체 API를 문서에 적고, 릴리스 노트에 링크합니다.

**문서 예제를 테스트하세요.** README의 코드가 실제 API와 맞지 않으면 소비자는 첫인상에서 실패합니다. 문서의 코드 블록을 추출해 컴파일하는 스크립트를 두면 좋습니다.

## 정리

- 공개 API 표면은 작고 명시적이어야 하며, 내부 구현은 `exports` 로 닫습니다.
- `exports` 맵은 타입·ESM·CJS 조건을 정의하고, `files` 로 배포 범위를 제한합니다.
- 브랜드 타입·판별 유니온·readonly로 잘못된 사용을 타입 수준에서 막습니다.
- 타입 변경도 breaking change가 될 수 있으므로 semver 판단에 포함합니다.
- `@deprecated` 와 제거 일정으로 소비자에게 예고합니다.
- `Equal`/`Expect`·`@ts-expect-error`·패키지 해석 도구로 공개 계약을 테스트합니다.

실습(`exercise.ts`)에서는 두 API 표면을 비교해 제거·추가·변경을 분류하고, breaking 여부에 따라 다음 semver 버전을 계산합니다. 0.x 규칙과 종류 변경까지 채점합니다.

## 다음 강의 예고

이제 도구와 API 설계를 마쳤습니다. 다음 모듈 [캡스톤과 최신 트렌드](/courses/typescript/09-capstone-trends/01-capstone-typesafe-api)에서는 지금까지 배운 타입 시스템을 실제 서비스로 연결합니다. zod 스키마에서 시작해 Hono 서버와 타입 추론 클라이언트를 만들고, 마지막에는 MCP 서버와 2026년 TypeScript 생태계의 변화를 다룹니다.

## 더 읽을거리

- [Node.js — Packages and exports](https://nodejs.org/api/packages.html)
- [TypeScript — Publishing declaration files](https://www.typescriptlang.org/docs/handbook/declaration-files/publishing.html)
- [TypeScript — isolatedDeclarations](https://www.typescriptlang.org/tsconfig/#isolatedDeclarations)
- [API Extractor](https://api-extractor.com/)
- [Are the types wrong?](https://arethetypeswrong.github.io/)
