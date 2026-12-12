---
title: "tsconfig와 strict"
summary: "TypeScript 프로젝트의 동작을 결정하는 tsconfig 옵션을 실무 관점에서 정리합니다. strict 계열이 각각 무엇을 막는지, module·moduleResolution 이 Node와 번들러에서 어떻게 다른지, isolatedModules·erasableSyntaxOnly 가 타입 지우기 실행과 어떤 관계인지, 프로젝트 레퍼런스로 빌드를 나누는 법을 다룹니다."
duration: 60
level: 중급
tags: [typescript, tsconfig, strict, module-resolution, project-references]
requiresKey: false
objectives:
  - "strict 와 그 하위 옵션(noImplicitAny·strictNullChecks·useUnknownInCatchVariables 등)이 각각 어떤 코드를 막는지 설명할 수 있다"
  - "noUncheckedIndexedAccess·exactOptionalPropertyTypes 가 strict 에 포함되지 않는 이유와 도입 시 비용을 판단할 수 있다"
  - "module·moduleResolution 을 Node ESM과 번들러 환경에 맞게 선택하고 verbatimModuleSyntax 와 함께 사용할 수 있다"
  - "isolatedModules·erasableSyntaxOnly 가 타입 지우기 실행과 어떤 제약을 만드는지 설명할 수 있다"
  - "composite·references·tsc -b 로 프로젝트 레퍼런스를 구성하고, 팀 표준 tsconfig 를 감사하는 함수를 작성할 수 있다"
---

## 왜 필요한가요?

TypeScript 코드가 컴파일되는 방식은 `tsconfig.json` 이 결정합니다. 같은 코드라도 `strict` 가 꺼져 있으면 `null` 검사를 통과하고, `moduleResolution` 이 맞지 않으면 패키지 타입을 찾지 못하며, `isolatedModules` 가 켜져 있으면 타입 재내보내기에서 오류가 납니다.

```json
{
  "compilerOptions": {
    "strict": true,
    "module": "preserve",
    "moduleResolution": "bundler",
    "noEmit": true
  }
}
```

이 네 줄은 현대적인 번들러 기반 프로젝트의 출발점입니다. 하지만 `strict` 가 정확히 무엇을 포함하는지, `noUncheckedIndexedAccess` 를 켜면 왜 코드 곳곳에 가드가 필요한지, `moduleResolution: "node16"` 과 `"bundler"` 가 어떤 차이를 만드는지는 설명하기 어렵습니다. 설정을 복사해 쓰면 동작은 하지만, 문제가 생겼을 때 원인을 찾기 어렵습니다.

이번 강의는 옵션 목록을 외우는 대신 **각 옵션이 막는 버그와 만드는 비용**을 기준으로 정리합니다. 마지막에는 팀 표준 설정을 감사하는 함수를 직접 만들어, 설정이 코드와 빌드에 미치는 영향을 코드로 확인합니다.

## 핵심 개념 1: strict 계열

`strict: true` 는 여러 옵션을 한 번에 켜는 우산입니다. 대표적으로 다음이 포함됩니다.

| 옵션 | 막는 것 | 예 |
|---|---|---|
| `strictNullChecks` | `null`·`undefined`를 다른 타입에 섞는 것 | `string` 에 `null` 대입 |
| `noImplicitAny` | 타입을 추론할 수 없는데 암묵적으로 `any` 가 되는 것 | 매개변수 타입 생략 |
| `strictFunctionTypes` | 함수 매개변수의 안전하지 않은 반공변 대입 | `(Dog)=>void` 를 `(Animal)=>void` 에 |
| `strictPropertyInitialization` | 생성자에서 초기화하지 않은 클래스 필드 | `class A { x: number }` |
| `useUnknownInCatchVariables` | `catch (e)` 를 `any` 로 쓰는 것 | `e.message` 바로 접근 |
| `noImplicitThis` | `this` 가 암묵적으로 `any` 가 되는 것 | 일반 함수의 `this` |
| `alwaysStrict` | 엄격 모드 코드 생성 | `"use strict"` 누락 |

`strict` 는 **버그를 줄이는 기본값**입니다. 새 프로젝트라면 반드시 켜고, 기존 프로젝트라면 파일 단위로 점진적으로 켜는 편이 좋습니다. `// @ts-strict-ignore` 같은 도구를 쓰는 팀도 있지만, 먼저 `strictNullChecks` 와 `noImplicitAny` 부터 켜는 것이 효과가 큽니다.

### strict 에 포함되지 않는 옵션

많은 사람이 놓치는 점은 `noUncheckedIndexedAccess` 와 `exactOptionalPropertyTypes` 가 `strict` 에 **포함되지 않는다**는 것입니다.

```ts
const counts: Record<string, number> = { paid: 2 };
const value = counts["missing"];   // 기본 설정에서는 number (실제로는 undefined)
value.toFixed();                   // 런타임 TypeError
```

`noUncheckedIndexedAccess` 를 켜면 인덱스 접근 결과에 `undefined` 가 붙어 이 버그를 막습니다. 대신 배열·객체 인덱싱마다 확인이 필요해 코드가 길어집니다.

```ts
const first = orders[0];
if (first) {
  console.log(first.amount);
}
```

`exactOptionalPropertyTypes` 는 선택적 프로퍼티에 `undefined` 를 명시적으로 넣는 것을 막습니다.

```ts
type Config = { retries?: number };
const a: Config = {};                    // OK
const b: Config = { retries: undefined }; // exactOptionalPropertyTypes 에서 오류
```

이 두 옵션은 코드 스타일과 기존 코드베이스에 큰 영향을 주므로, `strict` 와 별도로 도입 여부를 결정합니다. 새 프로젝트라면 켜는 것을 권장하고, 레거시 프로젝트라면 마이그레이션 비용을 측정한 뒤 결정하세요.

```mermaid
flowchart TD
    A["strict: true"] --> B["strictNullChecks"]
    A --> C["noImplicitAny"]
    A --> D["strictFunctionTypes"]
    A --> E["strictPropertyInitialization"]
    A --> F["useUnknownInCatchVariables"]
    G["별도 옵션"] --> H["noUncheckedIndexedAccess"]
    G --> I["exactOptionalPropertyTypes"]
    G --> J["noImplicitOverride"]
```

### strict 와 단언

`strict` 를 켜도 `as` 단언 앞에서는 검사가 무력해집니다.

```ts
const order = JSON.parse(body) as Order;
order.amount.toFixed();   // body 에 amount 가 없으면 런타임 오류
```

`as` 는 컴파일러에게 "내가 책임진다"고 말하는 것입니다. 외부 데이터에는 단언 대신 검증을 붙여야 합니다. 이 주제는 [런타임 검증](/courses/typescript/05-practical-typescript/02-runtime-validation)에서 다룹니다.

## 핵심 개념 2: module과 moduleResolution

`module` 은 출력 모듈 형식을, `moduleResolution` 은 `import` 경로를 해석하는 규칙을 정합니다. 둘은 함께 봐야 합니다.

| 환경 | module | moduleResolution | 비고 |
|---|---|---|---|
| 번들러(Vite·Next.js 등) | `preserve` 또는 `ESNext` | `bundler` | 확장자 생략, exports 해석 |
| Node ESM | `nodenext` | `nodenext` | 확장자·exports 엄격 |
| Node CommonJS | `commonjs` | `node10` | 레거시 |
| 라이브러리 배포 | `ESNext` + `commonjs` 빌드 | `bundler`/`node16` | 듀얼 패키지 |

`bundler` 는 번들러가 해석하는 방식을 따르므로 확장자 없는 import 와 `exports` 필드를 유연하게 처리합니다. `node16`/`nodenext` 는 Node 의 ESM 규칙을 따르므로 상대 경로에 확장자가 필요하고, `package.json` 의 `exports` 조건을 엄격히 적용합니다.

```ts
// bundler: 동작할 수 있음
import { parseOrder } from "./orders";

// nodenext ESM: 확장자 필요
import { parseOrder } from "./orders.js";
```

`verbatimModuleSyntax` 를 켜면 값 import 와 타입 import 를 명확히 구분해야 합니다.

```ts
import type { Order } from "./types.js";
import { createOrder } from "./orders.js";
```

타입만 가져오는데 `import { Order }` 를 쓰면 런타임에 존재하지 않는 바인딩을 만들 수 있습니다. `verbatimModuleSyntax` 는 이런 코드를 오류로 만들어, 트랜스파일러가 파일을 독립적으로 처리할 때 안전합니다.

`noEmit` 은 타입 검사만 하고 파일을 만들지 않습니다. 번들러가 실제 변환을 담당하는 프로젝트에서 `tsc` 는 검사기 역할만 합니다. 라이브러리를 배포한다면 `declaration: true` 로 `.d.ts` 를 생성하고, `noEmit` 은 끕니다.

## 핵심 개념 3: isolatedModules와 erasableSyntaxOnly

`isolatedModules` 는 **각 파일을 독립적으로 변환할 수 있어야 한다**는 제약입니다. Babel·esbuild·SWC·tsx 같은 도구는 파일 하나만 보고 변환하므로, 다른 파일의 타입 정보를 이용하는 문법은 문제가 됩니다.

대표적인 제약은 다음과 같습니다.

- 타입만 재내보내기할 때 `export type` 을 써야 합니다.
- `const enum` 은 파일 간 인라인에 의존하므로 제한됩니다.
- 선언 병합에 의존하는 패턴은 피해야 합니다.

```ts
// isolatedModules 에서 권장
export type { Order } from "./types.js";

// 문제가 될 수 있음
export { Order } from "./types.js";   // Order 가 타입뿐이면 런타임 오류
```

`erasableSyntaxOnly`(TypeScript 5.8+)는 더 나아가 **타입을 지우기만 해서 실행할 수 없는 문법**을 금지합니다. Node 의 타입 지우기 실행, `tsx`, 일부 번들러는 TypeScript 문법을 변환하지 않고 타입만 제거합니다. 이 환경에서는 다음 문법을 쓸 수 없습니다.

| 금지되는 문법 | 이유 | 대안 |
|---|---|---|
| `enum` | 런타임 객체를 생성 | `as const` 객체 + 유니온 |
| `namespace` | 런타임 스코프 생성 | ESM 모듈 |
| 생성자 매개변수 프로퍼티 | 생성자 본문 변환 필요 | 필드 선언 + 대입 |
| `import x = require()` | CommonJS 전용 변환 | ESM `import` |

```ts
// erasableSyntaxOnly 에서 오류
class User {
  constructor(private name: string) {}
}

// 대안
class User {
  private name: string;
  constructor(name: string) {
    this.name = name;
  }
}
```

이 옵션은 "타입은 지워지고, 실행 코드는 그대로 남는다"는 모델을 강제합니다. 라이브러리 코드나 Node 직접 실행을 염두에 둔다면 켜 두는 것이 안전합니다. 반대로 데코레이터·메타데이터에 의존하는 프레임워크는 별도 변환기가 필요하므로, 프로젝트의 실행 모델을 먼저 확인해야 합니다.

## 핵심 개념 4: target, lib, 프로젝트 레퍼런스

`target` 은 출력 JavaScript 의 문법 수준을, `lib` 은 사용할 수 있는 내장 타입 정의를 정합니다. Node 22 이상을 대상으로 한다면 `target: "ES2022"` 정도면 충분합니다. 브라우저 지원 범위가 넓다면 `target` 을 낮추고 `lib` 을 맞춥니다.

```json
{
  "compilerOptions": {
    "target": "ES2022",
    "lib": ["ES2022", "DOM", "DOM.Iterable"]
  }
}
```

`skipLibCheck: true` 는 `node_modules` 의 `.d.ts` 검사를 건너뜁니다. 라이브러리 간 타입 충돌로 빌드가 막히는 것을 줄여 주지만, 라이브러리 타입 자체의 문제를 숨길 수 있습니다. 대부분의 앱 프로젝트에서는 켜 두고, 원인 분석 때 끕니다.

### 프로젝트 레퍼런스

규모가 커지면 하나의 `tsconfig` 로 전체를 검사하는 비용이 커집니다. **프로젝트 레퍼런스(project references)** 는 앱과 라이브러리를 분리해 증분 빌드합니다.

```json
// packages/shared/tsconfig.json
{
  "compilerOptions": {
    "composite": true,
    "declaration": true,
    "outDir": "dist"
  },
  "include": ["src"]
}
```

```json
// apps/web/tsconfig.json
{
  "compilerOptions": {
    "composite": true,
    "noEmit": true
  },
  "references": [{ "path": "../../packages/shared" }]
}
```

`composite: true` 는 증분 빌드를 위한 메타데이터를 만들고, `references` 는 의존 관계를 선언합니다. 빌드는 `tsc -b` 로 실행합니다. `tsc -b --watch` 는 변경된 프로젝트만 다시 검사합니다.

```mermaid
flowchart LR
    A["packages/shared<br/>composite"] --> B["apps/web<br/>references"]
    A --> C["apps/admin<br/>references"]
    B --> D["tsc -b"]
    C --> D
    D --> E["변경된 프로젝트만 증분 빌드"]
```

프로젝트 레퍼런스는 모노레포에서 특히 유용하지만, 설정이 복잡해집니다. 프로젝트가 작다면 단일 `tsconfig` 로 시작하고, 빌드 시간이 문제가 될 때 나누는 편이 좋습니다.

## 핵심 개념 5: 팀 표준 설정과 감사

설정은 한 번 정하고 끝나지 않습니다. 새 패키지가 추가되고, 프레임워크가 바뀌고, 누군가 `strict` 를 끄는 일이 생깁니다. 그래서 **설정을 감사하는 코드**가 유용합니다.

```ts
type Issue = "strict" | "isolatedModules" | "moduleResolution" | "noEmit" | "target";

function auditConfig(config: TsConfig): Issue[] {
  const issues: Issue[] = [];
  if (!config.strict) issues.push("strict");
  if (!config.isolatedModules) issues.push("isolatedModules");
  if (config.moduleResolution === "classic") issues.push("moduleResolution");
  if (!config.noEmit && config.moduleResolution === "bundler") issues.push("noEmit");
  if (config.target === "ES2020" && config.erasableSyntaxOnly) issues.push("target");
  return issues;
}
```

실제 프로젝트에서는 `tsc --showConfig` 로 병합된 설정을 확인하고, CI 에서 특정 옵션이 꺼지면 실패하게 만들 수 있습니다. `typescript-eslint` 의 설정 검사나 자체 스크립트로도 가능합니다.

▶ 오른쪽 IDE의 `examples/01_strict.ts` 를 실행해 보세요. `strictNullChecks`·`noImplicitAny`·`useUnknownInCatchVariables` 가 코드에 만드는 차이와 `as` 단언의 위험을 확인합니다. 이어서 `examples/02_module.ts` 에서 모듈 해석과 타입 전용 import 를, `examples/03_config_audit.ts` 에서 설정 감사 함수를 실행해 보세요.

## 실무에서는

**새 프로젝트.** `strict: true`, `noUncheckedIndexedAccess: true`, `exactOptionalPropertyTypes: true`, `isolatedModules: true`, `erasableSyntaxOnly: true`, `verbatimModuleSyntax: true` 로 시작합니다. 번들러 프로젝트라면 `module: "preserve"`, `moduleResolution: "bundler"`, `noEmit: true` 를 씁니다.

**레거시 마이그레이션.** 한 번에 모든 옵션을 켜면 수백 개 오류가 나와 작업이 멈춥니다. `noImplicitAny` → `strictNullChecks` → 나머지 `strict` → `noUncheckedIndexedAccess` 순서로 단계적으로 켭니다. 파일별 예외는 `// @ts-expect-error` 보다 `// @ts-nocheck` 를 임시로 쓰고, 목록을 관리하세요.

**모노레포.** 공통 `tsconfig.base.json` 을 두고 각 패키지가 `extends` 합니다. `paths` 별칭은 번들러 설정과 반드시 일치시켜야 합니다. `tsc` 는 타입만 검사하고 실제 해석은 번들러가 하므로, 둘의 설정이 어긋나면 "IDE 에서는 되는데 빌드에서 실패"하는 문제가 생깁니다.

**CI.** `tsc --noEmit` 을 빌드와 별도 단계로 실행합니다. `--extendedDiagnostics` 로 시간을 기록하고, 급격한 증가를 감지합니다. `tsc -b` 를 쓰는 모노레포는 캐시 디렉터리를 보존해 증분 빌드를 활용합니다.

**타입 지우기 실행.** Node·tsx·esbuild 로 TypeScript 를 직접 실행한다면 `erasableSyntaxOnly` 와 `verbatimModuleSyntax` 를 켜서, 변환기 없이도 동작하는 코드만 작성하도록 강제합니다.

## 정리

- `strict` 는 `strictNullChecks`·`noImplicitAny`·`strictFunctionTypes`·`useUnknownInCatchVariables` 등을 묶은 우산입니다.
- `noUncheckedIndexedAccess`·`exactOptionalPropertyTypes` 는 strict 에 포함되지 않으므로 별도로 결정합니다.
- `module`·`moduleResolution` 은 실행 환경(번들러·Node ESM·CommonJS)에 맞춰 함께 선택합니다.
- `verbatimModuleSyntax` 는 값 import 와 타입 import 를 구분하게 합니다.
- `isolatedModules` 는 파일 독립 변환을, `erasableSyntaxOnly` 는 타입 지우기 실행을 보장합니다.
- `composite`·`references`·`tsc -b` 로 프로젝트를 나누어 증분 빌드합니다.
- 설정은 감사하고 CI 에서 강제해, 조용히 약화되는 것을 막습니다.

실습 과제(`exercise.ts`)에서는 팀 표준 `recommendedConfig` 를 채우고, `auditConfig` 로 위험한 설정을 찾고, `mergeConfig` 로 설정을 병합합니다. 채점은 각 옵션 값과 감사 결과, 원본 불변성을 확인합니다.

## 다음 강의 예고

`tsconfig` 로 타입 검사의 강도를 정했다면, 다음 강의 [런타임 검증](/courses/typescript/05-practical-typescript/02-runtime-validation)에서는 타입이 닿지 않는 경계를 다룹니다. zod 스키마로 API 응답·환경 변수·웹훅을 검증하고, 스키마에서 타입을 추론해 타입과 검증을 하나의 진실로 유지하는 방법을 배웁니다.

## 더 읽을거리

- [TypeScript — tsconfig Reference](https://www.typescriptlang.org/tsconfig/)
- [TypeScript Handbook — Modules](https://www.typescriptlang.org/docs/handbook/2/modules.html)
- [TypeScript 5.8 — erasableSyntaxOnly](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-5-8.html)
- [TypeScript Handbook — Project References](https://www.typescriptlang.org/docs/handbook/project-references.html)
