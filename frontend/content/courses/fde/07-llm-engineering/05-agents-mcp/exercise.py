"""과제: 에이전트 루프와 MCP 메시지 처리기를 완성하세요.

1. run_agent(question, tools=TOOLS, max_steps=4, mock=None) -> dict
   - messages = [{"role": "user", "content": question}] 에서 시작합니다.
   - 최대 max_steps 회 llm.chat(messages, system=SYSTEM, tools=tools, mock=mock) 을 호출합니다.
   - tool_calls 가 없으면 {"answer": response.text, "trace": trace, "stopped": "end_turn"}.
   - tool_calls 가 있으면 assistant 메시지를 붙이고 각 호출을 처리합니다.
       * 같은 (name, input) 조합이 이미 trace 에 있으면 실행하지 않고
         {"answer": None, "trace": trace, "stopped": "loop_detected"} 를 반환합니다.
         (입력 비교는 json.dumps(input, sort_keys=True) 로 합니다.)
       * REGISTRY 에 있으면 실행해 llm.tool_result 로 붙이고 trace 에
         {"name": ..., "input": ..., "ok": True} 를 추가합니다.
       * 없거나 예외가 나면 is_error=True 결과를 붙이고 trace 에 ok=False 를 추가합니다.
   - max_steps 를 다 쓰면 {"answer": None, "trace": trace, "stopped": "max_steps"}.

2. mcp_handle(request) -> dict
   - JSON-RPC 2.0 응답을 만듭니다.
   - request["jsonrpc"] != "2.0" 이면 error code -32600.
   - initialize: result = {"protocolVersion": "2025-06-18",
                          "capabilities": {"tools": {}},
                          "serverInfo": {"name": "hanbit-ops", "version": "1.0.0"}}
   - tools/list: result = {"tools": MCP_TOOLS}
   - tools/call: params {"name", "arguments"}
       * 모르는 도구면 error code -32602
       * 실행 결과는 result = {"content": [{"type": "text", "text": json.dumps(결과, ensure_ascii=False)}],
                              "isError": False}
       * 실행 중 예외는 같은 모양에 isError True, text=str(예외)
   - 그 밖의 메서드는 error code -32601.
   - 응답은 항상 {"jsonrpc": "2.0", "id": 요청의 id, ...}.

실행: python exercise.py
정답: solution.py
"""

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
    # TODO 1
    return {"answer": None, "trace": [], "stopped": "end_turn"}


def mcp_handle(request: dict) -> dict:
    # TODO 2
    return {"jsonrpc": "2.0", "id": request.get("id")}


if __name__ == "__main__":
    try:
        # 1) 정상 궤적
        result = run_agent(
            "HB-8001 반품 가능한가요?",
            mock=[
                {"tool": "get_order_status", "input": {"order_id": "HB-8001"}},
                {"tool": "get_policy", "input": {"topic": "반품"}},
                "수령 3일 경과로 반품 가능합니다.",
            ],
        )
        assert result["stopped"] == "end_turn" and len(result["trace"]) == 2, "도구 2회 후 최종 답변이어야 합니다"
        assert [t["name"] for t in result["trace"]] == ["get_order_status", "get_policy"]
        assert all(t["ok"] for t in result["trace"])
        assert "반품 가능" in result["answer"]

        # 2) 도구 오류 후에도 종료
        failed = run_agent(
            "HB-9999 조회",
            mock=[{"tool": "get_order_status", "input": {"order_id": "HB-9999"}}, "주문을 찾지 못했습니다."],
        )
        assert failed["stopped"] == "end_turn" and failed["trace"][0]["ok"] is False, "도구 오류는 trace 에 실패로 남아야 합니다"

        # 3) 같은 호출 반복 → 루프 감지
        looped = run_agent(
            "계속 조회",
            max_steps=4,
            mock=[{"tool": "get_order_status", "input": {"order_id": "HB-8001"}}],
        )
        assert looped["stopped"] == "loop_detected", "같은 도구·인자를 반복하면 loop_detected 로 멈춰야 합니다"
        assert len(looped["trace"]) == 1, "중복 호출은 실행하지 않습니다"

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
        assert init["result"]["serverInfo"]["name"] == "hanbit-ops" and init["id"] == 1, "initialize 응답 모양이 틀렸습니다"
        listed = mcp_handle({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        assert [t["name"] for t in listed["result"]["tools"]] == ["get_order_status", "get_policy"], "tools/list 는 MCP_TOOLS 를 반환해야 합니다"

        # 6) MCP tools/call
        called = mcp_handle(
            {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "get_order_status", "arguments": {"order_id": "HB-8001"}}}
        )
        assert called["result"]["isError"] is False, "정상 호출은 isError False"
        payload = json.loads(called["result"]["content"][0]["text"])
        assert payload["status"] == "배송 완료" and called["result"]["content"][0]["type"] == "text"

        errored = mcp_handle(
            {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "get_order_status", "arguments": {"order_id": "HB-9999"}}}
        )
        assert errored["result"]["isError"] is True, "도구 실행 예외는 isError True 로 감싸야 합니다"

        # 7) MCP 오류 코드
        unknown_tool = mcp_handle({"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "nope", "arguments": {}}})
        assert unknown_tool["error"]["code"] == -32602
        unknown_method = mcp_handle({"jsonrpc": "2.0", "id": 6, "method": "resources/read", "params": {}})
        assert unknown_method["error"]["code"] == -32601
        bad_version = mcp_handle({"jsonrpc": "1.0", "id": 7, "method": "tools/list"})
        assert bad_version["error"]["code"] == -32600

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
