"""예제 3: 같은 집계를 pandas와 Polars로 각각 수행하고 비교합니다."""

from __future__ import annotations

import pandas as pd
import polars as pl

RECORDS = [
    {"order_id": "HB-1", "region": "서울", "qty": 2, "unit_price": 1000, "discount": 0.1},
    {"order_id": "HB-2", "region": "부산", "qty": 1, "unit_price": 2500, "discount": 0.0},
    {"order_id": "HB-3", "region": "서울", "qty": 3, "unit_price": 800, "discount": 0.5},
    {"order_id": "HB-4", "region": "대구", "qty": 0, "unit_price": 1500, "discount": 0.0},
]

pdf = pd.DataFrame(RECORDS)
pandas_result = (
    pdf.assign(net=pdf["qty"] * pdf["unit_price"] * (1 - pdf["discount"]))
    .query("qty > 0")
    .groupby("region", as_index=False)
    .agg(revenue=("net", "sum"), orders=("order_id", "count"))
    .sort_values("region")
    .reset_index(drop=True)
)
print("pandas:")
print(pandas_result)

pldf = pl.DataFrame(RECORDS)
polars_result = (
    pldf.with_columns(net=pl.col("qty") * pl.col("unit_price") * (1 - pl.col("discount")))
    .filter(pl.col("qty") > 0)
    .group_by("region")
    .agg(revenue=pl.col("net").sum(), orders=pl.len())
    .sort("region")
)
print("\nPolars:")
print(polars_result)

pandas_rows = pandas_result.sort_values("region").to_dict("records")
polars_rows = polars_result.sort("region").to_dicts()
print("\n동일한가:", pandas_rows == polars_rows)
print("행:", pandas_rows)

back_to_pandas = polars_result.to_pandas()
print("\nPolars -> pandas:")
print(back_to_pandas.dtypes)
print(back_to_pandas)
