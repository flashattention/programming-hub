---
title: "Hooks — 예외 없이 실행되는 자동화"
summary: "Claude가 도구를 쓰기 전후, 알림이 울릴 때, 세션이 끝날 때 정해진 스크립트를 실행하는 훅을 배웁니다. 이벤트와 matcher, stdin으로 들어오는 JSON, 종료 코드 0·2의 의미를 익히고, 보호 경로를 막는 PreToolUse 훅과 저장할 때마다 도는 포맷터, 알림 로그 훅을 직접 작성해 settings.json에 등록합니다."
duration: 55
level: 중급
tags: [claude-code, hooks, automation, settings, security]
requiresKey: false
objectives:
  - 훅 이벤트와 matcher가 어떤 도구 호출에 실행되는지 설명할 수 있다
  - stdin JSON의 공통 필드와 이벤트별 필드를 구분해 읽을 수 있다
  - 종료 코드 0·2·기타의 차이와 JSON 출력의 역할을 구분할 수 있다
  - PreToolUse 훅으로 보호 경로를 deny·ask로 막는 스크립트를 작성할 수 있다
  - settings.json에 포맷터·알림 훅을 등록하고 JSON을 넣어 직접 시험할 수 있다
---

## 왜 필요한가요?

`.env` 파일에 운영 데이터베이스 비밀번호가 들어 있습니다. CLAUDE.md에는 "`.env`는 절대 읽거나 고치지 마세요"라고 굵게 적어 두었습니다. 그런데 Claude가 환경 변수 설정을 고치다가 `.env`를 편집했습니다. 악의가 아니라, 그 순간에는 그 파일이 작업에 필요한 것처럼 보였기 때문입니다.

[CLAUDE.md 강의](/courses/claude/03-customize/01-claude-md-memory)에서 본 것처럼 CLAUDE.md는 **부탁**입니다. 모델은 대체로 따르지만, 예외가 하나도 없어야 하는 규칙을 문장으로 보장할 수는 없습니다. [권한 강의](/courses/claude/03-customize/02-settings-permissions)의 deny 규칙은 파일 읽기·수정을 막지만, "저장할 때마다 포맷터를 돌린다"나 "테스트가 실패하면 계속 고친다" 같은 **행동의 순서**는 다루지 못합니다.

그 자리가 **훅(hook)**입니다. Claude Code가 특정 시점에 여러분의 스크립트를 직접 실행합니다. 모델의 판단을 거치지 않으므로, 스크립트가 성공하는 한 예외 없이 실행됩니다.

| 하고 싶은 일 | 맞는 도구 |
|---|---|
| 파일을 고칠 때마다 포맷터 실행 | PostToolUse 훅 |
| `.env`·`secrets/` 수정 차단 | PreToolUse 훅 + deny 규칙 |
| 작업이 끝나면 데스크톱 알림 | Notification·Stop 훅 |
| 읽기 자체를 막기 | `permissions.deny`의 `Read` 규칙 |
| "이런 스타일로 작성해" | CLAUDE.md, 출력 스타일, 스킬 |

훅은 **결정적인 일**에만 씁니다. 취향이나 판단이 필요한 일을 훅으로 옮기면, 예외 상황에서 일이 막히고 스크립트를 유지보수해야 합니다.

## 핵심 개념 1: 훅이 끼어드는 지점

Claude Code는 세션과 도구 호출의 여러 지점에서 훅을 부릅니다. 자주 쓰는 이벤트부터 봅니다.

| 이벤트 | 언제 | matcher가 보는 값 | 할 수 있는 일 |
|---|---|---|---|
| `SessionStart` | 세션 시작·재개·압축 후 | 시작 이유(`startup`, `resume`, `clear`, `compact`) | 추가 컨텍스트 주입 |
| `UserPromptSubmit` | 사용자가 프롬프트를 보낼 때 | 없음 | 프롬프트 검사·차단·컨텍스트 추가 |
| `PreToolUse` | 도구 호출 직전 | 도구 이름(`Bash`, `Edit`, `Write`, `Read`, `mcp__…`) | 허용·거부·확인 요청, 입력 수정 |
| `PermissionRequest` | 권한 프롬프트가 뜨기 직전 | 도구 이름 | 권한 판단을 대신함 |
| `PostToolUse` | 도구가 성공한 뒤 | 도구 이름 | 결과 검사, 피드백, 추가 컨텍스트 |
| `PostToolUseFailure` | 도구가 실패한 뒤 | 도구 이름 | 실패 원인 분석·안내 |
| `Notification` | Claude가 알림을 보낼 때 | 알림 종류 | 데스크톱 알림, 로그 |
| `Stop` | Claude가 턴을 끝내려 할 때 | 없음 | 계속하게 만들기, 완료 조건 검사 |
| `SubagentStart`·`SubagentStop` | 서브에이전트 시작·종료 | 에이전트 종류 | 위임 작업 감사 |
| `PreCompact`·`PostCompact` | 컨텍스트 압축 전후 | `manual`·`auto` | 압축 전에 남길 정보 기록 |
| `SessionEnd` | 세션 종료 | 종료 이유 | 정리·통계 |

이 밖에 `ConfigChange`, `CwdChanged`, `InstructionsLoaded`, `WorktreeCreate`, `WorktreeRemove`, `TaskCompleted`, `TeammateIdle` 같은 이벤트도 있습니다. 처음에는 위 표의 여섯 개면 충분합니다.

```mermaid
flowchart LR
    P[프롬프트 제출] --> U[UserPromptSubmit]
    U --> T{도구 호출}
    T --> A[PreToolUse<br/>거부·확인 가능]
    A --> R[권한 검사]
    R --> X[도구 실행]
    X -->|성공| B[PostToolUse]
    X -->|실패| F[PostToolUseFailure]
    B --> T
    F --> T
    T -->|턴 종료| S[Stop<br/>계속하게 만들 수 있음]
    S -->|계속| T
    S -->|종료| E[SessionEnd]
```

PreToolUse는 도구가 실제로 실행되기 **전에** 끝나야 합니다. 그래서 이 훅이 거부하면 파일은 한 줄도 바뀌지 않습니다. PostToolUse는 이미 실행된 뒤라 되돌리는 힘이 없고, 대신 "방금 저장한 파일을 포맷한다"처럼 **후처리**에 씁니다.

### matcher

설정의 `matcher`는 도구 이름에 맞는 정규식입니다. `Edit|Write`는 둘 중 하나, `*`나 빈 문자열은 모든 도구, `mcp__orders__.*`는 그 MCP 서버의 도구 전체를 뜻합니다. matcher가 없는 그룹은 모든 호출에 적용됩니다.

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Edit|Write|MultiEdit",
        "hooks": [
          { "type": "command", "command": "python3 \"$CLAUDE_PROJECT_DIR/.claude/hooks/guard_paths.py\"" }
        ]
      }
    ]
  }
}
```

`matcher`는 **도구 이름**에만 맞습니다. 파일 경로나 명령 내용으로 거르고 싶다면 matcher를 넓게 두고 스크립트 안에서 `tool_input`을 읽어 판단합니다.

## 핵심 개념 2: 어디에 두고, 어떻게 실행되는가

훅 설정은 다음 위치에 둘 수 있습니다.

| 위치 | 경로 | 적용 범위 |
|---|---|---|
| 사용자 | `~/.claude/settings.json` | 이 기계의 모든 프로젝트 |
| 프로젝트 | `.claude/settings.json` | 이 저장소, 팀과 공유 |
| 로컬 | `.claude/settings.local.json` | 이 저장소, 나만 |
| 플러그인 | `<plugin>/hooks/hooks.json` | 플러그인이 켜진 곳 |
| 스킬·에이전트 | 해당 정의 파일의 `hooks` 필드 | 그 스킬·에이전트가 활성일 때 |

프로젝트 훅은 저장소에 커밋해 팀이 같은 검사를 쓰게 합니다. 다만 훅은 **여러분의 권한으로 실행되는 프로그램**입니다. 낯선 저장소의 `.claude/settings.json`에 있는 훅은 실행 전에 반드시 읽어 봅니다. Claude Code도 신뢰하지 않은 폴더에서는 프로젝트 훅을 보류하거나 경고합니다.

실행 방식에서 알아 둘 점입니다.

- **같은 이벤트의 훅은 병렬로 실행됩니다.** 한 훅이 다른 훅의 출력에 의존하면 안 됩니다. 순서가 필요하면 하나의 스크립트 안에서 처리합니다.
- **같은 명령은 중복 제거됩니다.** 사용자 설정과 프로젝트 설정에 똑같은 훅을 넣어도 한 번만 돕니다.
- **시간 제한이 있습니다.** 훅마다 `timeout`(초)을 지정할 수 있고, 지정하지 않으면 기본값이 적용됩니다. 포맷터나 린터처럼 오래 걸릴 수 있는 작업은 넉넉히 주되, 매 도구 호출을 붙잡지 않게 짧게 유지합니다.
- **셸을 거칩니다.** `command`는 셸에서 실행되므로 경로에 공백이 있으면 따옴표로 감쌉니다. 프로젝트 기준 경로는 `$CLAUDE_PROJECT_DIR`, 플러그인 기준 경로는 `${CLAUDE_PLUGIN_ROOT}`를 씁니다.
- **확인은 `/hooks`에서 합니다.** 현재 세션에 로드된 훅 목록을 보고, `claude --debug`로 실행 로그를 볼 수 있습니다. `disableAllHooks` 설정이나 `--bare` 모드는 설정·플러그인 훅을 건너뜁니다.

> [!WARNING]
> 훅은 권한 프롬프트를 거치지 않습니다. `rm -rf`를 실행하는 훅을 커밋해 두면, 그 저장소를 신뢰한 팀원의 기계에서도 그대로 실행됩니다. 훅은 "자동화"가 아니라 "실행 코드"로 취급하고, 코드 리뷰와 버전 고정을 똑같이 적용합니다.

## 핵심 개념 3: stdin JSON과 종료 코드

훅 스크립트는 표준 입력으로 JSON 한 덩어리를 받습니다. 모든 이벤트에 공통인 필드가 있고, 이벤트별 필드가 더 붙습니다.

```json
{
  "session_id": "3f2a…",
  "transcript_path": "/home/dev/.claude/projects/…/session.jsonl",
  "cwd": "/repo",
  "permission_mode": "default",
  "hook_event_name": "PreToolUse",
  "tool_name": "Edit",
  "tool_input": {
    "file_path": "/repo/src/orders/api.py",
    "old_string": "…",
    "new_string": "…"
  }
}
```

| 필드 | 들어 있는 곳 | 쓰임 |
|---|---|---|
| `hook_event_name` | 항상 | 같은 스크립트를 여러 이벤트에 등록했을 때 분기 |
| `tool_name` | 도구 이벤트 | 어떤 도구인지 |
| `tool_input` | PreToolUse, PermissionRequest | 도구에 전달될 입력. `file_path`, `command`, `url` 등 |
| `tool_response` | PostToolUse | 도구 실행 결과 |
| `prompt` | UserPromptSubmit | 제출된 프롬프트 |
| `message`, `title` | Notification | 알림 문구 |
| `stop_hook_active` | Stop | 이미 Stop 훅 때문에 계속한 턴인지 |
| `source` | SessionStart | `startup`, `resume`, `clear`, `compact` |

종료 코드의 의미가 중요합니다.

| 종료 코드 | 뜻 | 결과 |
|---|---|---|
| `0` | 성공 | stdout이 있으면 이벤트에 따라 대화나 사용자에게 표시됩니다 |
| `2` | 차단 | stderr가 Claude에게 전달됩니다. PreToolUse면 도구 호출이 막힙니다 |
| 그 밖 | 오류 | 차단은 아니고, stderr가 사용자에게 표시됩니다 |

stdout으로 JSON을 내보내면 더 세밀하게 제어할 수 있습니다.

```json
{
  "systemMessage": "사용자에게 보일 경고",
  "continue": false,
  "stopReason": "왜 멈췄는지",
  "hookSpecificOutput": {
    "hookEventName": "PreToolUse",
    "permissionDecision": "deny",
    "permissionDecisionReason": ".env 는 수정할 수 없습니다"
  }
}
```

`permissionDecision`은 PreToolUse에서 `allow`, `deny`, `ask` 중 하나입니다. `additionalContext`는 모델의 컨텍스트에 덧붙는 문장이고, `updatedInput`은 도구 입력을 바꿉니다. Stop 훅에서는 `decision: "block"`과 `reason`으로 "아직 끝나지 않았다"고 알려 계속하게 만들 수 있습니다.

> [!CAUTION]
> 종료 코드 2와 JSON 출력을 한 스크립트에서 함께 쓰지 않습니다. 2로 끝나면 stdout의 JSON은 무시되고 stderr만 전달됩니다. "거부"는 JSON으로, "실패"는 종료 코드로, 둘 중 하나만 고릅니다.

## 핵심 개념 4: PreToolUse로 보호 경로 막기

가장 많이 쓰는 훅입니다. `Edit`·`Write`·`MultiEdit`의 `tool_input.file_path`를 보고, 위험한 경로면 `deny` 또는 `ask`를 돌려줍니다.

```python
#!/usr/bin/env python3
"""보호 경로를 수정하려는 도구 호출을 막는다."""
import json
import sys

payload = json.load(sys.stdin)
path = (payload.get("tool_input") or {}).get("file_path", "").replace("\\", "/")
name = path.rsplit("/", 1)[-1]
parts = [p for p in path.split("/") if p]

decision = None
if name == ".env" or (name.startswith(".env.") and name != ".env.example"):
    decision = ("deny", "환경 변수 파일은 직접 수정하지 않습니다. .env.example 만 고치세요.")
elif "secrets" in parts:
    decision = ("deny", "secrets/ 아래 파일은 어떤 도구로도 수정할 수 없습니다.")
elif "migrations" in parts:
    decision = ("ask", "마이그레이션 파일입니다. 내용을 확인한 뒤 진행하세요.")

if decision:
    kind, reason = decision
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": kind,
            "permissionDecisionReason": reason,
        }
    }))
```

핵심은 **스크립트가 실패해도 안전한 쪽으로 기울지 않는다**는 점입니다. JSON 파싱이 깨지거나 예외가 나면 훅은 오류로 끝나고, 도구 호출은 기본 권한 흐름으로 돌아갑니다. 보호가 목적이라면 matcher를 넓게 두고, `try/except`로 경로를 못 읽었을 때도 `deny`하는 편이 안전합니다.

경로 비교는 문자열 접두사보다 **경로 구성 요소**로 하는 편이 정확합니다. `/repo/secrets-old/key`는 `secrets/`가 아니고, `/repo/services/api/secrets/key`는 `secrets/`입니다. 위 코드처럼 `/`로 나눈 조각을 보면 이 차이를 지킬 수 있습니다. Windows 경로는 `\`를 `/`로 바꿔 같은 규칙을 적용합니다.

PreToolUse의 `allow`는 "권한 규칙을 무시하고 실행"이 아닙니다. deny·ask 규칙과 함께 평가되므로, 확실히 막아야 하는 경로는 훅과 `permissions.deny` 양쪽에 두는 것이 좋습니다. 훅은 맥락이 있는 판단(마이그레이션은 ask)에, deny 규칙은 예외 없는 차단에 씁니다.

▶ 오른쪽 IDE의 `examples/01_hook_lifecycle.py` 를 실행해 보세요. 한 번의 도구 호출에서 어떤 훅이 어떤 순서로 불리고, 어느 지점에서 막을 수 있는지 출력합니다.

## 핵심 개념 5: PostToolUse 포맷터

"수정할 때마다 포맷터를 돌려 달라"는 요청은 CLAUDE.md보다 PostToolUse 훅이 확실합니다. Claude가 포맷터를 잊을 여지가 없고, 포맷 결과가 다음 턴의 컨텍스트에 바로 반영됩니다.

```python
#!/usr/bin/env python3
"""Python 파일을 저장한 직후 ruff 로 포맷한다."""
import json
import subprocess
import sys
from pathlib import Path

payload = json.load(sys.stdin)
path = Path((payload.get("tool_input") or {}).get("file_path", ""))
if not path.exists() or path.suffix != ".py":
    sys.exit(0)

result = subprocess.run(
    [sys.executable, "-m", "ruff", "format", "--quiet", "--no-cache", str(path)],
    capture_output=True,
    text=True,
)
if result.returncode != 0:
    print(result.stderr or result.stdout, file=sys.stderr)
    sys.exit(2)   # stderr 가 Claude 에게 전달되어 스스로 고친다
```

설계할 때 지킬 것들입니다.

- **바뀐 파일만 처리합니다.** `tool_input.file_path`를 쓰고, 디렉터리 전체를 포맷하지 않습니다.
- **도구 호출을 다시 만들지 않습니다.** 훅 안에서 Claude를 부르거나 다른 도구를 실행하면 루프가 생깁니다. 셸 명령은 괜찮지만, 같은 파일을 다시 편집하게 만드는 출력은 피합니다.
- **빠르게 끝냅니다.** 저장할 때마다 도는 코드이므로, 1~2초 안에 끝나야 작업 흐름이 끊기지 않습니다.
- **실패를 삼키지 않습니다.** 포맷터가 실패하면 exit 2로 stderr를 넘겨 Claude가 원인을 보게 합니다. 조용히 `|| true`로 넘기면 깨진 코드가 그대로 남습니다.
- **포맷터가 없을 때를 생각합니다.** `ruff`가 없는 환경이라면 `FileNotFoundError`가 납니다. 설치 여부를 확인하고, 없으면 사용자에게 한 번만 알린 뒤 0으로 끝내는 식으로 처리합니다.

포맷터가 파일을 바꾸면 Claude가 원래 쓴 내용과 디스크의 내용이 달라집니다. Claude Code는 이후 읽기에서 디스크 내용을 보므로 보통 문제가 없지만, "내가 쓴 줄이 사라졌다"는 혼란을 줄이려면 포맷 규칙을 팀 문서에 적어 둡니다.

## 핵심 개념 6: Notification과 Stop

**Notification**은 Claude가 입력을 기다리거나 권한을 요청할 때 발생합니다. 오래 걸리는 작업을 다른 창에서 하고 있을 때 유용합니다.

```python
import json, sys
from pathlib import Path

payload = json.load(sys.stdin)
message = payload.get("message") or "Claude Code 알림"
with Path(__file__).with_name("notifications.log").open("a", encoding="utf-8") as f:
    f.write(message.strip() + "\n")
```

알림 훅의 stdout은 모델의 컨텍스트에 들어가지 않습니다. 사용자에게 보여 주려면 JSON의 `systemMessage`를 쓰거나, 터미널 알림 시퀀스를 내보냅니다. 로그 파일에 남기는 방식은 나중에 "언제 어떤 알림이 왔는지" 확인할 때 유용합니다.

**Stop**은 Claude가 턴을 끝내려 할 때 실행됩니다. 테스트가 통과하지 않았는데 끝내려 하면 `decision: "block"`으로 계속하게 만들 수 있습니다.

```json
{
  "decision": "block",
  "reason": "pytest tests/orders 가 아직 실패합니다. 출력을 읽고 고친 뒤 다시 실행하세요."
}
```

Stop 훅을 만들 때는 `stop_hook_active`를 확인합니다. 이 값이 `true`면 이미 Stop 훅 때문에 한 번 계속한 턴입니다. 같은 이유로 또 막으면 무한 루프가 됩니다. 두 번째에는 통과시키거나, 실패 원인을 사용자에게 보고하고 멈춥니다.

> [!TIP]
> Stop 훅은 "완료 조건"을 강제하는 강력한 수단이지만, 테스트가 원래 느리거나 불안정하면 세션이 끝나지 않습니다. `/goal`이나 프롬프트로 충분한 작업에는 Stop 훅을 쓰지 말고, "예외 없이 통과해야 하는 검사"에만 씁니다.

## 실무에서는

**훅을 직접 시험합니다.** 설정에 넣기 전에 JSON을 파이프로 넣어 봅니다. 이 한 줄이 디버깅 시간을 크게 줄입니다.

```bash
echo '{"hook_event_name":"PreToolUse","tool_name":"Edit","tool_input":{"file_path":"/repo/.env"}}' \
  | python3 .claude/hooks/guard_paths.py
```

**로그를 남깁니다.** 훅은 조용히 실패하기 쉽습니다. `~/.claude/hooks/hooks.log`에 시각·이벤트·판단을 한 줄씩 남기면, "왜 이 편집이 막혔지"를 추적할 수 있습니다. 단, 로그에 파일 내용이나 비밀 값을 쓰지 않습니다.

**훅은 작게 나눕니다.** 하나의 스크립트가 보호·포맷·알림을 모두 하면 실패 원인을 찾기 어렵습니다. 이벤트별로 파일을 나누고, 공통 로직은 같은 폴더의 모듈로 둡니다.

**훅과 권한을 겹으로 둡니다.** `.env` 보호는 `permissions.deny`의 `Read(.env)`와 PreToolUse 훅을 함께 씁니다. deny는 읽기 자체를 막고, 훅은 편집 도구에 맥락 있는 이유를 보여 줍니다. 하나가 뚫려도 다른 하나가 남습니다.

**팀에 배포할 때는 리뷰를 거칩니다.** 프로젝트 훅은 코드입니다. PR에서 스크립트를 읽고, 외부 네트워크 호출이나 `rm`·`git push` 같은 부작용이 없는지 확인합니다. 플러그인으로 배포하면 버전과 변경 이력을 남길 수 있습니다.

**흔한 실패 패턴**을 정리합니다.

- **모든 도구에 훅을 검:** 매 호출마다 수백 밀리초가 붙어 세션이 느려집니다. matcher를 좁힙니다.
- **exit 0으로 거부하기:** JSON 없이 0으로 끝나면 "성공"입니다. 거부는 exit 2 또는 `permissionDecision: deny`입니다.
- **stderr에 비밀 출력:** 차단 메시지는 Claude와 로그에 남습니다. 토큰이나 고객 정보를 쓰지 않습니다.
- **Stop 훅 무한 루프:** `stop_hook_active`를 확인하지 않으면 세션이 끝나지 않습니다.
- **훅을 CLAUDE.md 대신 쓰기:** 취향·선호는 훅이 아니라 CLAUDE.md나 출력 스타일에 둡니다.

## 과제

오른쪽 IDE의 `exercise/SCENARIO.md`를 읽고, orders-api 팀의 훅 세 개를 완성하세요.

1. `exercise/.claude/settings.json`: PreToolUse·PostToolUse·Notification 훅 등록
2. `exercise/.claude/hooks/guard_paths.py`: `.env`, `secrets/`, `infra/prod/`는 deny, `migrations/`는 ask
3. `exercise/.claude/hooks/format_file.py`: `.py` 파일만 ruff로 포맷, 실패하면 exit 2
4. `exercise/.claude/hooks/notify.py`: 알림 메시지를 `notifications.log`에 기록

`check.py`는 설정의 구조와 matcher를 확인하고, 각 스크립트에 실제 JSON을 넣어 판정과 파일 변경을 검사합니다. 보호 경로·허용 경로·확장자·인자 없음 같은 경계 사례도 함께 봅니다.

## 정리

- 훅은 Claude Code가 직접 실행하는 스크립트입니다. 모델의 판단과 무관하게, 정해진 시점에 돕니다.
- PreToolUse는 실행 전에 막고, PostToolUse는 실행 뒤에 후처리합니다. matcher는 도구 이름에 맞습니다.
- 입력은 stdin JSON입니다. `tool_name`, `tool_input`, `tool_response`, `stop_hook_active`를 읽습니다.
- exit 0은 성공, 2는 차단(stderr가 Claude에게), 그 밖은 비차단 오류입니다. JSON 출력과 2는 함께 쓰지 않습니다.
- 보호는 경로 구성 요소로 판단하고, 권한 deny 규칙과 겹으로 둡니다.
- 훅은 권한 프롬프트 없이 실행됩니다. 저장소에 커밋하기 전에 반드시 읽고 리뷰합니다.

## 다음 강의 예고

다음 강의 [개인화](/courses/claude/03-customize/05-personalize)에서는 팀 규칙이 아니라 **나에게 맞는 환경**을 만듭니다. 응답 스타일, 상태줄, 키 바인딩, 모델과 노력 수준을 상황에 맞게 고르는 법을 다룹니다.

## 더 읽을거리

- [Hooks reference — events, input, output, exit codes](https://code.claude.com/docs/en/hooks)
- [Hooks guide — examples and troubleshooting](https://code.claude.com/docs/en/hooks-guide)
- [Settings — hooks locations and disableAllHooks](https://code.claude.com/docs/en/settings)
- [Security — reviewing hooks and permissions](https://code.claude.com/docs/en/security)
- [Plugins reference — hooks/hooks.json and CLAUDE_PLUGIN_ROOT](https://code.claude.com/docs/en/plugins-reference)
