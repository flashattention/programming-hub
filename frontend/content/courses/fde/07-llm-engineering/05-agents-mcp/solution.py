"""정답: 에이전트 루프와 MCP 메시지 처리기"""

from __future__ import annotations

import json
from typing import Any, Callable

from hublab import llm

SYSTEM = "한빛물류 배송·반품 담당 에이전트입니다. 도구로 확인한 사실만 답합니다."

TOOLS = [
    {
        "name": "get_order_status",
        "description": "주문번호로 배송 상태를 조회한다.",
        "input_schema": {"type": "object", "properties": {"order_id": {"type": "string"}}, "required": ["order_id"]},
    },
    {
        "name": "get_policy",
        "description": "반품 정책을 조회한다.",
        "input_schema": {"type": "object", "properties": {"topic": {"type": "string"}}, "required": ["topic"]},
    },
]

ORDERS = {
    "HB-8001": {"status": "배송 완료", "days": 3},
    "HB-8002": {"status": "배송 중", "days": None},
}
POLICIES = {"반품": "수령 후 7일 이내 신청 가능"}


def get_order_status(order_id: str) -> dict:
    if order_id not in ORDERS:
        raise LookupError(f"{order_id} 주문이 없습니다")
    return {"order_id": order_id, **ORDERS[order_id]}


def get_policy(topic: str) -> dict:
    return {"topic": topic, "text": POLICIES[topic]}


REGISTRY: dict[str, Callable[..., Any]] = {"get_order_status": get_order_status, "get_policy": get_policy}

MCP_TOOLS = [
    {
        "name": "get_order_status",
        "description": "주문번호로 배송 상태를 조회한다.",
        "inputSchema": {"type": "object", "properties": {"order_id": {"type": "string"}}, "required": ["order_id"]},
    },
    {
        "name": "get_policy",
        "description": "반품 정책을 조회한다.",
        "inputSchema": {"type": "object", "properties": {"topic": {"type": "string"}}, "required": ["topic"]},
    },
]


def run_agent(question: str, tools: list[dict] = TOOLS, max_steps: int = 4, mock=None) -> dict:
    messages: list[dict] = [{"role": "user", "content": question}]
    trace: list[dict] = []
    seen: set[tuple[str, str]] = set()

    for _ in range(max_steps):
        response = llm.chat(messages, system=SYSTEM, tools=tools, mock=mock)
        if not response.tool_calls:
            return {"answer": response.text, "trace": trace, "stopped": "end_turn"}

        messages.append(response.to_message())
        for call in response.tool_calls:
            key = (call.name, json.dumps(call.input, sort_keys=True, ensure_ascii=False))
            if key in seen:
                return {"answer": None, "trace": trace, "stopped": "loop_detected"}
            seen.add(key)

            try:
                if call.name not in REGISTRY:
                    raise KeyError(f"사용할 수 없는 도구입니다: {call.name}")
                result = REGISTRY[call.name](**call.input)
                messages.append(llm.tool_result(call, result))
                trace.append({"name": call.name, "input": call.input, "ok": True})
            except Exception as error:
                messages.append(llm.tool_result(call, f"오류: {error}", is_error=True))
                trace.append({"name": call.name, "input": call.input, "ok": False})

    return {"answer": None, "trace": trace, "stopped": "max_steps"}


def mcp_handle(request: dict) -> dict:
    request_id = request.get("id")

    def ok(result: Any) -> dict:
        return {"jsonrpc": "2.0", "id": request_id, "result": result}

    def error(code: int, message: str) -> dict:
        return {"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": message}}

    if request.get("jsonrpc") != "2.0":
        return error(-32600, "Invalid Request")

    method = request.get("method")
    params = request.get("params") or {}

    if method == "initialize":
        return ok(
            {
                "protocolVersion": "2025-06-18",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "hanbit-ops", "version": "1.0.0"},
            }
        )
    if method == "tools/list":
        return ok({"tools": MCP_TOOLS})
    if method == "tools/call":
        name = params.get("name")
        arguments = params.get("arguments") or {}
        if name not in REGISTRY:
            return error(-32602, f"Unknown tool: {name}")
        try:
            result = REGISTRY[name](**arguments)
        except Exception as exc:
            return ok({"content": [{"type": "text", "text": str(exc)}], "isError": True})
        return ok({"content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False)}], "isError": False})

    return error(-32601, f"Method not found: {method}")


if __name__ == "__main__":
    # 1) 정상 궤적
    result = run_agent(
        "HB-8001 반품 가능한가요?",
        mock=[
            {"tool": "get_order_status", "input": {"order_id": "HB-8001"}},
            {"tool": "get_policy", "input": {"topic": "반품"}},
            "수령 3일 경과로 반품 가능합니다.",
        ],
    )
    assert result["stopped"] == "end_turn" and len(result["trace"]) == 2
    assert [t["name"] for t in result["trace"]] == ["get_order_status", "get_policy"]
    assert all(t["ok"] for t in result["trace"])
    assert "반품 가능" in result["answer"]

    # 2) 도구 오류 후에도 종료
    failed = run_agent(
        "HB-9999 조회",
        mock=[{"tool": "get_order_status", "input": {"order_id": "HB-9999"}}, "주문을 찾지 못했습니다."],
    )
    assert failed["stopped"] == "end_turn" and failed["trace"][0]["ok"] is False

    # 3) 같은 호출 반복 → 루프 감지
    looped = run_agent(
        "계속 조회",
        max_steps=4,
        mock=[{"tool": "get_order_status", "input": {"order_id": "HB-8001"}}],
    )
    assert looped["stopped"] == "loop_detected"
    assert len(looped["trace"]) == 1

    # 4) 스텝 제한
    limited = run_agent(
        "두 주문 조회",
        max_steps=2,
        mock=[
            {"tool": "get_order_status", "input": {"order_id": "HB-8001"}},
            {"tool": "get_order_status", "input": {"order_id": "HB-8002"}},
        ],
    )
    assert limited["stopped"] == "max_steps" and len(limited["trace"]) == 2

    # 5) MCP initialize / list
    init = mcp_handle({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
    assert init["result"]["serverInfo"]["name"] == "hanbit-ops" and init["id"] == 1
    listed = mcp_handle({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    assert [t["name"] for t in listed["result"]["tools"]] == ["get_order_status", "get_policy"]

    # 6) MCP tools/call
    called = mcp_handle(
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "get_order_status", "arguments": {"order_id": "HB-8001"}}}
    )
    assert called["result"]["isError"] is False
    payload = json.loads(called["result"]["content"][0]["text"])
    assert payload["status"] == "배송 완료" and called["result"]["content"][0]["type"] == "text"

    errored = mcp_handle(
        {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "get_order_status", "arguments": {"order_id": "HB-9999"}}}
    )
    assert errored["result"]["isError"] is True

    # 7) MCP 오류 코드
    unknown_tool = mcp_handle({"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "nope", "arguments": {}}})
    assert unknown_tool["error"]["code"] == -32602
    unknown_method = mcp_handle({"jsonrpc": "2.0", "id": 6, "method": "resources/read", "params": {}})
    assert unknown_method["error"]["code"] == -32601
    bad_version = mcp_handle({"jsonrpc": "1.0", "id": 7, "method": "tools/list"})
    assert bad_version["error"]["code"] == -32600

    print("✅ 모든 테스트 통과!")
