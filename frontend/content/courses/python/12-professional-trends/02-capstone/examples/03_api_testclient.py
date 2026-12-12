"""예제 3: FastAPI + TestClient 조회 API"""

import sqlite3
import tempfile
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.testclient import TestClient

app = FastAPI()
DB_PATH = Path(tempfile.mkdtemp()) / "orders.db"


def init_db() -> None:
    with sqlite3.connect(DB_PATH) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS orders (
                id TEXT PRIMARY KEY,
                amount INTEGER NOT NULL,
                currency TEXT NOT NULL
            );
            """
        )
        conn.executemany(
            "INSERT OR REPLACE INTO orders (id, amount, currency) VALUES (?, ?, ?)",
            [("HB-1", 1000, "KRW"), ("HB-2", 2500, "KRW")],
        )
        conn.commit()


def query(sql: str, params: tuple = ()) -> list[dict]:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        return [dict(row) for row in conn.execute(sql, params).fetchall()]
    finally:
        conn.close()


@app.get("/orders")
def list_orders(limit: int = Query(20, ge=1, le=100), offset: int = 0):
    return query(
        "SELECT id, amount, currency FROM orders ORDER BY id LIMIT ? OFFSET ?",
        (limit, offset),
    )


@app.get("/orders/{order_id}")
def get_order(order_id: str):
    rows = query("SELECT id, amount, currency FROM orders WHERE id = ?", (order_id,))
    if not rows:
        raise HTTPException(status_code=404, detail="order_not_found")
    return rows[0]


init_db()
client = TestClient(app)
print("list:", client.get("/orders").json())
print("limit:", client.get("/orders?limit=1").json())
print("missing:", client.get("/orders/HB-999").status_code)
print("invalid limit:", client.get("/orders?limit=0").status_code)
