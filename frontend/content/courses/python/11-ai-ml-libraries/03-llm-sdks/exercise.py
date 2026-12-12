"""과제: 구조화 출력 추출과 도구 호출 루프를 완성하세요.

1) extract_ticket(text) -> Ticket
   - llm.chat 에 system, json_schema=SCHEMA, mock={"data": {...}} 를 명시합니다.
   - Mock 데이터는 order_id="ORD-100", category="refund", urgency="high" 입니다.
   - 응답의 data 를 Ticket.model_validate 로 검증해 반환합니다.

2) run_agent(question, max_steps=4) -> {"answer": str, "trace": list}
   - messages 를 user 메시지로 시작합니다.
   - llm.chat(messages, tools=TOOLS, mock=MOCK_STEPS) 를 호출합니다.
   - 응답을 messages 에 붙이고, tool_calls 가 없으면 answer 를 반환합니다.
   - tool_calls 가 있으면 lookup_order 를 실행하고,
     llm.tool_result(call, result) 를 messages 에 붙입니다.
   - trace 에 {"name": call.name, "input": call.input} 를 순서대로 기록합니다.
   - max_steps 를 넘으면 RuntimeError 를 올립니다.

실행: python exercise.py
정답: solution.py
"""

from __future__ import annotations

from typing import Literal

from hublab import llm
from pydantic import BaseModel, Field

SCHEMA = {
    "type": "object",
    "properties": {
        "order_id": {"type": "string"},
        "category": {"type": "string", "enum": ["refund", "shipping", "other"]},
        "urgency": {"type": "string", "enum": ["low", "high"]},
    },
    "required": ["order_id", "category", "urgency"],
}

TOOLS = [
    {
        "name": "lookup_order",
        "description": "주문 ID로 주문 상태를 조회한다",
        "input_schema": {
            "type": "object",
            "properties": {"order_id": {"type": "string"}},
            "required": ["order_id"],
        },
    }
]

MOCK_STEPS = [
    {"tool": "lookup_order", "input": {"order_id": "ORD-100"}},
    "주문 ORD-100은 배송 중입니다.",
]


class Ticket(BaseModel):
    order_id: str = Field(pattern=r"^ORD-\d+$")
    category: Literal["refund", "shipping", "other"]
    urgency: Literal["low", "high"]


def lookup_order(order_id: str) -> dict:
    return {"order_id": order_id, "status": "배송 중"}


def extract_ticket(text: str) -> Ticket:
    # TODO: json_schema와 mock을 명시해 구조화 출력을 받고 검증하세요.
    return Ticket(order_id="ORD-000", category="other", urgency="low")


def run_agent(question: str, max_steps: int = 4) -> dict:
    # TODO: 도구 호출 루프를 구현하세요.
    return {"answer": "", "trace": []}


if __name__ == "__main__":
    try:
        ticket = extract_ticket("ORD-100 환불을 빨리 처리해 주세요")
        assert ticket.model_dump() == {
            "order_id": "ORD-100",
            "category": "refund",
            "urgency": "high",
        }, f"티켓이 다릅니다: {ticket}"

        result = run_agent("ORD-100 주문 상태를 알려 줘")
        assert result["trace"] == [
            {"name": "lookup_order", "input": {"order_id": "ORD-100"}}
        ], f"도구 호출 기록이 다릅니다: {result['trace']}"
        assert result["answer"] == "주문 ORD-100은 배송 중입니다.", (
            f"최종 답변이 다릅니다: {result['answer']!r}"
        )

        print("✅ 모든 테스트 통과!")
    except Exception as exc:
        print(f"❌ 아직 통과하지 못했습니다: {exc}")
        raise SystemExit(1)
