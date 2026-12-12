---
title: "패키지 매니저와 모노레포"
summary: "npm·pnpm·Bun의 차이를 lockfile과 설치 전략 중심으로 비교하고, 워크스페이스로 여러 패키지를 묶는 방법을 다룹니다. 의존성 드리프트와 중복 설치를 찾는 감사 코드, 위상 정렬 기반 빌드 순서, 콘텐츠 해시 캐시까지 직접 구현합니다."
duration: 55
level: 중급
tags: [typescript, npm, pnpm, bun, monorepo, turborepo, lockfile]
requiresKey: false
objectives:
  - "패키지 매니저가 lockfile·hoisting·워크스페이스를 다루는 방식을 비교하고 프로젝트에 맞는 선택을 할 수 있다"
  - "lockfile이 재현 가능한 설치를 보장하는 원리를 설명하고, 범위·무결성·버전 불일치 문제를 진단할 수 있다"
  - "워크스페이스 의존성 그래프를 위상 정렬해 빌드 순서를 계산하는 코드를 작성할 수 있다"
  - "변경된 파일에서 영향받는 패키지를 계산하고 콘텐츠 해시로 캐시 적중을 판단할 수 있다"
  - "모노레포에서 버전 정책과 릴리스 도구를 선택하고 흔한 운영 함정을 피할 수 있다"
---

## 왜 필요한가요?

신규 입사자가 로컬에서 `npm install` 을 실행했더니 테스트가 통과했습니다. 그런데 같은 커밋을 CI에서 돌리면 모듈을 찾지 못해 실패합니다. 누군가는 `react` 가 두 벌 설치되어 훅 오류를 겪고, 누군가는 존재하지 않는 패키지를 import하는데도 로컬에서만 동작합니다. 대부분은 코드 문제가 아니라 **의존성을 설치하고 해석하는 방식**의 차이에서 생깁니다.

프로젝트가 하나의 `package.json` 으로 끝나면 이런 문제가 잘 드러나지 않습니다. 하지만 앱과 라이브러리, 공용 UI, 서버, CLI가 한 저장소에 모이는 순간 이야기가 달라집니다. 패키지 매니저는 단순한 설치 도구가 아니라 **의존성 그래프와 빌드 순서를 관리하는 시스템**이 됩니다. 모노레포 도구는 그 그래프 위에서 무엇을 먼저 빌드하고 무엇을 캐시할지 결정합니다.

이번 강의에서는 도구 이름을 나열하지 않고, 다음 질문에 답하는 데 집중합니다.

- 왜 같은 `package.json` 인데 설치 결과가 달라지는가?
- `workspace:*` 는 무엇을 보장하고 무엇을 보장하지 않는가?
- 라이브러리 A가 바뀌면 앱 B를 다시 빌드해야 하는가?
- 캐시는 무엇을 입력으로 삼아야 안전한가?

## 핵심 개념 1: 패키지 매니저의 선택 기준

npm, pnpm, Bun은 모두 `package.json` 의 `dependencies` 를 읽고 레지스트리에서 패키지를 내려받습니다. 차이는 **디스크에 어떻게 배치하고, 어떤 의존성을 코드에서 볼 수 있게 하는가**입니다.

| 항목 | npm | pnpm | Bun |
|---|---|---|---|
| 기본 배치 | `node_modules` 에 중첩·호이스팅 | 전역 저장소 + 심볼릭 링크 | `node_modules` 에 배치, 자체 설치기 |
| 선언하지 않은 패키지 접근 | 호이스팅 덕에 가능한 경우가 많음 | 기본적으로 차단 | 설정에 따라 다름 |
| 워크스페이스 | `workspaces` 필드 | `pnpm-workspace.yaml` | `workspaces` 필드 |
| 잠금 파일 | `package-lock.json` | `pnpm-lock.yaml` | `bun.lock` |
| 강점 | 기본 도구, 생태계 호환성 | 엄격한 의존성, 디스크 절약 | 빠른 설치·실행, 내장 번들러 |

여기서 중요한 것은 "무엇이 더 빠른가"보다 **의존성 경계가 얼마나 엄격한가**입니다. npm의 호이스팅은 `node_modules` 를 위로 끌어올려 중복을 줄입니다. 덕분에 `package.json` 에 선언하지 않은 패키지도 import되는 경우가 생깁니다. 이를 **유령 의존성(phantom dependency)** 이라고 합니다. 로컬에서는 우연히 동작하지만, 다른 패키지가 그 의존성을 제거하거나 버전을 바꾸면 갑자기 깨집니다.

pnpm은 패키지를 전역 콘텐츠 주소 저장소에 두고, 각 패키지의 `node_modules` 에는 선언한 의존성만 심볼릭 링크합니다. 선언하지 않은 패키지를 import하면 바로 오류가 납니다. 처음에는 불편하지만, 의존성 경계가 명확해져 모노레포에서 특히 유용합니다. Bun은 설치와 실행을 한 도구로 묶고 `bun test`, `bun build` 를 제공합니다. 다만 기존 npm 생태계의 설치 후 스크립트나 네이티브 모듈 호환성을 프로젝트별로 확인해야 합니다.

> [!TIP]
> 패키지 매니저를 바꾸는 것은 취향 문제가 아닙니다. CI 캐시, 배포 스크립트, IDE, 보안 스캐너가 모두 lockfile 형식에 의존합니다. 팀 전체가 같은 도구와 같은 버전을 쓰도록 `packageManager` 필드나 Corepack 설정을 저장소에 고정하세요.

## 핵심 개념 2: lockfile과 재현 가능한 설치

`package.json` 의 `"zod": "^4.6.0"` 은 "4.6.0 이상 5.0.0 미만"이라는 **범위**입니다. 설치 시점에 레지스트리에 4.7.1이 있으면 그 버전이 설치됩니다. 그래서 `package.json` 만으로는 어제와 오늘의 설치 결과가 같다는 보장이 없습니다. 이 문제를 해결하는 것이 lockfile입니다.

lockfile은 각 의존성의 **정확한 버전, 다운로드 URL, 무결성 해시, 의존 관계**를 기록합니다. `npm ci`, `pnpm install --frozen-lockfile`, `bun install --frozen-lockfile` 은 lockfile을 변경하지 않고 그대로 설치합니다. lockfile과 `package.json` 이 어긋나면 실패합니다. 이것이 CI에서 원하는 동작입니다. CI가 조용히 새로운 버전을 설치하면, 테스트가 통과해도 배포 결과는 로컬과 달라질 수 있기 때문입니다.

```json
{
  "lockfileVersion": 3,
  "packages": {
    "node_modules/zod": {
      "version": "4.6.7",
      "integrity": "sha512-...",
      "resolved": "https://registry.npmjs.org/zod/-/zod-4.6.7.tgz"
    }
  }
}
```

lockfile을 읽을 때는 세 가지를 확인합니다.

1. **범위 충족**: `package.json` 의 범위를 lockfile 버전이 만족하는가?
2. **무결성**: `integrity` 가 있는가? 없다면 다운로드한 파일이 변조되지 않았음을 검증할 수 없습니다.
3. **완전성**: 모든 직접 의존성과 전이 의존성이 lockfile에 있는가?

범위가 `latest` 나 `*` 이면 lockfile이 있어도 다음 설치에서 다른 결과가 나올 수 있습니다. 라이브러리라면 특히 피해야 합니다. 소비자의 설치 시점에 따라 동작이 달라지기 때문입니다.

```ts
// 범위와 실제 설치 버전이 어긋나는 대표적인 상황
const manifest = { dependencies: { react: "^19.0.0" } };
const lockfile = { react: { version: "18.3.1" } };
// → package.json 만 올리고 lockfile 을 갱신하지 않음
```

이 상태에서 `npm ci` 는 실패합니다. 반대로 `npm install` 은 lockfile을 조용히 갱신할 수 있습니다. 로컬에서 `npm install` 을 습관적으로 실행하고 lockfile 변경을 커밋하지 않으면, CI와 로컬의 차이가 쌓입니다. 설치 명령을 팀 규칙으로 정하세요. 일반적으로 **로컬은 `install`, CI는 `ci`** 입니다.

lockfile을 다룰 때 함께 알아야 하는 필드가 `peerDependencies` 와 `overrides` 입니다. `peerDependencies` 는 "이 패키지를 쓰려면 호스트가 이 버전대의 패키지를 제공해야 한다"는 계약입니다. React 플러그인이 `react: ">=19"` 를 peer로 선언하면, 소비자가 React 18을 쓰는 프로젝트에서는 설치 경고가 납니다. 경고를 무시하면 런타임에서 훅이나 렌더러가 깨질 수 있습니다. `overrides`(npm)와 `pnpm.overrides` 는 전이 의존성의 버전을 강제로 올리거나 고정할 때 씁니다. 보안 패치를 빠르게 적용할 수 있지만, 라이브러리가 기대한 버전과 달라질 수 있으므로 변경 사유를 남겨야 합니다.

설치 명령도 환경별로 다릅니다. 로컬 개발에서는 lockfile을 갱신할 수 있는 `npm install` 이 편하지만, CI에서는 `npm ci` 로 고정합니다. 운영 이미지를 만들 때는 `npm ci --omit=dev` 로 개발 의존성을 제외합니다. 다만 빌드에 TypeScript나 번들러가 필요하다면 빌드 스테이지에서 설치하고, 실행 스테이지에는 산출물만 복사하는 **다단계 빌드**를 씁니다.

▶ 오른쪽 IDE의 `examples/03_lockfile_repro.ts` 를 실행해 보세요. lockfile 누락, 오래된 버전 고정, `latest` 범위를 각각 재현하고 왜 `npm ci` 가 실패해야 하는지 확인합니다.

## 핵심 개념 3: 워크스페이스

워크스페이스는 하나의 저장소 안에 여러 `package.json` 을 두고, 서로를 로컬 패키지로 연결하는 기능입니다. npm과 Bun은 루트 `package.json` 의 `workspaces` 필드를, pnpm은 `pnpm-workspace.yaml` 을 사용합니다.

```json
{
  "name": "shop",
  "private": true,
  "workspaces": ["apps/*", "packages/*"]
}
```

```json
{
  "name": "@shop/web",
  "dependencies": {
    "@shop/core": "workspace:*",
    "@shop/ui": "workspace:*"
  }
}
```

`workspace:*` 는 "레지스트리에서 찾지 말고 이 저장소의 패키지를 사용하라"는 뜻입니다. `workspace:^` 나 `workspace:~` 는 배포 시 로컬 버전을 기준으로 범위를 변환합니다. 예를 들어 로컬 버전이 1.4.2라면 `workspace:^` 는 배포되는 `package.json` 에서 `^1.4.2` 로 바뀝니다.

주의할 점은 `workspace:*` 가 **버전 호환성 검사까지 해 주지는 않는다**는 것입니다. `@shop/admin` 이 `@shop/core: "^2.0.0"` 을 선언했는데 로컬 core가 1.4.2라면, 설치 단계에서 불일치가 발생하거나 빌드 후에야 문제를 발견할 수 있습니다. 그래서 워크스페이스 패키지의 버전과 의존 범위를 함께 검사하는 감사 코드가 유용합니다.

```mermaid
flowchart TD
    W["apps/web"] --> U["@shop/ui"]
    W --> C["@shop/core"]
    U --> C
    C --> Z["zod ^4.6.0"]
    W --> R18["react ^18.3.0"]
    U --> R19["react ^19.0.0"]
    R18 --> D["중복 설치 위험"]
    R19 --> D
```

위 그래프에서 `react` 범위가 두 갈래로 갈라집니다. npm은 두 버전을 각각 설치할 수 있고, 이때 React 훅은 "서로 다른 React 인스턴스"를 보게 되어 `Invalid hook call` 이 납니다. pnpm도 버전이 다르면 별도 인스턴스를 둘 수 있습니다. 해결은 **단일 버전 정책(single version policy)** 입니다. 루트에서 `react` 버전을 고정하고, 모든 워크스페이스가 같은 범위를 쓰도록 강제합니다.

> [!WARNING]
> `workspace:*` 를 사용하는 패키지를 npm 레지스트리에 그대로 배포하면 소비자가 설치하지 못합니다. 배포 파이프라인에서 `workspace:` 범위를 실제 버전 범위로 바꾸는 단계가 필요합니다. pnpm은 `publishConfig` 와 `pnpm publish` 가 이를 처리하지만, 다른 도구는 별도 설정이 필요합니다.

## 핵심 개념 4: 빌드 그래프와 캐시

워크스페이스가 많아지면 "무엇을 먼저 빌드할 것인가"가 문제가 됩니다. `@shop/ui` 는 `@shop/core` 의 타입을 사용하므로 core의 `.d.ts` 가 먼저 생성되어야 합니다. 이 관계를 **방향 비순환 그래프(DAG)** 로 표현하고 위상 정렬합니다.

```ts
// 의존성을 먼저 방문하고, 자기 자신을 나중에 추가한다.
function visit(name: string): void {
  if (state.get(name) === "done") return;
  if (state.get(name) === "visiting") throw new Error("순환 의존성");
  state.set(name, "visiting");
  for (const dep of deps(name)) visit(dep);
  state.set(name, "done");
  order.push(name);
}
```

순환이 있으면 빌드 순서를 정할 수 없습니다. 패키지 A가 B를, B가 A를 의존하면 둘 다 상대의 출력이 필요합니다. 이때는 공통 코드를 별도 패키지로 추출하거나, 타입만 의존하도록 구조를 바꿔야 합니다.

빌드 순서를 구했다면 다음은 캐시입니다. Turborepo나 Nx 같은 도구는 각 태스크의 **입력 해시**를 계산하고, 이전 해시와 같으면 출력을 재사용합니다. 입력에는 보통 다음이 포함됩니다.

- 패키지의 소스 파일 내용
- 의존 패키지들의 태스크 해시
- lockfile
- 빌드 설정과 환경 변수 중 결과에 영향을 주는 값

```mermaid
flowchart LR
    S["core 소스"] --> H["hash(core)"]
    L["lockfile"] --> H
    H --> U["hash(ui)"]
    U --> W["hash(web)"]
    H --> A["hash(admin)"]
    W --> C{"이전 해시와 비교"}
    A --> C
    U --> C
    C -->|같음| HIT["캐시 재사용"]
    C -->|다름| MISS["다시 빌드"]
```

핵심은 **의존 패키지의 해시를 입력에 포함하는 것**입니다. core의 해시가 바뀌면 core에 의존하는 ui, web, admin의 해시도 연쇄적으로 바뀝니다. 반대로 ui만 바뀌면 core와 admin은 캐시를 재사용할 수 있습니다. 이 연쇄를 빠뜨리면 "캐시가 오래된 출력을 돌려주는" 가장 위험한 버그가 생깁니다.

▶ `examples/02_workspace_graph.ts` 에서 위상 정렬과 해시 캐시를 실행해 보세요. ui만 수정했을 때 core와 admin은 캐시 적중하고, ui와 web만 다시 빌드되는 것을 확인할 수 있습니다.

## 핵심 개념 5: 버전 정책과 릴리스

모노레포의 버전 정책은 크게 두 가지입니다.

| 정책 | 방식 | 적합한 경우 |
|---|---|---|
| 고정 버전 | 모든 패키지를 같은 버전으로 | 서로 강하게 결합된 제품, 단일 앱 |
| 독립 버전 | 패키지마다 버전을 따로 | 외부에 공개하는 라이브러리 묶음 |

고정 버전은 "이 릴리스는 core 1.8.0, ui 1.8.0, web 1.8.0"처럼 묶습니다. 사용자가 조합을 고민하지 않아도 되고, 내부 호환성을 맞추기 쉽습니다. 대신 하나의 패키지만 바뀌어도 전체 버전이 올라갑니다. 독립 버전은 변경된 패키지만 올립니다. 외부 소비자가 많을 때 유용하지만, 서로 호환되는 조합을 문서화해야 합니다.

릴리스 자동화에는 Changesets가 자주 쓰입니다. 변경 사항을 `.changeset/*.md` 에 기록하면, 릴리스 PR이 버전 범프와 CHANGELOG를 만들고, 배포는 별도 단계로 분리됩니다. 중요한 것은 **버전 범프 규칙을 사람이 기억하지 않게 만드는 것**입니다. 타입만 바뀌어도 소비자의 컴파일이 깨지면 메이저 변경입니다.

```ts
// 공개 타입이 바뀌면 런타임 동작이 같아도 메이저 후보입니다.
// before: type CreateOrder = { amount: number };
// after:  type CreateOrder = { amount: number; currency: "KRW" };
// 필수 필드 추가 → 기존 호출부가 모두 오류
```

> [!NOTE]
> 모노레포 도구는 빌드를 빠르게 해 주지만, 아키텍처를 대신 설계해 주지는 않습니다. 패키지 경계를 잘못 나누면 캐시 적중률이 떨어지고 순환 의존성이 생깁니다. "함께 배포되는가, 따로 배포되는가"를 기준으로 패키지를 나누세요.

## 실무에서는

**작은 팀은 단일 저장소의 단일 패키지로 시작하세요.** 모노레포는 패키지가 3개 이상이고, 배포 주기나 소유 팀이 다를 때 도입할 가치가 있습니다. 패키지가 하나인데 Turborepo부터 붙이면 설정만 늘어납니다.

**의존성 경계를 CI에서 강제하세요.** `pnpm install --frozen-lockfile` 로 설치하고, `pnpm why react` 로 중복을 확인합니다. `eslint-plugin-import` 의 `no-extraneous-dependencies` 나 `dependency-cruiser` 로 선언하지 않은 import를 잡을 수 있습니다. 유령 의존성은 로컬에서는 보이지 않으므로 자동화가 필요합니다.

**lockfile 충돌은 코드 충돌보다 위험합니다.** 두 사람이 각자 `npm install` 을 실행하면 lockfile이 크게 바뀝니다. lockfile은 가능하면 한 사람이 갱신하고, 충돌 시 직접 병합하지 말고 기준 브랜치에서 다시 설치해 재생성합니다. 리뷰에서는 버전 변경과 무결성 해시를 확인합니다.

**캐시 키에 환경 변수를 넣으세요.** `NODE_ENV` 나 API URL처럼 빌드 결과에 영향을 주는 값이 캐시 키에서 빠지면, 개발용 번들이 운영에 배포될 수 있습니다. Turborepo의 `env` 와 `globalEnv` 설정을 명시적으로 관리합니다.

**원격 캐시는 접근 제어와 함께 도입하세요.** CI에서만 쓰는 캐시라도 소스와 빌드 산출물이 오갑니다. 공개 저장소라면 특히 민감 정보가 산출물에 섞이지 않았는지 확인해야 합니다.

**패키지 매니저 버전을 고정하세요.** `packageManager` 필드에 `pnpm@...` 처럼 정확한 버전을 적고 Corepack으로 실행합니다. "최신 pnpm"을 쓰면 lockfile 형식이나 설치 동작이 팀원마다 달라질 수 있습니다.

## 정리

- 패키지 매니저의 핵심 차이는 속도보다 **의존성 배치와 경계의 엄격함**입니다.
- lockfile은 정확한 버전·무결성·의존 관계를 고정해 설치를 재현합니다. CI에서는 변경을 허용하지 않는 설치 명령을 씁니다.
- `workspace:*` 는 로컬 패키지를 연결하지만, 버전 호환성까지 검사하지는 않습니다.
- 워크스페이스 의존성은 DAG로 표현하고 위상 정렬해 빌드 순서를 정합니다. 순환은 구조를 바꿔 해결합니다.
- 캐시는 소스·의존 패키지 해시·lockfile·환경을 입력으로 삼아야 안전합니다.
- 버전 정책은 고정 버전과 독립 버전 중 제품 특성에 맞게 고르고, 변경 기록을 자동화합니다.

실습(`exercise.ts`)에서는 범위 검사, 위상 정렬, 영향받는 패키지 계산을 직접 구현합니다. 채점은 `^`/`~`/`0.x` 규칙, 순환 검출, 역방향 의존성 전파를 여러 입력으로 확인합니다.

## 다음 강의 예고

의존성 그래프와 빌드 순서를 이해했다면, 다음 강의 [번들러와 빌드](/courses/typescript/08-tooling-architecture/02-bundlers-build)에서는 그 그래프를 실제 파일로 묶는 과정을 다룹니다. esbuild로 트리 셰이킹과 소스맵을 실험하고, ESM과 CommonJS를 동시에 배포할 때 생기는 이중 패키지 문제를 재현합니다.

## 더 읽을거리

- [npm Docs — package-lock.json](https://docs.npmjs.com/cli/v11/configuring-npm/package-lock-json)
- [pnpm — Workspace](https://pnpm.io/workspaces)
- [Bun — Workspaces](https://bun.sh/docs/install/workspaces)
- [Turborepo — Caching](https://turborepo.com/docs/crafting-your-repository/caching)
- [Changesets](https://github.com/changesets/changesets)
