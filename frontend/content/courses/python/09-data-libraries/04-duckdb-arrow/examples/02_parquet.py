"""예제 2: Parquet 왕복·열 선택·필터·메타데이터를 확인합니다."""

from __future__ import annotations

import tempfile
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

table = pa.table(
    {
        "order_id": [f"HB-{i}" for i in range(1, 7)],
        "region": ["서울", "부산", "서울", "대구", "부산", "서울"],
        "amount": [1000, 2500, 800, 4000, 1500, 3200],
    }
)

with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "orders.parquet"
    pq.write_table(table, path, compression="zstd", row_group_size=2)

    meta = pq.ParquetFile(path).metadata
    print("file size:", path.stat().st_size, "bytes")
    print("rows:", meta.num_rows, "row groups:", meta.num_row_groups)
    print("created_by:", meta.created_by)
    print("schema:", pq.read_schema(path))

    only_columns = pq.read_table(path, columns=["region", "amount"])
    print("\n열 선택:")
    print(only_columns.to_pylist())

    filtered = pq.read_table(path, filters=[("amount", ">=", 2500)])
    print("\namount >= 2500:")
    print(filtered.to_pylist())

    combined = pq.read_table(
        path,
        columns=["region", "amount"],
        filters=[("region", "==", "서울")],
    )
    print("\n서울만:")
    print(combined.to_pylist())
