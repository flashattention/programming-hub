"""워크플로 vs 에이전트 — 같은 일을 두 방식으로 구현해 비교합니다.

워크플로: 의도 분류 → 필요한 도구를 코드가 정해진 순서로 호출 → 답변 생성.
에이전트: 모델이 매 단계에서 다음 도구를 고르고, 도구 결과를 보고 다시 판단.

간단한 요청에서는 비슷하지만, 예외가 많은 요청에서는 에이전트가 유연하고
대신 호출 수·비용·예측 가능성에서 불리할 수 있음을 확인합니다.
"""

from __future__ import annotations

from hublab import llm

ORDERS = {"HB-8001": {"status": "배송 완료", "days": 3}, "HB-8002": {"status": "배송 중", "days": None}}
POLICIES = {"반품": "수령 후 7일 이내 신청 가능", "환불": "상품 확인 후 영업일 5일"}

TOOLS = [
    {"name": "get_order_status", "description": "주문 상태 조회", "input_schema": {"type": "object", "properties": {"order_id": {"type": "string"}}, "required": ["order_id"]}},
    {"name": "get_policy", "description": "반품·환불 정책 조회", "input_schema": {"type": "object", "properties": {"topic": {"type": "string"}}, "required": ["topic"]}},
]


def get_order_status(order_id: str) -> dict:
    return {"order_id": order_id, **ORDERS[order_id]}


def get_policy(topic: str) -> str:
    return POLICIES[topic]


REGISTRY = {"get_order_status": get_order_status, "get_policy": get_policy}


def workflow(question: str, intent: str, calls: list[tuple[str, dict]], answer: str) -> list[tuple[str, str]]:
    """정해진 순서만 밟습니다. 의도 분류 결과에 따라 호출 목록이 코드에서 결정됩니다."""
    log: list[tuple[str, str]] = []
    llm.chat(question, system="의도를 분류한다.", mock=f'{{"intent": "{intent}"}}')
    log.append(("llm", "classify"))
    for name, arguments in calls:
        REGISTRY[name](**arguments)
        log.append(("tool", name))
    llm.chat(question, mock=answer)
    log.append(("llm", "answer"))
    return log


def agent(question: str, mocks: list) -> tuple[list[tuple[str, str]], str]:
    """모델이 다음 행동을 고릅니다. 최대 6스텝으로 제한합니다."""
    messages = [{"role": "user", "content": question}]
    log: list[tuple[str, str]] = []
    for step in range(6):
        response = llm.chat(messages, tools=TOOLS, mock=mocks[step] if step < len(mocks) else None)
        log.append(("llm", "decide"))
        if not response.tool_calls:
            return log, response.text
        messages.append(response.to_message())
        for call in response.tool_calls:
            result = REGISTRY[call.name](**call.input)
            messages.append(llm.tool_result(call, result))
            log.append(("tool", call.name))
    return log, "(중단: 최대 스텝 초과)"


simple_q = "HB-8001 배송 상태 알려 줘"
simple_workflow = workflow(simple_q, "status", [("get_order_status", {"order_id": "HB-8001"})], "HB-8001은 배송 완료입니다.")
simple_agent_log, simple_agent_answer = agent(
    simple_q,
    [{"tool": "get_order_status", "input": {"order_id": "HB-8001"}}, "HB-8001은 배송 완료입니다."],
)

complex_q = "HB-8001 받은 지 며칠 됐고 반품 가능한가요?"
complex_workflow = workflow(
    complex_q,
    "return_check",
    [("get_order_status", {"order_id": "HB-8001"}), ("get_policy", {"topic": "반품"})],
    "수령 3일 경과, 반품 가능합니다.",
)
complex_agent_log, complex_agent_answer = agent(
    complex_q,
    [
        {"tool": "get_order_status", "input": {"order_id": "HB-8001"}},
        {"tool": "get_policy", "input": {"topic": "반품"}},
        "수령 3일 경과, 반품 가능합니다.",
    ],
)


def summary(name: str, log: list[tuple[str, str]]) -> str:
    llm_calls = sum(kind == "llm" for kind, _ in log)
    tool_calls = sum(kind == "tool" for kind, _ in log)
    return f"{name:18s} LLM {llm_calls}회, 도구 {tool_calls}회, 순서={[x[1] for x in log]}"


print(summary("워크플로(단순)", simple_workflow))
print(summary("에이전트(단순)", simple_agent_log))
print(summary("워크플로(복합)", complex_workflow))
print(summary("에이전트(복합)", complex_agent_log))
print("\n에이전트 답변:", simple_agent_answer, "/", complex_agent_answer)

assert [name for _, name in simple_workflow] == ["classify", "get_order_status", "answer"]
assert [name for _, name in complex_workflow] == ["classify", "get_order_status", "get_policy", "answer"]
assert [name for _, name in simple_agent_log] == ["decide", "get_order_status", "decide"]
assert [name for _, name in complex_agent_log] == ["decide", "get_order_status", "decide", "get_policy", "decide"]

print("\n정리")
print("- 경로가 고정된 일은 워크플로가 예측 가능하고 테스트하기 쉽습니다.")
print("- 예외·분기가 많은 일은 에이전트가 유연하지만, 스텝·비용·권한 통제가 필요합니다.")
print("- 실무에서는 '워크플로 안에 에이전트 단계 하나'처럼 섞는 방식이 안전합니다.")
