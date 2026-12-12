"""규칙 기반 정보 추출: 주문 문의에서 주문번호·전화·금액·날짜를 뽑는다.

정규 표현식은 빠르고 설명 가능하지만, 표현이 조금만 달라지면 놓친다.
먼저 규칙으로 경계를 확인하고, 실패 사례를 모아 패턴을 보완한다.
"""

import re
from pprint import pprint

ORDER_RE = re.compile(r"\bORD-\d{4}-\d{4,6}\b")
PHONE_RE = re.compile(r"\b01[016789]-\d{3,4}-\d{4}\b")
AMOUNT_RE = re.compile(r"(\d{1,3}(?:,\d{3})+|\d+)\s*원")
DATE_RE = re.compile(r"(\d{4})[-년.]\s*(\d{1,2})[-월.]\s*(\d{1,2})일?")

texts = [
    "주문번호 ORD-2026-00123, 010-1234-5678로 12,000원 환불 요청. 2026-12-13 접수",
    "2025년 12월 5일에 3,500원 결제했는데 주문 ORD-2025-7788 문의합니다.",
    "주문 ORD-2024-9912 배송이 늦어요. 연락처는 010-9876-5432입니다.",
    "금액은 12000원이고 날짜는 2026. 1. 7. 입니다.",
]


def extract(text):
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


for text in texts:
    print("입력:", text)
    pprint(extract(text), sort_dicts=False)
    print()

print("놓친 경우를 찾는 방법:")
print("- '1,2000원'처럼 잘못된 쉼표, '12,000 원'처럼 공백이 있는 표기")
print("- '내일', '어제' 같은 상대 날짜, 두 자리 연도")
print("- 규칙은 재현율이 낮을 수 있으므로, 표본을 돌려 실패율을 측정해야 합니다.")
