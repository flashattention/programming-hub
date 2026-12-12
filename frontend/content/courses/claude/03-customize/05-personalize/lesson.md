---
title: "개인화 — 나에게 맞는 작업 환경"
summary: "같은 Claude Code를 쓰더라도 응답의 밀도, 화면에 보이는 정보, 손이 기억하는 단축키, 작업에 맞는 모델과 노력 수준은 사람마다 다릅니다. 출력 스타일과 상태줄, 키 바인딩, 모델·effort 선택을 공식 형식대로 설정하고, 내 작업에 맞는 상태줄 스크립트와 간결한 출력 스타일을 직접 만듭니다."
duration: 45
level: 초급
tags: [claude-code, output-styles, statusline, keybindings, model]
requiresKey: false
objectives:
  - 출력 스타일이 CLAUDE.md·스킬과 무엇이 다른지 설명하고 커스텀 스타일을 작성할 수 있다
  - statusLine 스크립트가 stdin으로 받는 정보로 한 줄 상태줄을 만들 수 있다
  - keybindings.json의 context·bindings 구조를 읽고 단축키를 바꿀 수 있다
  - 작업 성격에 따라 모델과 effort 수준을 고르고 그 비용을 설명할 수 있다
  - 개인 설정과 팀 설정을 구분해 어디에 무엇을 둘지 판단할 수 있다
---

## 왜 필요한가요?

같은 저장소에서 일하는 두 사람을 봅니다. 한 사람은 Claude의 답이 길다고 느껴서 매번 "결론부터, 세 줄로"라고 입력합니다. 다른 사람은 지금 어느 브랜치에 있는지, 컨텍스트가 얼마나 찼는지 확인하려고 `/status`를 계속 엽니다. 세 번째 사람은 사소한 rename에 상위 모델과 최대 노력 수준을 쓰고, 어려운 동시성 버그는 기본 설정으로 처리합니다.

이 차이는 실력이 아니라 **환경 설정**에서 옵니다. Claude Code는 기본값이 하나뿐이지만, 개인화 지점을 제공합니다.

| 개인화 대상 | 바꾸는 것 | 두는 곳 |
|---|---|---|
| 출력 스타일 | 응답의 구조·길이·설명 방식 | `~/.claude/output-styles/` |
| 상태줄 | 프롬프트 아래 한 줄에 보이는 정보 | `settings.json`의 `statusLine` |
| 키 바인딩 | 어떤 키가 어떤 동작을 하는지 | `~/.claude/keybindings.json` |
| 모델·effort | 추론의 깊이, 속도, 비용 | `/model`, `/effort`, 설정 |

```mermaid
flowchart TB
    U["사용자 설정<br/>~/.claude/settings.json"] --> E["이 세션의 유효 설정"]
    P["프로젝트 설정<br/>.claude/settings.json"] --> E
    L["로컬 설정<br/>.claude/settings.local.json"] --> E
    K["~/.claude/keybindings.json"] --> E
    E --> O["출력 스타일"]
    E --> S["상태줄"]
    E --> M["모델·effort"]
```

중요한 구분이 하나 있습니다. **팀의 규칙은 프로젝트에, 나의 취향은 사용자 설정에** 둡니다. 코드 스타일 가이드는 `.claude/settings.json`과 CLAUDE.md로 공유하지만, "나는 답을 짧게 받고 싶다"는 내 `~/.claude`에 둡니다. 이 구분을 지키지 않으면 내 취향이 팀 전체의 기본값이 되거나, 팀 규칙이 내 설정에 묻힙니다.

## 핵심 개념 1: 출력 스타일

**출력 스타일(output style)**은 Claude의 시스템 프롬프트에 붙는 응답 지침입니다. "답을 어떻게 구성할지"를 바꾸는 것이지, "무엇을 아는지"를 바꾸는 것이 아닙니다.

기본 제공 스타일에는 Default, Explanatory, Learning 등이 있습니다. Explanatory는 구현 선택과 코드베이스 패턴을 더 설명하고, Learning은 학습을 위해 일부 코드를 직접 작성하게 합니다. `/config`의 Output style 항목에서 고릅니다. 별도의 `/output-style` 명령은 최근 버전에서 제거되고 `/config`로 합쳐졌으므로, 습관적으로 명령을 찾지 않습니다.

### 커스텀 스타일 만들기

스타일은 마크다운 파일 하나입니다. 사용자 스타일은 `~/.claude/output-styles/`, 프로젝트 스타일은 `.claude/output-styles/`에 둡니다.

```markdown
---
name: concise
description: 결론과 근거만 남기는 간결한 리뷰 스타일
keep-coding-instructions: true
---

- 첫 문장에 결론을 씁니다. 인사말과 "물론입니다"로 시작하지 않습니다.
- 목록은 3개 이하로 유지하고, 비교가 필요할 때만 표로 만듭니다.
- 파일을 언급할 때는 `경로:줄` 형식으로 씁니다.
- 추측과 확인한 사실을 구분합니다. 확인하지 못했으면 "확인 필요"라고 씁니다.
```

프런트매터의 `name`은 `/config` 목록에 보이는 이름이고, 생략하면 파일 이름을 씁니다. `description`은 선택이지만, 여러 스타일을 두면 구분에 도움이 됩니다. `keep-coding-instructions`가 `true`면 Claude Code의 기본 코딩 지침이 스타일과 함께 유지됩니다. `false`면 그 지침을 대체하므로, 테스트 실행·도구 사용·안전 규칙을 스타일 본문에 직접 써야 합니다. 특별한 이유가 없다면 `true`를 권합니다.

스타일을 고르면 그 선택이 **로컬 설정**(`.claude/settings.local.json`)에 저장됩니다. 그래서 저장소를 커밋해도 팀원의 스타일은 바뀌지 않습니다. 팀 전체의 기본 스타일을 정하려면 프로젝트 설정의 `outputStyle`을 쓸 수 있지만, 대개는 각자 고르게 두는 편이 좋습니다.

### CLAUDE.md, 스킬, 출력 스타일의 차이

세 가지 모두 "지시"지만 적용되는 범위와 시점이 다릅니다.

| | CLAUDE.md | 스킬 | 출력 스타일 |
|---|---|---|---|
| 적용 | 모든 턴 | 호출한 턴 이후 | 모든 응답 |
| 내용 | 프로젝트 사실·명령·함정 | 특정 작업의 절차 | 응답의 형식·태도 |
| 예 | "테스트는 pnpm test" | "릴리스 노트 만드는 절차" | "결론부터 세 줄로" |
| 두는 곳 | 저장소 | 저장소·개인 | 주로 개인 |

"이 저장소에서는 커밋 메시지를 Conventional Commits로 쓴다"는 CLAUDE.md에, "답을 짧게 해 달라"는 출력 스타일에 둡니다. 스타일은 코드의 사실을 모르므로, 프로젝트 규칙을 스타일에 넣으면 다른 저장소에도 따라갑니다.

> [!NOTE]
> 출력 스타일은 응답의 **형식**을 바꾸는 도구입니다. 안전 규칙이나 권한을 바꾸지 않습니다. "위험한 명령을 실행하지 않는다"를 스타일에 적어도 강제되지 않습니다. 그런 규칙은 권한 규칙과 [훅](/courses/claude/03-customize/04-hooks)의 몫입니다.

▶ 오른쪽 IDE의 `examples/01_output_style.py` 를 실행해 보세요. 같은 작업 기록에 기본 스타일과 간결 스타일을 적용해, 어떤 문장이 남고 지워지는지 비교합니다.

## 핵심 개념 2: 상태줄

**상태줄(status line)**은 프롬프트 아래에 한 줄로 표시되는 정보입니다. 기본 상태줄은 모델과 현재 디렉터리 정도를 보여 줍니다. 여기에 브랜치, 컨텍스트 사용률, 세션 비용을 넣으면 `/status`를 열지 않아도 됩니다.

상태줄은 `settings.json`의 `statusLine`에 명령을 등록합니다.

```json
{
  "statusLine": {
    "type": "command",
    "command": "python3 \"$CLAUDE_PROJECT_DIR/.claude/statusline.py\"",
    "padding": 0
  }
}
```

```mermaid
flowchart LR
    J["stdin JSON<br/>model · workspace · cost"] --> S["statusline.py"]
    S --> F["stdout 첫 줄"]
    F --> T["터미널 상태줄"]
```

Claude Code는 이 명령을 실행하고, **stdin으로 JSON을 넣은 뒤 stdout의 첫 줄**을 상태줄로 그립니다. 여러 줄을 출력해도 첫 줄만 보입니다.

### 어떤 정보가 들어오는가

문서 기준으로 다음과 같은 필드가 들어옵니다. 버전에 따라 필드가 늘어날 수 있으므로 스크립트에서는 항상 `.get()`으로 방어합니다.

| 필드 | 내용 | 활용 |
|---|---|---|
| `model.display_name` | 현재 모델의 표시 이름 | 모델 이름 |
| `workspace.current_dir` | 현재 작업 디렉터리 | 폴더 이름 |
| `workspace.project_dir` | 프로젝트 루트 | 상대 경로 계산 |
| `context_window.used_percentage` | 컨텍스트 사용률(%) | `ctx 42%` |
| `cost.total_cost_usd` | 세션 누적 비용(달러) | `$0.12` |
| `output_style.name` | 선택한 출력 스타일 | 스타일 표시 |
| `version` | Claude Code 버전 | 문제 보고 시 |
| `session_id` | 세션 ID | 로그 상관관계 |

상태줄 스크립트는 자주, 그리고 짧은 간격으로 다시 실행됩니다. 무거운 네트워크 호출이나 전체 저장소 스캔을 넣으면 세션이 눈에 띄게 느려집니다. `git branch --show-current` 정도는 괜찮지만, 매번 `git status`를 돌리는 것은 피합니다.

```python
#!/usr/bin/env python3
import json
import subprocess
import sys
from pathlib import Path

data = json.load(sys.stdin)
model = (data.get("model") or {}).get("display_name") or "Claude"
cwd = (data.get("workspace") or {}).get("current_dir") or "."
name = Path(cwd).name or "repo"

try:
    branch = subprocess.run(
        ["git", "-C", cwd, "branch", "--show-current"],
        capture_output=True, text=True, timeout=0.5,
    ).stdout.strip() or "-"
except (OSError, subprocess.TimeoutExpired):
    branch = "-"

used = round(float((data.get("context_window") or {}).get("used_percentage") or 0))
cost = float((data.get("cost") or {}).get("total_cost_usd") or 0)
print(f"{model} · {name} · {branch} · ctx {used}% · ${cost:.2f}")
```

`timeout=0.5`처럼 상한을 두는 이유는, git이 느린 저장소(네트워크 마운트, 큰 인덱스)에서 상태줄이 멈추는 것을 막기 위해서입니다. 실패하면 `-`로 표시하고 넘어갑니다.

> [!TIP]
> 상태줄에 비밀 값을 넣지 않습니다. 상태줄은 화면 녹화·스크린샷·페어 프로그래밍에 그대로 노출됩니다. API 키, 고객 이메일, 내부 URL을 표시하지 않습니다.

▶ `examples/02_statusline.py` 를 실행해 보세요. 샘플 JSON을 넣어 상태줄 한 줄을 만들고, 필드가 빠졌을 때의 fallback도 확인합니다.

## 핵심 개념 3: 키 바인딩

**키 바인딩(keybindings)**은 `~/.claude/keybindings.json`에서 바꿉니다. `/keybindings`를 실행하면 이 파일이 편집기에서 열립니다. 형식은 "컨텍스트별 블록의 배열"입니다.

```json
{
  "$schema": "https://www.schemastore.org/claude-code-keybindings.json",
  "bindings": [
    {
      "context": "Chat",
      "bindings": {
        "ctrl+alt+h": "app:help"
      }
    }
  ]
}
```

- `bindings`는 **배열**입니다. 키를 바로 나열한 평면 객체가 아닙니다.
- 각 블록은 `context`와 `bindings`를 가집니다. 컨텍스트가 다르면 같은 키를 다른 동작에 쓸 수 있습니다.
- 동작 이름은 `app:help`처럼 `영역:동작` 형식입니다. 정확한 이름은 `/keybindings`와 문서에서 확인합니다.
- `null`을 값으로 두면 기본 바인딩을 해제합니다.
- 같은 컨텍스트에서 같은 키를 두 번 정의하면 마지막 값만 쓰입니다. 파일은 저장 즉시 다시 읽히므로 재시작이 필요 없습니다.

키 바인딩은 **터미널과 OS의 단축키와 충돌**할 수 있습니다. `ctrl+c`는 인터럽트, `ctrl+z`는 서스펜드처럼 터미널이 먼저 가로채는 키가 있습니다. 충돌 경고는 디버그 로그에 남으므로, 바꾼 키가 동작하지 않으면 `claude --debug`로 확인합니다.

키 바인딩은 개인 취향의 대표적인 예입니다. 저장소에 커밋하지 않고 `~/.claude/keybindings.json`에만 둡니다.

## 핵심 개념 4: 모델과 effort

모델과 노력 수준은 "얼마나 깊게 생각할지"를 정합니다. 둘 다 품질·속도·비용에 영향을 주지만, 조절하는 방식이 다릅니다.

**모델**은 `/model`로 바꾸고, 세션 시작 시 `--model`로 지정할 수 있습니다. `sonnet`, `opus`, `haiku` 같은 별칭과 전체 모델 이름을 씁니다. 별칭은 시점에 따라 바뀌므로, 스크립트나 문서에 고정하기보다 `/model`에서 현재 목록을 확인합니다.

**effort**는 같은 모델이 얼마나 많은 추론을 하게 할지 정합니다. `/effort` 또는 `--effort`로 `low`, `medium`, `high`, `xhigh`, `max` 중에서 고릅니다. 높은 수준은 어려운 설계·디버깅에 도움이 되지만, 지연 시간과 토큰 사용량이 늘어납니다. 낮은 수준은 기계적인 변경·검색·요약에 적합합니다.

| 작업 | 모델 | effort | 이유 |
|---|---|---|---|
| 오타·rename·포맷 | 빠른 모델 | low | 판단이 거의 필요 없음 |
| 일상적인 기능 구현 | 기본 모델 | medium | 속도와 품질의 균형 |
| 여러 파일에 걸친 설계 | 상위 모델 | high | trade-off 비교가 필요 |
| 원인을 모르는 동시성 버그 | 상위 모델 | xhigh·max | 가설을 세우고 검증하는 반복 |
| 대량 파일 분류 | 빠른 모델 | low | 처리량이 중요 |

설정 파일의 `model`과 `effortLevel`로 기본값을 정할 수 있지만, 둘 다 세션 중에 `/model`·`/effort`로 바꾸는 편이 일반적입니다.

> [!WARNING]
> "가장 높은 모델·최대 effort"가 항상 좋은 답은 아닙니다. 단순한 작업에 최대 설정을 쓰면 비용과 대기 시간만 늘고, 긴 컨텍스트에서는 오히려 주의가 분산될 수 있습니다. **작업의 난이도에 맞추는 것**이 개인화의 목적입니다.

▶ `examples/03_model_effort.py` 를 실행해 보세요. 작업 목록에 모델·effort를 배정하고, 각 선택의 예상 비용과 이유를 표로 보여 줍니다.

## 실무에서는

**설정을 층으로 나눕니다.** 팀 규칙은 `.claude/settings.json`(커밋), 개인 취향은 `~/.claude/settings.json`, 이 저장소에서만 필요한 실험은 `.claude/settings.local.json`에 둡니다. 상태줄·출력 스타일·키 바인딩은 개인 것이므로 사용자 층이 자연스럽습니다.

**상태줄은 작고 빠르게 유지합니다.** 브랜치와 컨텍스트 사용률 정도면 충분합니다. git 상태·테스트 결과·네트워크 정보를 넣기 시작하면 상태줄이 작업을 방해합니다. 느린 호출이 필요하면 캐시 파일을 쓰고, 오래된 값임을 표시합니다.

**출력 스타일은 한 문장으로 설명합니다.** "간결하게"는 사람마다 다릅니다. "첫 문장에 결론, 목록은 3개 이하, 비교만 표로"처럼 **셀 수 있는 규칙**으로 씁니다. 스타일이 길어지면 시스템 프롬프트를 차지하므로, 10줄 안쪽을 권합니다.

**모델 선택을 기록합니다.** 왜 이 작업에 상위 모델을 썼는지 PR이나 커밋 메시지에 한 줄 남기면, 나중에 비용을 줄일 지점을 찾기 쉽습니다. "복잡해서"가 아니라 "캐시 무효화 경로를 추적해야 해서"처럼 이유를 씁니다.

**개인화를 팀 표준으로 착각하지 않습니다.** 내 상태줄이 좋아 보여도 팀원의 터미널 폭·폰트·OS가 다릅니다. 공유하려면 스크립트를 플러그인이나 저장소의 `scripts/`에 두고, 각자 선택하게 합니다.

**흔한 실패 패턴**을 정리합니다.

- **`/output-style` 명령을 찾음**: 최근 버전에서는 `/config`의 Output style 항목으로 이동했습니다.
- **상태줄에서 매번 `git status`**: 큰 저장소에서 눈에 띄게 느려집니다. 브랜치 정도로 줄입니다.
- **keybindings.json을 평면 객체로 작성**: `{"bindings": [...]}` 배열이어야 합니다.
- **모든 작업에 최대 effort**: 비용과 대기가 늘고 품질 향상은 작업에 따라 다릅니다.
- **개인 스타일을 저장소에 커밋**: 팀원의 응답 형식이 의도치 않게 바뀝니다.

## 과제

오른쪽 IDE의 `exercise/SCENARIO.md`를 읽고, orders-api 팀에서 쓰는 개인화 파일 세 개를 완성하세요.

1. `exercise/.claude/settings.local.json`: `statusLine`과 `outputStyle` 등록
2. `exercise/.claude/statusline.py`: 모델·폴더·브랜치·컨텍스트·비용을 한 줄로 출력
3. `exercise/.claude/output-styles/concise.md`: 결론 우선, 3개 이하 목록, 비교만 표, 사실/추측 구분

`check.py`는 설정의 형식과 명령 경로를 확인하고, 상태줄 스크립트를 실제 git 저장소에서 여러 JSON으로 실행해 출력 형식을 비교합니다. 필드가 빠졌을 때의 fallback과 긴 출력(첫 줄만 사용)도 검사합니다.

## 정리

- 출력 스타일은 응답의 형식을 바꾸고, `/config`에서 고릅니다. `keep-coding-instructions: true`면 기본 코딩 지침이 유지됩니다.
- 상태줄은 `statusLine` 명령이 stdin으로 받은 JSON을 바탕으로 stdout 첫 줄을 그립니다. 자주 실행되므로 가볍게 만듭니다.
- 키 바인딩은 `~/.claude/keybindings.json`의 `{"bindings": [{context, bindings}]}` 구조입니다.
- 모델과 effort는 작업 난이도에 맞춥니다. 최대 설정이 항상 정답은 아닙니다.
- 팀 규칙은 프로젝트에, 개인 취향은 사용자 설정에 둡니다.

## 다음 강의 예고

여기까지가 프로젝트를 Claude에 맞추는 일이었습니다. 다음 모듈 [확장하기](/courses/claude/04-extend/01-mcp)에서는 Claude Code 밖의 시스템을 도구로 연결하는 **MCP**부터 시작합니다. 이슈 트래커, 데이터베이스, 사내 문서를 Claude가 직접 다루게 만드는 법을 배웁니다.

## 더 읽을거리

- [Output styles — custom styles and keep-coding-instructions](https://code.claude.com/docs/en/output-styles)
- [Status line — JSON input and command configuration](https://code.claude.com/docs/en/statusline)
- [Keybindings — contexts, actions and chords](https://code.claude.com/docs/en/keybindings)
- [Model configuration — aliases, effort and fallback](https://code.claude.com/docs/en/model-config)
- [Settings — user, project and local scopes](https://code.claude.com/docs/en/settings)
