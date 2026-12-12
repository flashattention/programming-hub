"""도구 오류를 대화로 복구하기 — 알 수 없는 도구, 잘못된 인자, 최종 안내.

도구 실패를 프로세스 예외로 터뜨리면 대화가 끊깁니다.
대신 is_error=True 인 tool_result 로 돌려주고 모델이 다음 행동을 고르게 합니다.
"""

from __future__ import annotations

import re

from hublab import llm

TOOLS = [
    {
        "name": "get_order_status",
        "description": "주문번호로 배송 상태를 조회한다.",
        "input_schema": {
            "type": "object",
            "properties": {"order_id": {"type": "string"}},
            "required": ["order_id"],
        },
    },
    {
        "name": "create_return",
        "description": "반품 접수를 생성한다. 사유가 필요하다.",
        "input_schema": {
            "type": "object",
            "properties": {"order_id": {"type": "string"}, "reason": {"type": "string"}},
            "required": ["order_id", "reason"],
        },
    },
]

ORDERS = {"HB-8001": {"status": "배송 중", "last_event": "인천 허브 출발"}}


def get_order_status(order_id: str) -> dict:
    if not re.fullmatch(r"HB-\d{4}", order_id):
        raise ValueError("주문번호는 HB-숫자4 형식이어야 합니다")
    if order_id not in ORDERS:
        raise LookupError(f"{order_id} 주문이 없습니다")
    return {"order_id": order_id, **ORDERS[order_id]}


def create_return(order_id: str, reason: str) -> dict:
    if not reason.strip():
        raise ValueError("반품 사유가 필요합니다")
    return {"return_id": "RT-1001", "order_id": order_id, "status": "접수"}


REGISTRY = {"get_order_status": get_order_status, "create_return": create_return}

SYSTEM = "한빛물류 상담원입니다. 도구 오류가 나면 사용자에게 가능한 다음 단계를 안내합니다."

responses = [
    {"tool": "refund_all", "input": {"order_id": "HB-8001"}},
    {"tool": "get_order_status", "input": {"order_id": ""}},
    "주문번호를 확인하지 못해 조회가 어렵습니다. 주문 확인서의 번호(HB-네 자리)를 다시 알려 주세요.",
]

messages = [{"role": "user", "content": "HB-8001 반품하고 환불까지 한 번에 해 주세요."}]
errors = 0

for step in range(1, 5):
    response = llm.chat(messages, system=SYSTEM, tools=TOOLS, mock=responses[step - 1] if step <= len(responses) else None)
    messages.append(response.to_message())
    print(f"\n[step {step}] tool_calls={[c.name for c in response.tool_calls]}")

    if not response.tool_calls:
        print("최종 답변:", response.text)
        break

    for call in response.tool_calls:
        print(f"  요청: {call.name}({call.input})")
        try:
            if call.name not in REGISTRY:
                raise KeyError(f"사용할 수 없는 도구입니다: {call.name}")
            result = REGISTRY[call.name](**call.input)
            messages.append(llm.tool_result(call, result))
            print("  결과:", result)
        except Exception as error:
            errors += 1
            block = llm.tool_result(call, f"오류: {error}", is_error=True)
            messages.append(block)
            print("  오류 결과:", block["content"][0]["content"])

assert errors == 2, "알 수 없는 도구와 잘못된 인자, 두 번의 오류가 있어야 합니다"
assert all(isinstance(m["content"], list) for m in messages[2::2][:2]), "오류도 tool_result 메시지로 전달합니다"
final_blocks = messages[-1]["content"]
final_text = "".join(b.get("text", "") for b in final_blocks if isinstance(b, dict)) if isinstance(final_blocks, list) else final_blocks
assert messages[-1]["role"] == "assistant" and "주문번호" in final_text
assert any(b.get("is_error") for m in messages if isinstance(m["content"], list) for b in m["content"])

print("\n정리")
print("- 도구 오류는 대화를 끊지 말고 tool_result(is_error=True)로 돌려줍니다.")
print("- 알 수 없는 도구는 사용 가능한 도구 목록을 다시 알려 주면 회복이 쉬워집니다.")
print("- 위험한 요청(전체 환불)은 도구 권한으로 막고, 사람 승인 절차로 넘깁니다.")
