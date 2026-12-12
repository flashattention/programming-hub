"""예제 1: 구조화 출력과 스트리밍 (모두 Mock, 네트워크 없음)"""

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


class Ticket(BaseModel):
    order_id: str = Field(pattern=r"^ORD-\d+$")
    category: Literal["refund", "shipping", "other"]
    urgency: Literal["low", "high"]


def main() -> None:
    response = llm.chat(
        "ORD-100 환불을 빨리 처리해 주세요",
        system="고객 문의를 분류한다. JSON 스키마를 따른다.",
        json_schema=SCHEMA,
        mock={"data": {"order_id": "ORD-100", "category": "refund", "urgency": "high"}},
    )
    print("원본 데이터:", response.data)
    print("stop_reason:", response.stop_reason)
    print("usage:", response.usage)

    ticket = Ticket.model_validate(response.data)
    print("검증된 티켓:", ticket)

    pieces = []
    for piece in llm.stream(
        "환불 정책을 한 문장으로 요약해 줘",
        mock="환불은 결제일로부터 7일 이내에 신청할 수 있습니다.",
    ):
        pieces.append(piece)
        print(piece, end="", flush=True)
    print()
    print("조각 수:", len(pieces))
    assert ticket.order_id == "ORD-100"
    assert "".join(pieces).startswith("환불은")


if __name__ == "__main__":
    main()
