"""예제 2: 검증된 주문을 변환하고 중복 제거·지역 집계를 수행합니다."""

from __future__ import annotations

from datetime import date

import pandas as pd
from pydantic import BaseModel, Field


class Order(BaseModel):
    order_id: str = Field(pattern=r"^HB-\d+$")
    region: str
    qty: int = Field(gt=0)
    unit_price: int = Field(ge=0)
    discount: float = Field(ge=0, le=0.5)
    ordered_at: date


orders = [
    Order(order_id="HB-1", region="서울", qty=2, unit_price=1000, discount=0.1, ordered_at=date(2026, 12, 1)),
    Order(order_id="HB-2", region="부산", qty=1, unit_price=2500, discount=0.0, ordered_at=date(2026, 12, 1)),
    Order(order_id="HB-1", region="서울", qty=3, unit_price=1000, discount=0.1, ordered_at=date(2026, 12, 2)),
    Order(order_id="HB-3", region="서울,강남", qty=1, unit_price=800, discount=0.5, ordered_at=date(2026, 12, 3)),
]

df = pd.DataFrame([order.model_dump(mode="json") for order in orders])
df["ordered_at"] = pd.to_datetime(df["ordered_at"])
df["net"] = df["qty"] * df["unit_price"] * (1 - df["discount"])

print("변환 전:")
print(df[["order_id", "region", "qty", "net"]])

deduped = df.drop_duplicates(subset="order_id", keep="last").sort_values("order_id").reset_index(drop=True)
print("\n중복 제거 후:")
print(deduped[["order_id", "region", "net", "ordered_at"]])

summary = (
    deduped.groupby("region", as_index=False)
    .agg(revenue=("net", "sum"), orders=("order_id", "count"))
    .sort_values("region")
)
print("\n지역별 리포트:")
print(summary)
print("총 매출:", round(float(deduped["net"].sum()), 2))
