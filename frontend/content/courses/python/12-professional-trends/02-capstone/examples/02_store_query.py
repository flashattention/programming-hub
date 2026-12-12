"""예제 2: SQLite 멱등 저장과 조회"""

import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS orders (
    id TEXT PRIMARY KEY,
    amount INTEGER NOT NULL,
    currency TEXT NOT NULL
);
"""


def save(conn: sqlite3.Connection, orders: list[dict]) -> int:
    rows = [(o["id"], o["amount"], o["currency"]) for o in orders]
    conn.executemany(
        """
        INSERT INTO orders (id, amount, currency) VALUES (?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET
            amount = excluded.amount,
            currency = excluded.currency
        """,
        rows,
    )
    conn.commit()
    return len(rows)


conn = sqlite3.connect(":memory:")
conn.row_factory = sqlite3.Row
conn.executescript(SCHEMA)

print("first save:", save(conn, [
    {"id": "HB-1", "amount": 1000, "currency": "KRW"},
    {"id": "HB-2", "amount": 2500, "currency": "KRW"},
]))
print("second save (upsert):", save(conn, [
    {"id": "HB-1", "amount": 1200, "currency": "KRW"},
]))

rows = conn.execute("SELECT id, amount, currency FROM orders ORDER BY id").fetchall()
print("rows:", [dict(row) for row in rows])
print("count:", conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0])
conn.close()
