"""JSON Schema + pydantic 으로 인보이스 추출하고, 오류를 되돌려 고칩니다.

첫 응답은 금액이 "1,250,000" 문자열이고 날짜가 잘못된 값입니다.
pydantic 검증 오류를 모델에 그대로 알려 주고, 두 번째 응답에서 올바른 값을 받습니다.
(Mock 응답을 리스트로 지정해 이 흐름을 결정적으로 재현합니다.)
"""

from __future__ import annotations

import json
from datetime import date

from pydantic import BaseModel, Field, ValidationError, field_validator

from hublab import llm

SCHEMA = {
    "type": "object",
    "properties": {
        "invoice_no": {"type": "string"},
        "total_krw": {"type": "integer"},
        "due_date": {"type": "string"},
        "items": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"name": {"type": "string"}, "qty": {"type": "integer"}},
                "required": ["name", "qty"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["invoice_no", "total_krw", "due_date"],
    "additionalProperties": False,
}


class Item(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    qty: int = Field(gt=0, le=10_000)


class Invoice(BaseModel):
    invoice_no: str = Field(pattern=r"^HB-\d{4}-\d{4}$")
    total_krw: int = Field(gt=0)
    due_date: date
    items: list[Item] = Field(default_factory=list)

    @field_validator("due_date")
    @classmethod
    def sane_year(cls, value: date) -> date:
        if not 2020 <= value.year <= 2100:
            raise ValueError("납기일 연도가 범위를 벗어났습니다")
        return value


SYSTEM = "문서에서 인보이스 정보를 추출해 JSON 으로만 답합니다. 값을 추측하지 않습니다."
document = "한빛물류 인보이스 HB-2026-0042 / 합계 1,250,000원 / 납기 2026-12-31 / 모니터 2대"

attempts = [
    {"data": {"invoice_no": "HB-2026-0042", "total_krw": "1,250,000", "due_date": "2026-13-40", "items": [{"name": "모니터", "qty": 2}]}},
    {"data": {"invoice_no": "HB-2026-0042", "total_krw": 1250000, "due_date": "2026-12-31", "items": [{"name": "모니터", "qty": 2}]}},
]

messages = [{"role": "user", "content": f"<document>\n{document}\n</document>"}]
invoice: Invoice | None = None

for number in range(1, 4):
    response = llm.chat(messages, system=SYSTEM, json_schema=SCHEMA, mock=attempts[number - 1] if number <= len(attempts) else None)
    print(f"\n시도 {number}: {response.text}")
    try:
        data = response.data if response.data is not None else json.loads(response.text)
        invoice = Invoice.model_validate(data)
    except (ValidationError, json.JSONDecodeError) as error:
        detail = str(error).splitlines()[:4]
        print("  검증 실패:")
        for line in detail:
            print("   ", line.strip())
        messages.append(response.to_message())
        messages.append({"role": "user", "content": f"아래 검증 오류를 고쳐 JSON 으로 다시 답하세요.\n{error}"})
        continue
    print("  검증 통과:", invoice.model_dump())
    break

assert invoice is not None, "재시도 후에도 유효한 인보이스를 얻지 못했습니다"
assert invoice.total_krw == 1250000 and invoice.due_date.isoformat() == "2026-12-31"
assert attempts[0]["data"]["total_krw"] == "1,250,000"  # 첫 응답은 일부러 문자열

print("\n대화 기록의 역할 순서:", [m["role"] for m in messages])
print("정리")
print("- json_schema 는 형식을 유도하지만 보장하지 않습니다. pydantic 검증을 함께 씁니다.")
print("- 검증 오류의 필드와 이유를 모델에 돌려주면 두 번째 시도에서 고칠 확률이 높아집니다.")
print("- 재시도는 1~2회로 제한하고, 반복 실패는 격리해 사람이 확인합니다.")
