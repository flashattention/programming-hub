"""LLM 구조화 추출 + 스키마 검증 + 교정 루프 (Mock 모드).

LLM에게 JSON Schema를 주면 그 형식으로 답하려 하지만, 항상 맞는 것은 아니다.
여기서는 형식 오류를 검증기가 잡고, 오류 메시지를 모델에 다시 보내 교정한다.
API 키가 없으면 hublab 이 준비한 Mock 응답으로 같은 흐름을 재현한다.
"""

import json
import re

from hublab import llm

SCHEMA = {
    "type": "object",
    "properties": {
        "order_id": {"type": "string", "pattern": r"^ORD-\d{4}-\d{4,6}$"},
        "amount": {"type": "integer", "minimum": 0},
        "reason": {"type": "string", "enum": ["배송 지연", "상품 불량", "단순 변심"]},
    },
    "required": ["order_id", "amount", "reason"],
}

GOOD = {"order_id": "ORD-2026-00123", "amount": 12000, "reason": "배송 지연"}
BAD = {"order_id": "2026-123", "amount": "12,000원", "reason": "배송이 늦어서"}


def validate(record):
    errors = []
    if not isinstance(record, dict):
        return ["최상위 값이 객체가 아닙니다"]
    if not re.fullmatch(r"ORD-\d{4}-\d{4,6}", str(record.get("order_id", ""))):
        errors.append("order_id 는 ORD-YYYY-NNNN 형식이어야 합니다")
    amount = record.get("amount")
    if not isinstance(amount, int) or isinstance(amount, bool) or amount < 0:
        errors.append("amount 는 0 이상의 정수여야 합니다")
    if record.get("reason") not in ("배송 지연", "상품 불량", "단순 변심"):
        errors.append("reason 은 허용된 범주 중 하나여야 합니다")
    return errors


user = "주문 ORD-2026-00123 배송이 너무 늦어서 12,000원 환불받고 싶어요."
messages = [{"role": "user", "content": user}]
mock_responses = [{"data": BAD}, {"data": GOOD}]
record = None

for attempt in range(1, 3):
    response = llm.chat(
        messages,
        system="고객 문의에서 주문 정보를 추출해 JSON 으로만 답한다.",
        json_schema=SCHEMA,
        mock=mock_responses,
        temperature=0,
    )
    record = response.data
    errors = validate(record)
    print(f"[시도 {attempt}] 추출:", json.dumps(record, ensure_ascii=False))
    print("  검증 오류:", errors or "없음")
    if not errors:
        print("  → 검증 통과. 저장 가능.")
        break
    messages.append(response.to_message())
    messages.append({
        "role": "user",
        "content": "다음 오류를 고쳐 스키마에 맞는 JSON 만 다시 보내세요: " + " / ".join(errors),
    })

print()
print("최종 레코드:", record)
print("Mock 모드:", llm.is_mock())
print()
print("실무 원칙:")
print("1. 검증기는 모델 밖에 둔다. 모델이 스키마를 지켰다고 가정하지 않는다.")
print("2. 교정 횟수를 제한한다. 2~3회 후에도 실패하면 사람 검수로 보낸다.")
print("3. 원문과 추출 결과를 함께 저장해 감사 가능하게 한다.")
print("4. 금액·날짜는 문자열이 아니라 정수·ISO 형식으로 정규화한다.")
