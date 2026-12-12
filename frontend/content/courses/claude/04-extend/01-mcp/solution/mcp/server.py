"""orders MCP 서버 (stdio)."""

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
    server.run()
