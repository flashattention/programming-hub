---
title: "MCP — 외부 도구를 Claude의 도구로"
summary: "이슈 트래커·데이터베이스·사내 문서를 Claude Code의 도구로 연결하는 MCP를 배웁니다. stdio와 HTTP 전송, local·project·user 스코프, .mcp.json의 환경 변수 확장, OAuth 인증을 익히고, Python SDK로 주문 조회 MCP 서버를 직접 만들어 JSON-RPC 클라이언트로 검증합니다."
duration: 60
level: 중급
tags: [claude-code, mcp, json-rpc, python, integration]
requiresKey: false
objectives:
  - MCP의 호스트·클라이언트·서버 역할과 도구·리소스·프롬프트를 설명할 수 있다
  - stdio와 HTTP 전송의 차이, local·project·user 스코프의 쓰임을 구분할 수 있다
  - .mcp.json에 서버를 등록하고 비밀 값을 환경 변수로 분리할 수 있다
  - Python SDK로 입력 스키마가 있는 MCP 도구를 구현할 수 있다
  - tools/list·tools/call을 직접 호출해 서버 동작을 검증할 수 있다
---

## 왜 필요한가요?

Claude가 주문 상태를 물어볼 때마다 여러분이 대시보드를 열어 복사해 붙이고 있다면, Claude는 그 시스템을 **모릅니다**. 코드는 읽을 수 있지만 운영 데이터베이스의 주문, 이슈 트래커의 티켓, 사내 위키의 장애 대응 문서에는 접근하지 못합니다.

[에이전트 루프](/courses/claude/01-getting-started/03-agent-loop-permissions)에서 본 것처럼 Claude Code의 능력은 **도구**로 정해집니다. 파일 읽기·검색·셸 실행은 기본으로 있고, 그 밖의 시스템은 하나씩 연결해야 합니다. 연결마다 전용 플러그인을 만들면 시스템 수만큼 통합 코드가 늘어납니다.

**MCP(Model Context Protocol)**는 이 연결을 표준화합니다. 서버가 "이런 도구와 리소스를 제공합니다"라고 선언하면, Claude Code가 그 서버를 클라이언트로 붙여 도구 목록에 넣습니다. 한 번 만든 서버는 Claude Code뿐 아니라 MCP를 지원하는 다른 호스트에서도 씁니다.

| 연결 대상 | MCP 없이 | MCP 서버로 |
|---|---|---|
| 주문 DB | Claude에게 SQL을 복사해 붙임 | `search_orders` 도구 |
| 이슈 트래커 | 브라우저에서 확인 후 요약 | `create_issue`, `list_issues` |
| 사내 문서 | 파일로 내려받아 `@` 참조 | `docs://runbook/refund` 리소스 |
| 배포 시스템 | 셸 스크립트를 매번 설명 | `deploy_status` 도구 |

MCP는 만능 연결이 아닙니다. 서버도 프로그램이고, 여러분의 권한으로 실행됩니다. **무엇을 도구로 노출할지, 어떤 권한으로 실행할지**를 설계하는 것이 이 강의의 핵심입니다.

## 핵심 개념 1: 호스트, 클라이언트, 서버

MCP는 **JSON-RPC 2.0**으로 대화하는 클라이언트-서버 프로토콜입니다. Claude Code가 호스트이자 클라이언트이고, 연결된 프로그램이 서버입니다.

```mermaid
flowchart LR
    H["Claude Code<br/>(host)"] --> C1["MCP client A"]
    H --> C2["MCP client B"]
    C1 -->|stdio| S1["orders 서버<br/>로컬 프로세스"]
    C2 -->|HTTP| S2["issue 서버<br/>원격 HTTPS"]
    S1 --> D1[(주문 DB)]
    S2 --> D2[(이슈 트래커)]
```

- **stdio**: Claude Code가 서버 프로세스를 직접 실행하고 표준 입출력으로 JSON-RPC를 주고받습니다. 로컬 스크립트·CLI 래퍼에 적합합니다.
- **HTTP**: 원격 서버에 HTTPS로 붙습니다. Streamable HTTP가 기본이고, 오래된 SSE 전송도 지원됩니다. 조직의 SaaS를 연결할 때 씁니다.
- **WebSocket**: `ws` 전송도 설정할 수 있지만, 일반적인 선택은 아닙니다.

서버는 세 가지를 제공할 수 있습니다.

| 기능 | 무엇 | Claude Code에서 |
|---|---|---|
| 도구(tool) | 입력 스키마가 있는 함수 | `mcp__<서버>__<도구>`로 호출 |
| 리소스(resource) | URI로 읽는 문서·데이터 | `@server:resource` 멘션, 읽기 도구 |
| 프롬프트(prompt) | 재사용할 프롬프트 템플릿 | `/mcp__server__prompt` 형태 |

대부분의 통합은 도구로 충분합니다. 리소스는 "읽기 전용 문서"에, 프롬프트는 "정해진 형식의 요청"에 씁니다.

도구 이름은 호스트가 `mcp__orders__search_orders`처럼 네임스페이스를 붙입니다. 그래서 여러 서버가 같은 `search` 도구를 가져도 충돌하지 않습니다. 권한 규칙도 이 이름을 씁니다.

```json
{
  "permissions": {
    "allow": ["mcp__orders__search_orders", "mcp__orders__get_order"],
    "ask": ["mcp__orders__refund_order"]
  }
}
```

`mcp__orders__*`는 그 서버의 모든 도구, `mcp__*`는 모든 MCP 도구입니다. 읽기 도구는 allow, 상태를 바꾸는 도구는 ask나 deny로 두는 것이 기본입니다.

## 핵심 개념 2: 전송과 스코프

### 서버 추가하기

CLI로 추가하는 방법이 가장 빠릅니다.

```bash
# 로컬 stdio 서버: 기본 스코프는 local
claude mcp add orders -- python3 mcp/server.py

# 환경 변수와 함께
claude mcp add orders -e ORDERS_FILE=data/orders.json -- python3 mcp/server.py

# 원격 HTTP 서버
claude mcp add --transport http sentry https://mcp.sentry.dev/mcp

# 헤더로 API 키 전달
claude mcp add --transport http corridor https://app.corridor.dev/api/mcp \
  --header "Authorization: Bearer $CORRIDOR_TOKEN"
```

스코프는 세 가지입니다.

| 스코프 | 저장 위치 | 공유 | 쓰임 |
|---|---|---|---|
| `local` (기본) | 이 프로젝트의 사용자 설정 | 나만 | 실험, 개인 자격 증명 |
| `project` | `.mcp.json` (저장소 루트) | 팀 | 팀이 같은 서버를 쓰게 함 |
| `user` | 사용자 전역 설정 | 나, 모든 프로젝트 | 개인용 서버 |

프로젝트 스코프는 `.mcp.json`을 커밋해 팀과 공유합니다. 단, 그 파일에 비밀 값을 쓰면 안 됩니다. `.mcp.json`의 문자열은 `${VAR}`와 `${VAR:-기본값}` 문법으로 환경 변수를 확장합니다.

```json
{
  "mcpServers": {
    "orders": {
      "type": "stdio",
      "command": "python3",
      "args": ["mcp/server.py"],
      "env": {
        "ORDERS_FILE": "${ORDERS_FILE:-data/orders.json}"
      }
    }
  }
}
```

원격 서버의 토큰은 `env`가 아니라 `headers`에 두되, 값은 역시 환경 변수로 둡니다. 토큰을 `.mcp.json`에 직접 쓰면 git 기록에 남습니다.

프로젝트 `.mcp.json`의 서버는 처음 사용할 때 **승인 대화상자**가 뜹니다. 저장소를 신뢰하기 전에 서버가 실행되지 않도록 한 장치입니다. 승인·거부 기록을 초기화하려면 `claude mcp reset-project-choices`를 씁니다.

### 상태와 인증

```bash
claude mcp list          # 설정된 서버와 연결 상태
claude mcp get orders    # 한 서버의 상세 설정
claude mcp remove orders
```

세션 안에서는 `/mcp`로 서버 목록을 보고, 연결·재연결·인증을 할 수 있습니다. 원격 서버가 OAuth를 요구하면 브라우저가 열리고, 토큰은 OS 키체인에 저장됩니다. 토큰을 지우려면 `claude mcp logout <이름>`입니다. CI처럼 브라우저를 쓸 수 없는 환경에서는 `--client-id`, `--client-secret`, `--callback-port` 같은 옵션을 검토합니다.

> [!WARNING]
> `.mcp.json`에 `sk-...` 같은 토큰을 커밋하는 사고가 가장 흔합니다. `args`·`env`·`headers` 어디에도 비밀 값을 직접 쓰지 말고, `${VAR}`로 참조합니다. 이미 커밋했다면 토큰을 재발급하고 git 기록에서 제거합니다.

## 핵심 개념 3: 서버가 제공하는 도구의 모양

도구는 이름, 설명, JSON Schema 입력, 선택적 주석(annotation)으로 이루어집니다. Claude는 설명과 스키마를 보고 어떤 인자를 넣을지 판단합니다. 그래서 **설명이 곧 프롬프트**입니다.

```json
{
  "name": "search_orders",
  "description": "주문 상태로 주문을 검색한다. 상태는 pending, shipped, cancelled 중 하나.",
  "inputSchema": {
    "type": "object",
    "properties": {
      "status": { "type": "string", "enum": ["pending", "shipped", "cancelled"] },
      "limit": { "type": "integer", "default": 10, "minimum": 1, "maximum": 50 }
    },
    "required": ["status"]
  },
  "annotations": { "readOnlyHint": true }
}
```

- **설명에 단위와 제약을 씁니다.** "금액"이 아니라 "금액(센트, 정수)"처럼 씁니다.
- **스키마를 좁힙니다.** `enum`, `minimum`, `maximum`, `default`가 있으면 잘못된 호출이 줄어듭니다.
- **주석은 힌트입니다.** `readOnlyHint`, `destructiveHint`, `idempotentHint`는 호스트와 사용자에게 의도를 알리지만, 서버가 실제로 그렇게 동작하는지는 별개입니다. 주석을 보안 경계로 믿지 않습니다.
- **큰 결과는 자릅니다.** 주문 10만 건을 한 번에 돌려주면 컨텍스트가 터집니다. `limit`과 페이지 커서를 둡니다.
- **도구 수를 줄입니다.** 도구가 많으면 설명만으로 컨텍스트를 차지합니다. Claude Code는 도구가 많을 때 필요한 도구를 찾아 쓰는 도구 검색을 활용하지만, 서버를 작게 나누는 편이 낫습니다.

리소스는 `docs://runbook/refund` 같은 URI로 읽는 데이터입니다. 도구처럼 인자를 받아 계산하는 것이 아니라, "이 문서를 읽어라"에 가깝습니다. 프롬프트는 `/mcp__server__prompt`로 호출하는 템플릿입니다.

## 핵심 개념 4: Python SDK로 서버 만들기

설치된 Python MCP SDK 2.x에서는 `MCPServer`를 씁니다. 1.x의 `FastMCP`는 2.x에서 `MCPServer`로 이름이 바뀌었으므로, 예전 예제를 그대로 복사하면 import 오류가 납니다.

```python
import json
import os
from pathlib import Path

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

DATA = Path(os.environ.get("ORDERS_FILE", "data/orders.json"))
ORDERS = json.loads(DATA.read_text(encoding="utf-8"))

server = MCPServer("orders", version="0.1.0")


@server.tool(annotations=ToolAnnotations(readOnlyHint=True))
def search_orders(status: str, limit: int = 10) -> list[dict]:
    """주문 상태로 주문을 검색한다. 상태는 pending, shipped, cancelled 중 하나."""
    if limit < 1:
        raise ToolError("limit 은 1 이상이어야 합니다")
    rows = [order for order in ORDERS if order["status"] == status]
    return sorted(rows, key=lambda order: order["id"])[:limit]


@server.tool(annotations=ToolAnnotations(readOnlyHint=True))
def get_order(order_id: str) -> dict:
    """주문 ID로 주문 하나를 가져온다. 없으면 오류를 낸다."""
    for order in ORDERS:
        if order["id"] == order_id:
            return order
    raise ToolError(f"주문을 찾을 수 없습니다: {order_id}")


if __name__ == "__main__":
    server.run()          # 기본 전송은 stdio
```

핵심은 함수의 **타입 힌트와 docstring**입니다. SDK가 타입 힌트로 입력 스키마를 만들고, docstring을 도구 설명으로 씁니다. 반환값이 dict나 list면 구조화된 결과(structuredContent)도 함께 만들어집니다.

사용자에게 보여 줄 오류는 `ToolError`로 냅니다. SDK는 일반 예외의 메시지를 "Error executing tool …"로 가리지만, `ToolError`의 메시지는 그대로 도구 결과에 실립니다. "주문을 찾을 수 없습니다: A-9999"처럼 Claude와 사용자가 읽을 문장을 넣습니다.

서버를 직접 실행하면 stdio에서 JSON-RPC를 기다립니다. 터미널에서 그냥 실행하면 멈춘 것처럼 보이는 것이 정상입니다. 테스트는 JSON-RPC 클라이언트나 MCP Inspector로 합니다.

> [!NOTE]
> 원격 서버를 만들 때는 `server.run(transport="streamable-http")`를 쓰고, 인증·CORS·세션 관리를 별도로 설계해야 합니다. 이 강의의 실습은 로컬 stdio 서버에 집중합니다.

## 핵심 개념 5: 직접 호출해 검증하기

MCP 서버를 만들었으면 "Claude가 잘 쓰겠지"로 끝내지 않습니다. JSON-RPC를 직접 보내 도구 목록과 호출 결과를 확인합니다. 와이어 프로토콜은 단순합니다.

```json
{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"check","version":"0"}}}
{"jsonrpc":"2.0","method":"notifications/initialized"}
{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}
{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"search_orders","arguments":{"status":"pending","limit":1}}}
```

순서가 중요합니다. `initialize` 응답을 받은 뒤 `notifications/initialized`를 보내야 하고, 그다음에 `tools/list`를 호출합니다. 응답의 `id`로 요청을 맞춥니다. 서버가 알림을 먼저 보낼 수 있으므로, 클라이언트는 id가 없는 메시지를 건너뛰어야 합니다.

`tools/call`의 결과는 `content` 배열(텍스트·이미지 등)과 선택적 `structuredContent`로 옵니다. 도구가 예외를 내면 `isError: true`와 오류 텍스트가 옵니다. Claude는 이 텍스트를 읽고 다음 행동을 정합니다.

▶ 오른쪽 IDE의 `examples/01_jsonrpc_wire.py` 를 실행해 보세요. initialize부터 tools/call까지의 요청·응답을 그대로 출력합니다.

▶ `examples/02_mcp_server.py` 는 실제 `MCPServer`를 만들고 등록된 도구 스키마를 출력합니다. 서버를 띄우지 않으므로 안전하게 실행할 수 있습니다.

▶ `examples/03_mcp_scopes.py` 는 local·project·user 설정을 합쳐 실제로 적용될 서버를 계산하고, `${VAR:-기본값}` 확장을 보여 줍니다.

## 실무에서는

**작은 서버 여러 개가 큰 서버 하나보다 낫습니다.** 주문, 이슈, 문서를 한 서버에 넣으면 도구 설명이 거대해지고 권한을 세밀하게 나누기 어렵습니다. 시스템 경계마다 서버를 나눕니다.

**읽기와 쓰기를 분리합니다.** `search_orders`는 allow, `refund_order`는 ask나 deny로 둡니다. 서버 쪽에서도 쓰기 도구에 확인 절차를 넣습니다. MCP 도구는 Claude가 호출하면 실행되므로, "실수로 환불"이 가능한 설계를 피합니다.

**자격 증명은 서버가 갖습니다.** Claude에게 DB 비밀번호를 주는 것이 아니라, MCP 서버가 자기 환경 변수로 DB에 붙습니다. Claude는 도구 이름과 인자만 봅니다. 이 경계가 프롬프트 인젝션의 피해를 줄입니다.

**결과를 작게 유지합니다.** 도구 결과는 컨텍스트에 들어갑니다. 1000행을 돌려주면 그 턴의 나머지 작업 공간이 줄어듭니다. `limit`, 필드 선택, 요약을 기본으로 둡니다.

**버전과 실패를 다룹니다.** 서버가 죽으면 도구 호출이 실패하고 Claude는 다른 방법을 찾습니다. `claude mcp list`와 `/mcp`로 상태를 확인하고, stdio 서버라면 로그를 stderr로 보내 디버깅합니다. stdout에 로그를 쓰면 JSON-RPC 메시지가 깨집니다. **stdio 서버의 stdout은 프로토콜 전용**입니다.

**팀 배포는 프로젝트 스코프로.** `.mcp.json`을 커밋하고, 비밀은 각자 환경 변수로 둡니다. 새 팀원은 승인 대화상자만 수락하면 같은 도구를 씁니다. 서버 코드도 저장소에 두고 버전을 고정합니다.

**흔한 실패 패턴**을 정리합니다.

- **stdout에 디버그 출력**: JSON-RPC 파서가 깨집니다. 로그는 stderr로.
- **`.mcp.json`에 토큰 커밋**: 즉시 재발급 대상입니다.
- **도구 설명에 제약 누락**: Claude가 잘못된 인자를 넣고, 서버가 500을 냅니다.
- **거대한 결과**: 컨텍스트를 잡아먹습니다. limit을 둡니다.
- **모든 도구 allow**: 쓰기 도구까지 묻지 않고 실행됩니다. 기본은 읽기만 allow.

## 과제

오른쪽 IDE의 `exercise/SCENARIO.md`를 읽고, orders-api 팀의 MCP 서버를 완성하세요.

1. `exercise/mcp/server.py`: `orders` 서버와 `search_orders`, `get_order` 도구
2. `exercise/.mcp.json`: stdio 서버 등록, `ORDERS_FILE` 환경 변수 확장

`check.py`는 `.mcp.json`의 형식과 비밀 값 포함 여부를 확인하고, 서버를 실제로 실행해 JSON-RPC로 initialize·tools/list·tools/call을 호출합니다. 상태 필터, limit, 없는 주문의 오류, `ORDERS_FILE` 재정의까지 검사합니다.

## 정리

- MCP는 JSON-RPC 2.0 기반의 표준입니다. Claude Code가 호스트·클라이언트, 연결된 프로그램이 서버입니다.
- stdio는 로컬 프로세스, HTTP는 원격 서비스에 씁니다. 스코프는 local·project·user입니다.
- `.mcp.json`은 팀과 공유하고, 비밀 값은 `${VAR}`로 참조합니다. 프로젝트 서버는 첫 사용 때 승인합니다.
- 도구는 이름·설명·JSON Schema·주석으로 정의합니다. 설명과 스키마가 Claude의 호출 품질을 좌우합니다.
- Python SDK 2.x에서는 `MCPServer`를 쓰고, 타입 힌트와 docstring으로 스키마를 만듭니다.
- stdio 서버의 stdout은 프로토콜 전용입니다. 로그는 stderr로 보냅니다.

## 다음 강의 예고

MCP로 도구를 늘렸더니 이번에는 메인 대화의 컨텍스트가 금방 찹니다. 다음 강의 [서브에이전트](/courses/claude/04-extend/02-subagents)에서는 탐색과 리뷰를 별도 컨텍스트로 위임해, 메인 세션을 가볍게 유지하는 법을 배웁니다.

## 더 읽을거리

- [Connect Claude Code to tools via MCP](https://code.claude.com/docs/en/mcp)
- [MCP specification](https://modelcontextprotocol.io/specification)
- [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk)
- [MCP security best practices](https://modelcontextprotocol.io/docs/concepts/security)
- [Claude Code permissions — MCP tool rules](https://code.claude.com/docs/en/permissions)
