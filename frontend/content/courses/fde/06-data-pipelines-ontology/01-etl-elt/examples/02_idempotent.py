"""예제 2: 같은 파일을 다시 처리해도 결과가 같은지(멱등성) 확인하기"""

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


def summary(con: sqlite3.Connection) -> tuple[int, int]:
    return con.execute("SELECT COUNT(*), COALESCE(SUM(amount_cents), 0) FROM stg_orders").fetchone()


con = sqlite3.connect(":memory:")
init_db(con)
load_day(con, Path("data/orders_day1.csv"))
load_day(con, Path("data/orders_day2.csv"))
first = summary(con)
print("after day1+day2:", first)

load_day(con, Path("data/orders_day1.csv"))
second = summary(con)
print("after rerun day1:", second)
print("idempotent:", first == second)
