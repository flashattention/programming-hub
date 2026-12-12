"""예제 1: pydantic 으로 CSV 행을 검증하고 실패 사유를 모으기"""

import csv
from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, ValidationError


class OrderIn(BaseModel):
    order_id: str = Field(pattern=r"^HB-\d{4}$")
    order_date: date
    customer: str = Field(min_length=1)
    amount_cents: int = Field(ge=0)
    status: Literal["PAID", "SHIPPED", "DELIVERED", "CANCELLED"]


valid: list[dict] = []
invalid: list[dict] = []
seen: set[str] = set()

with open("data/orders.csv", encoding="utf-8", newline="") as f:
    for n, row in enumerate(csv.DictReader(f), start=2):
        try:
            order = OrderIn.model_validate(row)
        except ValidationError as e:
            invalid.append({"line": n, "order_id": row.get("order_id"), "reason": e.errors()[0]["msg"]})
            continue
        if order.order_id in seen:
            invalid.append({"line": n, "order_id": order.order_id, "reason": "중복 주문 ID"})
            continue
        seen.add(order.order_id)
        valid.append(order.model_dump())

print("valid:", len(valid))
print("invalid:", len(invalid))
for item in invalid:
    print(" -", item)
