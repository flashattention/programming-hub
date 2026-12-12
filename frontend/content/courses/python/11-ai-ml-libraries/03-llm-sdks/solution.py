"""정답: 구조화 출력 추출과 도구 호출 루프"""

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
    response = llm.chat(
        text,
        system="고객 문의를 분류하고 JSON 스키마에 맞춰 답한다.",
        json_schema=SCHEMA,
        mock={"data": {"order_id": "ORD-100", "category": "refund", "urgency": "high"}},
    )
    return Ticket.model_validate(response.data)


def run_agent(question: str, max_steps: int = 4) -> dict:
    messages = [{"role": "user", "content": question}]
    trace: list[dict] = []

    for _ in range(max_steps):
        response = llm.chat(messages, tools=TOOLS, mock=MOCK_STEPS)
        messages.append(response.to_message())

        if not response.tool_calls:
            return {"answer": response.text, "trace": trace}

        for call in response.tool_calls:
            result = lookup_order(**call.input)
            trace.append({"name": call.name, "input": call.input})
            messages.append(llm.tool_result(call, result))

    raise RuntimeError("도구 호출 상한을 넘었습니다")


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
