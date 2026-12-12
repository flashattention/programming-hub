"""도구 호출 한 바퀴: tool_use → 실행 → tool_result → 최종 답변.

모델은 get_order_status 도구를 골라 HB-8001 을 조회하고, 결과를 받은 뒤 답합니다.
(Mock 응답을 리스트로 지정해 메시지 순서를 결정적으로 재현합니다.)
"""

from __future__ import annotations

import json

from hublab import llm

ORDERS = {
    "HB-8001": {"status": "배송 중", "last_event": "2026-12-11 09:20 인천 허브 출발", "carrier": "한빛택배"},
    "HB-8002": {"status": "배송 완료", "last_event": "2026-12-10 14:05 고객 수령", "carrier": "한빛택배"},
}

TOOLS = [
    {
        "name": "get_order_status",
        "description": "주문번호로 배송 상태와 마지막 이벤트를 조회한다. 주문번호는 HB-숫자4 형식이다.",
        "input_schema": {
            "type": "object",
            "properties": {"order_id": {"type": "string", "pattern": r"^HB-\d{4}$"}},
            "required": ["order_id"],
            "additionalProperties": False,
        },
    }
]


def get_order_status(order_id: str) -> dict:
    if order_id not in ORDERS:
        raise LookupError(f"{order_id} 주문을 찾을 수 없습니다")
    return {"order_id": order_id, **ORDERS[order_id]}


REGISTRY = {"get_order_status": get_order_status}

SYSTEM = (
    "당신은 한빛물류 배송 상담원입니다. 배송 상태는 반드시 get_order_status 도구로 확인하고, "
    "도구 결과에 없는 내용은 추측하지 않습니다."
)

messages = [{"role": "user", "content": "HB-8001 지금 어디쯤인가요?"}]
trace: list[dict] = []

# 1회차: 도구 호출, 2회차: 최종 답변
responses = [
    {"tool": "get_order_status", "input": {"order_id": "HB-8001"}},
    "HB-8001은 현재 배송 중입니다. 12월 11일 09:20에 인천 허브를 출발했습니다.",
]

for step in range(1, 4):
    response = llm.chat(messages, system=SYSTEM, tools=TOOLS, mock=responses[step - 1] if step <= len(responses) else None)
    print(f"\n[step {step}] stop_reason={response.stop_reason}, tool_calls={len(response.tool_calls)}")

    if not response.tool_calls:
        print("최종 답변:", response.text)
        messages.append(response.to_message())
        break

    messages.append(response.to_message())
    for call in response.tool_calls:
        print(f"  tool_use: {call.name} {call.input}")
        try:
            result = REGISTRY[call.name](**call.input)
            block = llm.tool_result(call, result)
            trace.append({"name": call.name, "input": call.input, "ok": True, "result": result})
            print("  tool_result:", json.dumps(result, ensure_ascii=False))
        except Exception as error:  # 도구 실패도 대화를 끊지 않고 결과로 돌려줍니다.
            block = llm.tool_result(call, f"도구 실행 실패: {error}", is_error=True)
            trace.append({"name": call.name, "input": call.input, "ok": False, "result": str(error)})
            print("  tool_result(error):", error)
        messages.append(block)

print("\n메시지 순서")
for i, message in enumerate(messages):
    text = message["content"] if isinstance(message["content"], str) else [b.get("type") for b in message["content"]]
    print(f"  {i}: {message['role']:9s} {text}")

assert trace and trace[0]["ok"] is True and trace[0]["name"] == "get_order_status"
assert messages[1]["role"] == "assistant"
assert any(isinstance(m["content"], list) and m["content"][0].get("type") == "tool_result" for m in messages)
assert messages[-1]["role"] == "assistant"
final_blocks = messages[-1]["content"]
final_text = "".join(b.get("text", "") for b in final_blocks if isinstance(b, dict)) if isinstance(final_blocks, list) else final_blocks
assert "인천 허브" in final_text, "최종 답변은 도구 결과의 내용을 근거로 해야 합니다"

print("\n정리")
print("- 모델은 도구를 직접 실행하지 않습니다. 우리 코드가 검증 후 실행하고 결과를 돌려줍니다.")
print("- assistant(tool_use) → user(tool_result) 순서를 지켜야 다음 턴에서 모델이 결과를 봅니다.")
print("- tool_result 에는 도구가 실제로 돌려준 값만 넣고, 없는 내용을 지어내지 않습니다.")
