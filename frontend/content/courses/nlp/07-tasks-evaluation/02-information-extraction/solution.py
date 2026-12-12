"""실습: 정보 추출과 스키마 검증

1. extract_fields(text) -> dict
2. validate_record(record) -> list[str]
"""

import re
from datetime import date as date_cls

ORDER_RE = re.compile(r"\bORD-\d{4}-\d{4,6}\b")
PHONE_RE = re.compile(r"(?<!\d)01[016789]-\d{3,4}-\d{4}(?!\d)")
AMOUNT_RE = re.compile(r"(\d{1,3}(?:,\d{3})+|\d+)\s*원")
DATE_RE = re.compile(r"(\d{4})\s*[-년.]\s*(\d{1,2})\s*[-월.]\s*(\d{1,2})\s*일?")


def extract_fields(text):
    order = ORDER_RE.search(text)
    phone = PHONE_RE.search(text)
    amount = AMOUNT_RE.search(text)
    date = DATE_RE.search(text)
    return {
        "order_id": order.group(0) if order else None,
        "phone": phone.group(0) if phone else None,
        "amount": int(amount.group(1).replace(",", "")) if amount else None,
        "date": (
            f"{int(date.group(1)):04d}-{int(date.group(2)):02d}-{int(date.group(3)):02d}"
            if date
            else None
        ),
    }


def validate_record(record):
    errors = []
    if not re.fullmatch(r"ORD-\d{4}-\d{4,6}", str(record.get("order_id") or "")):
        errors.append("order_id: ORD-YYYY-NNNN(NNN) 형식이 아닙니다")
    phone = str(record.get("phone") or "")
    if not PHONE_RE.fullmatch(phone):
        errors.append("phone: 010-1234-5678 형식의 휴대전화 번호가 아닙니다")
    amount = record.get("amount")
    if not isinstance(amount, int) or isinstance(amount, bool) or amount < 0:
        errors.append("amount: 0 이상의 정수여야 합니다")
    date_text = str(record.get("date") or "")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date_text):
        errors.append("date: YYYY-MM-DD 형식이 아닙니다")
    else:
        try:
            date_cls.fromisoformat(date_text)
        except ValueError:
            errors.append("date: 달력에 존재하지 않는 날짜입니다")
    return errors


if __name__ == "__main__":
    sample = "주문번호 ORD-2026-00123, 010-1234-5678로 12,000원 환불 요청. 2026-12-13 접수"
    print(extract_fields(sample))
    print(validate_record({**extract_fields(sample)}))

# ------------------------------------------------------------------ 자가 채점
_text = "주문번호 ORD-2026-00123, 010-1234-5678로 12,000원 환불 요청. 2026-12-13 접수"
_r = extract_fields(_text)
assert _r["order_id"] == "ORD-2026-00123", "extract_fields: 주문번호를 그대로 추출하세요"
assert _r["phone"] == "010-1234-5678", "extract_fields: 전화번호 형식을 유지하세요"
assert _r["amount"] == 12000, "extract_fields: 쉼표를 제거하고 정수로 변환하세요"
assert _r["date"] == "2026-12-13", "extract_fields: 날짜를 YYYY-MM-DD 로 정규화하세요"

_r2 = extract_fields("2025년 12월 5일에 3,500 원 결제, 주문 ORD-2025-7788")
assert _r2["date"] == "2025-12-05", "extract_fields: 한 자리 월·일은 0으로 채우세요"
assert _r2["amount"] == 3500, "extract_fields: '3,500 원' 처럼 공백이 있어도 금액을 찾으세요"
assert _r2["phone"] is None, "extract_fields: 없는 필드는 None"

_r3 = extract_fields("2026. 1. 7. 주문 ORD-2024-9912")
assert _r3["date"] == "2026-01-07", "extract_fields: 점 구분 날짜도 ISO 로 바꾸세요"

assert validate_record(_r) == [], "validate_record: 올바른 레코드는 오류가 없어야 합니다"
_bad = {"order_id": "2026-123", "phone": "02-123-4567", "amount": -1, "date": "2026-02-30"}
_errs = validate_record(_bad)
assert len(_errs) == 4, "validate_record: 네 필드 모두 오류를 보고하세요"
for _key in ("order_id", "phone", "amount", "date"):
    assert any(_key in e for e in _errs), f"validate_record: {_key} 오류 메시지에 필드명을 포함하세요"
assert validate_record({"order_id": "ORD-2026-0001", "phone": "010-0000-0000", "amount": 0, "date": "2024-02-29"}) == [], "validate_record: 0원과 윤년 날짜는 유효합니다"

print("✅ 모든 테스트 통과!")
