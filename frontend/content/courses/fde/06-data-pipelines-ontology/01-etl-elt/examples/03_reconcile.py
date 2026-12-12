"""예제 3: 파일 건수와 적재 건수 대사(reconciliation)

- 파일의 데이터 행 수와 pipeline_runs.rows_loaded 를 비교한다.
- 실제 테이블 건수와 파일 건수가 다르면 중복·격리·누락을 조사한다.
"""

import csv
import sqlite3
from pathlib import Path


def rows_in_file(path: Path) -> int:
    return len(list(csv.DictReader(path.read_text(encoding="utf-8").splitlines())))


def rows_in_db(con: sqlite3.Connection, file_name: str) -> int:
    return con.execute("SELECT rows_loaded FROM pipeline_runs WHERE file_name = ?", (file_name,)).fetchone()[0]


con = sqlite3.connect(":memory:")
con.executescript(
    """
    CREATE TABLE pipeline_runs (file_name TEXT PRIMARY KEY, rows_loaded INTEGER NOT NULL);
    CREATE TABLE stg_orders (order_id TEXT PRIMARY KEY, amount_cents INTEGER NOT NULL);
    """
)
con.executemany(
    "INSERT INTO pipeline_runs VALUES (?, ?)",
    [("orders_day1.csv", 3), ("orders_day2.csv", 3)],
)
con.executemany(
    "INSERT INTO stg_orders VALUES (?, ?)",
    [("HB-6001", 42000), ("HB-6002", 17000), ("HB-6003", 0), ("HB-6004", 89000), ("HB-6005", 32000)],
)
con.commit()

for name in ["orders_day1.csv", "orders_day2.csv"]:
    expected = rows_in_file(Path("data") / name)
    loaded = rows_in_db(con, name)
    print(f"{name}: file={expected} loaded={loaded} match={expected == loaded}")

print("orders in db:", con.execute("SELECT COUNT(*) FROM stg_orders").fetchone()[0])
print("amount sum:", con.execute("SELECT SUM(amount_cents) FROM stg_orders").fetchone()[0])
