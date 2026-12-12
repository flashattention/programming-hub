"""예제 2: groupby 집계, transform 비중, merge 검증을 확인합니다."""

from __future__ import annotations

import pandas as pd

orders = pd.DataFrame(
    {
        "order_id": ["HB-1", "HB-2", "HB-3", "HB-4"],
        "customer_id": ["C-1", "C-1", "C-2", "C-3"],
        "region": ["서울", "부산", "서울", "대구"],
        "qty": [2, 1, 3, 1],
        "unit_price": [1000, 2500, 800, 1500],
        "ordered_at": pd.to_datetime(["2026-12-01", "2026-12-01", "2026-12-02", "2026-12-03"]),
    }
)
orders["net"] = orders["qty"] * orders["unit_price"]

summary = (
    orders.groupby("region", as_index=False)
    .agg(
        order_count=("order_id", "count"),
        revenue=("net", "sum"),
        avg_qty=("qty", "mean"),
    )
    .sort_values("revenue", ascending=False)
)
print("지역별 요약:")
print(summary)

orders["region_total"] = orders.groupby("region")["net"].transform("sum")
orders["share"] = orders["net"] / orders["region_total"]
print("\n지역 내 비중:")
print(orders[["order_id", "region", "net", "share"]])

pivot = orders.pivot_table(
    index="region",
    columns=orders["ordered_at"].dt.date,
    values="qty",
    aggfunc="sum",
    fill_value=0,
)
print("\npivot_table:")
print(pivot)

customers = pd.DataFrame(
    {
        "customer_id": ["C-1", "C-2", "C-3"],
        "segment": ["VIP", "일반", "휴면"],
    }
)
merged = orders.merge(customers, on="customer_id", how="left", validate="many_to_one", indicator=True)
print("\nmerge 결과:")
print(merged[["order_id", "customer_id", "segment", "_merge"]])
print("행 수:", len(orders), "->", len(merged))

duplicated = pd.concat([customers, customers.iloc[[0]]], ignore_index=True)
try:
    orders.merge(duplicated, on="customer_id", how="left", validate="many_to_one")
except pd.errors.MergeError as exc:
    print("\n중복 키 검증 실패:", str(exc).splitlines()[0])
