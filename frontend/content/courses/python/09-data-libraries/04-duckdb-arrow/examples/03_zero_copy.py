"""예제 3: Arrow와 pandas·Polars 사이의 교환을 확인합니다."""

from __future__ import annotations

import pandas as pd
import polars as pl
import pyarrow as pa

table = pa.table(
    {
        "order_id": ["HB-1", "HB-2", "HB-3"],
        "region": ["서울", "부산", "서울"],
        "amount": [1000, 2500, 800],
        "ordered_at": pd.to_datetime(["2026-12-01", "2026-12-01", "2026-12-02"]),
    }
)
print("Arrow schema:")
print(table.schema)
print("Arrow nbytes:", table.nbytes)

pdf = table.to_pandas()
print("\npandas dtypes:")
print(pdf.dtypes)
print(pdf)

pldf = pl.from_arrow(table)
print("\nPolars schema:")
print(pldf.schema)

back = pa.Table.from_pandas(pdf, preserve_index=False)
print("\npandas -> Arrow:")
print(back.schema)
print("행 수 동일:", back.num_rows == table.num_rows)

print("\npandas 인덱스를 보존하면:")
with_index = pa.Table.from_pandas(pdf, preserve_index=True)
print(with_index.schema.names)

print("\nPolars -> Arrow -> pylist:")
print(pldf.to_arrow().select(["order_id", "amount"]).to_pylist())
