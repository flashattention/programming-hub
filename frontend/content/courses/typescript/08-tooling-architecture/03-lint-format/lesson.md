---
title: "린트와 포맷"
summary: "린트·포맷·타입 검사를 역할별로 나누고, ESLint flat config와 타입 인지 규칙이 무엇을 잡는지 정리합니다. Biome·Oxlint의 속도 trade-off, 억제 주석의 수명 관리, 경고 예산(baseline)으로 CI를 안정시키는 방법을 실습합니다."
duration: 55
level: 중급
tags: [typescript, eslint, biome, oxlint, prettier, lint, ci]
requiresKey: false
objectives:
  - "린트·포맷·타입 검사의 역할을 구분하고 각 도구에 맞는 책임을 배분할 수 있다"
  - "ESLint flat config와 typescript-eslint 의 타입 인지 규칙이 필요한 상황을 설명할 수 있다"
  - "Biome·Oxlint 같은 고속 도구의 장단점을 비교해 프로젝트에 맞게 선택할 수 있다"
  - "억제 주석과 경고 예산을 설계해 기존 부채를 관리하면서 새 문제를 막을 수 있다"
  - "에디터·pre-commit·CI에서 같은 검사를 일관되게 실행하는 파이프라인을 구성할 수 있다"
---

## 왜 필요한가요?

코드 리뷰에서 "여기 세미콜론 빠졌어요", "따옴표 스타일이 달라요" 같은 대화가 반복되면 정작 중요한 설계 논의에 쓸 시간이 줄어듭니다. 반대로 스타일을 전혀 맞추지 않으면 diff가 지저분해지고, 사소한 실수가 운영 장애로 이어집니다. 린트와 포맷은 이 두 문제를 자동화로 해결하는 도구입니다.

하지만 도구를 많이 붙인다고 품질이 좋아지지는 않습니다. 같은 문제를 ESLint와 Prettier가 동시에 잡으려다 설정이 충돌하고, 타입 검사와 린트가 서로 다른 결과를 내며, 경고가 수천 개 쌓여 아무도 읽지 않는 상태가 됩니다. 현업에서 중요한 것은 **무엇을 어디서 잡을지 정하는 일**입니다.

이번 강의에서는 다음 질문에 답합니다.

- 포맷터와 린터의 경계는 어디인가?
- 타입 검사가 잡는 오류를 린트가 또 잡아야 하는가?
- 타입 인지(type-aware) 린트는 왜 느리고, 언제 켜야 하는가?
- 기존 경고 부채를 유지하면서 새 경고를 막으려면 어떻게 해야 하는가?

## 핵심 개념 1: 린트·포맷·타입 검사의 분업

세 도구는 목적이 다릅니다.

| 도구 | 질문 | 예 | 실패했을 때 |
|---|---|---|---|
| 포맷터 | "같은 의미를 같은 모양으로 썼는가?" | 들여쓰기, 따옴표, 줄바꿈 | 자동 수정 |
| 린터 | "위험하거나 일관되지 않은 패턴인가?" | `any`, floating promise, 미사용 변수 | 경고·오류 |
| 타입 검사 | "타입이 맞는가?" | `string` 에 `number` 대입 | 컴파일 실패 |

포맷터는 **의미를 바꾸지 않는** 변환만 합니다. 그래서 거의 항상 자동 수정할 수 있고, CI에서는 "포맷되지 않은 파일이 있는가"만 확인하면 됩니다. 린터는 의미에 가까운 판단을 하므로 자동 수정이 안전하지 않은 경우가 많습니다. 타입 검사는 프로그램 전체의 타입 관계를 보므로 가장 무겁지만, 가장 정확한 오류를 잡습니다.

```mermaid
flowchart LR
    A["소스"] --> B["포맷터"]
    B --> C["린터"]
    C --> D["타입 검사"]
    D --> E["테스트"]
    B -->|자동 수정| A
    C -->|안전한 수정만| A
    D -->|타입 오류| F["실패"]
```

이 순서에는 이유가 있습니다. 포맷을 먼저 맞추면 린트 diff가 안정되고, 린트를 통과한 코드만 타입 검사로 넘기면 오류 메시지가 덜 섞입니다. 물론 CI에서는 각 단계를 독립적으로 실행해 어느 단계에서 실패했는지 명확히 보여 주는 편이 좋습니다.

> [!TIP]
> "포맷 규칙을 린트 규칙으로 넣지 마세요." ESLint의 스타일 규칙과 Prettier가 같은 파일을 두 번 고치면 충돌합니다. 스타일은 포맷터에 맡기고, 린터는 버그 가능성과 일관성에 집중합니다.

## 핵심 개념 2: ESLint flat config와 타입 인지 규칙

ESLint는 버전 9부터 **flat config**(`eslint.config.js`)를 기본으로 사용합니다. 기존 `.eslintrc` 의 `extends` 체인 대신, 설정 객체 배열을 조합합니다.

```js
// eslint.config.js
import js from "@eslint/js";
import tseslint from "typescript-eslint";

export default tseslint.config(
  js.configs.recommended,
  ...tseslint.configs.recommendedTypeChecked,
  {
    languageOptions: {
      parserOptions: {
        projectService: true,
        tsconfigRootDir: import.meta.dirname,
      },
    },
    rules: {
      "@typescript-eslint/no-floating-promises": "error",
      "@typescript-eslint/no-misused-promises": "error",
      "@typescript-eslint/consistent-type-imports": "warn",
    },
  },
);
```

`recommendedTypeChecked` 는 이름 그대로 **타입 정보가 필요한 규칙**을 포함합니다. 대표적으로 다음을 잡습니다.

- `no-floating-promises`: `async` 함수를 `await` 없이 호출해 오류를 놓치는 코드
- `no-misused-promises`: `onClick={async () => ...}` 처럼 Promise를 반환하면 안 되는 위치
- `await-thenable`: `await` 가 의미 없는 값에 붙은 코드
- `no-unnecessary-type-assertion`: 타입 검사기가 이미 아는 단언

이 규칙들은 단순한 텍스트 패턴으로는 정확히 판별할 수 없습니다. 호출 대상이 Promise를 반환하는지, `onClick` 의 기대 타입이 무엇인지 알아야 하기 때문입니다. 그래서 ESLint는 TypeScript 컴파일러의 타입 정보를 빌려 씁니다.

```ts
// 타입 정보가 있어야 잡을 수 있는 예
async function save(): Promise<void> {}

function onClick() {
  save(); // no-floating-promises
}

const handler = async () => {}; // no-misused-promises (이벤트 핸들러 위치)
```

대가는 속도입니다. 프로젝트 전체의 타입 프로그램을 만들어야 하므로, 파일 단위 린트보다 훨씬 느립니다. 그래서 보통 **로컬에서는 빠른 규칙만, CI에서는 타입 인지 규칙 전체**를 돌리거나, 변경된 파일에만 타입 인지 린트를 적용합니다. `projectService` 는 이 비용을 줄이기 위한 설정이지만, 모노레포에서는 `tsconfig` 구성에 따라 체감 차이가 큽니다.

> [!IMPORTANT]
> TypeScript 7.0은 2026년 7월에 배포되었고, 7.0에는 기존 JavaScript 기반 컴파일러 API가 포함되지 않았습니다. typescript-eslint처럼 컴파일러 API를 직접 쓰는 도구는 한동안 TypeScript 6와 나란히 실행해야 할 수 있습니다. 공식 블로그는 `@typescript/typescript6` 패키지와 npm 별칭으로 병행 설치하는 방법을 안내합니다. 팀에서 TypeScript 7로 올릴 때는 린트 도구의 지원 현황을 먼저 확인하세요.

타입 전용 import를 값 import와 구분하는 것도 린트가 도와줍니다. `consistent-type-imports` 는 타입으로만 쓰이는 바인딩을 `import type` 으로 바꿉니다.

```ts
// before
import { Order, createOrder } from "./orders.js";

// after
import type { Order } from "./orders.js";
import { createOrder } from "./orders.js";
```

이 규칙은 단순한 스타일이 아닙니다. `verbatimModuleSyntax` 나 Node의 타입 지우기 실행 환경에서는 타입만 있는 바인딩을 값처럼 import하면 런타임 오류가 납니다. 린트가 이 차이를 자동으로 잡아 주면, 빌드 도구를 바꿀 때 생기는 사고를 줄일 수 있습니다.

규칙을 고를 때는 "이 규칙이 막는 버그가 우리 코드에서 실제로 발생했는가"를 기준으로 삼습니다. 발생하지 않은 버그를 상상해 규칙을 수십 개 켜면, 예외 주석만 늘어납니다. 반대로 `no-floating-promises` 처럼 비동기 코드에서 조용히 실패하는 패턴은 초기에 반드시 켜는 편이 좋습니다.

## 핵심 개념 3: Biome·Oxlint와 속도 trade-off

ESLint + Prettier 조합은 생태계가 넓지만, 도구가 여러 개고 설정이 복잡합니다. Biome과 Oxlint는 Rust 기반으로 빠르게 동작하며, 린트와 포맷을 하나의 도구로 묶거나 더 적은 설정을 지향합니다.

| 항목 | ESLint + Prettier | Biome | Oxlint |
|---|---|---|---|
| 언어 | JavaScript | Rust | Rust |
| 강점 | 방대한 플러그인, 타입 인지 규칙 | 린트·포맷 통합, 빠른 시작 | 매우 빠른 린트, ESLint 호환 규칙 |
| 타입 인지 | typescript-eslint로 지원 | 도구·버전별 지원 범위 확인 필요 | 지원 범위 확인 필요 |
| 마이그레이션 | 표준 | 설정 변환 도구 제공 | 일부 규칙 자동 매핑 |
| 적합한 경우 | 복잡한 규칙, 기존 생태계 | 새 프로젝트, 단일 도구 선호 | 대규모 코드베이스의 빠른 피드백 |

도구 선택에서 흔한 실수는 "가장 빠른 도구"를 무조건 고르는 것입니다. 타입 인지 규칙이 없으면 `no-floating-promises` 같은 중요한 버그를 놓칠 수 있습니다. 반대로 모든 규칙을 타입 인지로 돌리면 CI가 느려집니다. 현실적인 전략은 **역할을 나누는 것**입니다.

1. 포맷은 Biome이나 Prettier 한 도구로 고정합니다.
2. 빠른 린트(Oxlint 또는 ESLint의 비타입 규칙)를 에디터와 pre-commit에 둡니다.
3. 타입 인지 규칙은 CI에서 변경 파일 또는 전체에 대해 실행합니다.
4. 타입 검사(`tsc --noEmit`)는 별도 단계로 유지합니다.

도구를 두 개 쓰면 설정 중복이 생기므로, 공통 규칙은 공유 설정 패키지로 묶는 편이 좋습니다. 모노레포에서는 루트 설정을 `extends` 하고 패키지별 예외만 둡니다.

## 핵심 개념 4: 억제 주석과 부채 관리

린트를 도입하면 기존 코드에서 경고가 쏟아집니다. 이때 두 가지 극단이 있습니다. 하나는 모든 경고를 무시하도록 규칙을 끄는 것이고, 다른 하나는 수천 개 경고를 한 번에 고치려다 릴리스가 멈추는 것입니다. 좋은 전략은 **부채를 측정하고, 새 부채를 막는 것**입니다.

### 억제 주석

특정 줄에서만 규칙을 끄려면 억제 주석을 씁니다.

```ts
// eslint-disable-next-line @typescript-eslint/no-explicit-any -- 외부 SDK 타입이 any 입니다
const payload: any = response.body;
```

주석에는 반드시 **이유**를 남깁니다. 이유가 없으면 6개월 뒤에 이 예외가 왜 필요한지 아무도 모릅니다. 팀 규칙으로 "억제 주석에는 `-- 이유` 를 붙인다"를 정하고, 이유 없는 주석을 잡는 메타 규칙을 두세요.

억제는 **줄 단위**로 좁게 씁니다. 파일 전체를 끄는 `/* eslint-disable */` 는 최후의 수단입니다. 파일 전체 예외가 필요하면 `overrides` 로 파일을 명시하고, 만료일이나 이슈 번호를 주석에 남깁니다.

```ts
// 나쁜 예: 파일 전체에서 규칙을 끔
/* eslint-disable @typescript-eslint/no-explicit-any */
```

### 경고 예산(baseline)

기존 경고를 한 번에 0으로 만들기 어렵다면, 현재 개수를 **baseline** 으로 저장하고 "줄어들거나 같으면 통과, 늘어나면 실패"로 규칙을 정합니다.

```json
{
  "no-console": 12,
  "no-explicit-any": 34,
  "no-floating-promises": 0
}
```

새 코드가 `no-console` 을 하나 추가하면 13이 되어 실패합니다. 기존 12개는 그대로 허용되므로 점진적으로 줄일 수 있습니다. baseline 은 코드와 함께 버전 관리하고, 경고를 줄였을 때 갱신합니다.

```mermaid
flowchart TD
    A["현재 린트 결과"] --> B["규칙별 개수 집계"]
    B --> C{"baseline 과 비교"}
    C -->|감소·동일| D["통과"]
    C -->|증가| E["실패: 새 경고를 고치세요"]
    B --> F{"error 심각도"}
    F -->|1개 이상| E
```

> [!WARNING]
> baseline 을 "영구 면제"로 쓰면 부채가 고정됩니다. 릴리스마다 목표치를 정해 조금씩 낮추고, `no-floating-promises` 처럼 버그와 직결되는 규칙은 처음부터 baseline 0으로 시작하세요.

## 핵심 개념 5: 에디터·pre-commit·CI

같은 검사를 세 곳에서 실행하되, 목적을 다르게 둡니다.

| 위치 | 목적 | 범위 | 속도 |
|---|---|---|---|
| 에디터 | 즉시 피드백 | 현재 파일 | 수백 ms |
| pre-commit | 커밋 전 실수 방지 | staged 파일 | 수 초 |
| CI | 기준 강제 | 전체 또는 변경 영향 | 수 분 |

에디터에서는 저장 시 포맷과 빠른 린트만 실행합니다. 타입 인지 린트를 저장할 때마다 돌리면 편집이 느려집니다. pre-commit에는 `lint-staged` 로 staged 파일만 검사합니다. CI에서는 전체를 돌리되, 캐시와 변경 감지를 활용합니다.

```json
{
  "lint-staged": {
    "*.{ts,tsx}": ["biome check --write", "eslint --max-warnings=0"],
    "*.{json,md}": ["biome format --write"]
  }
}
```

`--max-warnings=0` 은 경고도 실패로 바꿉니다. 경고를 "나중에 보자"로 두면 쌓이기 때문입니다. 다만 baseline 을 쓰는 규칙은 별도 스크립트에서 개수를 비교하고, 이 플래그는 신규 규칙에만 적용하는 식으로 조합할 수 있습니다.

CI 시간이 길다면 린트 캐시를 사용합니다. ESLint는 `--cache` 로 파일별 결과를 저장하고, 변경되지 않은 파일은 건너뜁니다. 캐시 키에는 린트 설정과 플러그인 버전이 포함되어야 합니다. 설정을 바꿨는데 캐시가 이전 결과를 돌려주면 "왜 CI는 통과하는데 로컬은 실패하지?"라는 혼란이 생깁니다. CI에서는 캐시 디렉터리를 명시하고(`--cache-location`), 설정 파일 해시를 키에 넣거나 설정 변경 시 캐시를 무효화하세요. 캐시는 속도를 위한 것이지, 검사를 생략하기 위한 것이 아닙니다.

CI에서는 린트 결과를 파일로 남겨 코드 리뷰에 표시하면 좋습니다. SARIF 형식으로 출력하면 GitHub 코드 스캔에 연결할 수 있습니다.

## 실무에서는

**새 프로젝트.** 포맷터 하나, 린터 하나, `tsc --noEmit` 하나로 시작합니다. 규칙을 수백 개 켜기보다 `no-floating-promises`, `no-misused-promises`, `consistent-type-imports`, `no-explicit-any` 정도로 핵심을 잡습니다. 규칙은 나중에 추가할 수 있지만, 처음부터 너무 많으면 개발 속도가 떨어집니다.

**레거시 프로젝트.** 먼저 현재 경고 수를 측정합니다. 그다음 `error` 규칙은 즉시 고치고, `warning` 규칙은 baseline 으로 동결합니다. 파일 단위 예외는 목록을 만들어 관리하고, 분기마다 10%씩 줄이는 목표를 세웁니다.

**모노레포.** 루트에 공통 설정을 두고 각 패키지가 상속합니다. 패키지별로 프레임워크 규칙(React, Next.js)을 추가합니다. `turbo lint` 처럼 태스크로 묶어 변경된 패키지만 검사합니다.

**타입 인지 린트의 비용.** CI에서 타입 인지 린트가 10분 이상 걸린다면, 변경 파일만 대상으로 돌리거나 `projectService` 설정을 점검합니다. 그래도 느리면 PR에서는 빠른 규칙만, main 브랜치에서 전체를 돌리는 2단계 전략을 씁니다.

**포맷 변경은 별도 PR로.** 포맷터 도입이나 규칙 변경은 코드 로직 변경과 섞지 않습니다. 전체 파일이 바뀌어 리뷰가 불가능해지기 때문입니다. "포맷만" PR을 먼저 병합하고, 그다음 기능 PR을 올립니다.

**도구 버전 고정.** 린트 도구는 규칙 기본값이 바뀌면 결과가 달라집니다. `package.json` 에 정확한 버전을 고정하고, 업그레이드는 별도 PR에서 전체 diff를 확인합니다.

## 정리

- 포맷터는 의미를 바꾸지 않는 스타일, 린터는 위험한 패턴, 타입 검사는 타입 관계를 담당합니다.
- ESLint flat config는 설정 객체 배열로 구성하고, 타입 인지 규칙은 컴파일러의 타입 정보를 사용합니다.
- 타입 인지 린트는 강력하지만 느리므로 실행 위치와 범위를 나눕니다.
- Biome·Oxlint는 빠르지만 타입 인지 규칙 지원 범위를 확인해야 합니다.
- 억제 주석에는 이유를 붙이고, 파일 전체 예외는 최후의 수단으로 둡니다.
- 경고 예산(baseline)으로 기존 부채를 동결하고 새 경고를 막습니다.
- 에디터·pre-commit·CI는 같은 규칙을 다른 범위와 속도로 실행합니다.

실습(`exercise.ts`)에서는 설정 가능한 미니 린터를 구현합니다. 규칙별 심각도, 억제 주석의 이유 검사, 안전한 자동 수정까지 직접 만들면서 린트 엔진의 동작을 확인합니다.

## 다음 강의 예고

코드 스타일과 버그 패턴을 자동화했다면, 다음 강의 [라이브러리 API 설계](/courses/typescript/08-tooling-architecture/04-library-api-design)에서는 외부에 공개하는 타입 계약을 설계합니다. `exports` 맵, 선언 파일, 버전 관리, 타입 테스트를 통해 소비자의 컴파일을 깨뜨리지 않는 방법을 다룹니다.

## 더 읽을거리

- [ESLint — Flat Config](https://eslint.org/docs/latest/use/configure/configuration-files)
- [typescript-eslint — Typed Linting](https://typescript-eslint.io/getting-started/typed-linting/)
- [Biome — Linter](https://biomejs.dev/linter/)
- [Oxlint — Documentation](https://oxc.rs/docs/guide/usage/linter)
- [TypeScript 7.0 발표](https://devblogs.microsoft.com/typescript/announcing-typescript-7-0/)
