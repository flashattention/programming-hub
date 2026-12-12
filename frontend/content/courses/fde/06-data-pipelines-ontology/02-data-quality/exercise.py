"""과제: 주문 CSV 를 pydantic 으로 검증하고 실패 행을 격리하세요.

`validate_orders(path)` -> (valid, invalid)
- pydantic 모델로 각 행을 검증
- 주문 ID 중복은 invalid 로
- valid 는 `model_dump(mode="json")` 형태의 dict
- invalid 는 {"line", "order_id", "reason"}

실행: python exercise.py
정답: solution.py
"""

import csv
from datetime import date
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, ValidationError


class OrderIn(BaseModel):
    order_id: str = Field(pattern=r"^HB-\d{4}$")
    order_date: date
    customer: str = Field(min_length=1)
    amount_cents: int = Field(ge=0)
    status: Literal["PAID", "SHIPPED", "DELIVERED", "CANCELLED"]


def validate_orders(path: Path) -> tuple[list[dict], list[dict]]:
    valid: list[dict] = []
    invalid: list[dict] = []
    # TODO: CSV 를 읽고 OrderIn.model_validate, 중복 검사, 사유 수집
    return valid, invalid


if __name__ == "__main__":
    try:
        valid, invalid = validate_orders(Path("data/orders.csv"))
        assert len(valid) == 5, f"정상 행은 5건이어야 합니다 (현재 {len(valid)})"
        assert len(invalid) == 6, f"격리 행은 6건이어야 합니다 (현재 {len(invalid)})"

        ids = [r["order_id"] for r in valid]
        assert ids == ["HB-6101", "HB-6102", "HB-6107", "HB-6108", "HB-6109"], ids
        assert valid[0]["order_date"] == "2026-04-01", valid[0]

        invalid_ids = {r["order_id"] for r in invalid}
        assert {"HB-6103", "HB-6104", "HB-6105", "HB-6106", "BAD-1"} <= invalid_ids, invalid_ids
        assert any("중복" in r["reason"] for r in invalid), invalid
        assert any("0" in r["reason"] for r in invalid if r["order_id"] == "HB-6103"), invalid

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
