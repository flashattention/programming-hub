"""실습: 도구 호출 에이전트 루프

run_agent(task, tools, tool_fns, mock, max_steps=4) -> dict
"""

from hublab import llm


def run_agent(task, tools, tool_fns, mock, max_steps=4):
    messages = [{"role": "user", "content": task}]
    trace = []
    for step in range(1, max_steps + 1):
        r = llm.chat(messages, tools=tools, mock=mock, temperature=0)
        if not r.tool_calls:
            return {"answer": r.text, "steps": step, "trace": trace, "stopped": False}
        messages.append(r.to_message())
        for call in r.tool_calls:
            fn = tool_fns.get(call.name)
            if fn is None:
                result = {"error": f"허용되지 않은 도구: {call.name}"}
            else:
                try:
                    result = fn(**call.input)
                except Exception as exc:  # 도구 오류를 모델에 돌려준다
                    result = {"error": f"{type(exc).__name__}: {exc}"}
            trace.append({"step": step, "tool": call.name, "input": dict(call.input), "result": result})
            messages.append(llm.tool_result(call, result))
    return {"answer": "최대 단계 초과", "steps": max_steps, "trace": trace, "stopped": True}


if __name__ == "__main__":
    tools = [{
        "name": "get_order",
        "description": "주문 조회",
        "input_schema": {
            "type": "object",
            "properties": {"order_id": {"type": "string"}},
            "required": ["order_id"],
        },
    }]
    mock = [{"tool": "get_order", "input": {"order_id": "ORD-1"}}, "배송 중입니다."]
    print(run_agent("ORD-1 상태?", tools, {"get_order": lambda order_id: "배송 중"}, mock))

# ------------------------------------------------------------------ 자가 채점
_TOOLS = [{
    "name": "get_order",
    "description": "주문 조회",
    "input_schema": {
        "type": "object",
        "properties": {"order_id": {"type": "string"}},
        "required": ["order_id"],
    },
}]
_FNS = {"get_order": lambda order_id: {"order_id": order_id, "status": "배송 중"}}
_MOCK = [{"tool": "get_order", "input": {"order_id": "ORD-1"}}, "ORD-1은 배송 중입니다."]
_result = run_agent("ORD-1 상태?", _TOOLS, _FNS, _MOCK, max_steps=3)
assert _result["answer"] == "ORD-1은 배송 중입니다.", "run_agent: 도구 결과 뒤 최종 답을 반환하세요"
assert _result["steps"] == 2, "run_agent: 도구 1회 + 최종 답 1회 = 2단계"
assert _result["stopped"] is False, "run_agent: 정상 종료는 stopped=False"
assert _result["trace"][0]["tool"] == "get_order", "run_agent: trace 에 도구 이름을 기록하세요"
assert _result["trace"][0]["input"] == {"order_id": "ORD-1"}, "run_agent: 도구 입력을 기록하세요"
assert _result["trace"][0]["result"]["status"] == "배송 중", "run_agent: 도구 실행 결과를 기록하세요"

_err = run_agent(
    "없는 도구를 불러 보세요",
    _TOOLS,
    _FNS,
    [{"tool": "delete_all", "input": {}}, "도구 오류를 확인했습니다."],
    max_steps=3,
)
assert "error" in _err["trace"][0]["result"], "run_agent: 없는 도구는 error 결과로 처리하고 루프를 계속하세요"
assert _err["answer"] == "도구 오류를 확인했습니다.", "run_agent: 도구 오류 후에도 최종 답을 받을 수 있어야 합니다"

_loop = run_agent(
    "계속 도구를 부르는 상황",
    _TOOLS,
    _FNS,
    [{"tool": "get_order", "input": {"order_id": "ORD-1"}}] * 2,
    max_steps=2,
)
assert _loop["stopped"] is True and _loop["steps"] == 2, "run_agent: max_steps 초과 시 stopped=True"
assert len(_loop["trace"]) == 2, "run_agent: 매 단계의 도구 호출을 trace 에 남기세요"

_no_tool = run_agent("그냥 인사", [], {}, "안녕하세요", max_steps=2)
assert _no_tool["answer"] == "안녕하세요" and _no_tool["steps"] == 1, "run_agent: 도구가 없으면 한 번에 답합니다"
assert _no_tool["trace"] == [], "run_agent: 도구를 안 쓰면 trace 는 비어야 합니다"

print("✅ 모든 테스트 통과!")
