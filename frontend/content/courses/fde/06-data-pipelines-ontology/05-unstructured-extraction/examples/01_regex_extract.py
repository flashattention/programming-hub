"""예제 1: 정규식으로 이메일 본문에서 주문 필드 추출하기"""

import re
from pathlib import Path

text = Path("data/email.txt").read_text(encoding="utf-8")


def extract(text: str) -> dict:
    order_id = re.search(r"주문번호\s*:\s*(HB-\d{4})", text)
    order_date = re.search(r"주문일\s*:\s*(\d{4}-\d{2}-\d{2})", text)
    amount = re.search(r"금액\s*:\s*([\d,]+)\s*원", text)
    status = re.search(r"상태\s*:\s*([A-Z]+)", text)
    return {
        "order_id": order_id.group(1) if order_id else None,
        "order_date": order_date.group(1) if order_date else None,
        "amount_cents": int(amount.group(1).replace(",", "")) * 100 if amount else None,
        "status": status.group(1) if status else None,
    }


print(extract(text))
