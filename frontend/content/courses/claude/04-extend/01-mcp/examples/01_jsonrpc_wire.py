"""MCP 서버와 주고받는 JSON-RPC 메시지를 그대로 보여 줍니다.

실제 프로세스를 띄우지 않고, initialize → notifications/initialized → tools/list →
tools/call 순서를 작은 가짜 서버로 재현합니다. 각 줄이 표준 입출력으로 오가는 한 메시지입니다.
"""

from __future__ import annotations

import json

ORDERS = [
    {"id": "A-1001", "status": "shipped", "total_cents": 12900},
    {"id": "A-1002", "status": "pending", "total_cents": 4500},
]


def serve(request: dict) -> dict | None:
    method = request.get("method")
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": request["id"],
            "result": {
                "protocolVersion": "2025-06-18",
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": "orders", "version": "0.1.0"},
            },
        }
    if method == "notifications/initialized":
        return None
    if method == "tools/list":
        return {
            "jsonrpc": "2.0",
            "id": request["id"],
            "result": {
                "tools": [
                    {
                        "name": "search_orders",
                        "description": "주문 상태로 주문을 검색한다.",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "status": {"type": "string"},
                                "limit": {"type": "integer", "default": 10},
                            },
                            "required": ["status"],
                        },
                    }
                ]
            },
        }
    if method == "tools/call":
        params = request.get("params") or {}
        if params.get("name") != "search_orders":
            return {
                "jsonrpc": "2.0",
                "id": request["id"],
                "error": {"code": -32601, "message": "Unknown tool"},
            }
        args = params.get("arguments") or {}
        rows = [o for o in ORDERS if o["status"] == args.get("status")]
        rows = rows[: int(args.get("limit", 10))]
        return {
            "jsonrpc": "2.0",
            "id": request["id"],
            "result": {
                "content": [{"type": "text", "text": json.dumps(rows, ensure_ascii=False)}],
                "structuredContent": {"result": rows},
                "isError": False,
            },
        }
    return {
        "jsonrpc": "2.0",
        "id": request.get("id"),
        "error": {"code": -32601, "message": f"Unknown method: {method}"},
    }


REQUESTS = [
    {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2025-06-18",
            "capabilities": {},
            "clientInfo": {"name": "wire-demo", "version": "0"},
        },
    },
    {"jsonrpc": "2.0", "method": "notifications/initialized"},
    {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
    {
        "jsonrpc": "2.0",
        "id": 3,
        "method": "tools/call",
        "params": {"name": "search_orders", "arguments": {"status": "pending", "limit": 1}},
    },
]

print("클라이언트 → 서버 / 서버 → 클라이언트")
print("=" * 70)
for request in REQUESTS:
    print("→", json.dumps(request, ensure_ascii=False))
    response = serve(request)
    if response is not None:
        print("←", json.dumps(response, ensure_ascii=False))
    else:
        print("← (알림이므로 응답 없음)")
    print()

print("관찰:")
print("- initialize 뒤에 notifications/initialized 를 보내야 도구를 쓸 수 있습니다.")
print("- 응답의 id 로 요청과 응답을 맞춥니다. 알림에는 id 가 없습니다.")
print("- tools/call 결과는 content 배열과 structuredContent 로 옵니다.")
print("- stdio 서버라면 이 JSON 한 줄들이 실제 표준 입출력으로 오갑니다. stdout 에 로그를 섞으면 안 됩니다.")
