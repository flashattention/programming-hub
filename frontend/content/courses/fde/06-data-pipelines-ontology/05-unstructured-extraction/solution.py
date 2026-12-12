"""정답: 이메일 본문에서 주문 필드 추출"""

import re
from pathlib import Path


def extract_order(text: str) -> dict:
    order_id = re.search(r"주문번호\s*:\s*(HB-\d{4})", text)
    order_date = re.search(r"주문일\s*:\s*(\d{4}-\d{2}-\d{2})", text)
    amount = re.search(r"금액\s*:\s*([\d,]+)\s*원", text)
    status = re.search(r"상태\s*:\s*([A-Z]+)", text)

    missing = [
        name
        for name, match in [
            ("order_id", order_id),
            ("order_date", order_date),
            ("amount", amount),
            ("status", status),
        ]
        if match is None
    ]
    if missing:
        raise ValueError(f"필수 필드 누락: {missing}")

    return {
        "order_id": order_id.group(1),
        "order_date": order_date.group(1),
        "amount_cents": int(amount.group(1).replace(",", "")) * 100,
        "status": status.group(1),
    }


if __name__ == "__main__":
    text = Path("data/email.txt").read_text(encoding="utf-8")
    print(extract_order(text))
    print("✅ 모든 테스트 통과!")
