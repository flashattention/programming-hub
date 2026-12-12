---
title: "에이전트 루프와 권한"
summary: "Claude Code가 도구로 일하는 방식과, 그 행동을 통제하는 권한 모드·승인 프롬프트·권한 규칙을 배웁니다. 여섯 가지 권한 모드의 차이를 구분하고, 무엇을 맡기고 무엇을 직접 확인할지 판단하는 기준을 세운 뒤, 권한 판정 순서를 코드로 구현해 봅니다."
duration: 45
level: 초급
tags: [claude-code, permissions, agent-loop, auto-mode, safety]
requiresKey: false
objectives:
  - Claude Code의 주요 도구와 어떤 도구가 승인을 필요로 하는지 설명할 수 있다
  - 여섯 가지 권한 모드의 차이를 구분하고 상황에 맞는 모드를 고를 수 있다
  - deny → ask → allow 평가 순서로 권한 규칙의 결과를 예측할 수 있다
  - auto 모드 분류기가 막는 행동과 그 한계를 설명할 수 있다
  - 되돌릴 수 있는지를 기준으로 맡길 일과 확인할 일을 나눌 수 있다
---

## 왜 필요한가요?

Claude Code를 쓰기 시작한 팀에서 흔히 보이는 두 장면이 있습니다.

첫째는 **승인 피로**입니다. 모든 수정과 명령마다 승인 프롬프트가 뜨고, 열 번째쯤부터는 읽지 않고 Yes를 누릅니다. 통제하는 것처럼 보이지만 실제로는 아무것도 검토하지 않습니다.

둘째는 반대편입니다. 프롬프트가 귀찮아서 모든 검사를 끄는 모드로 돌리다가, Claude가 정리한다며 커밋하지 않은 작업을 지워 버립니다.

두 실패 모두 권한 체계를 "켜고 끄는 스위치"로 이해해서 생깁니다. 실제로는 층이 여러 개입니다. **권한 모드**가 기본 동작을 정하고, **권한 규칙**이 특정 도구 호출을 미리 허용하거나 막고, **체크포인트**가 파일 변경을 되돌립니다. 이 층들을 알면 묻는 횟수는 줄이면서 정말 위험한 행동만 사람 앞에 세울 수 있습니다.

## 핵심 개념 1: 루프는 도구 호출의 연속이다

[앞 강의](/courses/claude/01-getting-started/01-claude-and-claude-code)에서 본 것처럼 Claude Code는 맥락 수집 → 행동 → 결과 검증을 반복합니다. 이 루프의 한 걸음 한 걸음은 **도구 호출(tool call)**입니다. 모델이 "이 도구를 이 인자로 실행해 달라"고 요청하고, Claude Code가 권한을 검사한 뒤 실행하고, 결과를 모델에게 돌려줍니다.

자주 보게 될 도구는 다음과 같습니다.

| 도구 | 하는 일 | 승인 필요 |
|---|---|---|
| `Read` | 파일 내용 읽기 | 아니요 |
| `Edit` | 파일의 특정 부분 수정 | 예 |
| `Write` | 파일 생성 또는 덮어쓰기 | 예 |
| `Bash` | 셸 명령 실행 | 예 (읽기 전용 명령 제외) |
| `Glob` / `Grep` | 패턴으로 파일 찾기 / 내용 검색 | 아니요 |
| `WebFetch` / `WebSearch` | URL 내용 가져오기 / 웹 검색 | 예 |
| `Agent` | 별도 컨텍스트를 가진 서브에이전트에 작업 위임 | 아니요 |
| `AskUserQuestion` | 사용자에게 객관식 질문 | 아니요 |

"승인 필요"는 수동 모드를 기준으로 한 것입니다. 표에서 원칙이 보입니다. **읽는 행동은 묻지 않고, 바꾸거나 바깥으로 나가는 행동은 묻습니다.**

`Bash`에는 예외가 있습니다. `ls`, `cat`, `head`, `grep`, `find`, `diff`, `git`의 읽기 전용 형태처럼 Claude Code가 읽기 전용으로 인식하는 명령은 모든 모드에서 프롬프트 없이 실행됩니다.

> [!NOTE]
> macOS·Linux·WSL에서는 기본 도구 목록에 `Glob`과 `Grep`이 없고, Claude가 `Bash` 도구로 `find`와 `grep`을 실행해 검색합니다. 그래서 트랜스크립트에 검색이 `Bash` 호출로 보일 수 있습니다. 동작 원리는 같습니다.

▶ 오른쪽 IDE의 `examples/01_agent_loop.py` 를 실행해 보세요. 배송비 버그를 고치는 과정이 도구 호출 네 번으로 펼쳐지고, 도구 결과가 다음 행동의 근거가 되는 흐름을 볼 수 있습니다.

## 핵심 개념 2: 권한 모드

**권한 모드(permission mode)**는 세션에서 Claude가 묻지 않고 할 수 있는 행동의 기준선입니다.

| 모드 (설정값) | 묻지 않고 실행되는 것 | 잘 맞는 상황 |
|---|---|---|
| 수동 (`default`) | 작업 디렉터리 안의 파일 읽기 등 승인이 필요 없는 행동 | 민감한 작업, 낯선 코드 |
| `acceptEdits` | 읽기, 파일 수정, 흔한 파일 시스템 명령(`mkdir`, `touch`, `mv`, `cp` 등) | 수정 내용을 에디터나 `git diff`로 나중에 검토하며 반복할 때 |
| `plan` | 읽기. 계획을 승인하기 전까지 소스 수정은 막힘 | 바꾸기 전에 코드베이스를 조사할 때 |
| `auto` | 전부. 단, 분류기 모델이 백그라운드에서 검토해 위험한 것을 막음 | 긴 작업, 승인 피로 줄이기 |
| `dontAsk` | 읽기와 미리 승인한 도구만. 물어야 할 호출은 거부 | 잠가 둔 CI와 스크립트 |
| `bypassPermissions` | 전부 | 격리된 컨테이너·VM 전용 |

수동 모드의 설정값은 `default`이고, CLI에서는 `manual`이라는 별칭도 받습니다.

**세션이 어떤 모드로 시작하는가.** Claude Code v2.1.283 이상에서 대화형 터미널 세션과 VS Code 세션의 내장 기본값은 `auto`입니다. 다음 순서로 먼저 해당하는 것이 적용됩니다.

1. `--permission-mode` 플래그
2. 설정 파일의 `permissions.defaultMode`
3. 내장 기본값

`claude -p`로 실행하는 비대화형 실행과 Agent SDK는 내장 기본값이 `default`입니다. 조직이 auto 모드를 꺼 둔 경우에도 수동으로 시작합니다.

**세션 중에 바꾸기.** `Shift+Tab`을 누르면 모드가 순환합니다. `auto`에서 시작했다면 수동 → `acceptEdits` → `plan` → 다시 `auto` 순서입니다. 현재 모드는 프롬프트 아래 상태 표시줄에 `⏸ manual mode on`, `⏵⏵ accept edits on`, `⏸ plan mode on`, `⏵⏵ auto mode on`처럼 나타납니다. `dontAsk`는 순환에 나타나지 않고 플래그로만 설정합니다.

```bash
claude --permission-mode plan      # 조사만 하고 싶을 때
claude --permission-mode manual    # 모든 수정·명령을 직접 승인하고 싶을 때
```

> [!CAUTION]
> `bypassPermissions`는 권한 프롬프트와 안전 검사를 끕니다. 공식 문서는 이 모드를 컨테이너나 VM처럼 격리된 환경에서만 쓰라고 명시합니다. 프롬프트가 귀찮다는 이유로 자기 노트북에서 켜는 모드가 아닙니다. 그 목적이라면 `auto` 모드나 뒤에서 볼 allow 규칙이 답입니다.

## 핵심 개념 3: 승인 프롬프트의 흐름

수동 모드에서 Claude가 `npm test`를 실행하려 하면 프롬프트가 뜹니다. 무엇을 하려는지 설명과 명령이 표시되고, 선택지가 나옵니다.

```text
Bash command
  Run the test suite
  npm test
  This command requires approval

Do you want to proceed?
  1. Yes
  2. Yes, and don't ask again for: npm test *
  3. Yes, and switch to auto mode
  4. No
```

- **Yes**: 이번 한 번만 승인합니다.
- **Yes, and don't ask again**: 승인하고 규칙으로 저장합니다. Bash 명령은 그 리포의 `.claude/settings.local.json`에 저장되어 이후 세션에도 적용됩니다. 파일 수정에 대한 승인은 파일에 저장되지 않고 세션이 끝날 때까지만 유지됩니다.
- **Yes, and switch to auto mode**: 승인하고 세션을 auto 모드로 바꿉니다.
- **No** 또는 `Esc`: 거절합니다. `Tab`을 누르면 답에 코멘트를 달 수 있어서, 거절하면서 "테스트는 `pnpm`으로 돌려 주세요"처럼 이유를 전할 수 있습니다.

프롬프트를 볼 때 확인할 것은 세 가지입니다. **무슨 명령인가, 어디에 영향을 주는가, 되돌릴 수 있는가.** "don't ask again"을 고를 때는 저장되는 패턴의 범위도 봅니다. `npm test *`는 안전하지만, 범위가 넓은 패턴을 습관적으로 저장하면 프롬프트를 둔 의미가 사라집니다.

```mermaid
flowchart TD
    T[Claude가 도구 호출 요청] --> D{deny 규칙에 맞음?}
    D -->|예| X[거부]
    D -->|아니요| A{ask 규칙에 맞음?}
    A -->|예| P[사용자에게 프롬프트]
    A -->|아니요| L{allow 규칙에 맞음?}
    L -->|예| R[실행]
    L -->|아니요| M{권한 모드의 기본 동작}
    M -->|수동| P
    M -->|auto| C[분류기 검토]
    M -->|dontAsk| X
    C -->|통과| R
    C -->|차단| X
    P -->|Yes| R
    P -->|No| X
```

## 핵심 개념 4: 권한 규칙 — deny, ask, allow

모드는 기준선이고, **권한 규칙(permission rule)**이 그 위에 얹힙니다. 규칙은 설정 파일의 `permissions` 아래에 씁니다.

```json
{
  "permissions": {
    "allow": ["Bash(pnpm tsc --noEmit)"],
    "ask": ["Bash(git push *)"],
    "deny": ["Read(./.env)", "Read(./secrets/**)"]
  }
}
```

- **allow**: 승인 없이 실행합니다.
- **ask**: 실행 전에 확인을 받습니다.
- **deny**: 실행하지 못하게 막습니다.

평가 순서는 **deny → ask → allow**이고, 이 순서에서 처음 맞는 규칙이 결과를 정합니다. 규칙이 얼마나 구체적인지는 순서를 바꾸지 않습니다. `Bash(aws *)`를 deny에 두면 allow에 `Bash(aws s3 ls)`가 있어도 막힙니다. allow로 deny에 예외 구멍을 낼 수 없습니다.

꼭 기억할 성질이 두 가지 있습니다.

1. **deny 규칙은 모든 모드에서 유효합니다.** `auto`와 `bypassPermissions`에서도 막습니다. "절대 안 되는 것"을 둘 곳은 여기입니다.
2. **규칙은 모델이 아니라 Claude Code가 집행합니다.** 프롬프트나 CLAUDE.md에 "`.env`를 읽지 마"라고 쓰면 Claude는 대부분 따르지만 보장은 없습니다. deny 규칙은 모델이 무엇을 결정했든 적용됩니다.

세션 안에서 `/permissions`를 실행하면 현재 규칙과 각 규칙이 어느 설정 파일에서 왔는지 볼 수 있고, 규칙을 추가·삭제할 수 있습니다. 규칙 문법과 설정 파일 계층은 [settings.json과 권한 규칙](/courses/claude/03-customize/02-settings-permissions)에서 자세히 다룹니다.

▶ `examples/02_rule_precedence.py` 를 실행해 보세요. 같은 호출이 deny·ask·allow 가운데 어느 규칙에 먼저 걸리는지 출력됩니다.

> [!WARNING]
> 흔한 실수: 규칙은 의도가 아니라 **도구 호출**에 맞춰집니다. `Read(./.env)` deny 규칙은 `Read` 도구와 `cat .env` 같은 흔한 파일 읽기 명령은 잡지만, 그 파일을 여는 스크립트를 실행하는 것까지는 잡지 못합니다. 운영체제 수준의 제한이 필요하면 샌드박스를 함께 씁니다.

## 핵심 개념 5: auto 모드와 분류기

`auto` 모드에서는 사람 대신 별도의 **분류기(classifier) 모델**이 행동을 실행 전에 검토합니다. 분류기는 요청 범위를 벗어난 행동, 모르는 인프라를 건드리는 행동, Claude가 읽은 적대적인 내용에 이끌린 것으로 보이는 행동을 찾습니다.

분류기는 작업 디렉터리와 세션 시작 시점에 설정된 git 원격 저장소를 신뢰하고, 그 밖은 외부로 봅니다. 기본으로 막는 행동의 예는 다음과 같습니다.

- `curl | bash`처럼 코드를 내려받아 실행하기
- 민감한 데이터를 외부 엔드포인트로 보내기
- 프로덕션 배포와 마이그레이션
- 강제 푸시(force push)
- `git reset --hard`, `git clean -fd`처럼 커밋하지 않은 변경을 버릴 수 있는 명령
- 사람이 승인하지 않은 PR 병합, CI 검사 끄기

막힌 행동은 알림으로 표시되고 `/permissions`의 **Recently blocked** 탭에 남습니다. 거기서 승인하면 Claude가 다시 시도할 수 있습니다. 분류기가 **연속 3번 또는 세션 합계 20번** 막으면 auto 모드가 일시 중지되고 다시 프롬프트로 묻기 시작합니다.

대화에서 말한 경계도 분류기가 읽습니다. "내가 검토하기 전에는 푸시하지 마"라고 하면 기본 규칙이 허용하는 행동이어도 막습니다. 다만 이 경계는 규칙으로 저장되는 것이 아니라 매번 대화 기록에서 다시 읽는 것이어서, 대화가 압축되어 그 메시지가 사라지면 함께 사라질 수 있습니다.

> [!IMPORTANT]
> auto 모드는 프롬프트를 줄여 줄 뿐 안전을 보장하지 않습니다. 분류기는 규칙이 아니라 판단을 내리는 모델이고, 판단은 틀릴 수 있습니다. 예외가 있으면 안 되는 금지 사항은 deny 규칙에 둡니다.

## 무엇을 맡기고 무엇을 확인할까

모드와 규칙을 고르는 기준은 하나로 모입니다. **잘못됐을 때 되돌릴 수 있는가.**

| 행동 | 되돌리기 | 권장 |
|---|---|---|
| 파일 읽기, 검색 | 되돌릴 것이 없음 | 맡긴다 |
| 작업 디렉터리 안의 파일 수정 | 체크포인트(`Esc` 두 번)와 git으로 가능 | 맡기고 diff로 검토 |
| 테스트·린트·빌드 실행 | 대체로 부작용 없음 | 맡긴다. 자주 쓰면 allow 규칙으로 |
| 의존성 설치, 로컬 DB 마이그레이션 | 번거롭지만 가능 | 내용을 보고 승인 |
| `git push`, PR 생성 | 남에게 보이지만 수습 가능 | ask 규칙으로 매번 확인 |
| 프로덕션 배포, 강제 푸시, 데이터 삭제 | 불가능하거나 매우 어려움 | 사람이 직접 하거나 deny 규칙 |
| 비밀 파일(`.env`, 키) 읽기 | 한 번 노출되면 회수 불가 | deny 규칙 |

체크포인트의 한계도 이 표에 반영되어 있습니다. 체크포인트는 Claude가 **파일 편집 도구로 고친 파일**을 되돌립니다. Bash 명령으로만 바뀐 파일은 추적하지 않고, 데이터베이스·API·배포처럼 바깥 시스템에 일어난 일도 되돌리지 못합니다. 그래서 바깥에 영향을 주는 행동일수록 사람 쪽에 가깝게 둡니다.

**상황별 출발점**은 이렇게 잡습니다.

- 처음 보는 리포, 프로덕션에 가까운 코드: 수동 모드 또는 `plan`
- 익숙한 리포에서의 일상 작업: `auto` + 비밀 파일 deny + `git push` ask
- 수정이 많은 리팩터링을 지켜보며 진행: `acceptEdits`
- CI 스크립트: `dontAsk` + 필요한 도구만 allow

## 실무에서는

**수동 모드에서 프롬프트가 너무 잦다면** Yes를 반사적으로 누르는 대신 원인을 줄입니다. `/fewer-permission-prompts`는 최근 트랜스크립트에서 자주 나온 읽기 전용 Bash·MCP 호출을 찾아 프로젝트 `.claude/settings.json`의 허용 목록에 추가해 줍니다.

**auto 모드가 평범한 일을 계속 막는다면** 분류기가 우리 인프라를 모르는 것입니다. 매번 수동으로 승인하지 말고 `~/.claude/settings.json`의 `autoMode` 설정에 신뢰하는 저장소와 도메인을 설명해 둡니다.

**CLAUDE.md에 강조 표시를 늘리고 있다면** 신호입니다. 같은 줄에 "중요", "절대"를 덧붙여도 Claude가 계속 놓친다면, 그 규칙은 지침이 아니라 강제해야 할 규칙입니다. deny 규칙이나 훅(hook)으로 옮깁니다. 반대로 예외가 많은 선호 사항까지 규칙으로 막아 두었다면 지우고 Claude의 판단에 맡깁니다.

**팀 리포라면** 규칙의 위치가 적용 대상을 정합니다. `.claude/settings.local.json`과 `~/.claude/settings.json`은 나만, 커밋한 `.claude/settings.json`은 리포에서 일하는 모두에게 적용됩니다.

## 과제

오른쪽 IDE의 `exercise.py`에서 `decide(mode, action, rules)`를 완성하세요. 도구 호출 하나를 `"allow"`(그냥 실행), `"ask"`(프롬프트), `"deny"`(거부), `"classifier"`(분류기 검토) 가운데 무엇으로 처리할지 돌려주는 함수입니다. 판정 순서는 파일 맨 위에 적혀 있고, 이 강의의 핵심 개념 2·4를 단순화한 것입니다.

구현하면서 확인할 점은 세 가지입니다.

- deny 규칙이 `bypassPermissions`를 포함한 모든 모드에서, 읽기 요청에도 이기는가
- ask 규칙이 더 넓은 allow 규칙보다 먼저 평가되는가
- `dontAsk` 모드가 "물어야 하는 것"을 전부 거부로 바꾸는가

> [!NOTE]
> 과제의 모델은 학습용으로 단순화한 것입니다. 실제 Claude Code에는 보호 경로(`.git`, `.claude` 등), 작업 디렉터리 밖 경로, plan 모드에서의 분류기 사용처럼 더 많은 경우가 있습니다. 정확한 동작은 "더 읽을거리"의 문서를 기준으로 삼으세요.

## 정리

- 에이전트 루프의 한 걸음은 도구 호출이고, 읽기는 묻지 않으며 수정·실행·네트워크는 권한 검사를 거칩니다.
- 권한 모드는 여섯 가지입니다. 대화형 터미널 세션의 내장 기본값은 `auto`이고 `Shift+Tab`으로 바꿉니다.
- 규칙은 deny → ask → allow 순서로 평가되며, deny는 모든 모드에서 유효합니다.
- auto 모드의 분류기는 판단하는 모델이지 보장이 아닙니다. 예외 없는 금지는 deny 규칙에 둡니다.
- 맡길지 확인할지는 "되돌릴 수 있는가"로 정합니다. 체크포인트는 편집 도구로 고친 파일만 되돌립니다.

## 다음 강의 예고

다음 강의 [잘 요청하는 법](/courses/claude/01-getting-started/04-asking-well)에서는 같은 작업이라도 결과가 크게 달라지는 요청 작성법을 다룹니다. 맥락·목표·검증 기준을 주는 법과 파일·이미지·URL을 넘기는 법을 익히고, 나쁜 요청을 직접 고쳐 씁니다.

## 더 읽을거리

- [How Claude Code works — 에이전트 루프와 도구](https://code.claude.com/docs/en/how-claude-code-works)
- [Tools reference — 도구 전체 목록](https://code.claude.com/docs/en/tools-reference)
- [Choose a permission mode](https://code.claude.com/docs/en/permission-modes)
- [Configure permissions — 규칙 문법과 평가 순서](https://code.claude.com/docs/en/permissions)
- [Configure auto mode](https://code.claude.com/docs/en/auto-mode-config)
- [Checkpointing](https://code.claude.com/docs/en/checkpointing)
- [Best practices — Enforce the rules that can't have exceptions](https://code.claude.com/docs/en/best-practices)
