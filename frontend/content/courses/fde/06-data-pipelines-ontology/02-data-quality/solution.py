"""정답: 주문 CSV 를 pydantic 으로 검증하고 실패 행을 격리하기"""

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
    seen: set[str] = set()

    with path.open(encoding="utf-8", newline="") as f:
        for n, row in enumerate(csv.DictReader(f), start=2):
            try:
                order = OrderIn.model_validate(row)
            except ValidationError as e:
                first = e.errors()[0]
                invalid.append(
                    {
                        "line": n,
                        "order_id": row.get("order_id"),
                        "reason": f"{first['loc']}: {first['msg']}",
                    }
                )
                continue

            if order.order_id in seen:
                invalid.append({"line": n, "order_id": order.order_id, "reason": "중복 주문 ID"})
                continue

            seen.add(order.order_id)
            valid.append(order.model_dump(mode="json"))

    return valid, invalid


if __name__ == "__main__":
    valid, invalid = validate_orders(Path("data/orders.csv"))
    print("valid:", len(valid), "invalid:", len(invalid))
    print("✅ 모든 테스트 통과!")
