---
title: "모듈과 에러: ESM·CommonJS·Error 설계"
summary: "ESM과 CommonJS의 차이, import/export와 type-only import, 동적 import, 패키지 exports 해석, Error 서브클래스와 cause로 실패를 설계하는 법, using(명시적 자원 관리)과 정리 패턴을 배웁니다. 라이브러리 경계에서 모듈과 에러를 일관되게 다루는 기준을 다룹니다."
duration: 55
level: 중급
tags: [typescript, esm, commonjs, modules, error, cause, using, resource-management]
requiresKey: false
objectives:
  - ESM과 CommonJS의 로드·해석 차이를 설명할 수 있다
  - import/export·type-only import·동적 import를 상황에 맞게 사용할 수 있다
  - Error 서브클래스와 cause로 실패 정보를 보존할 수 있다
  - using과 try/finally로 자원을 결정적으로 정리할 수 있다
  - 모듈 경계에서 공개 API와 에러 계약을 설계할 수 있다
---

## 왜 필요한가요?

TypeScript 프로젝트에서 `import`가 갑자기 `ERR_MODULE_NOT_FOUND`로 실패하거나, `require`와 `import`가 섞여 dual package 문제가 생깁니다. 에러도 마찬가지입니다. `throw new Error("실패")`만 던지면 호출자는 원인·코드·복구 가능성을 알 수 없습니다.

모듈과 에러는 **경계**입니다. 패키지가 무엇을 공개하고 어떻게 로드되는지, 실패를 어떤 타입과 정보로 전달하는지가 라이브러리·서비스의 사용성을 결정합니다.

이 강의는 ESM/CommonJS의 차이를 정리하고, TypeScript의 모듈 문법과 에러 설계, 자원 정리를 다룹니다.

## 핵심 개념 1: ESM과 CommonJS

- **ESM(ECMAScript Modules)**: `import`/`export`, 정적 분석, top-level await, 브라우저·Node 공통.
- **CommonJS(CJS)**: `require`/`module.exports`, 동적 로드, Node 전통 방식.

```ts
// ESM
import { readFile } from "node:fs/promises";
export function sum(a: number, b: number): number {
  return a + b;
}
```

```js
// CommonJS
const { readFile } = require("node:fs/promises");
module.exports = { sum(a, b) { return a + b; } };
```

- ESM은 import가 정적으로 분석되어 트리 셰이킹·순환 검사에 유리합니다.
- CJS는 `require`를 조건부로 호출할 수 있습니다.
- Node에서 `.mjs`는 ESM, `.cjs`는 CJS, `.js`는 `package.json`의 `"type"`에 따릅니다.
- TypeScript는 `module`·`moduleResolution` 설정에 따라 출력·해석이 달라집니다.

## 핵심 개념 2: import/export 문법

```ts
import defaultExport from "./module.ts";
import { named, type OnlyType } from "./module.ts";
import * as ns from "./module.ts";
import "./side-effect.ts";

export const value = 1;
export function fn(): void {}
export default class Service {}
export type { OnlyType };
```

- `type` 수정자는 런타임 import를 제거합니다.
- `import type`은 타입만 가져옵니다.
- `export type`은 타입만 재노출합니다.
- 사이드 이펙트 import는 실행만 필요할 때 씁니다.
- `export *`는 충돌·공개 범위를 키울 수 있어 신중히 씁니다.

### 동적 import

```ts
async function loadPlugin(name: string): Promise<unknown> {
  const module = await import(`./plugins/${name}.js`);
  return module.default;
}
```

- 코드 스플리팅·지연 로딩에 씁니다.
- 경로가 동적이면 번들러가 모든 후보를 포함하거나 경고합니다.
- 실패는 Promise 거부로 처리합니다.
- 신뢰할 수 없는 경로를 그대로 import하지 않습니다.

## 핵심 개념 3: 패키지 exports와 해석

`package.json`의 `exports`가 공개 경로를 정의합니다.

```json
{
  "name": "shop",
  "type": "module",
  "exports": {
    ".": {
      "types": "./dist/index.d.ts",
      "import": "./dist/index.js",
      "require": "./dist/index.cjs"
    },
    "./utils": {
      "types": "./dist/utils.d.ts",
      "import": "./dist/utils.js"
    }
  }
}
```

- `exports`는 공개 API의 입구를 제한합니다.
- `import`·`require` 조건에 따라 다른 파일을 제공할 수 있습니다.
- dual package는 ESM/CJS 두 사본이 생겨 상태가 갈라질 수 있습니다.
- `types` 조건을 먼저 두어 타입 해석을 보장합니다.
- 내부 파일 직접 import를 막아 API를 안정적으로 유지합니다.

```mermaid
flowchart LR
    A["import 'shop/utils'"] --> B["package.json exports"]
    B --> C{"조건: types/import/require"}
    C --> D["타입 선언"]
    C --> E["ESM 빌드"]
    C --> F["CJS 빌드"]
    D --> G["타입 검사"]
    E --> H["런타임 로드"]
    F --> H
```

해석 결과가 타입 검사와 런타임에서 일치해야 합니다. `exports`·`types`·확장자 설정이 어긋나면 컴파일 후 실행에서 실패합니다.

> [!WARNING]
> `exports`를 정의하면 명시하지 않은 하위 경로는 접근할 수 없습니다. 기존 사용자를 깨지 않도록 마이그레이션·deprecation을 계획합니다.

## 핵심 개념 4: Error 서브클래스

```ts
class AppError extends Error {
  constructor(
    message: string,
    readonly code: string,
    options?: ErrorOptions,
  ) {
    super(message, options);
    this.name = "AppError";
  }
}

class ValidationError extends AppError {
  constructor(message: string, readonly field: string) {
    super(message, "validation_error");
    this.name = "ValidationError";
  }
}
```

- `extends Error`로 타입·스택을 유지합니다.
- `name`을 설정해 로그에서 구분합니다.
- `code`·`field` 같은 구조화 정보를 담습니다.
- `instanceof`로 분기할 수 있습니다.
- `Error.captureStackTrace`는 V8 전용이므로 이식성을 고려합니다.

### cause

```ts
try {
  JSON.parse("{");
} catch (error) {
  throw new AppError("설정 파싱 실패", "config_parse", { cause: error });
}
```

- `cause`로 저수준 원인을 보존합니다.
- 로그·에러 트래커가 체인을 보여 줍니다.
- `error.cause`는 `unknown`이므로 좁혀서 사용합니다.
- 사용자 응답에는 내부 cause를 노출하지 않습니다.

## 핵심 개념 5: 에러 계약

- 복구 가능한 오류와 프로그래머 오류를 구분합니다.
- 공개 API는 도메인 에러 타입을 문서화합니다.
- `code`는 기계 분기, `message`는 사람이 읽을 정보입니다.
- 민감 정보를 메시지·cause에 넣지 않습니다.
- 경계에서 한 번 로깅하고, 내부에서는 전파합니다.
- `unknown`을 좁혀 처리합니다.

```ts
function describeError(error: unknown): string {
  if (error instanceof ValidationError) return `입력 오류(${error.field})`;
  if (error instanceof AppError) return `앱 오류(${error.code})`;
  if (error instanceof Error) return error.message;
  return String(error);
}
```

## 핵심 개념 6: using과 자원 정리

`using`은 스코프를 벗어날 때 `Symbol.dispose`를 호출합니다.

```ts
class TempFile {
  constructor(readonly path: string) {}
  [Symbol.dispose](): void {
    // 파일 정리
  }
}

function work(): void {
  using file = new TempFile("/tmp/x");
  // 블록을 벗어나면 dispose
}
```

- `using`은 명시적 자원 관리(Explicit Resource Management) 문법입니다.
- `Symbol.dispose`를 구현한 객체에 씁니다.
- 비동기는 `await using`과 `Symbol.asyncDispose`를 씁니다.
- 지원하지 않는 런타임에서는 `try/finally`로 같은 효과를 냅니다.
- 정리는 예외 경로에서도 보장되어야 합니다.

```ts
function withResource<T extends Disposable, R>(resource: T, fn: (r: T) => R): R {
  try {
    return fn(resource);
  } finally {
    resource[Symbol.dispose]();
  }
}
```

## 핵심 개념 7: 모듈 경계 설계

- 공개 API는 `index.ts`에서 재노출합니다.
- 내부 구현은 `_internal`·`internal/`로 표시합니다.
- 타입만 공개할 때는 `export type`을 씁니다.
- 사이드 이펙트 import를 최소화합니다.
- 패키지 `exports`로 하위 경로 접근을 통제합니다.
- 에러 타입을 공개하고 `code` 목록을 문서화합니다.
- 버전·deprecation 정책을 정합니다.

## 핵심 개념 8: package.json과 확장자

```json
{
  "type": "module",
  "main": "./dist/index.cjs",
  "module": "./dist/index.js",
  "types": "./dist/index.d.ts"
}
```

- `"type": "module"`이면 `.js`가 ESM, `"commonjs"`이면 CJS입니다.
- `.mjs`는 항상 ESM, `.cjs`는 항상 CJS입니다.
- TypeScript 소스 확장자는 `.ts`·`.tsx`이고, 출력 확장자는 설정에 따릅니다.
- `main`·`module`·`types`는 도구 호환용, `exports`는 현대적 공개 경계입니다.
- 라이브러리는 `exports`와 `types`를 함께 제공합니다.

## 핵심 개념 9: ESM과 CJS 상호 운용

- ESM에서 CJS를 import하면 기본 내보내기(default)로 보입니다.
- CJS에서 ESM을 require하면 Node 버전·설정에 따라 제한됩니다.
- named export 인식은 정적 분석에 의존합니다.
- dual package는 ESM/CJS 사본이 생겨 싱글턴·캐시가 갈라질 수 있습니다.
- 가능하면 한 가지 모듈 시스템을 선택하고, 필요하면 래퍼로 경계를 둡니다.

```ts
import legacy from "./legacy.cjs";
console.log(legacy.value);
```

## 핵심 개념 10: 모듈 해석 설정

TypeScript의 `moduleResolution`은 import 해석 방식을 결정합니다.

- `node16`/`nodenext`: Node의 ESM/CJS 규칙과 `exports`를 따릅니다. 확장자·조건을 엄격히 봅니다.
- `bundler`: 번들러 환경에 맞춰 확장자 생략을 허용합니다.
- `node10`(classic): 오래된 방식, 신규 프로젝트에는 부적합합니다.
- `paths` 별칭은 빌드·런타임 양쪽에서 해석되어야 합니다.
- `verbatimModuleSyntax`는 타입/값 import를 명확히 분리합니다.

설정이 런타임과 다르면 컴파일은 되지만 실행에서 `ERR_MODULE_NOT_FOUND`가 납니다. 빌드·테스트·실행을 같은 해석 규칙으로 맞춥니다. 특히 모노레포에서는 워크스페이스 패키지의 `exports`와 TypeScript `paths`를 함께 확인해야 합니다.

## 핵심 개념 11: 에러 직렬화와 로깅

```ts
function toLog(error: unknown): Record<string, unknown> {
  if (error instanceof AppError) {
    return { name: error.name, code: error.code, message: error.message };
  }
  if (error instanceof Error) {
    return { name: error.name, message: error.message, stack: error.stack };
  }
  return { value: String(error) };
}
```

- Error는 `JSON.stringify`하면 `{}`가 되기 쉽습니다. 명시적으로 필드를 꺼냅니다.
- `name`·`message`·`code`·`stack`·`cause`를 구조화합니다.
- 민감 정보·원문 payload는 로그에 넣지 않습니다.
- 사용자 응답에는 내부 스택·cause를 노출하지 않습니다.
- 요청 ID로 로그를 연결합니다.

## 핵심 개념 12: async dispose

```ts
class Connection {
  async [Symbol.asyncDispose](): Promise<void> {
    // 비동기 정리
  }
}

async function work(): Promise<void> {
  await using conn = new Connection();
  // 블록 종료 시 await dispose
}
```

- 비동기 자원은 `Symbol.asyncDispose`와 `await using`을 씁니다.
- 연결·파일 핸들·트랜잭션 정리에 적합합니다.
- 미지원 런타임에서는 `try/finally { await conn.close(); }`를 씁니다.
- 정리 중 예외가 원래 예외를 덮지 않도록 주의합니다.

## 핵심 개념 13: 에러 테스트

- `assert.throws`·`expect(...).rejects`로 타입·메시지·code를 검증합니다.
- `cause` 체인을 확인합니다.
- 정리 함수가 예외 경로에서도 호출됐는지 확인합니다.
- `unknown` 입력을 좁히는 함수의 분기를 표로 테스트합니다.
- 에러 메시지 전체를 스냅샷으로 고정하면 변경에 취약해집니다. code·필드를 검증합니다.

## 핵심 개념 14: 공개 API 체크리스트

- [ ] `exports`에 공개 경로를 명시했는가?
- [ ] `types` 조건이 있는가?
- [ ] ESM/CJS 사용자가 모두 import할 수 있는가?
- [ ] 내부 파일 직접 접근을 막았는가?
- [ ] 에러 타입·code를 문서화했는가?
- [ ] 정리·취소 계약이 있는가?
- [ ] 버전·deprecation 정책이 있는가?

## 실무에서는

**모듈 시스템을 하나로.** ESM을 기본으로 하고, CJS 호환이 필요하면 `exports` 조건과 테스트를 갖춥니다.

**타입과 값을 구분.** `import type`으로 런타임 의존을 줄입니다.

**에러를 구조화.** `code`·`cause`·도메인 필드를 담고, `unknown`을 좁혀 처리합니다.

**자원은 결정적으로 정리.** `using` 또는 `try/finally`를 씁니다.

**경계에서 로깅.** 내부는 전파, API·워커 진입점에서 컨텍스트와 함께 기록합니다.

**흔한 실수**를 정리합니다.

- `require`와 `import`를 한 파일에서 혼용합니다.
- `exports` 없이 내부 파일을 공개해 버립니다.
- Error를 상속하지 않고 문자열을 던집니다.
- cause를 버리거나 사용자에게 노출합니다.
- `using`을 지원하지 않는 런타임에서 그대로 씁니다.
- 정리 코드를 성공 경로에만 둡니다.

## 정리

- ESM은 정적 import/export, CJS는 require 기반입니다. 패키지 설정과 확장자로 해석이 결정됩니다.
- `type` 수정자·동적 import·`exports`로 공개 API와 로딩을 설계합니다.
- Error 서브클래스에 `code`·도메인 필드를 담고 `cause`로 원인을 보존합니다. 사용자 응답과 내부 로그의 정보 수준을 분리합니다.
- `using`·`try/finally`로 자원을 결정적으로 정리합니다. 정리 순서와 예외 전파를 테스트로 고정합니다.
- 모듈·에러 계약을 문서화하고 경계에서 로깅합니다. 내부 구현과 공개 API를 분리하면 변경이 사용자 코드를 덜 깨뜨립니다.

## 다음 강의 예고

다음 모듈 [타입 시스템 기초](/courses/typescript/03-type-system-basics/01-inference-annotations)에서는 추론·인터페이스·유니온·제네릭의 기초를 다룹니다.

## 더 읽을거리

- [Node.js — Modules: ECMAScript modules](https://nodejs.org/api/esm.html)
- [TypeScript — Modules](https://www.typescriptlang.org/docs/handbook/2/modules.html)
- [MDN — Error.cause](https://developer.mozilla.org/docs/Web/JavaScript/Reference/Global_Objects/Error/cause)
- [TypeScript — using declarations](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-5-2.html)
