"""도구 호출 루프: 모델이 주문 조회 도구를 부르고 결과로 답한다.

Mock 응답으로 '도구 호출 → 실행 → 결과 전달 → 최종 답'의 메시지 흐름을 재현합니다.
실제 모델에서도 메시지 구조와 실행 루프는 같습니다.
"""

import json

from hublab import llm

ORDERS = {
    "ORD-2026-00123": {"status": "배송 중", "eta": "2026-12-15", "amount": 12000},
    "ORD-2025-7788": {"status": "배송 완료", "eta": "2025-12-05", "amount": 3500},
}

tools = [{
    "name": "get_order",
    "description": "주문번호로 주문 상태·도착 예정일·금액을 조회한다",
    "input_schema": {
        "type": "object",
        "properties": {"order_id": {"type": "string"}},
        "required": ["order_id"],
    },
}]


def get_order(order_id):
    order = ORDERS.get(order_id)
    if order is None:
        return {"error": "주문을 찾을 수 없습니다"}
    return {"order_id": order_id, **order}


tool_fns = {"get_order": get_order}

messages = [{"role": "user", "content": "주문 ORD-2026-00123이 언제 도착하나요?"}]
mock = [
    {"tool": "get_order", "input": {"order_id": "ORD-2026-00123"}},
    "주문 ORD-2026-00123은 배송 중이며 2026-12-15 도착 예정입니다.",
]

print("=== 에이전트 루프 ===")
for step in range(1, 5):
    r = llm.chat(
        messages,
        system="주문 조회 도구를 사용해 정확히 답한다.",
        tools=tools,
        mock=mock,
        temperature=0,
    )
    print(f"[단계 {step}] stop_reason={r.stop_reason}")
    if r.tool_calls:
        messages.append(r.to_message())
        for call in r.tool_calls:
            print(f"  도구 호출: {call.name}({json.dumps(call.input, ensure_ascii=False)})")
            result = tool_fns[call.name](**call.input)
            print("  도구 결과:", json.dumps(result, ensure_ascii=False))
            messages.append(llm.tool_result(call, result))
        continue
    print("  최종 답:", r.text)
    break

print()
print("메시지 역할 순서:", [m["role"] for m in messages])
print()
print("실무 원칙:")
print("- 도구 결과는 모델이 아니라 애플리케이션이 실행한다.")
print("- 도구 입력을 스키마로 검증하고, 오류를 모델에 돌려준다.")
print("- 최대 단계 수를 두어 무한 루프를 막는다.")
print("- 부작용이 있는 도구(환불·삭제)는 사람 승인과 권한 검사를 둔다.")
