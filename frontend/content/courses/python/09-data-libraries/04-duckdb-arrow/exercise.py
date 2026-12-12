"""과제: PyArrow로 테이블을 만들고 필터·집계·Parquet 왕복을 수행하세요.

구현할 함수
1) build_table(rows) -> pa.Table
   - 스키마: order_id string, region string, amount int64, qty int64
   - rows는 위 키를 가진 dict 리스트
2) high_value(table, minimum) -> pa.Table
   - amount >= minimum 인 행만 반환
   - pyarrow.compute 사용, 입력 table은 수정하지 않음
3) revenue_by_region(table) -> pa.Table
   - net = amount * qty 열을 추가
   - region별 net 합계
   - region 오름차순 정렬
   - 결과 열: region, net_sum
4) write_and_read(table, path) -> pa.Table
   - path에 Parquet(zstd 압축)으로 쓰고 다시 읽어 반환
   - 읽은 테이블의 스키마와 행이 원본과 같아야 함

실행: python exercise.py
정답: solution.py
"""

from __future__ import annotations

from pathlib import Path

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq


def build_table(rows: list[dict]) -> pa.Table:
    # TODO
    return pa.table({})


def high_value(table: pa.Table, minimum: int) -> pa.Table:
    # TODO
    return table


def revenue_by_region(table: pa.Table) -> pa.Table:
    # TODO
    return pa.table({})


def write_and_read(table: pa.Table, path: Path) -> pa.Table:
    # TODO
    return pa.table({})


# ---- 자가 채점 (exercise.py와 solution.py가 동일해야 합니다)
if __name__ == "__main__":
    import tempfile

    try:
        rows = [
            {"order_id": "HB-1", "region": "서울", "amount": 1000, "qty": 2},
            {"order_id": "HB-2", "region": "부산", "amount": 2500, "qty": 1},
            {"order_id": "HB-3", "region": "서울", "amount": 800, "qty": 3},
            {"order_id": "HB-4", "region": "대구", "amount": 4000, "qty": 1},
        ]
        table = build_table(rows)
        assert table.num_rows == 4, "행 수를 확인하세요"
        assert table.schema.field("amount").type == pa.int64(), "amount는 int64여야 합니다"
        assert table.schema.field("region").type == pa.string(), "region은 string이어야 합니다"

        high = high_value(table, 2500)
        assert high.num_rows == 2, "amount >= 2500인 행은 2개입니다"
        assert high.column("order_id").to_pylist() == ["HB-2", "HB-4"], "필터 결과를 확인하세요"
        assert table.num_rows == 4, "입력 테이블을 수정하면 안 됩니다"

        revenue = revenue_by_region(table)
        assert revenue.column_names == ["region", "net_sum"], "결과 열 이름을 확인하세요"
        assert revenue.to_pylist() == [
            {"region": "대구", "net_sum": 4000},
            {"region": "부산", "net_sum": 2500},
            {"region": "서울", "net_sum": 4400},
        ], "지역별 net 합계를 확인하세요"

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "orders.parquet"
            restored = write_and_read(table, path)
            assert path.exists(), "Parquet 파일이 생성되어야 합니다"
            assert restored.num_rows == table.num_rows, "왕복 후 행 수가 같아야 합니다"
            assert restored.schema.equals(table.schema), "왕복 후 스키마가 같아야 합니다"
            compression = pq.ParquetFile(path).metadata.row_group(0).column(0).compression
            assert compression == "ZSTD", "zstd 압축을 사용해야 합니다"

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
