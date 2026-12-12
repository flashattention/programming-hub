"""과제: 이메일 본문에서 주문 필드를 추출하세요.

`extract_order(text)` -> dict
- order_id: HB-####
- order_date: YYYY-MM-DD
- amount_cents: "42,000원" -> 42000 * 100
- status: 영문 대문자
- 필수 필드가 없으면 ValueError

실행: python exercise.py
정답: solution.py
"""

import re
from pathlib import Path


def extract_order(text: str) -> dict:
    # TODO: 정규식으로 필드를 추출하고, 없으면 ValueError 를 내세요.
    return {}


if __name__ == "__main__":
    try:
        text = Path("data/email.txt").read_text(encoding="utf-8")
        data = extract_order(text)
        assert data["order_id"] == "HB-6201", data
        assert data["order_date"] == "2026-04-12", data
        assert data["amount_cents"] == 4_200_000, data
        assert data["status"] == "PAID", data

        try:
            extract_order("주문번호: HB-6201 만 있는 메일")
        except ValueError:
            pass
        else:
            raise AssertionError("필수 필드가 없으면 ValueError 를 내야 합니다")

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
