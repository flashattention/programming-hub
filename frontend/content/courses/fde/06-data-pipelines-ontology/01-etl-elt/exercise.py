"""과제: 일별 CSV 를 스테이징에 업서트하는 ETL 을 완성하세요.

- `load_day(con, path)` : CSV 를 읽어 검증하고 stg_orders 에 upsert, 실행 기록 저장, 적재 건수 반환
- `summary(con)`       : (주문 수, 금액 합계) 반환
- 같은 파일을 다시 처리해도 결과가 같아야 합니다.

실행: python exercise.py
정답: solution.py
"""

import csv
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

ALLOWED = {"PAID", "SHIPPED", "DELIVERED", "CANCELLED"}


def init_db(con: sqlite3.Connection) -> None:
    con.executescript(
        """
        CREATE TABLE IF NOT EXISTS stg_orders (
          order_id TEXT PRIMARY KEY,
          order_date TEXT NOT NULL,
          customer TEXT NOT NULL,
          amount_cents INTEGER NOT NULL,
          status TEXT NOT NULL,
          source_file TEXT NOT NULL,
          updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS pipeline_runs (
          file_name TEXT PRIMARY KEY,
          loaded_at TEXT NOT NULL,
          rows_loaded INTEGER NOT NULL
        );
        """
    )


def load_day(con: sqlite3.Connection, path: Path) -> int:
    # TODO 1: CSV 를 읽고, amount/status 를 검증하고, order_id 기준으로 upsert 하세요.
    # TODO 2: pipeline_runs 에 file_name, loaded_at, rows_loaded 를 upsert 하세요.
    # TODO 3: commit 후 적재 건수를 반환하세요.
    return 0


def summary(con: sqlite3.Connection) -> tuple[int, int]:
    # TODO 4: COUNT(*) 와 COALESCE(SUM(amount_cents), 0)
    return (0, 0)


if __name__ == "__main__":
    try:
        con = sqlite3.connect(":memory:")
        init_db(con)

        n1 = load_day(con, Path("data/orders_day1.csv"))
        assert n1 == 3, f"day1 적재 건수는 3이어야 합니다 (현재 {n1})"
        n2 = load_day(con, Path("data/orders_day2.csv"))
        assert n2 == 3, f"day2 적재 건수는 3이어야 합니다 (현재 {n2})"

        count, total = summary(con)
        assert count == 5, f"주문 수는 5여야 합니다 (현재 {count})"
        assert total == 180000, f"금액 합계는 180000이어야 합니다 (현재 {total})"

        status = con.execute("SELECT status FROM stg_orders WHERE order_id = 'HB-6002'").fetchone()[0]
        assert status == "DELIVERED", f"HB-6002 는 day2 값으로 갱신되어야 합니다 (현재 {status})"

        runs = con.execute("SELECT COUNT(*) FROM pipeline_runs").fetchone()[0]
        assert runs == 2, f"실행 기록은 2건이어야 합니다 (현재 {runs})"

        load_day(con, Path("data/orders_day1.csv"))
        assert summary(con) == (5, 180000), "같은 파일을 다시 처리해도 결과가 같아야 합니다"

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
