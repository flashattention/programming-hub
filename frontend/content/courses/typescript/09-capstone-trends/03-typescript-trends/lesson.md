---
title: "TypeScript 최신 트렌드"
summary: "2026년 12월 기준 TypeScript 생태계를 정리합니다. TypeScript 7 네이티브 컴파일러와 7.1의 API 복귀, Node의 타입 지우기 실행, ECMAScript 2026, AI 에이전트·MCP 시대의 타입 안전성, 번들러·린트 도구의 방향을 확인합니다."
duration: 60
level: 중급
tags: [typescript, typescript-7, node, ecmascript-2026, ai-agents, mcp, trends]
requiresKey: false
objectives:
  - "TypeScript 7 네이티브 컴파일러의 성능·기본값 변화와 마이그레이션 위험을 설명할 수 있다"
  - "Node의 타입 지우기 실행이 지원하는 문법과 한계를 구분하고 빌드 전략을 선택할 수 있다"
  - "ECMAScript 2026에 포함된 기능과 2027로 밀린 기능을 구분할 수 있다"
  - "MCP·AI SDK 시대에 도구 경계의 타입 안전성이 왜 중요한지 설명할 수 있다"
  - "번들러·린트·모노레포 도구의 방향을 비교하고 다음에 배울 우선순위를 정할 수 있다"
---

## 왜 필요한가요?

TypeScript 생태계는 2026년에 큰 전환점을 지났습니다. 컴파일러가 Go로 다시 쓰였고, Node는 TypeScript 파일을 직접 실행하기 시작했으며, ECMAScript 2026에는 오래 기다린 유틸리티가 들어왔습니다. AI 에이전트는 도구 호출을 표준화하면서 "타입이 곧 안전장치"가 되는 영역을 넓혔습니다.

이 변화는 일상적인 코드 작성법을 조금씩 바꿉니다. `tsc` 가 빨라졌다고 해서 타입 설계가 쉬워지는 것은 아니고, Node가 타입을 지워 실행한다고 해서 타입 검사가 필요 없어지는 것도 아닙니다. 오히려 **어디서 검사하고 어디서 실행하는지**를 더 명확히 나눠야 합니다.

이번 강의는 뉴스 요약이 아니라 판단 기준입니다. 새 버전을 언제 도입할지, 어떤 도구를 유지할지, 무엇을 먼저 배울지 결정할 수 있도록 2026년 12월의 상황을 정리합니다.

> [!NOTE]
> 이 글은 2026년 12월 13일 기준으로 확인한 내용입니다. TypeScript 7.0과 7.1 RC는 공식 발표를 참고했고, 일부 생태계 수치·날짜는 2차 보도에 기반하므로 도입 전에 공식 문서를 다시 확인하세요. 확인하지 못한 항목은 "가정" 또는 "예시"로 표시합니다.

## 핵심 개념 1: TypeScript 7 네이티브 컴파일러

TypeScript 7.0은 2026년 7월 8일 공식 발표되었습니다. 기존 JavaScript 코드베이스를 Go로 포팅한 네이티브 컴파일러로, 공식 발표에 따르면 전체 빌드에서 **8배에서 12배** 빠른 속도를 보입니다. VS Code 코드베이스는 125.7초에서 10.6초로 줄었고, 메모리 사용량도 6~26% 감소했습니다.

```mermaid
flowchart LR
    A["TypeScript 소스"] --> B["scanner / parser"]
    B --> C["binder"]
    C --> D["checker"]
    D --> E["emitter"]
    D --> F["LSP 서버"]
    D --> G[".d.ts 생성"]
```

빠른 이유는 단순히 언어를 바꾼 것이 아니라 **공유 메모리 멀티스레딩**을 활용하기 때문입니다. 파싱·타입 검사·출력을 병렬화하고, `--checkers`·`--builders` 로 병렬 수준을 조정합니다. `--singleThreaded` 는 디버깅이나 자원이 제한된 환경에서 유용합니다.

하지만 7.0에는 중요한 제약이 있었습니다. **기존 JavaScript 기반 컴파일러 API가 포함되지 않았습니다.** typescript-eslint, Volar, 일부 번들러 플러그인은 컴파일러 API에 의존하므로, TypeScript 7.0만으로는 동작하지 않을 수 있습니다. 공식 발표는 `@typescript/typescript6` 패키지와 npm 별칭으로 6.0과 7.0을 병행 설치하는 방법을 안내합니다.

```json
{
  "devDependencies": {
    "@typescript/native": "npm:typescript@^7.0.2",
    "typescript": "npm:@typescript/typescript6@^6.0.2"
  }
}
```

2026년 12월 4일에는 TypeScript 7.1 RC가 발표되었습니다. 공식 블로그에 따르면 7.1은 모듈형 컴파일러 API(`typescript/sync`, `typescript/async`, `typescript/ast` 등)를 복원하고, `--target es2026` 을 안정화하며, Vue·Svelte·Astro용 콘텐츠 매퍼를 개선합니다. 실험적 WebAssembly 패키지도 언급되었습니다. 7.1이 정식 배포되면 도구 생태계가 다시 7.x로 올라올 가능성이 큽니다.

### 기본값 변화

TypeScript 7은 6.0의 기본값을 이어받습니다. 새 프로젝트나 마이그레이션에서 확인할 항목은 다음과 같습니다.

| 옵션 | TypeScript 7 기본값 | 영향 |
|---|---|---|
| `strict` | `true` | 암묵적 any·null 검사가 기본 |
| `module` | `esnext` | CommonJS 프로젝트는 명시 필요 |
| `target` | esnext 직전 안정 버전 | 출력 문법 수준 |
| `noUncheckedSideEffectImports` | `true` | 부수 효과 import 검사 강화 |
| `rootDir` | `./` | `src` 구조는 명시 권장 |
| `types` | `[]` | 전역 타입은 직접 나열 |

하드 오류가 된 항목도 있습니다. `target: es5`, `downlevelIteration`, `moduleResolution: node/node10/classic`, `module: amd/umd/systemjs/none`, `baseUrl` 은 더 이상 동작하지 않습니다. `esModuleInterop` 과 `allowSyntheticDefaultImports` 를 `false` 로 둘 수 없고, `alwaysStrict` 도 항상 true입니다.

▶ `examples/03_ts7_migration.ts` 에서 레거시 tsconfig를 감사하고 자동 마이그레이션하는 코드를 실행해 보세요. 오류 7건이 0건이 되는 과정을 확인할 수 있습니다.

## 핵심 개념 2: 타입 지우기 실행

Node는 TypeScript 문법을 **변환하지 않고 타입만 지워** 실행하는 기능을 제공합니다. Node 문서 기준으로 타입 지우기는 Stable이며, `node file.ts` 로 실행할 수 있습니다. 단, Node는 `tsconfig.json` 을 읽지 않고 타입 검사도 하지 않습니다.

```mermaid
flowchart TD
    A[".ts 파일"] --> B{"erasable syntax only?"}
    B -->|예| C["타입을 공백으로 치환"]
    C --> D["Node 실행"]
    B -->|아니요| E["enum · 값 namespace · 매개변수 프로퍼티"]
    E --> F["변환기 필요 (tsx, esbuild 등)"]
```

지원되지 않는 대표 문법은 다음과 같습니다.

| 문법 | 이유 | 대안 |
|---|---|---|
| `enum` | 런타임 객체 생성 | `as const` 객체 + 유니온 |
| 값을 내보내는 `namespace` | 런타임 스코프 생성 | ESM 모듈 |
| 생성자 매개변수 프로퍼티 | 생성자 본문 변환 필요 | 필드 선언 + 대입 |
| `import x = require()` | CommonJS 전용 변환 | ESM `import` |
| `.tsx` | JSX 변환 필요 | 별도 변환기 |
| 데코레이터 | 아직 표준 변환 단계 | 프레임워크 변환기 |

또한 import 경로에 확장자가 필요하고, 타입만 가져올 때는 `import type` 을 써야 합니다. `node_modules` 안의 TypeScript 파일은 기본적으로 실행하지 않습니다. 모노레포의 private 워크스페이스는 예외 플래그가 있지만, 배포 패키지에 `.ts` 를 넣는 것은 권장되지 않습니다.

```ts
// Node 타입 지우기에서 동작
import type { Order } from "./types.ts";
const order: Order = { id: "A-1", amount: 12000 };

// 동작하지 않음 — 변환 필요
enum Status { Paid, Shipped }
```

타입 지우기 실행은 개발·스크립트·일부 백엔드에서 빌드 단계를 줄여 줍니다. 하지만 **타입 검사를 대체하지 않습니다.** CI에서 `tsc --noEmit` 을 반드시 유지하고, `erasableSyntaxOnly`·`verbatimModuleSyntax` 를 켜서 실행 모델과 코드 스타일을 맞추세요.

> [!IMPORTANT]
> 이 저장소의 Node 22 샌드박스는 TypeScript 지원 없이 컴파일되어 있을 수 있습니다. `examples/02_type_stripping.ts` 는 `process.features.typescript` 를 확인해 실행 프로브를 건너뛰고, 정적 분석 결과만 보여 줍니다. 실제 런타임에서는 버전과 빌드 옵션을 먼저 확인하세요.

## 핵심 개념 3: ECMAScript 2026

ECMAScript 2026은 2026년 6월 30일 확정되었습니다. 여러 2차 보도가 공통으로 언급하는 7개 기능은 다음과 같습니다.

| 기능 | 설명 | 실무 활용 |
|---|---|---|
| `Array.fromAsync` | 비동기 이터러블을 배열로 | 스트림·페이지 수집 |
| `Error.isError` | 오류 객체 판별 | `instanceof` 경계 보완 |
| `Math.sumPrecise` | 정밀 합계 | 금액·통계 누적 |
| `Uint8Array` base64/hex | 바이너리 ↔ Base64·16진수 | 파일·토큰·해시 처리 |
| `Iterator.concat` | 이터레이터 연결 | 지연 평가 파이프라인 |
| `Map/WeakMap.getOrInsert` | 없으면 삽입 후 반환 | 카운터·캐시 |
| `JSON.parse` 원본 텍스트 접근 | `JSON.rawJSON` 포함 | 정밀 숫자·원문 보존 |

Temporal과 `using`(명시적 자원 관리)은 2026년 컷오프를 넘겨 **ES2027** 로 예정되었습니다. “Temporal이 ES2026에 들어왔다”는 글을 본다면, 확정 연도를 다시 확인하세요.

```ts
// ES2026 이전 환경을 위한 폴백
const sum = Math.sumPrecise?.([1e17, 1, -1e17]) ?? compensatedSum([1e17, 1, -1e17]);
```

런타임 지원은 버전마다 다릅니다. 새 API를 바로 쓰기 전에 기능 감지와 폴백을 두거나, 트랜스파일·폴리필 전략을 정해야 합니다. 특히 Node LTS와 브라우저의 지원 시점이 다르므로, 라이브러리라면 소비자 환경을 기준으로 판단하세요.

▶ `examples/01_es2026_features.ts` 에서 기능 감지와 폴백을 실행해 보세요. 이 샌드박스에서는 `Array.fromAsync` 와 `JSON.rawJSON` 은 있고, `Math.sumPrecise`·`Error.isError`·`Uint8Array` base64는 없어 폴백이 사용됩니다.

## 핵심 개념 4: AI 에이전트와 TypeScript

2025~2026년의 큰 변화는 AI 에이전트가 **도구를 호출하는 애플리케이션**이 되었다는 점입니다. MCP는 도구·리소스·프롬프트를 표준화했고, TypeScript SDK로 서버를 만들 수 있습니다. AI SDK와 에이전트 프레임워크는 도구 호출·구조화 출력·스트리밍을 1급 기능으로 다룹니다.

이 영역에서 TypeScript의 역할은 두 가지입니다.

1. **도구 경계의 스키마**: 모델이 만든 인자를 zod로 검증하고, 구조화된 출력을 돌려줍니다.
2. **애플리케이션의 안전장치**: 도구 결과를 데이터로 취급하고, 권한·한도·확인 절차를 코드로 강제합니다.

```ts
// 모델이 만든 인자라고 해서 믿지 않는다.
const parsed = RefundInput.safeParse(modelArguments);
if (!parsed.success) return toolError("입력이 올바르지 않습니다");
if (parsed.data.amount > LIMIT && !parsed.data.approvalCode) {
  return toolError("승인 코드가 필요합니다");
}
```

에이전트 프레임워크의 API는 빠르게 바뀝니다. 특정 버전의 클래스 이름을 외우기보다, **도구 스키마·확인 절차·관측 가능성**이라는 원칙을 기억하세요. 프레임워크를 바꿔도 이 원칙은 유지됩니다.

> [!WARNING]
> AI가 생성한 코드나 도구 인자를 타입 단언(`as`)으로 통과시키지 마세요. 타입은 컴파일 시점의 약속일 뿐이며, 런타임 값은 별도로 검증해야 합니다. 프롬프트 인젝션은 도구 결과를 통해 정책을 바꾸려 시도할 수 있습니다.

## 핵심 개념 5: 생태계 지도와 학습 우선순위

2026년 12월의 도구 지형을 계층으로 정리하면 다음과 같습니다.

```mermaid
flowchart TD
    L["언어: TypeScript 7.0 / 7.1 RC"] --> R["런타임: Node 26 LTS, Deno, Bun"]
    L --> T["타입 검사: tsc --noEmit"]
    L --> B["번들러: Vite/Rolldown, esbuild, tsdown"]
    L --> Q["품질: ESLint + typescript-eslint, Biome, Oxlint"]
    L --> A["에이전트: MCP, AI SDK"]
    R --> D["배포: 컨테이너, 서버리스, 엣지"]
```

| 계층 | 2026년 방향 | 학습 우선순위 |
|---|---|---|
| 언어 | 네이티브 컴파일러, 엄격한 기본값 | 높음 |
| 런타임 | 타입 지우기, ESM 중심 | 높음 |
| 번들러 | Rust 기반 고속화, 단일 엔진 | 중간 |
| 린트 | 타입 인지 규칙과 고속 린터 병행 | 중간 |
| 에이전트 | MCP·도구 스키마·평가 | 높음 |

번들러는 Rust 기반으로 빠르게 이동하고 있습니다. Vite는 Rolldown을 기본 번들러로 통합하는 방향으로 갔고, esbuild·tsdown·Oxc도 변환·번들·린트를 나눠 맡습니다. 도구가 빨라질수록 **타입 설계와 테스트**의 상대적 중요성은 커집니다. 빌드가 10배 빨라져도 잘못된 계약은 10배 빨리 배포될 뿐입니다.

학습 우선순위는 다음과 같이 제안합니다.

1. **타입 시스템의 기초**: 판별 유니온, 제네릭, 내로잉. 도구가 바뀌어도 변하지 않습니다.
2. **경계 검증**: zod, API 계약, 도구 스키마.
3. **런타임 이해**: 이벤트 루프, ESM, 타입 지우기.
4. **도구 활용**: 번들러·린트·모노레포는 필요할 때 깊게.
5. **에이전트 설계**: MCP, 확인 절차, 평가.

## 실무에서는

**TypeScript 7 도입은 도구 호환성부터 확인하세요.** `tsc` 만 쓰는 프로젝트는 비교적 쉽게 올릴 수 있습니다. typescript-eslint, Volar, 번들러 플러그인을 쓴다면 7.1 API 또는 6.0 병행 설치가 필요합니다. CI에서 `tsc --version` 과 도구 버전을 함께 기록하세요.

**타입 지우기 실행은 개발에, 타입 검사는 CI에.** `node file.ts` 가 편하다고 `tsc --noEmit` 을 빼면 타입 오류가 런타임까지 갑니다. 실행 환경은 타입을 지울 뿐 검사하지 않습니다.

**새 ECMAScript 기능은 기능 감지와 함께.** 라이브러리라면 소비자 런타임을, 앱이라면 배포 대상 브라우저·Node 버전을 기준으로 폴리필을 결정합니다. `Math.sumPrecise` 처럼 정밀도가 중요한 기능은 폴백의 정확성도 테스트하세요.

**도구 수를 줄이세요.** 번들러·린터·포맷터·테스트 러너가 각각 설정을 가지면 유지비가 큽니다. Biome처럼 통합된 도구나, Vite처럼 개발·빌드를 묶는 도구를 검토하되, 타입 인지 린트처럼 꼭 필요한 기능은 별도로 유지합니다.

**AI 도구는 평가(eval)와 함께.** 도구 설명을 바꾸면 모델의 선택이 달라집니다. 대표 요청 세트를 만들고, 올바른 도구 선택률·인자 정확도·오류 복구율을 측정하세요. 프롬프트만 보고 품질을 판단하지 마세요.

**버전을 고정하고 업그레이드를 분리하세요.** TypeScript·Node·번들러·린트를 한 번에 올리면 문제 원인을 찾기 어렵습니다. 한 번에 하나씩, 전체 테스트와 빌드 시간을 비교하며 올립니다.

## 정리

- TypeScript 7.0은 Go 기반 네이티브 컴파일러로 8~12배 빠른 빌드를 제공하지만, 7.0에는 컴파일러 API가 없습니다.
- 7.1 RC는 모듈형 API와 ES2026 target을 추가해 도구 생태계의 복귀를 준비합니다.
- Node의 타입 지우기 실행은 `enum`·값 namespace·매개변수 프로퍼티를 지원하지 않으며, 타입 검사를 대체하지 않습니다.
- ECMAScript 2026에는 `Array.fromAsync`·`Error.isError`·`Math.sumPrecise`·`Uint8Array` base64/hex·`Iterator.concat`·`Map.getOrInsert` 등이 포함됩니다.
- Temporal과 `using` 은 ES2027로 예정되어 있습니다.
- AI 에이전트 시대에는 도구 스키마·확인 절차·관측 가능성이 타입만큼 중요합니다.
- 도구는 빨라지지만, 타입 설계와 경계 검증의 중요성은 줄어들지 않습니다.

실습(`exercise.ts`)에서는 TypeScript 7 tsconfig를 감사하고 마이그레이션합니다. 하드 오류 5건, `types`·`rootDir` 경고, 원본 불변성을 채점합니다.

## 다음 강의 예고

이 강의로 TypeScript 코스의 본문이 끝납니다. 다음 단계는 직접 만드는 것입니다. 지금까지 만든 주문 API와 MCP 서버를 확장해 인증·페이지네이션·관측성을 붙이고, 실제 배포 파이프라인에 `tsc --noEmit`, 린트, 번들 크기 예산을 연결해 보세요. 다른 코스로는 [FDE](/courses/fde)에서 서비스 통합과 운영을, [CS 네트워크](/courses/cs-network)에서 HTTP·TLS 기반을 이어서 배울 수 있습니다.

## 더 읽을거리

- [Announcing TypeScript 7.0](https://devblogs.microsoft.com/typescript/announcing-typescript-7-0/)
- [Announcing TypeScript 7.1 RC](https://devblogs.microsoft.com/typescript/announcing-typescript-7-1-rc/)
- [Node.js — Modules: TypeScript](https://nodejs.org/api/typescript.html)
- [TC39 — Finished proposals](https://github.com/tc39/proposals/blob/main/finished-proposals.md)
- [ECMAScript 2026 발표 요약 (OpenReplay)](https://blog.openreplay.com/whats-new-ecmascript-2026)
- [Model Context Protocol](https://modelcontextprotocol.io/)
- [Vercel AI SDK](https://ai-sdk.dev/)
