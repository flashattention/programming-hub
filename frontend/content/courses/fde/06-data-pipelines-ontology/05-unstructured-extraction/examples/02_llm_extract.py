"""예제 2: hublab LLM 으로 JSON 스키마 추출 + pydantic 검증

Mock 모드에서는 mock= 으로 지정한 응답이 그대로 돌아온다.
실제 키가 있으면 진짜 모델이 응답한다.
"""

from pathlib import Path

from hublab import llm
from pydantic import BaseModel, Field

text = Path("data/email.txt").read_text(encoding="utf-8")


class OrderExtract(BaseModel):
    order_id: str = Field(pattern=r"^HB-\d{4}$")
    order_date: str
    amount_cents: int = Field(ge=0)
    status: str


schema = {
    "type": "object",
    "properties": {
        "order_id": {"type": "string"},
        "order_date": {"type": "string"},
        "amount_cents": {"type": "integer"},
        "status": {"type": "string"},
    },
    "required": ["order_id", "order_date", "amount_cents", "status"],
}

r = llm.chat(
    "다음 문서에서 주문 필드를 추출해 JSON 으로만 답하세요.\n\n<document>\n" + text + "\n</document>",
    json_schema=schema,
    mock={
        "data": {
            "order_id": "HB-6201",
            "order_date": "2026-04-12",
            "amount_cents": 4_200_000,
            "status": "PAID",
        }
    },
)

order = OrderExtract.model_validate(r.data)
print(order)
print("mock:", llm.is_mock())
