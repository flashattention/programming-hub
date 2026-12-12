"""실제 MCP Python SDK 로 도구를 등록하고, 만들어진 입력 스키마를 확인합니다.

server.run() 을 호출하지 않으므로 프로세스가 멈추지 않습니다.
서버를 실제로 띄우려면 파일 끝의 주석처럼 transport 를 지정합니다.
"""

from __future__ import annotations

import asyncio
import json

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations

ORDERS = [
    {"id": "A-1001", "status": "shipped", "total_cents": 12900},
    {"id": "A-1002", "status": "pending", "total_cents": 4500},
]


def build_server() -> MCPServer:
    server = MCPServer("orders", version="0.1.0")

    @server.tool(annotations=ToolAnnotations(readOnlyHint=True))
    def search_orders(status: str, limit: int = 10) -> list[dict]:
        """주문 상태로 주문을 검색한다. 상태는 pending, shipped, cancelled 중 하나."""
        rows = [order for order in ORDERS if order["status"] == status]
        return sorted(rows, key=lambda order: order["id"])[: max(1, limit)]

    @server.tool(annotations=ToolAnnotations(readOnlyHint=True))
    def get_order(order_id: str) -> dict:
        """주문 ID로 주문 하나를 가져온다."""
        for order in ORDERS:
            if order["id"] == order_id:
                return order
        raise ValueError(f"주문을 찾을 수 없습니다: {order_id}")

    return server


async def main() -> None:
    server = build_server()
    tools = await server.list_tools()
    print(f"등록된 도구: {len(tools)}개\n")
    for tool in tools:
        print(f"- {tool.name}")
        print(f"  설명: {tool.description}")
        print("  입력 스키마:")
        print(json.dumps(tool.input_schema, ensure_ascii=False, indent=2))
        print(f"  읽기 전용 힌트: {getattr(tool.annotations, 'read_only_hint', None)}")
        print()


asyncio.run(main())

# 실제 서버로 띄우려면:
#   server = build_server()
#   server.run()                      # stdio
#   server.run(transport="streamable-http")   # 원격 HTTP
print("다음 단계: server.run() 으로 stdio 서버를 띄우고 JSON-RPC 클라이언트로 호출합니다.")
