---
title: "선언 파일"
summary: "타입이 없는 JavaScript 라이브러리와 전역 객체를 TypeScript 에 알려 주는 .d.ts 선언 파일을 다룹니다. declare의 종류, 앰비언트 모듈, 모듈·전역 보강, @types 해석, 라이브러리 타입 배포까지 실무 경계를 정리합니다."
duration: 60
level: 고급
tags: [typescript, declaration-files, dts, module-augmentation, ambient]
requiresKey: false
objectives:
  - ".d.ts 파일에서 declare로 값·함수·클래스·모듈의 타입을 선언할 수 있다"
  - "스크립트 선언과 외부 모듈 선언의 차이, 앰비언트 모듈과 전역 선언의 범위를 구분할 수 있다"
  - "모듈 보강과 전역 보강으로 기존 라이브러리 타입을 확장하고, 충돌을 피할 수 있다"
  - "타입이 없는 라이브러리에 로컬 shim을 작성하고 @types·allowJs·checkJs를 상황에 맞게 선택할 수 있다"
  - "라이브러리를 배포할 때 declaration·types·exports 조건을 구성하고, 선언 파일의 any 누수를 점검할 수 있다"
---

## 왜 필요한가요?

TypeScript 프로젝트에서도 타입이 없는 코드는 계속 만납니다. 오래된 사내 라이브러리, jQuery 플러그인, 분석 SDK, CSS 모듈, 전역으로 주입되는 설정 객체가 대표적입니다.

```ts
import { parseCsv } from "legacy-csv";
// 오류: 'legacy-csv' 모듈의 선언 파일을 찾을 수 없습니다.
```

패키지에 `.d.ts` 가 없으면 TypeScript 는 모듈의 모양을 알 수 없습니다. `// @ts-ignore` 로 넘기면 모든 타입 검사가 사라지고, `any` 가 코드 전체로 퍼집니다.

```ts
import { parseCsv } from "legacy-csv";
// @ts-ignore
const result = parseCsv(text);
result.rows[0].amout;   // 오타를 잡지 못합니다
```

**선언 파일(declaration file)** 은 이런 코드에 타입을 붙이는 공식적인 방법입니다. `.d.ts` 는 실행 코드를 만들지 않고 타입 정보만 제공합니다. 라이브러리 저자는 배포 패키지에 `.d.ts` 를 포함하고, 사용자는 없을 때 로컬 shim 을 작성합니다. 이번 강의에서는 선언 파일의 문법과 범위, 모듈 보강, 타입 없는 라이브러리 다루기, 배포 설정까지 정리합니다. [tsconfig](/courses/typescript/05-practical-typescript/01-tsconfig)의 `types`·`typeRoots`·`skipLibCheck` 와 함께 보면 좋습니다.

## 핵심 개념 1: declare와 .d.ts

`.d.ts` 파일은 타입 선언만 담습니다. `declare` 는 "이 값이 런타임에 존재한다"고 TypeScript 에 알려 주며, 구현은 다른 곳(JS 파일·전역 스크립트·네이티브 모듈)에 있습니다.

```ts
declare const APP_VERSION: string;
declare function trackEvent(name: string, props?: Record<string, unknown>): void;
declare class LegacyClient {
  constructor(baseUrl: string);
  get<T>(path: string): Promise<T>;
}
```

| 선언 | 용도 |
|---|---|
| `declare var` / `let` / `const` | 전역 변수 |
| `declare function` | 전역 함수 |
| `declare class` | 전역 클래스 |
| `declare namespace` | 전역 네임스페이스 |
| `declare module "x"` | 앰비언트 모듈 |
| `declare global` | 외부 모듈에서 전역 보강 |

### 스크립트 선언 vs 모듈 선언

`.d.ts` 파일에 최상위 `import`/`export` 가 없으면 **스크립트**로 취급되어 선언이 전역에 노출됩니다.

```ts
// globals.d.ts (스크립트)
declare const __APP_VERSION__: string;
```

반대로 `export` 가 하나라도 있으면 **외부 모듈**이 되어, 선언이 파일 스코프에 갇힙니다. 전역으로 만들려면 `declare global` 을 씁니다.

```ts
// globals.d.ts (모듈)
export {};

declare global {
  var __APP_VERSION__: string;
}
```

`declare global` 은 외부 모듈이나 앰비언트 모듈 안에서만 사용할 수 있습니다. 그래서 앰비언트 모듈 선언과 전역 변수를 한 파일에 둘 때는 파일을 스크립트로 유지하고 `declare var` 를 최상위에 두는 편이 단순합니다.

### 앰비언트 모듈

패키지에 타입이 없을 때 모듈 이름과 모양을 선언합니다.

```ts
// legacy-csv.d.ts
declare module "legacy-csv" {
  export type CsvRow = Record<string, string>;
  export type ParseResult = { rows: CsvRow[]; errors: string[] };

  export function parseCsv(text: string, options?: { delimiter?: string }): ParseResult;
  export function stringifyCsv(rows: CsvRow[], columns?: string[]): string;
}
```

이제 `import { parseCsv } from "legacy-csv"` 가 타입 검사를 받습니다. 런타임에는 실제 패키지가 필요합니다. 선언 파일은 구현을 만들지 않습니다.

와일드카드 모듈도 선언할 수 있습니다.

```ts
declare module "*.css" {
  const classes: Record<string, string>;
  export default classes;
}

declare module "*.svg" {
  const url: string;
  export default url;
}
```

번들러가 이런 파일을 문자열로 처리한다면, 타입도 그에 맞춰 선언합니다.

### 선언 파일을 프로젝트에 포함하기

`tsconfig.json` 의 `include` 에 `.d.ts` 가 들어 있으면 자동으로 포함됩니다. 특정 파일에서만 명시하려면 삼중 슬래시 지시자를 씁니다.

```ts
/// <reference path="./legacy-csv.d.ts" />
```

삼중 슬래시는 오래된 방식이지만, 라이브러리나 단일 파일 예제에서는 여전히 유효합니다. 애플리케이션 코드에서는 `tsconfig` 의 `include` 나 `typeRoots` 로 관리하는 편이 좋습니다.

```mermaid
flowchart LR
    A["import 'legacy-csv'"] --> B{"패키지에 .d.ts 가 있는가"}
    B -->|"예"| C["패키지 타입 사용"]
    B -->|"아니오"| D{"@types/legacy-csv 가 있는가"}
    D -->|"예"| E["DefinitelyTyped 타입 사용"]
    D -->|"아니오"| F["로컬 shim 작성"]
    F --> G["declare module 'legacy-csv'"]
```

## 핵심 개념 2: 모듈 보강과 전역 보강

기존 라이브러리의 타입을 **확장**해야 할 때가 있습니다. 예를 들어 Express 의 `Request` 에 `user` 를 추가하거나, 사내 로거에 `debug` 메서드를 더하는 경우입니다. 선언 병합(declaration merging)으로 기존 인터페이스에 필드를 추가합니다.

```ts
// logger.ts
export interface Logger {
  info(message: string): void;
}
```

```ts
// augment.ts
import type { Logger } from "./logger.ts";

declare module "./logger.ts" {
  interface Logger {
    debug(message: string): void;
  }
}
```

모듈 보강은 **같은 모듈 지정자**를 사용해야 합니다. `./logger.ts` 로 가져왔다면 `declare module "./logger.ts"` 로 보강합니다. 확장자 유무가 다르면 별개의 모듈로 취급될 수 있습니다.

전역 보강은 라이브러리가 전역 객체를 확장할 때 씁니다.

```ts
export {};

declare global {
  interface Window {
    analytics?: { track(name: string, props?: Record<string, unknown>): void };
  }
}

window.analytics?.track("app.checkout", { amount: 36000 });
```

`Window` 인터페이스에 선택적 필드를 추가했습니다. 선택적으로 둔 이유는 스크립트가 로드되지 않은 환경에서도 코드가 동작해야 하기 때문입니다.

### 보강의 위험

- **전역 오염.** `declare global` 로 너무 많은 것을 추가하면 이름 충돌이 생깁니다. 가능하면 모듈 보강을 우선하세요.
- **중복 선언.** 같은 인터페이스에 같은 이름의 필드를 다른 타입으로 추가하면 오류가 납니다.
- **런타임과의 불일치.** 타입만 보강하고 실제 런타임에 그 필드가 없으면 실행 중 오류가 납니다. 보강은 "라이브러리가 실제로 제공하는 것"에만 사용하세요.
- **버전 업그레이드.** 라이브러리가 자체적으로 같은 필드를 추가하면 충돌할 수 있습니다. 업그레이드 후 보강을 제거하세요.

## 핵심 개념 3: 타입 없는 라이브러리 다루기

타입이 없는 패키지를 만났을 때 선택지는 다음과 같습니다.

| 상황 | 방법 |
|---|---|
| `@types/foo` 가 있음 | 설치하고 `types`/`typeRoots` 확인 |
| 패키지에 타입이 있음 | `exports` 의 `types` 조건 확인 |
| JS 소스가 있음 | `allowJs` + `checkJs` + JSDoc |
| 타입 없이 배포됨 | 로컬 `.d.ts` shim 작성 |
| 사내 포크 | 원본 타입을 복사해 유지 |
| 정말 모르겠음 | `unknown` 으로 감싸는 어댑터 작성 |

### allowJs와 checkJs

JavaScript 파일을 프로젝트에 포함하고 싶다면 `allowJs: true` 를 켭니다. `checkJs: true` 를 함께 켜면 JSDoc 주석을 이용해 타입을 검사합니다.

```js
/**
 * @param {string} text
 * @param {{ delimiter?: string }} [options]
 * @returns {{ rows: Record<string, string>[], errors: string[] }}
 */
export function parseCsv(text, options = {}) {
  // ...
}
```

JSDoc 은 별도 `.d.ts` 없이도 기본적인 타입을 제공합니다. 다만 복잡한 제네릭·조건부 타입은 표현이 어렵습니다. 라이브러리 전체를 타이핑하려면 `.d.ts` 가 낫습니다.

### 로컬 shim 작성

```ts
// types/legacy-csv/index.d.ts
declare module "legacy-csv" {
  export function parseCsv(text: string): { rows: Record<string, string>[] };
}
```

`tsconfig.json` 의 `include` 에 `types` 폴더를 넣거나, `typeRoots` 를 설정합니다.

```json
{
  "compilerOptions": {
    "typeRoots": ["./node_modules/@types", "./types"]
  },
  "include": ["src", "types"]
}
```

shim 은 **최소한으로**. 실제로 쓰는 함수와 옵션만 선언하고, 모르는 반환값은 `unknown` 으로 둡니다. `any` 로 선언하면 라이브러리 경계에서 타입 검사가 사라집니다.

### 어댑터로 격리하기

외부 라이브러리의 타입을 도메인 전체에 노출하지 않습니다. 경계에서 우리 타입으로 변환합니다.

```ts
type StockRow = { sku: string; quantity: number };

function toStockRows(result: ParseResult): StockRow[] {
  return result.rows.map((row) => ({
    sku: row.sku ?? "",
    quantity: Number(row.quantity ?? "0"),
  }));
}
```

이렇게 하면 라이브러리를 교체할 때 어댑터만 바꾸면 됩니다. [런타임 검증](/courses/typescript/05-practical-typescript/02-runtime-validation)의 스키마를 어댑터에 붙이면 외부 데이터의 모양까지 검증할 수 있습니다.

## 핵심 개념 4: 라이브러리 타입 배포

라이브러리를 배포한다면 소비자가 타입을 자동으로 찾을 수 있게 해야 합니다.

```json
{
  "name": "order-kit",
  "types": "./dist/index.d.ts",
  "exports": {
    ".": {
      "types": "./dist/index.d.ts",
      "import": "./dist/index.js",
      "require": "./dist/index.cjs"
    }
  }
}
```

`types` 필드는 기본 타입 진입점이고, `exports` 의 `types` 조건은 서브패스별 타입을 지정합니다. TypeScript 의 `moduleResolution: "node16"`/`"bundler"` 는 `exports` 를 해석하므로, 조건 순서와 확장자를 정확히 맞춰야 합니다.

`declaration: true` 로 `.d.ts` 를 생성하고, `declarationMap: true` 로 소스 매핑을 만들면 IDE 에서 원본 소스로 이동할 수 있습니다. `composite` 프로젝트에서는 `tsc -b` 가 선언 파일을 증분 생성합니다.

```mermaid
flowchart TD
    A["src/index.ts"] --> B["tsc --declaration"]
    B --> C["dist/index.js"]
    B --> D["dist/index.d.ts"]
    D --> E["package.json types"]
    D --> F["exports['.'].types"]
    E --> G["소비자 IDE 자동 완성"]
    F --> G
```

### 선언 파일 품질 점검

- **any 누수.** 공개 API 의 매개변수·반환에 `any` 가 있으면 소비자에게 전파됩니다.
- **내부 타입 노출.** `private` 필드의 타입이나 내부 구현 타입이 `.d.ts` 에 나오지 않게 합니다.
- **문서화.** 공개 함수에 JSDoc 을 붙이면 IDE 툴팁에 나타납니다.
- **버전 관리.** 타입 변경도 의미 있는 변경입니다. `typesVersions` 로 TypeScript 버전별 타입을 나눌 수 있지만, 유지 비용이 큽니다.
- **테스트.** 소비자 관점의 타입 테스트(`tsd`, `vitest` typecheck)로 공개 API 를 고정합니다.

## 핵심 개념 5: 흔한 함정과 판단

| 함정 | 증상 | 해결 |
|---|---|---|
| `@ts-ignore` 로 넘김 | 이후 모든 타입 검사가 사라짐 | shim 또는 어댑터 |
| shim 에 `any` 사용 | 경계에서 타입 구멍 | `unknown` + 검증 |
| 잘못된 모듈 지정자 | 보강이 적용되지 않음 | import 와 동일한 경로 |
| 전역 보강 남용 | 이름 충돌 | 모듈 보강 우선 |
| `node_modules` 직접 수정 | 재설치 시 사라짐 | 로컬 shim 또는 upstream PR |
| 런타임에 없는 선언 | 실행 중 오류 | 실제 제공되는 것만 선언 |
| `skipLibCheck` 맹신 | 라이브러리 타입 오류 은폐 | 원인 분석 시 끄기 |

**upstream 우선.** 타입이 없다면 DefinitelyTyped 에 기여하거나 라이브러리 저장소에 `.d.ts` 를 추가하는 것이 가장 좋습니다. 로컬 shim 은 임시방편이며, 버전이 올라가면 낡습니다.

**선언과 구현의 거리.** `.d.ts` 는 "이렇게 동작한다"는 약속입니다. 실제 JS 구현이 다르면 타입은 거짓말이 됩니다. 가능하면 실제 구현을 읽고 선언하세요.

**타입 테스트.** 선언 파일은 컴파일만으로 검증되지 않습니다. 소비자 코드에서 기대한 자동 완성·오류가 나는지 확인하는 타입 테스트를 작성하세요.

## 실무에서는

**레거시 SDK.** 사내 분석·결제 SDK 가 JS 로만 배포된다면, 사용하는 함수만 shim 으로 선언하고 어댑터에서 도메인 타입으로 변환합니다. SDK 버전이 바뀌면 shim 도 함께 갱신합니다.

**프레임워크 확장.** Express·Fastify·Hono 의 요청 객체에 사용자 정보를 추가할 때 모듈 보강을 씁니다. 인증 미들웨어가 실제로 그 필드를 채우는지 확인하고, 선택적으로 선언하세요.

**에셋 모듈.** `*.css`·`*.svg`·`*.md` import 는 번들러마다 반환 타입이 다릅니다. 프로젝트의 번들러 설정에 맞춰 와일드카드 모듈을 선언합니다.

**모노레포.** 공통 `types` 패키지를 만들어 여러 앱이 공유하는 전역·모듈 선언을 모읍니다. `typeRoots` 로 참조하면 중복 선언을 줄일 수 있습니다.

**배포.** `package.json` 의 `exports`·`types`·`files` 를 함께 점검합니다. `files` 에 `dist` 를 포함하지 않으면 `.d.ts` 가 누락됩니다.

▶ 오른쪽 IDE의 `examples/01_ambient.ts` 를 실행해 보세요. 앰비언트 모듈과 전역 변수 선언, 타입 전용 import 를 확인합니다. 이어서 `examples/02_module_augmentation.ts` 에서 모듈 보강을, `examples/03_untyped_module.ts` 에서 타입 없는 라이브러리를 어댑터로 감싸는 방법을 실행해 보세요.

## 정리

- `.d.ts` 는 구현 없이 타입만 선언하며, `declare` 로 값·함수·클래스·모듈을 표현합니다.
- 최상위 import/export 가 없으면 스크립트(전역), 있으면 외부 모듈입니다. 전역 보강은 `declare global` 로 합니다.
- 앰비언트 모듈은 타입이 없는 패키지의 모양을 선언합니다.
- 모듈 보강은 같은 모듈 지정자로 기존 인터페이스를 확장합니다.
- `@types` → `allowJs`/`checkJs` → 로컬 shim → 어댑터 순서로 해결책을 찾습니다.
- shim 에 `any` 를 쓰지 말고 `unknown` 과 검증으로 경계를 지킵니다.
- 라이브러리 배포 시 `declaration`·`types`·`exports` 조건을 맞춥니다.
- 선언은 런타임 약속이므로 실제 구현과 일치해야 합니다.

실습 과제(`exercise.ts`)에서는 `legacy-analytics.d.ts` 의 선언을 사용해 이벤트 생성·타입 가드·배치 요약·전역 빌드 ID 읽기를 구현합니다. 채점은 선언된 타입 사용과 런타임 검증을 함께 확인합니다.

## 다음 강의 예고

TypeScript 코스의 실무 모듈을 마쳤습니다. 다음 모듈 [Node 백엔드](/courses/typescript/06-node-backend/01-node-runtime)에서는 Node 런타임의 내장 모듈·스트림·프로세스·시그널을 다루고, Node 가 TypeScript 를 직접 실행하는 흐름을 실습합니다. 지금까지 배운 타입 시스템과 검증·에러 처리·DI 가 실제 서버 코드에서 어떻게 쓰이는지 이어집니다.

## 더 읽을거리

- [TypeScript Handbook — Declaration Files](https://www.typescriptlang.org/docs/handbook/declaration-files/introduction.html)
- [TypeScript Handbook — Modules .d.ts](https://www.typescriptlang.org/docs/handbook/declaration-files/templates/module-d-ts.html)
- [TypeScript Handbook — Module Augmentation](https://www.typescriptlang.org/docs/handbook/declaration-merging.html#module-augmentation)
- [DefinitelyTyped](https://github.com/DefinitelyTyped/DefinitelyTyped)
