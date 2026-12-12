# 상황: orders-api 팀의 MCP 서버

주문 운영팀이 Claude Code에서 주문 상태를 바로 확인하고 싶어 합니다. 이미 `data/orders.json`에
주문 스냅샷이 있고, 이번에는 읽기 전용 MCP 서버를 만들어 프로젝트 스코프로 공유합니다.

## 1. `.mcp.json`

프로젝트 루트(`exercise/`)의 `.mcp.json`에 `orders` 서버를 등록합니다.

- `type`: `stdio`
- `command`: `python3`
- `args`: `["mcp/server.py"]` — 프로젝트 루트 기준 상대 경로
- `env.ORDERS_FILE`: `${ORDERS_FILE:-data/orders.json}`
- 토큰·비밀 값·원격 URL을 넣지 않습니다.

## 2. `mcp/server.py`

- `ORDERS_FILE` 환경 변수를 읽고, 없으면 `data/orders.json`을 읽습니다.
- `MCPServer("orders", version="0.1.0")`를 만듭니다. (MCP Python SDK 2.x)
- 도구 두 개를 등록합니다.

### `search_orders(status: str, limit: int = 10) -> list[dict]`

- `status`와 정확히 일치하는 주문만 고릅니다.
- `id` 오름차순으로 정렬한 뒤 `limit`개를 반환합니다.
- `limit`이 1보다 작으면 `ToolError`를 냅니다.
- 설명에 상태 값(`pending`, `shipped`, `cancelled`)을 적습니다.
- `readOnlyHint=True` 주석을 답니다.

### `get_order(order_id: str) -> dict`

- `order_id`와 일치하는 주문 하나를 반환합니다.
- 없으면 `ToolError(f"주문을 찾을 수 없습니다: {order_id}")`를 냅니다.
- 두 오류 모두 `from mcp.server.mcpserver.exceptions import ToolError` 로 가져옵니다.
- `readOnlyHint=True` 주석을 답니다.

두 도구 모두 docstring을 한국어로 씁니다. SDK가 이 docstring을 도구 설명으로 사용합니다.

## 3. 실행

```bash
ORDERS_FILE=data/orders.json python3 mcp/server.py
```

서버는 stdio에서 JSON-RPC를 기다리므로, 터미널에서 실행하면 멈춘 것처럼 보입니다.
정상입니다. `check.py`가 JSON-RPC 클라이언트로 검사합니다.

## 채점

`check.py`는 `.mcp.json` 형식을 확인한 뒤 서버를 실행해 다음을 봅니다.

- initialize 응답의 서버 이름·버전
- tools/list의 도구 이름·설명·입력 스키마·readOnlyHint
- `pending` 검색, limit 적용, 없는 상태의 빈 결과
- `get_order` 성공과 없는 주문의 `isError`
- `ORDERS_FILE`을 다른 파일로 바꿨을 때 그 데이터를 읽는지
