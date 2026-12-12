---
title: "GitHub Actions와 CI"
summary: "PR이 열릴 때마다 Claude가 1차 리뷰를 하고, 이슈 멘션으로 코드를 고치게 하는 워크플로를 만듭니다. GitHub Action의 두 동작 모드와 권한, 포크 PR에서 비밀을 지키는 방법, 비용·시간 상한을 익힌 뒤 리뷰 워크플로를 직접 작성해 채점기로 검증합니다."
duration: 55
level: 중급
tags: [claude-code, github-actions, ci, code-review, security]
requiresKey: false
objectives:
  - GitHub Action의 대화형 모드와 자동화 모드의 차이를 트리거 기준으로 설명할 수 있다
  - 리뷰 워크플로에 필요한 최소 권한과 인증 방식을 구분해 설정할 수 있다
  - 포크 PR·pull_request_target·GITHUB_TOKEN 과 관련된 보안 함정을 피할 수 있다
  - 턴 수·시간·동시성으로 실행 비용을 제한하는 워크플로를 작성할 수 있다
  - 요구 사항을 만족하는 PR 리뷰 워크플로를 작성하고 검증할 수 있다
---

## 왜 필요한가요?

PR이 하루에 스무 개 올라오는 팀을 생각해 봅시다. 리뷰어는 두세 개를 자세히 보고, 나머지는 "LGTM"으로 넘깁니다. 놓친 것은 대개 사소한 스타일이 아니라 **반복되는 실수**입니다. 에러를 삼키는 `except`, 테스트 없는 분기, `any`로 도망간 타입, 비밀 값을 로그에 찍는 코드. 사람이 매번 같은 것을 지적하는 대신, 기계가 먼저 한 번 훑고 사람은 판단이 필요한 부분에 집중하게 만들 수 있습니다.

Claude Code GitHub Action은 이 일을 합니다. PR 코멘트에서 `@claude`를 부르면 코드를 읽고 답하거나 커밋을 만들고, `prompt`를 주면 이벤트가 발생할 때마다 자동으로 실행됩니다. 이슈를 PR로 바꾸는 작업, 야간 리포트, 릴리스 노트 초안도 같은 Action으로 처리합니다.

```mermaid
flowchart LR
    A[PR 열림 · 수정됨] --> B[워크플로 트리거]
    C[이슈에 @claude] --> B
    D[크론] --> B
    B --> E{모드}
    E -->|prompt 없음| F[멘션을 기다리는<br/>대화형 모드]
    E -->|prompt 있음| G[즉시 실행하는<br/>자동화 모드]
    F --> H[코멘트 · 커밋]
    G --> H
    H --> I[사람이 최종 판단]
```

이 강의의 초점은 "Action을 붙이는 법"이 아니라 **안전하게 붙이는 법**입니다. CI에는 저장소 쓰기 권한과 API 키가 있습니다. 설정을 한 줄 잘못 쓰면 포크 PR 하나로 키가 새거나, 봇이 자기 PR을 무한히 트리거할 수 있습니다. 마지막에는 리뷰 워크플로를 직접 작성하고, 권한·트리거·비밀·상한을 검사하는 채점기로 확인합니다.

## 핵심 개념 1: 두 가지 동작 모드

Action은 워크플로 설정만 보고 모드를 스스로 정합니다.

| 모드 | 조건 | 동작 | 결과 위치 |
|---|---|---|---|
| 대화형 | `prompt` 입력이 없음 | 이슈·PR 코멘트의 트리거 문구(`@claude`)를 기다림 | 트리거된 이슈/PR 코멘트 |
| 자동화 | `prompt` 입력이 있음 | 멘션 없이 즉시 실행 | 기본은 워크플로 로그, 프롬프트가 시키면 코멘트 |

대화형 모드는 `issue_comment`, `pull_request_review_comment`, 새 이슈의 본문·제목 같은 이벤트에서 트리거 문구를 찾습니다. 자동화 모드는 `prompt`가 있으므로 `pull_request`, `schedule`, `workflow_dispatch` 어디에나 붙일 수 있습니다.

```yaml
name: Claude Review
on:
  pull_request:
    types: [opened, synchronize, ready_for_review, reopened]
jobs:
  review:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v6
      - uses: anthropics/claude-code-action@v1
        with:
          anthropic_api_key: ${{ secrets.ANTHROPIC_API_KEY }}
          prompt: "/code-review:code-review --comment ${{ github.repository }}/pull/${{ github.event.pull_request.number }}"
```

### 누가 실행할 수 있는가

Action은 실행 전에 트리거한 사람을 검사합니다.

- **쓰기 권한**: 이슈·PR 이벤트에서 트리거한 사용자에게 저장소 쓰기 권한이 있어야 합니다. 없으면 실행이 실패합니다. 쓰기 권한이 없는 사람을 허용하려면 `allowed_non_write_users`와 자체 `github_token`을 함께 줍니다.
- **사람 여부**: 모든 이벤트에서 봇이 트리거하면 거부합니다. 봇을 허용하려면 `allowed_bots`에 명시합니다. 이 검사는 크론 실행에도 적용되며, GitHub가 크론을 "마지막으로 스케줄을 바꾼 사용자"에게 귀속시키기 때문에 그 사용자가 봇이면 막힙니다.

이 두 검사가 없으면 공개 저장소에서 누구나 `@claude`를 불러 API 비용을 쓰게 만들 수 있습니다. Action을 붙일 때 가장 먼저 확인할 것은 트리거 문구가 아니라 **누가 트리거할 수 있는지**입니다.

## 핵심 개념 2: 인증과 최소 권한

### 비밀 값

인증은 두 가지입니다.

| 방식 | 입력 | 준비 |
|---|---|---|
| API 키 | `anthropic_api_key: ${{ secrets.ANTHROPIC_API_KEY }}` | Claude Console에서 키 발급 |
| 구독 토큰 | `claude_code_oauth_token: ${{ secrets.CLAUDE_CODE_OAUTH_TOKEN }}` | 로컬에서 `claude setup-token` |

구독 토큰은 토큰을 만든 사람의 구독에 묶입니다. 조직 전체가 공유하는 워크플로라면 API 키가 관리하기 쉽습니다. 어느 쪽이든 **저장소에 직접 커밋하지 않고 GitHub Secrets에 둡니다.**

### `permissions` 블록

워크플로의 `permissions`는 `GITHUB_TOKEN`이 할 수 있는 일을 정합니다. Action은 별도 GitHub App으로 인증하지만, 체크아웃과 코멘트 작성에는 토큰 권한이 필요합니다. 리뷰만 하는 워크플로의 최소 구성은 다음과 같습니다.

```yaml
permissions:
  contents: read
  pull-requests: read
  issues: read
  id-token: write
```

- `contents: read`: 코드를 체크아웃합니다. 코드를 고치고 push하는 워크플로라면 `write`가 필요합니다.
- `pull-requests: read`, `issues: read`: PR과 이슈를 읽습니다. 코멘트를 달려면 `write`가 필요합니다.
- `id-token: write`: Action의 기본 GitHub App 인증에 필요합니다. 자체 `github_token`을 줘도 이 권한은 필요합니다.
- `actions: read`: PR의 CI 결과와 로그를 읽고 싶을 때 추가합니다.

`permissions: write-all`은 편하지만, 리뷰 봇에게 저장소 전체 쓰기 권한을 주는 것과 같습니다. 리뷰 job과 수정 job을 나누고, 각 job에 필요한 것만 줍니다.

> [!WARNING]
> `pull_request_target`은 포크 PR에서도 비밀 값에 접근할 수 있게 합니다. 그런데 이 이벤트에서 PR의 head를 체크아웃해 코드를 실행하면, 공격자가 PR에 넣은 스크립트가 여러분의 비밀과 쓰기 토큰으로 실행됩니다. 포크 PR을 다루면서 비밀이 필요한 워크플로는 `pull_request`를 쓰고, 비밀이 필요한 후속 작업은 별도 승인·환경 보호로 분리합니다.

### 포크 PR과 비밀

공개 저장소에서 포크 PR이 트리거한 워크플로에는 GitHub가 저장소 비밀을 주지 않습니다. 그래서 리뷰가 실행되지 않거나 인증 오류가 납니다. 이는 버그가 아니라 보호 장치입니다. 같은 저장소의 브랜치에서 온 PR만 자동 리뷰하고, 포크 PR은 메인테이너가 라벨을 붙였을 때 실행하는 식으로 운영합니다.

```yaml
jobs:
  review:
    if: github.event.pull_request.head.repo.full_name == github.repository
```

### OIDC로 장기 비밀 없애기

조직 규모에서는 정적 API 키 대신 워크로드 아이덴티티 페더레이션을 쓸 수 있습니다. 워크플로의 GitHub OIDC 토큰을 Claude Console 서비스 계정과 교환합니다. 이때도 `id-token: write`가 필요하고, `anthropic_federation_rule_id`, `anthropic_organization_id` 같은 입력을 설정합니다. 키를 주기적으로 돌리는 운영 부담이 사라집니다.

## 핵심 개념 3: 리뷰 워크플로 만들기

### 빠른 설치와 수동 설치

가장 빠른 길은 Claude Code에서 `/install-github-app`을 실행하는 것입니다. GitHub App 설치, 비밀 생성, 워크플로 파일 추가를 안내하고 PR까지 만들어 줍니다. 조직 정책상 앱을 직접 설치해야 하거나 워크플로를 완전히 통제하고 싶으면 수동으로 설정합니다.

1. Claude GitHub App을 저장소에 설치합니다.
2. `ANTHROPIC_API_KEY` 또는 `CLAUDE_CODE_OAUTH_TOKEN`을 Secrets에 추가합니다.
3. `.github/workflows/`에 워크플로 파일을 둡니다.

### 리뷰를 PR 코멘트로 보내기

공식 `code-review` 플러그인을 쓰는 예시입니다.

```yaml
name: Code Review
on:
  pull_request:
    types: [opened, synchronize, ready_for_review, reopened]
jobs:
  review:
    runs-on: ubuntu-latest
    permissions:
      contents: read
      pull-requests: read
      issues: read
      id-token: write
    steps:
      - uses: actions/checkout@v6
        with:
          fetch-depth: 1
      - uses: anthropics/claude-code-action@v1
        with:
          anthropic_api_key: ${{ secrets.ANTHROPIC_API_KEY }}
          plugin_marketplaces: "https://github.com/anthropics/claude-plugins-official.git"
          plugins: "code-review@claude-plugins-official"
          prompt: "/code-review:code-review --comment ${{ github.repository }}/pull/${{ github.event.pull_request.number }}"
          claude_args: '--allowedTools "mcp__github_inline_comment__create_inline_comment"'
```

두 줄이 결과 위치를 정합니다.

- `--comment`: 리뷰를 PR에 인라인 코멘트로 달거나, 문제가 없으면 요약 코멘트 하나를 답니다. 없으면 워크플로 로그에만 남습니다.
- `claude_args`의 `--allowedTools`: 인라인 코멘트를 다는 MCP 도구를 허용합니다. 스킬의 `allowed-tools`에 같은 이름이 있어도, Action이 그 MCP 서버를 띄우려면 이 인자가 필요합니다.

### 직접 프롬프트 쓰기

플러그인 없이도 됩니다. 다만 리뷰의 기준을 프롬프트에 명시해야 일관된 결과가 나옵니다.

```yaml
with:
  prompt: |
    이 PR의 diff를 검토합니다. 다음만 보고합니다.
    - 버그로 이어질 수 있는 로직 오류
    - 빠진 테스트
    - 비밀 값이나 자격 증명 노출
    스타일 선호는 보고하지 않습니다. 각 항목은 파일:줄과 근거를 함께 씁니다.
  claude_args: "--max-turns 6"
```

### 이슈에서 PR까지

```yaml
name: Claude Fix Issue
on:
  issues:
    types: [labeled]
jobs:
  fix:
    if: github.event.label.name == 'claude-fix'
    runs-on: ubuntu-latest
    permissions:
      contents: write
      pull-requests: write
      issues: write
      id-token: write
    steps:
      - uses: actions/checkout@v6
      - uses: anthropics/claude-code-action@v1
        with:
          anthropic_api_key: ${{ secrets.ANTHROPIC_API_KEY }}
          prompt: "이슈 #${{ github.event.issue.number }} 를 해결하고 PR을 만들어 주세요."
```

쓰기 권한이 필요한 job입니다. 리뷰 job과 분리하고, 이 워크플로가 만든 커밋이 다시 리뷰를 트리거하지 않도록 `GITHUB_TOKEN` 대신 App 인증을 쓰는 것이 좋습니다. GitHub는 기본 `GITHUB_TOKEN`으로 만든 커밋에 대해 워크플로를 다시 실행하지 않습니다.

▶ 오른쪽 IDE의 `examples/01_permissions_matrix.py`를 실행해 보세요. 워크플로 종류별로 필요한 최소 권한과, 위험한 조합이 어떤 것인지 표로 출력합니다.

## 핵심 개념 4: 비용과 실행 시간을 제한한다

CI에서 Claude를 돌리면 두 종류의 비용이 나옵니다. GitHub Actions 분과 API 토큰입니다. 둘 다 상한을 걸 수 있습니다.

| 수단 | 막는 것 | 설정 |
|---|---|---|
| `--max-turns` | 한 실행이 끝없이 도는 것 | `claude_args: "--max-turns 6"` |
| `timeout-minutes` | job 전체가 멈추지 않는 것 | job 레벨 |
| `concurrency` | 같은 PR에 실행이 겹치는 것 | 그룹 + `cancel-in-progress: true` |
| 프롬프트 구체화 | 불필요한 턴 | 이슈 템플릿, 명확한 요청 |
| 짧은 CLAUDE.md | 매 실행마다 읽는 토큰 | 중복·자명한 내용 제거 |

```yaml
concurrency:
  group: claude-review-${{ github.event.pull_request.number }}
  cancel-in-progress: true

jobs:
  review:
    timeout-minutes: 20
```

`concurrency`는 같은 PR에 커밋이 연달아 올라올 때 유용합니다. 이전 리뷰를 취소하고 최신 커밋만 봅니다. 이 설정이 없으면 리뷰가 큐에 쌓여 비용과 지연이 함께 늘어납니다.

크론 실행은 공개 저장소에서 60일 동안 저장소 활동이 없으면 GitHub가 비활성화합니다. 야간 리포트가 조용히 멈췄다면 이 규칙을 먼저 확인합니다. 크론은 기본 브랜치의 워크플로만 실행한다는 점도 기억합니다.

▶ `examples/02_cost_guard.py`는 턴 수·입력 크기·모델 단가로 대략적인 상한을 계산합니다. 정확한 청구액이 아니라 "이 설정이 얼마나 위험한지"를 감으로 잡는 도구입니다.

## 핵심 개념 5: 신뢰 경계와 감사

CI의 Claude는 여러분의 저장소와 토큰을 가진 자동화입니다. 다음 경계를 지킵니다.

- **리뷰는 읽기 전용으로.** 리뷰 봇이 코드를 고치게 하면 리뷰와 수정의 책임이 섞입니다. 수정은 별도 job, 별도 트리거로 분리합니다.
- **비밀은 최소로.** 리뷰 job에 배포 키를 주지 않습니다. DB 비밀번호가 필요한 테스트는 Claude가 아니라 일반 CI가 돌립니다.
- **`pull_request_target`에서 PR 코드를 실행하지 않습니다.** 이 조합은 공격자가 가장 좋아하는 지점입니다.
- **워크플로 파일도 코드 리뷰 대상입니다.** `permissions`, `uses`, `prompt`가 바뀌면 리뷰를 요구합니다. `uses`는 가능하면 태그보다 커밋 SHA로 고정합니다.
- **감사 로그를 남깁니다.** 어떤 PR에 어떤 프롬프트로 실행됐는지, 비용은 얼마였는지 워크플로 로그와 아티팩트에 남깁니다.

> [!IMPORTANT]
> Action이 만든 변경은 사람이 최종 검토합니다. 자동 리뷰는 "판단을 대신하는 것"이 아니라 "판단할 거리를 줄여 주는 것"입니다. 자동 수정 PR을 자동 머지까지 연결하면, 프롬프트 인젝션 한 번이 배포까지 이어질 수 있습니다.

## 실무에서는

**작게 시작합니다.** 첫 주는 `@claude` 멘션에 답하는 대화형 모드만 켭니다. 팀이 출력 품질과 비용을 확인한 뒤 자동 리뷰를 켭니다. 처음부터 쓰기 권한과 자동 수정을 붙이면 신뢰를 잃기 쉽습니다.

**리뷰 기준을 CLAUDE.md에 둡니다.** "우리 팀은 에러를 삼키지 않는다", "공개 API 응답 형식은 바꾸지 않는다" 같은 규칙을 저장소의 CLAUDE.md에 적으면 매 프롬프트에 반복하지 않아도 됩니다. 단, 길게 쓰지 않습니다. 매 실행마다 읽는 비용이 듭니다.

**이슈 템플릿으로 입력을 정형화합니다.** 재현 절차, 기대 동작, 관련 파일이 있는 이슈는 Claude가 첫 턴에 바로 일합니다. 빈 이슈는 탐색에 여러 턴을 씁니다.

**자동 수정은 사람이 라벨을 붙일 때만.** `issues: labeled` 트리거와 `claude-fix` 라벨을 조합하면, 아무 이슈나 자동으로 고치는 일을 막습니다. 봇이 만든 PR에는 `needs-human-review` 라벨을 자동으로 답니다.

**실패를 조용히 넘기지 않습니다.** 인증 오류, 권한 부족, 턴 초과는 모두 눈에 보이게 실패시킵니다. `continue-on-error: true`로 초록불을 만들면 리뷰가 멈춘 것을 아무도 모릅니다.

**워크플로를 두 개로 나눕니다.** `claude-review.yml`(읽기 전용, PR 이벤트)과 `claude-fix.yml`(쓰기, 라벨 이벤트)로 분리합니다. 권한과 비밀을 각각 좁힐 수 있고, 사고가 났을 때 어느 쪽인지 바로 압니다.

## 과제

`exercise/SCENARIO.md`의 요구 사항을 읽고 `exercise/.github/workflows/claude-review.yml`을 완성하세요. 지금 파일은 형태만 갖춘 빈 워크플로입니다.

요구 사항은 다음과 같습니다.

- PR이 열리거나 수정되거나 다시 리뷰 가능해질 때 실행
- 읽기 전용 권한. `contents`, `pull-requests`, `issues`는 읽기, `id-token`은 쓰기
- 같은 PR의 이전 실행을 취소하는 동시성 그룹
- 20분 타임아웃
- `anthropics/claude-code-action@v1` 사용, API 키는 Secrets 참조
- 리뷰를 PR 코멘트로 게시하고, 인라인 코멘트 도구를 허용
- 턴 수 6으로 제한
- `pull_request_target`, `write-all`, 전체 권한 우회, 하드코딩된 키 금지

`check.py`는 YAML 구조를 파싱해 트리거·권한·스텝·입력·상한을 검사합니다. 요구 사항을 만족하지 못하면 어느 키가 왜 틀렸는지 알려 줍니다.

## 정리

- `prompt`가 없으면 멘션을 기다리는 대화형 모드, 있으면 즉시 실행하는 자동화 모드입니다.
- 트리거는 쓰기 권한과 사람 여부를 검사합니다. 공개 저장소에서는 이 검사가 비용 공격을 막습니다.
- 리뷰 job은 읽기 전용으로, `id-token: write`를 포함한 최소 권한만 줍니다. 수정 job은 분리합니다.
- 포크 PR에는 비밀이 제공되지 않습니다. `pull_request_target`에서 PR 코드를 실행하지 않습니다.
- `--max-turns`, `timeout-minutes`, `concurrency`로 비용과 지연을 제한합니다.
- 자동 수정은 라벨·승인 뒤에만, 결과는 사람이 최종 검토합니다.

## 다음 강의 예고

다음 강의 [예약 작업과 클라우드 세션](/courses/claude/05-automation/03-scheduled-cloud)에서는 세션 안의 `/loop`와 크론, 내 컴퓨터가 꺼져 있어도 도는 클라우드 세션을 비교합니다. 무엇을 로컬에 두고 무엇을 클라우드로 보낼지 판단하는 기준을 다룹니다.

## 더 읽을거리

- [Claude Code GitHub Actions](https://code.claude.com/docs/en/github-actions)
- [claude-code-action 저장소](https://github.com/anthropics/claude-code-action)
- [Claude Code Action security](https://github.com/anthropics/claude-code-action/blob/main/docs/security.md)
- [GitHub Actions — Security hardening for GitHub Actions](https://docs.github.com/en/actions/security-for-github-actions/security-guides/security-hardening-for-github-actions)
- [Code Review](https://code.claude.com/docs/en/code-review)
