"""MCP 서버의 핵심 모양 — JSON-RPC 로 도구 목록과 호출을 주고받습니다.

MCP(Model Context Protocol)는 호스트(예: IDE·에이전트 앱)와 서버가
initialize → tools/list → tools/call 순서로 대화하는 표준입니다.
여기서는 전송(stdio·HTTP) 없이 메시지 처리 함수만 구현해 프로토콜 모양을 확인합니다.
(실제 서버는 공식 SDK 의 서버 클래스와 전송 계층을 사용합니다.)
"""

from __future__ import annotations

import json
from typing import Any, Callable

TOOLS = [
    {
        "name": "get_order_status",
        "description": "주문번호로 배송 상태를 조회한다.",
        "inputSchema": {
            "type": "object",
            "properties": {"order_id": {"type": "string", "pattern": r"^HB-\d{4}$"}},
            "required": ["order_id"],
        },
    },
    {
        "name": "get_policy",
        "description": "반품·환불 정책을 조회한다.",
        "inputSchema": {
            "type": "object",
            "properties": {"topic": {"type": "string", "enum": ["반품", "환불"]}},
            "required": ["topic"],
        },
    },
]

ORDERS = {"HB-8001": {"status": "배송 중", "last_event": "인천 허브 출발"}}
POLICIES = {"반품": "수령 후 7일 이내 신청", "환불": "상품 확인 후 영업일 5일"}


class RpcError(Exception):
    def __init__(self, code: int, message: str) -> None:
        self.code = code
        self.message = message


def get_order_status(order_id: str, **_: Any) -> dict:
    if order_id not in ORDERS:
        raise LookupError(f"{order_id} 주문이 없습니다")
    return {"order_id": order_id, **ORDERS[order_id]}


def get_policy(topic: str, **_: Any) -> dict:
    if topic not in POLICIES:
        raise ValueError("지원하지 않는 정책입니다")
    return {"topic": topic, "text": POLICIES[topic]}


REGISTRY: dict[str, Callable[..., Any]] = {"get_order_status": get_order_status, "get_policy": get_policy}


def handle(request: dict) -> dict:
    """JSON-RPC 2.0 요청 하나를 처리해 응답을 돌려줍니다."""
    request_id = request.get("id")
    method = request.get("method")
    params = request.get("params") or {}

    def ok(result: Any) -> dict:
        return {"jsonrpc": "2.0", "id": request_id, "result": result}

    def error(code: int, message: str) -> dict:
        return {"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": message}}

    if request.get("jsonrpc") != "2.0":
        return error(-32600, "Invalid Request")

    if method == "initialize":
        return ok(
            {
                "protocolVersion": "2025-06-18",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "hanbit-ops", "version": "1.0.0"},
            }
        )

    if method == "tools/list":
        return ok({"tools": TOOLS})

    if method == "tools/call":
        name = params.get("name")
        arguments = params.get("arguments") or {}
        if name not in REGISTRY:
            return error(-32602, f"Unknown tool: {name}")
        try:
            result = REGISTRY[name](**arguments)
        except Exception as exc:  # 도구 실행 오류는 결과의 isError 로 알립니다.
            return ok({"content": [{"type": "text", "text": str(exc)}], "isError": True})
        return ok({"content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False)}], "isError": False})

    return error(-32601, f"Method not found: {method}")


def show(title: str, response: dict) -> None:
    print(f"\n{title}")
    print(json.dumps(response, ensure_ascii=False, indent=2))


init = handle({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}})
show("initialize", init)
assert init["result"]["serverInfo"]["name"] == "hanbit-ops"
assert "tools" in init["result"]["capabilities"]

listed = handle({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
show("tools/list", listed)
assert [tool["name"] for tool in listed["result"]["tools"]] == ["get_order_status", "get_policy"]

called = handle(
    {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "get_order_status", "arguments": {"order_id": "HB-8001"}}}
)
show("tools/call (성공)", called)
assert called["result"]["isError"] is False
payload = json.loads(called["result"]["content"][0]["text"])
assert payload["status"] == "배송 중"

failed = handle(
    {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "get_order_status", "arguments": {"order_id": "HB-9999"}}}
)
show("tools/call (도구 오류)", failed)
assert failed["result"]["isError"] is True

unknown = handle({"jsonrpc": "2.0", "id": 5, "method": "resources/read", "params": {}})
show("알 수 없는 메서드", unknown)
assert unknown["error"]["code"] == -32601

print("\n정리")
print("- MCP 서버는 initialize·tools/list·tools/call 같은 메서드에 JSON-RPC 로 응답합니다.")
print("- 도구 실행 실패는 isError 결과로, 프로토콜 오류는 JSON-RPC error 로 구분합니다.")
print("- 실제 배포에서는 stdio·HTTP 전송, 인증, 테넌트별 서버 분리를 함께 설계합니다.")
