"""예제 1: DataFrame 생성·선택·할당·Copy-on-Write를 확인합니다."""

from __future__ import annotations

import pandas as pd

orders = pd.DataFrame(
    {
        "order_id": ["HB-1", "HB-2", "HB-3", "HB-4"],
        "region": ["서울", "부산", "서울", "대구"],
        "qty": [2, 1, 3, 1],
        "unit_price": [1000, 2500, 800, 1500],
        "ordered_at": pd.to_datetime(["2026-12-01", "2026-12-01", "2026-12-02", "2026-12-03"]),
    }
)

print("shape:", orders.shape)
print("dtypes:")
print(orders.dtypes)
print("\ninfo:")
orders.info()
print("\n앞 3행:")
print(orders.head(3))

print("\nloc (라벨):")
print(orders.loc[0, "region"])
print(orders.loc[orders["qty"] >= 2, ["order_id", "qty"]])

print("\niloc (위치):")
print(orders.iloc[0:2, 0:2])

print("\nquery:")
print(orders.query("region == '서울' and qty > 1"))

orders.loc[orders["qty"] >= 3, "flag"] = "bulk"
print("\n.loc 할당 후 flag:")
print(orders[["order_id", "qty", "flag"]])

subset = orders[orders["region"] == "서울"].copy()
subset["qty"] = subset["qty"] * 10
print("\n복사본 수정 후 원본 qty:", orders["qty"].tolist())
print("복사본 qty:", subset["qty"].tolist())

print("\nassign으로 새 열:")
with_net = orders.assign(net=orders["qty"] * orders["unit_price"])
print(with_net[["order_id", "net"]])
