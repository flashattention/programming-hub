"""예제 1: Arrow Table·RecordBatch·compute 연산을 확인합니다."""

from __future__ import annotations

import pyarrow as pa
import pyarrow.compute as pc

table = pa.table(
    {
        "order_id": ["HB-1", "HB-2", "HB-3", "HB-4"],
        "region": ["서울", "부산", "서울", "대구"],
        "amount": [1000, 2500, 800, 4000],
        "qty": [2, 1, 3, 1],
    }
)

print("schema:")
print(table.schema)
print("rows:", table.num_rows, "columns:", table.num_columns)
print("amount 버퍼 바이트:", table.column("amount").nbytes)

print("\n열 선택:")
print(table.select(["order_id", "amount"]).to_pylist())

print("\nRecordBatch:")
batch = table.to_batches()[0]
print(type(batch).__name__, batch.num_rows, batch.num_columns)

mask = pc.greater_equal(table["amount"], 2000)
print("\n2000 이상:")
print(table.filter(mask).to_pylist())

print("\n합계:", pc.sum(table["amount"]).as_py())

net = pc.multiply(table["amount"], table["qty"])
with_net = table.append_column("net", net)
print("\nnet 열 추가:")
print(with_net.select(["order_id", "net"]).to_pylist())

summary = with_net.group_by("region").aggregate([("net", "sum"), ("order_id", "count")]).sort_by("region")
print("\n지역별 집계:")
print(summary.to_pylist())
