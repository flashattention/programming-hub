"""예제 2: LazyFrame의 쿼리 계획과 최적화를 확인합니다."""

from __future__ import annotations

import polars as pl

lf = pl.LazyFrame(
    {
        "order_id": ["HB-1", "HB-2", "HB-3", "HB-4"],
        "region": ["서울", "부산", "서울", "대구"],
        "qty": [2, 1, 3, 0],
        "unit_price": [1000, 2500, 800, 1500],
        "discount": [0.1, 0.0, 0.5, 0.0],
    }
)

query = (
    lf.filter(pl.col("qty") > 0)
    .select("order_id", "region", "qty", "unit_price", "discount")
    .with_columns(net=pl.col("qty") * pl.col("unit_price") * (1 - pl.col("discount")))
    .group_by("region")
    .agg(revenue=pl.col("net").sum(), orders=pl.len())
    .sort("revenue", descending=True)
)

print("LazyFrame은 collect 전까지 계산하지 않습니다.")
print("schema:", query.collect_schema())
print("\n최적화된 계획:")
print(query.explain())

result = query.collect()
print("\n결과:")
print(result)
print("shape:", result.shape)

print("\n중간 collect는 최적화를 끊습니다. 최종 결과만 한 번 수집합니다.")
print("limit 계획:")
print(query.limit(1).explain())
