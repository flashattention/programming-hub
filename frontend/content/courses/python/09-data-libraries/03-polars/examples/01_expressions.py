"""예제 1: Polars 표현식으로 파생 열·조건·그룹 집계·조인을 수행합니다."""

from __future__ import annotations

import polars as pl

orders = pl.DataFrame(
    {
        "order_id": ["HB-1", "HB-2", "HB-3", "HB-4"],
        "customer_id": ["C-1", "C-1", "C-2", "C-9"],
        "region": ["서울", "부산", "서울", "대구"],
        "qty": [2, 1, 3, 0],
        "unit_price": [1000, 2500, 800, 1500],
        "discount": [0.1, 0.0, 0.5, 0.0],
    }
)
print("schema:")
print(orders.schema)

net = pl.col("qty") * pl.col("unit_price") * (1 - pl.col("discount"))
enriched = orders.with_columns(net=net).filter(pl.col("net") > 0)
print("\nnet > 0:")
print(enriched.select("order_id", "region", "net").sort("net", descending=True))

tiered = enriched.with_columns(
    tier=pl.when(pl.col("net") >= 2500)
    .then(pl.lit("high"))
    .when(pl.col("net") >= 1500)
    .then(pl.lit("mid"))
    .otherwise(pl.lit("low"))
)
print("\n등급:")
print(tiered.select("order_id", "net", "tier"))

summary = (
    enriched.group_by("region")
    .agg(
        revenue=pl.col("net").sum(),
        order_count=pl.len(),
        avg_qty=pl.col("qty").mean(),
    )
    .sort("region")
)
print("\n지역별 요약:")
print(summary)

with_share = enriched.with_columns(
    region_total=pl.col("net").sum().over("region"),
).with_columns(share=pl.col("net") / pl.col("region_total"))
print("\n지역 내 비중:")
print(with_share.select("order_id", "region", "net", "share"))

customers = pl.DataFrame({"customer_id": ["C-1", "C-2"], "segment": ["VIP", "일반"]})
joined = orders.join(customers, on="customer_id", how="left").with_columns(
    pl.col("segment").fill_null("unknown")
)
print("\nleft join:")
print(joined.select("order_id", "customer_id", "segment"))
