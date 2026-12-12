---
title: "Agent SDK"
summary: "Claude Code의 에이전트 루프를 파이썬·타입스크립트 라이브러리로 가져옵니다. query()의 메시지 흐름, 커스텀 도구와 MCP, 권한 콜백과 훅, 세션 재개와 비용 추적을 익힌 뒤 도구 호출을 정책으로 통제하는 미니 에이전트 루프를 직접 구현합니다."
duration: 60
level: 고급
tags: [claude-code, agent-sdk, python, tools, permissions]
requiresKey: false
objectives:
  - Agent SDK가 CLI·Client SDK·Managed Agents와 어떻게 다른지 설명할 수 있다
  - query()의 메시지 흐름과 옵션으로 에이전트 실행을 구성할 수 있다
  - 커스텀 도구를 정의하고 권한 콜백으로 호출을 통제할 수 있다
  - 세션 재개·포크와 비용 추적을 설명할 수 있다
  - 정책 기반 권한 검사가 들어간 도구 루프를 구현할 수 있다
---

## 왜 필요한가요?

지금까지 Claude Code는 터미널과 CI에서 쓰는 도구였습니다. 그런데 사내 승인 시스템에 "이 PR을 검토해 줘" 버튼을 붙이고, 고객 지원 콘솔에서 "이 티켓을 분류하고 담당자를 추천해 줘"를 실행하고, 배치 작업으로 수백 개의 리포를 점검하려면 어떻게 해야 할까요? 셸 명령을 문자열로 조립하는 방법도 있지만, 대화 상태·도구 결과·권한·에러를 직접 다뤄야 하는 순간 금세 한계가 옵니다.

**Agent SDK**는 Claude Code의 에이전트 루프를 라이브러리로 제공합니다. 같은 내장 도구(Read, Edit, Bash 등), 같은 컨텍스트 관리, 같은 권한·훅·서브에이전트·MCP를 파이썬이나 타입스크립트 코드에서 쓸 수 있습니다.

```mermaid
flowchart LR
    A[내 애플리케이션] --> B[Agent SDK]
    B --> C[Claude Code 에이전트 루프]
    C --> D[내장 도구<br/>Read · Edit · Bash]
    C --> E[내 도구<br/>MCP · 인프로세스]
    C --> F[권한 · 훅]
    C --> G[세션 · 컨텍스트]
    D --> H[결과 메시지]
    E --> H
    F --> H
    H --> A
```

CLI의 `-p`도 같은 루프를 부르지만, SDK는 그 위에 **타입이 있는 메시지 스트림, 도구 승인 콜백, 세션 객체, 비용 집계**를 얹습니다. "한 번 호출하고 결과를 파싱"하는 수준을 넘어, 대화를 이어가고 도구 실행을 애플리케이션 정책으로 통제하려면 SDK가 맞습니다.

이 강의의 예제는 샌드박스에 Claude Code 바이너리가 없으므로 SDK를 실제로 실행하지 않습니다. 대신 SDK가 주고받는 메시지 구조를 그대로 흉내 내어, 여러분이 작성할 루프와 권한 정책을 검증합니다. 실제 프로젝트에서는 `claude-agent-sdk`(Python) 또는 `@anthropic-ai/claude-agent-sdk`(TypeScript)를 설치하고 같은 코드를 씁니다.

## 핵심 개념 1: SDK의 자리

공식 문서는 네 가지 도구를 구분합니다.

| 하고 싶은 것 | 쓰는 것 | 얻는 것 |
|---|---|---|
| 내 파이썬·TS 앱 안에서 Claude Code 에이전트를 돌린다 | Agent SDK | 내장 도구, 권한, 세션, 훅, MCP |
| 터미널에서 대화형으로 개발한다 | Claude Code CLI | 사람이 쓰는 인터페이스 |
| Claude API를 직접 호출한다 | Client SDK(anthropic) | 원시 Messages API, 도구 루프는 내가 작성 |
| Anthropic이 호스트하는 에이전트를 쓴다 | Managed Agents | 호스팅된 에이전트 하네스 |

Agent SDK와 Client SDK를 헷갈리기 쉽습니다.

- **Client SDK**는 모델에게 메시지를 보내고 `tool_use`를 받아 여러분이 실행한 뒤 `tool_result`를 다시 보내는 **원시 루프**를 제공합니다. 도구 실행, 대화 기록, 컨텍스트 압축을 직접 관리합니다.
- **Agent SDK**는 그 루프 전체를 이미 구현한 **에이전트 하네스**입니다. 파일 읽기·수정, 셸 실행, 권한, 서브에이전트, 스킬, MCP 연결이 들어 있습니다. 여러분은 "무엇을 맡길지"와 "무엇을 막을지"를 정합니다.

파이썬 패키지는 `claude-agent-sdk`, 타입스크립트 패키지는 `@anthropic-ai/claude-agent-sdk`입니다. SDK는 내부적으로 Claude Code 실행 파일을 구동하므로, 배포 환경에 그 실행 파일과 인증이 준비되어 있어야 합니다. 또한 Anthropic은 승인 없이 제3자 제품이 claude.ai 로그인을 제공하는 것을 허용하지 않으므로, 제품에 넣을 때는 API 키 인증을 씁니다.

## 핵심 개념 2: query()와 메시지 흐름

가장 단순한 실행은 `query()`입니다. 프롬프트와 옵션을 주면 메시지의 비동기 스트림이 돌아옵니다.

```python
import anyio
from claude_agent_sdk import ClaudeAgentOptions, query

async def main():
    options = ClaudeAgentOptions(
        system_prompt="너는 주문 API 팀의 코드 리뷰어다. 근거 없는 추측은 하지 않는다.",
        allowed_tools=["Read", "Grep", "Glob"],
        permission_mode="default",
        cwd="/srv/orders-api",
        max_turns=6,
    )
    async for message in query(prompt="src/orders 의 트랜잭션 경계를 검토해 줘", options=options):
        print(type(message).__name__, message)

anyio.run(main)
```

메시지 타입은 대화형 세션에서 보던 것과 같습니다.

| 메시지 | 내용 | 활용 |
|---|---|---|
| `SystemMessage` (`init`) | 세션 ID, 모델, 도구, MCP 서버 | 어떤 환경으로 시작했는지 기록 |
| `AssistantMessage` | 텍스트, `ToolUseBlock`, 사고 블록 | 진행 표시, 도구 호출 추적 |
| `UserMessage` | `ToolResultBlock` | 도구 실행 결과 확인 |
| `ResultMessage` | 최종 결과, 비용, 사용량, 오류 여부 | 성공 판정, 비용 집계 |

`ResultMessage`의 `total_cost_usd`와 usage는 클라이언트 추정치입니다. 여러 번 호출해 누적 비용을 보려면 각 결과의 값을 더하거나, 세션을 이어서 실행할 때의 누적 값을 사용합니다.

### 주요 옵션

| 옵션 | 역할 | 실무 팁 |
|---|---|---|
| `system_prompt` | 에이전트의 역할·규칙 | 앱의 정책을 명시 |
| `allowed_tools` | 승인 없이 쓸 도구 | 최소로, 읽기부터 |
| `permission_mode` | 기본 권한 모드 | `default`, `acceptEdits`, `plan`, `bypassPermissions` 등 |
| `cwd` | 작업 디렉터리 | 요청·리포별로 분리 |
| `max_turns` | 턴 상한 | 비용·루프 방지 |
| `setting_sources` | 어떤 설정 파일을 읽을지 | `[]`로 프로젝트 설정 차단 가능 |
| `mcp_servers` | MCP 서버 정의 | stdio·HTTP·인프로세스 |
| `hooks` | 수명주기 콜백 | 감사·차단·포맷 |
| `can_use_tool` | 도구 승인 콜백 | 애플리케이션 정책 집행 |

`setting_sources`는 특히 중요합니다. 기본값에 따라 프로젝트의 `.claude/settings.json`, CLAUDE.md, 스킬, 훅이 로드됩니다. 여러분의 앱이 사용자 저장소를 대신 실행한다면, 그 저장소의 설정이 앱의 권한을 바꾸지 않도록 범위를 명시합니다.

### 대화를 이어가기

한 번의 `query()`는 한 작업입니다. 여러 턴을 오가며 사용자와 상호작용하려면 `ClaudeSDKClient`를 씁니다.

```python
from claude_agent_sdk import ClaudeSDKClient, ClaudeAgentOptions

async with ClaudeSDKClient(options=ClaudeAgentOptions(allowed_tools=["Read"])) as client:
    await client.query("auth 모듈 구조를 설명해 줘")
    async for message in client.receive_response():
        ...
    await client.query("그중 토큰 갱신 부분만 더 자세히")
    async for message in client.receive_response():
        ...
```

세션은 `resume`으로 이어가고, `fork_session`으로 갈라칠 수 있습니다. 같은 세션을 이어가면 이전 대화와 도구 결과가 컨텍스트에 남습니다. 새 요청은 새 세션으로 시작하는 편이 오염이 적습니다.

▶ `examples/01_message_flow.py`를 실행해 보세요. SDK 메시지와 같은 모양의 이벤트를 순서대로 읽어 텍스트·도구 호출·결과·비용을 분리합니다.

## 핵심 개념 3: 커스텀 도구와 MCP

Agent SDK에서 도구를 추가하는 방법은 두 가지입니다.

1. **외부 MCP 서버**: 이미 있는 MCP 서버를 `mcp_servers`에 연결합니다. stdio, HTTP, SSE를 지원합니다.
2. **인프로세스 SDK MCP 서버**: 파이썬 함수에 `@tool`을 붙여 앱 안에서 도구를 정의합니다. 별도 프로세스가 없어 배포가 간단합니다.

```python
from claude_agent_sdk import create_sdk_mcp_server, tool

@tool("lookup_order", "주문 ID로 주문 상태를 조회한다", {"order_id": str})
async def lookup_order(args):
    order = await db.get_order(args["order_id"])
    return {"content": [{"type": "text", "text": f"{order.status} / {order.updated_at}"}]}

server = create_sdk_mcp_server(name="orders", version="1.0.0", tools=[lookup_order])
options = ClaudeAgentOptions(
    mcp_servers={"orders": server},
    allowed_tools=["mcp__orders__lookup_order"],
)
```

도구 이름은 `mcp__<서버>__<도구>` 규칙을 따릅니다. `allowed_tools`에 이 이름을 넣어야 승인 없이 실행됩니다. 서버 이름과 도구 이름을 바꾸면 권한 규칙도 함께 바꿔야 하므로, 이름은 공개 API처럼 다룹니다.

도구 설명은 모델이 언제 그 도구를 쓸지 결정하는 근거입니다. "주문을 조회한다"보다 "주문 ID로 결제·배송 상태와 마지막 갱신 시각을 조회한다. 주문 ID는 숫자 8자리다"가 훨씬 정확한 호출을 만듭니다. 입력 스키마에 필수 필드와 형식을 적고, 반환은 모델이 읽기 좋은 텍스트나 JSON으로 만듭니다.

> [!TIP]
> 도구가 많아지면 `tool_search`로 필요한 도구만 불러오게 할 수 있습니다. 모든 도구 정의를 시스템 프롬프트에 넣으면 토큰과 혼동이 함께 늘어납니다.

## 핵심 개념 4: 권한 콜백과 훅

Agent SDK의 권한은 CLI의 `allow`/`deny` 규칙과 **애플리케이션 콜백** 두 층으로 구성됩니다.

### can_use_tool

`can_use_tool`은 도구 호출 직전에 불립니다. 도구 이름, 입력, 컨텍스트를 받아 허용·거부를 돌려줍니다.

```python
from claude_agent_sdk import PermissionResultAllow, PermissionResultDeny

ALLOW_WRITE = False  # 앱 설정에서 주입한다

async def can_use_tool(tool_name, tool_input, context):
    if tool_name == "Bash":
        command = tool_input.get("command", "")
        if any(bad in command for bad in ("rm -rf", "sudo", "curl", "git push")):
            return PermissionResultDeny(message="이 명령은 앱 정책에서 금지됩니다")
        if not command.startswith(("pytest", "ruff", "git status", "git diff")):
            return PermissionResultDeny(message="허용 목록에 없는 셸 명령입니다")
    if tool_name in {"Write", "Edit"} and not ALLOW_WRITE:
        return PermissionResultDeny(message="쓰기 권한이 없는 세션입니다")
    return PermissionResultAllow()
```

콜백은 **결정적 정책**을 담는 곳입니다. "위험해 보이면 거부"를 모델의 판단에 맡기지 않고, 코드로 씁니다. 거부 메시지는 모델에게도 전달되므로, 모델이 우회를 시도하지 않도록 이유를 분명히 적습니다.

주의할 점이 있습니다. `Bash` 명령 문자열 검사는 보안 경계가 아닙니다. `sh -c 'curl ...'`, `/usr/bin/curl`, 스크립트 파일 실행은 문자열 검사를 우회합니다. 정말로 막아야 하는 것은 샌드박스·컨테이너·네트워크 정책으로 막고, 콜백은 흔한 실수를 줄이는 층으로 씁니다.

### 훅

훅은 수명주기 이벤트에 붙습니다.

| 훅 | 시점 | 쓰임 |
|---|---|---|
| `PreToolUse` | 도구 실행 전 | 차단, 입력 수정, 감사 로그 |
| `PostToolUse` | 도구 실행 후 | 포맷, 결과 검증, 알림 |
| `UserPromptSubmit` | 사용자 입력 직전 | 입력 정규화, 금지어 차단 |
| `Stop` | 턴 종료 직전 | 남은 작업 확인, 강제 계속 |
| `SessionStart`/`SessionEnd` | 세션 시작·종료 | 환경 준비, 정리, 텔레메트리 |

`PreToolUse` 훅은 `can_use_tool`과 역할이 겹쳐 보입니다. 차이는 **누가 결정하나**입니다. `can_use_tool`은 SDK를 감싼 애플리케이션이, 훅은 에이전트 설정의 일부로 실행됩니다. 정책을 앱 코드에 두고 싶으면 콜백, 여러 진입점(CLI·SDK)에서 같은 규칙을 쓰고 싶으면 훅이 낫습니다.

> [!WARNING]
> `bypassPermissions` 모드는 모든 권한 검사를 우회합니다. 격리된 일회성 컨테이너가 아니라면 쓰지 않습니다. SDK에서 이 모드를 선택할 수 있게 만들었다면, 그것은 앱의 기능이 아니라 취약점일 수 있습니다.

## 핵심 개념 5: 운영에 필요한 것들

### 격리

Agent SDK는 파일을 읽고 셸을 실행합니다. 앱이 여러 사용자의 요청을 처리한다면, 요청마다 작업 디렉터리를 분리합니다. 공유 디렉터리를 쓰면 A 사용자의 에이전트가 B 사용자의 파일을 보게 됩니다.

```python
options = ClaudeAgentOptions(cwd=f"/work/{job_id}", setting_sources=[], max_turns=8)
```

`setting_sources=[]`는 프로젝트 설정을 읽지 않게 합니다. 신뢰할 수 없는 저장소를 다룰 때 기본값으로 두면 그 저장소의 훅과 MCP가 실행될 수 있습니다. 필요한 설정만 명시적으로 주입합니다.

### 시간·비용·동시성

- `max_turns`로 턴 수를 제한합니다.
- 앱의 요청 타임아웃과 SDK 실행 시간을 함께 둡니다.
- 동시 실행 수를 제한합니다. 한 프로세스가 여러 세션을 띄우면 메모리와 API 한도가 함께 소모됩니다.
- `ResultMessage`의 비용·사용량을 요청 ID와 함께 저장합니다.

### 오류 처리

SDK 실행은 인증 오류, 도구 오류, 권한 거부, 턴 초과로 끝날 수 있습니다. 모두 같은 예외로 처리하지 말고, 결과 메시지의 오류 정보와 도구 결과의 `is_error`를 구분합니다. 도구 하나가 실패해도 에이전트가 다른 방법으로 계속할 수 있는 경우가 많습니다.

### 관측성

메시지 스트림을 그대로 로그에 쏟으면 민감한 파일 내용과 프롬프트가 남습니다. 구조화 로그로 다음만 남깁니다.

- 세션 ID, 요청 ID, 모델, 턴 수
- 호출된 도구 이름과 허용/거부 결정(입력 전문은 마스킹)
- 최종 상태, 비용, 소요 시간

디버깅이 필요할 때만 상세 로그를 켜고, 보존 기간을 짧게 둡니다.

▶ `examples/02_permission_policy.py`는 읽기·쓰기·셸·MCP 도구에 대한 정책 판정을 표로 보여 줍니다. `examples/03_session_budget.py`는 여러 실행의 비용을 합산하고 재개 인자를 만드는 방법을 보여 줍니다.

## 실무에서는

**도구는 "할 수 있는 일"이 아니라 "허락한 일"입니다.** SDK에 내장 도구가 있다고 해서 모두 열어 두지 않습니다. 읽기 전용 에이전트는 Read/Grep/Glob만, 수정 에이전트는 별도 세션으로 나눕니다.

**프롬프트보다 정책을 먼저.** "파일을 지우지 마세요"를 시스템 프롬프트에 쓰는 것과 `rm`을 거부하는 것은 신뢰도가 다릅니다. 프롬프트는 방향을, 콜백·샌드박스가 경계를 담당합니다.

**세션을 짧게.** 한 세션에 여러 작업을 밀어 넣으면 컨텍스트가 오염되고 비용이 커집니다. 작업 단위로 새 세션을 만들고, 이어가야 할 때만 `resume`합니다.

**결과를 구조화합니다.** 최종 텍스트를 정규식으로 긁지 말고, 에이전트가 정해진 JSON을 출력하게 하거나 도구 결과를 직접 수집합니다. 앱이 소비할 값과 사람이 읽을 설명을 분리합니다.

**평가를 둡니다.** 같은 입력 20개를 돌려 도구 호출 순서, 거부 횟수, 최종 결과를 비교합니다. 모델이나 프롬프트를 바꿀 때 회귀를 잡는 유일한 방법입니다.

## 과제

`exercise.py`에는 두 함수가 비어 있습니다.

1. `can_use(tool_name, tool_input, allow_write=False)`: 도구 호출을 정책으로 판정해 `(허용 여부, 이유)`를 돌려줍니다.
   - 읽기 도구(Read, Glob, Grep)와 읽기 전용 MCP 도구는 허용
   - Write/Edit는 `allow_write`가 참일 때만 허용
   - Bash는 `pytest`, `ruff`, `git status`, `git diff` 같은 허용 목록만 실행
   - `rm -rf`, `sudo`, `curl`, `wget`, `git push`는 거부
   - 그 밖의 도구는 기본 거부
2. `run_agent(call_model, run_tool, prompt, allow_write=False, max_turns=4)`: 모델 호출과 도구 실행을 번갈아 하며, 허용된 도구만 실행하고 거부는 `tool_result`로 돌려줍니다. 도구가 하나도 없는 턴에서 끝나고, 턴 상한을 넘으면 `RuntimeError`를 냅니다.

채점은 정책의 여러 입력과, 허용·거부·도구 예외·턴 초과 시나리오를 확인합니다. 거부된 도구가 실제로 실행되지 않았는지도 봅니다.

## 정리

- Agent SDK는 Claude Code의 에이전트 루프를 라이브러리로 제공합니다. Client SDK(원시 Messages API)와 다릅니다.
- `query()`는 메시지 스트림을, `ClaudeSDKClient`는 여러 턴의 대화를 다룹니다. `ResultMessage`로 성공·비용을 판정합니다.
- 도구는 외부 MCP 또는 인프로세스 SDK MCP 서버로 추가하고, `mcp__서버__도구` 이름을 권한 규칙에 씁니다.
- `can_use_tool`은 결정적 정책을, 훅은 수명주기 자동화를 담당합니다. 문자열 검사는 보안 경계가 아닙니다.
- 요청마다 작업 디렉터리와 설정 소스를 분리하고, 턴·시간·동시성·비용을 제한합니다.
- 세션은 작업 단위로 짧게, 결과는 구조화해, 로그에는 최소 정보만 남깁니다.

## 다음 강의 예고

다음 모듈 [Messages API](/courses/claude/06-claude-api/01-messages-api)부터는 Claude API를 직접 다룹니다. 요청·응답 구조, 스트리밍, 멀티모달, 토큰 계산으로 시작해 도구 사용과 캐싱·배치까지 내려갑니다. Agent SDK가 대신 해 주던 일을 원시 API에서 어떻게 조립하는지 보게 됩니다.

## 더 읽을거리

- [Agent SDK overview](https://code.claude.com/docs/en/agent-sdk/overview)
- [Agent SDK quickstart](https://code.claude.com/docs/en/agent-sdk/quickstart)
- [Python SDK reference](https://code.claude.com/docs/en/agent-sdk/python)
- [TypeScript SDK reference](https://code.claude.com/docs/en/agent-sdk/typescript)
- [SDK permissions](https://code.claude.com/docs/en/agent-sdk/permissions)
- [SDK hooks](https://code.claude.com/docs/en/agent-sdk/hooks)
