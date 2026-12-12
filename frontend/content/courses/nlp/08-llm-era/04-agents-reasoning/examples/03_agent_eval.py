"""에이전트 평가: 시나리오별 성공 여부·도구 사용·단계 수를 측정한다.

답변 내용만 보면 '도구를 올바르게 썼는지'를 놓칩니다.
여기서는 기대 도구·기대 답·최대 단계로 실행을 채점합니다.
"""

from hublab import llm

TOOLS = [{
    "name": "get_order",
    "description": "주문 상태 조회",
    "input_schema": {
        "type": "object",
        "properties": {"order_id": {"type": "string"}},
        "required": ["order_id"],
    },
}]

ORDERS = {
    "ORD-1": {"status": "배송 중", "eta": "2026-12-15"},
    "ORD-2": {"status": "배송 완료", "eta": "2026-12-01"},
}

SCENARIOS = [
    {
        "task": "ORD-1은 언제 도착하나요?",
        "mock": [
            {"tool": "get_order", "input": {"order_id": "ORD-1"}},
            "2026-12-15 도착 예정입니다.",
        ],
        "expect_tool": "get_order",
        "expect_answer": "2026-12-15",
    },
    {
        "task": "ORD-2 상태를 알려 주세요.",
        "mock": [
            {"tool": "get_order", "input": {"order_id": "ORD-2"}},
            "배송 완료되었습니다.",
        ],
        "expect_tool": "get_order",
        "expect_answer": "배송 완료",
    },
    {
        "task": "ORD-9 상태를 알려 주세요.",
        "mock": [
            {"tool": "get_order", "input": {"order_id": "ORD-9"}},
            "주문을 찾을 수 없습니다.",
        ],
        "expect_tool": "get_order",
        "expect_answer": "찾을 수 없습니다",
    },
]


def run(task, mock):
    messages = [{"role": "user", "content": task}]
    used = []
    for step in range(1, 4):
        r = llm.chat(messages, tools=TOOLS, mock=mock, temperature=0)
        if not r.tool_calls:
            return {"answer": r.text, "used": used, "steps": step}
        messages.append(r.to_message())
        for call in r.tool_calls:
            used.append(call.name)
            order = ORDERS.get(call.input.get("order_id"))
            result = order if order else {"error": "주문을 찾을 수 없습니다"}
            messages.append(llm.tool_result(call, result))
    return {"answer": "최대 단계 초과", "used": used, "steps": 3}


rows = []
for scenario in SCENARIOS:
    run_result = run(scenario["task"], scenario["mock"])
    tool_ok = scenario["expect_tool"] in run_result["used"]
    answer_ok = scenario["expect_answer"] in run_result["answer"]
    rows.append({
        "task": scenario["task"],
        "tool_ok": tool_ok,
        "answer_ok": answer_ok,
        "steps": run_result["steps"],
        "success": tool_ok and answer_ok and run_result["steps"] <= 2,
    })
    print(scenario["task"])
    print("  도구:", run_result["used"], "| 답:", run_result["answer"])
    print("  tool_ok=", tool_ok, "answer_ok=", answer_ok, "steps=", run_result["steps"])

print()
print("성공률:", sum(r["success"] for r in rows) / len(rows))
print("평균 단계:", sum(r["steps"] for r in rows) / len(rows))
print()
print("평가 축:")
print("- 정답성: 기대 내용이 답에 포함되는가")
print("- 도구 선택: 필요한 도구를 불렀는가, 불필요한 도구를 부르지 않았는가")
print("- 효율: 최소 단계로 끝났는가")
print("- 안전: 권한 밖 도구·입력을 거부했는가")
print("- 비용: 토큰·지연이 예산 안인가")
