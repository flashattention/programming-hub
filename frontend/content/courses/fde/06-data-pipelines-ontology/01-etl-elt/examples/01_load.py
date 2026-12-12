"""예제 1: 일별 CSV 를 스테이징 테이블에 업서트하는 ETL

- 랜딩 파일을 읽어 검증하고, order_id 기준으로 upsert
- 실행 기록을 pipeline_runs 에 남긴다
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
    rows = list(csv.DictReader(path.read_text(encoding="utf-8").splitlines()))
    now = datetime.now(timezone.utc).isoformat()
    loaded = 0
    for row in rows:
        amount = int(row["amount_cents"])
        if amount < 0 or row["status"] not in ALLOWED:
            print("격리:", row)
            continue
        con.execute(
            """
            INSERT INTO stg_orders (order_id, order_date, customer, amount_cents, status, source_file, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT (order_id) DO UPDATE SET
              order_date = excluded.order_date,
              customer = excluded.customer,
              amount_cents = excluded.amount_cents,
              status = excluded.status,
              source_file = excluded.source_file,
              updated_at = excluded.updated_at
            """,
            (row["order_id"], row["order_date"], row["customer"], amount, row["status"], path.name, now),
        )
        loaded += 1
    con.execute(
        """
        INSERT INTO pipeline_runs (file_name, loaded_at, rows_loaded) VALUES (?, ?, ?)
        ON CONFLICT (file_name) DO UPDATE SET loaded_at = excluded.loaded_at, rows_loaded = excluded.rows_loaded
        """,
        (path.name, now, loaded),
    )
    con.commit()
    return loaded


con = sqlite3.connect(":memory:")
init_db(con)
print("day1 loaded:", load_day(con, Path("data/orders_day1.csv")))
print("day2 loaded:", load_day(con, Path("data/orders_day2.csv")))

print("\norders:")
for row in con.execute("SELECT order_id, status, amount_cents FROM stg_orders ORDER BY order_id"):
    print(row)

print("\nsummary:", con.execute("SELECT COUNT(*), SUM(amount_cents) FROM stg_orders").fetchone())
print("runs:", con.execute("SELECT file_name, rows_loaded FROM pipeline_runs ORDER BY file_name").fetchall())
