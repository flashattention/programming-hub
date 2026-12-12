"""에이전트 루프 — 모델이 다음 행동을 고르고, 도구 결과를 보며 목표를 완수합니다.

주문 상태 확인 → 반품 정책 확인 → 반품 접수 → 최종 안내의 4단계를
모델이 스스로 고르는 흐름을 Mock 응답으로 재현합니다.
쓰기 도구(create_return)는 실행 전에 승인 함수를 거칩니다.
"""

from __future__ import annotations

from hublab import llm

ORDERS = {
    "HB-8001": {"status": "배송 완료", "delivered_days_ago": 3, "item": "모니터"},
    "HB-8002": {"status": "배송 중", "delivered_days_ago": None, "item": "키보드"},
}
POLICIES = {
    "반품": "반품은 수령 후 7일 이내에 신청할 수 있습니다. 개봉 상품은 검수 후 결정됩니다.",
    "환불": "환불은 상품 확인 후 영업일 기준 5일 안에 처리됩니다.",
}

TOOLS = [
    {
        "name": "get_order_status",
        "description": "주문번호로 배송 상태와 수령 후 경과일을 조회한다.",
        "input_schema": {"type": "object", "properties": {"order_id": {"type": "string"}}, "required": ["order_id"]},
    },
    {
        "name": "get_policy",
        "description": "반품·환불 정책 문구를 조회한다. topic 은 '반품' 또는 '환불'.",
        "input_schema": {"type": "object", "properties": {"topic": {"type": "string"}}, "required": ["topic"]},
    },
    {
        "name": "create_return",
        "description": "반품을 접수한다. 실행 전에 사람 승인이 필요하다.",
        "input_schema": {"type": "object", "properties": {"order_id": {"type": "string"}, "reason": {"type": "string"}}, "required": ["order_id", "reason"]},
    },
]

WRITE_TOOLS = {"create_return"}


def get_order_status(order_id: str) -> dict:
    if order_id not in ORDERS:
        raise LookupError("주문이 없습니다")
    return {"order_id": order_id, **ORDERS[order_id]}


def get_policy(topic: str) -> str:
    return POLICIES.get(topic, "해당 정책이 없습니다")


def create_return(order_id: str, reason: str) -> dict:
    return {"return_id": "RT-2001", "order_id": order_id, "status": "접수", "reason": reason}


REGISTRY = {"get_order_status": get_order_status, "get_policy": get_policy, "create_return": create_return}


def approve(name: str, arguments: dict) -> bool:
    """실제 시스템에서는 담당자 UI·정책 엔진이 이 자리에 들어갑니다."""
    print(f"  [승인 확인] {name} {arguments}")
    return name == "create_return" and arguments.get("order_id") == "HB-8001"


SYSTEM = (
    "당신은 한빛물류 반품 담당 에이전트입니다. 주문 상태와 정책을 도구로 확인한 뒤, "
    "가능하면 반품을 접수하고 결과를 안내합니다. 확인되지 않은 내용은 추측하지 않습니다."
)

responses = [
    {"tool": "get_order_status", "input": {"order_id": "HB-8001"}},
    {"tool": "get_policy", "input": {"topic": "반품"}},
    {"tool": "create_return", "input": {"order_id": "HB-8001", "reason": "화면 불량"}},
    "HB-8001은 배송 완료 후 3일이 지나 반품 기간(7일) 안입니다. 반품 접수번호 RT-2001로 접수했습니다.",
]

messages = [{"role": "user", "content": "HB-8001 모니터 화면이 불량인데 반품되고 환불도 되나요?"}]
trace: list[dict] = []

for step in range(1, 7):
    response = llm.chat(messages, system=SYSTEM, tools=TOOLS, mock=responses[step - 1] if step <= len(responses) else None)
    if not response.tool_calls:
        print(f"\n[step {step}] 최종 답변: {response.text}")
        messages.append(response.to_message())
        break

    messages.append(response.to_message())
    for call in response.tool_calls:
        print(f"\n[step {step}] tool_use: {call.name} {call.input}")
        if call.name in WRITE_TOOLS and not approve(call.name, call.input):
            messages.append(llm.tool_result(call, "승인되지 않았습니다. 담당자에게 요청하세요.", is_error=True))
            trace.append({"name": call.name, "input": call.input, "ok": False, "reason": "approval_denied"})
            continue
        try:
            result = REGISTRY[call.name](**call.input)
            messages.append(llm.tool_result(call, result))
            trace.append({"name": call.name, "input": call.input, "ok": True})
            print(f"  결과: {result}")
        except Exception as error:
            messages.append(llm.tool_result(call, f"오류: {error}", is_error=True))
            trace.append({"name": call.name, "input": call.input, "ok": False, "reason": str(error)})

print("\n실행 궤적")
for i, item in enumerate(trace, start=1):
    print(f"  {i}. {item['name']} ok={item['ok']} {item['input']}")

assert [t["name"] for t in trace] == ["get_order_status", "get_policy", "create_return"], "도구를 확인 순서대로 실행해야 합니다"
assert all(t["ok"] for t in trace)
assert trace[2]["input"]["reason"] == "화면 불량"
assert messages[-1]["role"] == "assistant"

print("\n정리")
print("- 에이전트 루프는 '도구 선택 → 실행 → 결과 관찰'을 반복하고, 도구 호출이 없으면 끝납니다.")
print("- 쓰기 도구는 승인 게이트를 두고, 거부되면 모델이 사용자에게 안내하게 합니다.")
print("- 궤적(trace)을 남기면 왜 그런 결론에 도달했는지 검증하고 평가할 수 있습니다.")
