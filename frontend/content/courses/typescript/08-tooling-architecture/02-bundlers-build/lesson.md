---
title: "번들러와 빌드"
summary: "번들러가 모듈 그래프를 해석해 파일을 묶는 과정을 따라가며, 트리 셰이킹·소스맵·ESM/CJS 이중 배포를 실습합니다. esbuild로 직접 빌드하고 metafile과 소스맵을 분석해, 배포 크기와 디버깅 품질을 함께 관리하는 방법을 다룹니다."
duration: 60
level: 중급
tags: [typescript, esbuild, bundler, tree-shaking, sourcemap, esm, cjs]
requiresKey: false
objectives:
  - "번들러의 resolve·transform·graph·emit 단계를 설명하고 tsc 의 역할과 구분할 수 있다"
  - "트리 셰이킹이 동작하는 조건과 sideEffects 설정이 만드는 위험을 판단할 수 있다"
  - "소스맵의 mappings 를 읽고 스택 트레이스가 원본 TypeScript 를 가리키게 만들 수 있다"
  - "exports 맵으로 ESM 과 CommonJS 를 분기하고 이중 패키지 위험을 재현할 수 있다"
  - "라이브러리 빌드에서 번들 방식과 선언 파일 생성, 배포 파일 구성을 결정할 수 있다"
---

## 왜 필요한가요?

TypeScript 파일은 브라우저와 Node가 그대로 실행하지 못합니다. 타입을 지우고, 여러 파일을 묶고, 필요한 경우 더 오래된 JavaScript로 변환해야 합니다. 개발 중에는 `tsx` 나 Vite 개발 서버가 이 일을 대신해 주지만, 배포할 때는 결과물의 크기·형식·디버깅 정보를 직접 책임져야 합니다.

현업에서 자주 만나는 장면은 다음과 같습니다.

- 라이브러리를 배포했더니 `require` 로는 되는데 `import` 로는 named export가 없다고 합니다.
- 운영에서 난 오류의 스택 트레이스가 `index-4f2a.js:1:48211` 처럼 알아볼 수 없습니다.
- `import { one } from "big-lib"` 한 줄 때문에 번들이 수백 KB 커졌습니다.
- `tsc` 로 빌드했더니 `.js` 옆에 `.d.ts` 가 생기지 않아 소비자의 타입이 사라졌습니다.

이 문제들은 "번들러가 무엇을 하는지"를 알면 대부분 예방할 수 있습니다. 이번 강의에서는 esbuild를 직접 호출해 모듈 그래프와 metafile을 읽고, 소스맵을 해독하고, ESM/CJS를 동시에 배포해 봅니다.

## 핵심 개념 1: 번들러의 파이프라인

번들러는 entry 파일에서 시작해 import를 따라가며 **모듈 그래프**를 만듭니다. 그다음 사용되지 않는 코드를 제거하고, 청크로 나누고, 최종 파일을 출력합니다.

```mermaid
flowchart LR
    A["entry"] --> B["resolve"]
    B --> C["transform"]
    C --> D["module graph"]
    D --> E["tree shaking"]
    E --> F["chunk"]
    F --> G["minify"]
    G --> H["emit + sourcemap"]
```

각 단계의 역할은 다음과 같습니다.

| 단계 | 하는 일 | TypeScript와의 관계 |
|---|---|---|
| resolve | import 경로를 실제 파일로 바꿈 | `exports` 맵, 확장자, 경로 별칭 |
| transform | TS·JSX를 JS로 변환 | 타입 제거, 문법 다운레벨 |
| graph | 의존 관계를 수집 | 순환·중복 모듈 발견 |
| tree shaking | 사용되지 않는 export 제거 | ESM 정적 구조 필요 |
| chunk | 초기 로드와 지연 로드 분리 | dynamic import |
| emit | 파일과 소스맵 출력 | `outfile`, `outdir`, `format` |

중요한 점은 **`tsc` 가 번들러가 아니라는 것**입니다. `tsc` 는 타입을 검사하고 파일별로 JavaScript와 `.d.ts` 를 출력할 수 있지만, 모듈을 하나로 묶거나 트리 셰이킹을 하지 않습니다. 현대적인 구성은 역할을 나눕니다.

- `tsc --noEmit`: 타입 검사
- esbuild·Rolldown·Vite: 변환과 번들
- `tsc --emitDeclarationOnly`: 라이브러리용 선언 파일 생성

도구 선택은 배포 대상에 따라 달라집니다.

| 도구 | 강점 | 주의할 점 |
|---|---|---|
| Vite | 개발 서버·HMR·프로덕션 빌드 통합 | 플러그인 호환성, 설정 계층 |
| esbuild | 매우 빠른 변환·번들, 단순한 API | 타입 검사는 하지 않음 |
| tsdown | 라이브러리 빌드에 필요한 출력·선언 파일 중심 | 프로젝트 성숙도 확인 |
| tsc | 정확한 타입 검사와 선언 출력 | 번들·트리 셰이킹 없음 |

> [!NOTE]
> "번들러를 바꾼다"는 결정은 빌드 속도만 보고 내리면 안 됩니다. 플러그인, CSS 처리, 환경 변수 주입, 소스맵 품질, 선언 파일 생성까지 함께 검토해야 합니다.

개발 모드와 프로덕션 모드는 목표가 다릅니다. Vite 같은 도구는 개발 중에는 모든 모듈을 미리 묶지 않고 브라우저의 ESM 요청에 따라 파일을 변환해 제공합니다. 그래서 수정한 파일만 다시 변환하면 되고, HMR이 빠릅니다. 반면 프로덕션에서는 네트워크 요청 수를 줄이고 사용하지 않는 코드를 제거하기 위해 번들합니다. Vite는 최근 버전에서 개발 변환과 프로덕션 번들을 Rolldown이라는 단일 엔진으로 통합하는 방향으로 이동했습니다. 도구가 달라져도 **개발에서는 모듈을 그대로, 배포에서는 최적화된 번들로**라는 구분은 유지됩니다.

번들 크기를 이야기할 때 minify와 압축(compress)을 구분해야 합니다. minify는 공백·식별자·dead code를 줄여 **파일 자체**를 작게 만들고, gzip·brotli는 전송 시점에 **반복을 압축**합니다. 두 수치는 다르므로 CI에서는 보통 gzip 또는 brotli 크기를 예산으로 삼습니다. minify 결과가 작아도 압축 후 크기가 비슷한 경우가 많아, 두 지표를 함께 보는 것이 좋습니다.

## 핵심 개념 2: 트리 셰이킹

트리 셰이킹(tree shaking)은 사용되지 않는 export를 결과물에서 제거하는 최적화입니다. 조건은 까다롭습니다.

1. 모듈이 **정적 ESM** 이어야 합니다. `require` 나 동적 속성 접근은 분석을 어렵게 만듭니다.
2. import한 바인딩이 실제로 사용되어야 합니다.
3. 모듈에 **부수 효과(side effect)** 가 없다고 번들러가 판단할 수 있어야 합니다.

```ts
// money.ts
export function formatMoney(n: number): string {
  return n.toLocaleString("ko-KR") + "원";
}
export function unusedMoney(n: number): number {
  return n * 2;
}

// index.ts
import { formatMoney } from "./money.js";
console.log(formatMoney(1200));
```

`unusedMoney` 는 import되지 않았으므로 제거될 수 있습니다. 반면 다음 코드는 다릅니다.

```ts
// analytics.ts
console.log("analytics: page_view");
```

이 모듈은 export를 쓰지 않지만, 로드되는 순간 콘솔에 출력하는 **부수 효과**가 있습니다. 번들러가 함부로 지우면 동작이 바뀝니다. 그래서 패키지 저자는 `package.json` 의 `sideEffects` 필드로 "이 파일들은 부수 효과가 있다"고 알려 줍니다.

```json
{
  "sideEffects": ["./src/analytics.ts"]
}
```

`sideEffects: false` 는 "모든 모듈이 순수하다"는 선언입니다. 가장 공격적으로 코드를 제거할 수 있지만, 부수 효과가 있는 모듈까지 사라지는 사고가 납니다. CSS import, 폴리필, 전역 등록 코드가 대표적인 피해자입니다.

```mermaid
flowchart TD
    A["import { formatMoney }"] --> B["사용됨: 유지"]
    C["unusedMoney export"] --> D["사용 안 됨: 제거"]
    E["import './analytics'"] --> F{"sideEffects 설정"}
    F -->|지정됨| G["유지"]
    F -->|false| H["제거 — 동작 변경"]
```

배럴 파일(barrel file)도 주의해야 합니다. `index.ts` 에서 수십 개를 `export *` 하면, 소비자가 하나만 import해도 번들러가 전체 그래프를 분석해야 합니다. 코드는 제거되더라도 빌드 시간과 타입 검사 비용이 늘어납니다. 공개 API가 아니라면 배럴을 만들지 말고, 깊은 경로 import를 허용하는 편이 좋습니다.

▶ `examples/01_tree_shaking.ts` 를 실행해 보세요. `treeShaking` 과 `sideEffects` 세 조합의 출력 크기와 metafile 입력을 비교합니다.

## 핵심 개념 3: 소스맵

번들·압축된 코드에서 오류가 나면 스택 트레이스가 원본과 다릅니다. **소스맵(source map)** 은 생성된 위치를 원본 파일·줄·열로 되돌리는 데이터입니다.

```json
{
  "version": 3,
  "sources": ["../src/checkout.ts"],
  "sourcesContent": ["export function checkout(total: number) { ... }"],
  "mappings": ";AAAO,SAAS,SAAS,OAAuB;AAC9C,..."
}
```

`mappings` 는 Base64 VLQ로 인코딩된 세그먼트 목록입니다. 각 세그먼트는 `[생성 열, 소스 인덱스, 원본 줄, 원본 열]` 의 델타를 담습니다. 줄은 `;` 로, 세그먼트는 `,` 로 구분합니다. 직접 해독하면 "생성 4행이 원본 3행에서 왔다"는 관계를 확인할 수 있습니다.

소스맵을 실제로 쓰려면 두 가지가 필요합니다.

1. 출력 파일에 `//# sourceMappingURL=...` 주석이 있어야 합니다.
2. 실행 환경이 소스맵을 읽어야 합니다. Node는 `--enable-source-maps` 로 켭니다.

esbuild에서 `sourcemap: "external"` 은 `.map` 파일만 만들고 주석을 붙이지 않습니다. `"linked"` 는 주석까지 붙입니다. 브라우저 개발자 도구는 주석을 찾아 맵을 로드합니다.

| 설정 | 출력 | 용도 |
|---|---|---|
| `false` | 없음 | 소스 노출을 막아야 할 때 |
| `"linked"` | `.map` + 주석 | 일반 배포, 디버깅 |
| `"external"` | `.map` 만 | 맵을 별도 업로드할 때 |
| `"inline"` | 코드 안에 data URL | 작은 스크립트, 데모 |
| `"hidden"` | `.map` 만, 주석 없음 | 오류 수집 서비스에만 업로드 |

운영에서는 `hidden` 을 쓰고 소스맵을 공개하지 않은 채 Sentry 같은 서비스에 올리는 패턴이 흔합니다. 소스맵에는 `sourcesContent` 로 원본 코드가 들어갈 수 있으므로, 공개 CDN에 그대로 두면 내부 코드가 노출됩니다.

▶ `examples/02_source_maps.ts` 에서 VLQ를 해독해 생성 줄과 원본 줄을 대응시키고, `node --enable-source-maps` 로 스택 트레이스가 `src/checkout.ts:3` 을 가리키는지 확인하세요.

## 핵심 개념 4: 출력 형식과 이중 패키지

JavaScript 모듈 형식은 크게 ESM(`import`/`export`)과 CommonJS(`require`/`module.exports`)입니다. 라이브러리는 둘 다 지원해야 하는 경우가 많습니다. 이때 `package.json` 의 `exports` 맵으로 조건을 분기합니다.

```json
{
  "name": "demo-lib",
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
    }
  }
}
```

`exports` 는 **키 순서가 우선순위**입니다. `types` 를 가장 위에 두어 TypeScript가 선언 파일을 먼저 찾게 합니다. `import` 와 `require` 는 각각 ESM과 CJS 소비자에게 제공됩니다. `default` 는 마지막 fallback입니다.

```mermaid
flowchart TD
    P["package.json exports"] --> I["import 조건"]
    P --> R["require 조건"]
    I --> E["dist/index.mjs"]
    R --> C["dist/index.cjs"]
    E --> S1["ESM 모듈 상태"]
    C --> S2["CJS 모듈 상태"]
    S1 --> H["이중 패키지 위험"]
    S2 --> H
```

문제는 **이중 패키지 위험(dual package hazard)** 입니다. 같은 패키지가 ESM과 CJS로 각각 로드되면, 모듈 수준 상태가 두 벌 생깁니다. 카운터, 캐시, `instanceof` 검사, 싱글턴이 모두 어긋납니다. 위 다이어그램처럼 `import` 로 만든 인스턴스와 `require` 로 만든 인스턴스가 서로를 모릅니다.

해결책은 세 가지입니다.

1. **ESM만 배포**하고, CJS 소비자는 dynamic import를 쓰게 합니다. 가장 단순하지만 호환성 비용이 있습니다.
2. **CJS를 단일 구현으로 두고 ESM 래퍼**를 제공합니다. 상태가 하나로 유지됩니다.
3. 상태를 모듈 밖(전역, DB, 명시적 컨텍스트)으로 옮겨 두 인스턴스가 같은 저장소를 보게 합니다.

> [!WARNING]
> `exports` 맵을 추가하면 기존의 `main`/`module` 기반 해석이 바뀝니다. 소비자가 `demo-lib/dist/internal.js` 같은 깊은 경로를 import하고 있었다면 갑자기 막힙니다. 메이저 버전에서 도입하고, 필요한 하위 경로는 `exports` 에 명시하세요.

## 핵심 개념 5: 라이브러리 빌드와 배포

앱 빌드와 라이브러리 빌드는 목표가 다릅니다. 앱은 초기 로드 크기와 청크 분할이 중요하고, 라이브러리는 **소비자의 번들러가 최적화할 수 있는 형태**로 내보내는 것이 중요합니다.

라이브러리 빌드에서 자주 쓰는 전략은 다음과 같습니다.

| 전략 | 출력 | 장점 | 단점 |
|---|---|---|---|
| 번들 | 파일 1~2개 | 배포 단순, 중복 제거 | 소비자 트리 셰이킹 제한 |
| 모듈 보존 | 소스 구조 유지 | 세밀한 트리 셰이킹 | 파일 수 많음 |
| 외부 의존성 | peer dependency | 중복 방지 | 소비자 설치 부담 |

React 같은 프레임워크는 `peerDependencies` 로 두고 번들에 포함하지 않습니다. 포함하면 소비자 앱에 React가 두 벌 생겨 훅이 깨집니다. 반대로 작은 유틸리티는 번들에 포함해 설치 부담을 줄일 수 있습니다.

선언 파일은 반드시 함께 배포해야 합니다. `tsc --emitDeclarationOnly` 로 `.d.ts` 를 만들거나, tsdown·rollup-plugin-dts 같은 도구로 번들합니다. `package.json` 의 `types` 와 `exports.types` 가 실제 파일을 가리키는지 확인하세요.

```json
{
  "files": ["dist"],
  "types": "./dist/index.d.ts",
  "sideEffects": false
}
```

`files` 는 npm 패키지에 포함할 경로를 제한합니다. `src` 와 테스트를 함께 배포하면 패키지가 커지고 내부 구현이 노출됩니다. 배포 전에 `npm pack --dry-run` 으로 실제 포함 파일을 확인하는 습관이 좋습니다.

## 실무에서는

**번들 크기는 예산으로 관리하세요.** PR마다 번들 크기를 측정하고, 일정 비율 이상 증가하면 경고합니다. `size-limit` 이나 CI 스크립트로 entry별 gzip 크기를 기록합니다. "나중에 줄이자"는 결정은 거의 실행되지 않습니다.

**소스맵은 비공개로 업로드하세요.** `hidden` 소스맵을 만들어 오류 수집 서비스에만 올리고, CDN에는 `.map` 을 두지 않습니다. `sourcesContent` 포함 여부와 내부 URL 노출을 확인합니다.

**트리 셰이킹은 소비자 설정에 달려 있습니다.** 라이브러리가 ESM으로 배포되어도 소비자가 CJS로 가져오면 최적화가 제한됩니다. `sideEffects` 를 정확히 표시하고, `exports` 의 `import` 조건을 제공하세요.

**`tsc` 와 번들러의 모듈 해석을 맞추세요.** `paths` 별칭을 쓰면 `tsconfig` 와 번들러 설정을 둘 다 갱신해야 합니다. 한쪽만 바뀌면 IDE는 통과하지만 빌드가 실패합니다.

**동적 import는 청크 경계입니다.** `import("./admin")` 은 별도 파일을 만들고, 필요할 때 로드합니다. 라우트 단위 분할은 초기 로드에 효과가 큽니다. 다만 청크가 너무 많아지면 요청 수가 늘어나므로, 핵심 경로는 하나로 유지합니다.

**빌드 재현성을 확인하세요.** 같은 커밋에서 두 번 빌드했을 때 해시가 같은지, `node_modules` 를 지웠을 때도 같은 결과가 나오는지 확인합니다. 환경 변수나 시각이 번들에 들어가면 재현성이 깨집니다.

## 정리

- 번들러는 resolve → transform → graph → tree shaking → chunk → emit 순서로 동작합니다.
- `tsc` 는 타입 검사와 선언 출력을 담당하고, 번들·트리 셰이킹은 번들러가 담당합니다.
- 트리 셰이킹은 정적 ESM과 정확한 `sideEffects` 선언에 의존합니다. `false` 는 부수 효과 모듈을 지울 수 있습니다.
- 소스맵은 생성 위치를 원본으로 되돌립니다. `linked` 는 주석까지, `hidden` 은 비공개 업로드에 적합합니다.
- `exports` 맵으로 ESM/CJS를 분기할 수 있지만, 이중 패키지 위험과 상태 분리를 검토해야 합니다.
- 라이브러리는 선언 파일·`files`·peer dependency를 함께 설계해야 합니다.

실습(`exercise.ts`)에서는 esbuild를 호출해 트리 셰이킹 설정별 번들 크기와 포함 모듈을 비교합니다. 채점은 사용하지 않는 함수 제거, 부수 효과 유지, `sideEffects: false` 의 위험을 확인합니다.

## 다음 강의 예고

번들과 배포 형태를 정했다면, 다음 강의 [린트와 포맷](/courses/typescript/08-tooling-architecture/03-lint-format)에서는 코드 품질을 자동으로 유지하는 방법을 다룹니다. ESLint의 타입 인지 규칙과 Biome·Oxlint의 속도 trade-off, 자동 수정, CI에서 경고를 실패로 바꾸는 전략을 비교합니다.

## 더 읽을거리

- [esbuild — Build API](https://esbuild.github.io/api/)
- [esbuild — Tree shaking](https://esbuild.github.io/api/#tree-shaking)
- [Node.js — Source map support](https://nodejs.org/api/cli.html#--enable-source-maps)
- [Node.js — Packages and exports](https://nodejs.org/api/packages.html#package-entry-points)
- [TypeScript — Publishing](https://www.typescriptlang.org/docs/handbook/declaration-files/publishing.html)
