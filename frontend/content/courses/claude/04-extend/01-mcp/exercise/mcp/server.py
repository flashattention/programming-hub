"""orders MCP 서버 (stdio).

TODO: SCENARIO.md 의 요구 사항대로 search_orders 와 get_order 도구를 등록하세요.
"""

import json
import os
from pathlib import Path

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

DATA = Path(os.environ.get("ORDERS_FILE", "data/orders.json"))
ORDERS = json.loads(DATA.read_text(encoding="utf-8"))

server = MCPServer("TODO", version="0.0.0")


# TODO: @server.tool(annotations=ToolAnnotations(readOnlyHint=True)) 로
#       search_orders(status: str, limit: int = 10) -> list[dict] 를 등록하세요.
#       id 오름차순 정렬, limit 적용, limit < 1 이면 ToolError.


# TODO: get_order(order_id: str) -> dict 를 등록하세요.
#       없으면 ToolError(f"주문을 찾을 수 없습니다: {order_id}").


if __name__ == "__main__":
    server.run()
