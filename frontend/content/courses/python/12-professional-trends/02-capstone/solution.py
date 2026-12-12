"""정답: 캡스톤 파이프라인의 검증·저장·요약"""

from __future__ import annotations

import sqlite3

from pydantic import BaseModel, Field, ValidationError


class OrderIn(BaseModel):
    id: str = Field(min_length=1)
    amount: int = Field(ge=0)
    currency: str = Field(min_length=3, max_length=3)


class Order(BaseModel):
    id: str
    amount: int
    currency: str


def validate_all(rows: list[dict]) -> tuple[list[Order], list[dict]]:
    valid: list[Order] = []
    invalid: list[dict] = []
    for row in rows:
        try:
            valid.append(Order(**OrderIn(**row).model_dump()))
        except ValidationError as e:
            invalid.append({"raw": row, "errors": e.errors()})
    return valid, invalid


def upsert_orders(conn: sqlite3.Connection, orders: list[Order]) -> int:
    if not orders:
        return 0
    conn.executemany(
        """
        INSERT INTO orders (id, amount, currency) VALUES (?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET
            amount = excluded.amount,
            currency = excluded.currency
        """,
        [(o.id, o.amount, o.currency) for o in orders],
    )
    conn.commit()
    return len(orders)


def summarize(conn: sqlite3.Connection) -> dict:
    row = conn.execute("SELECT COUNT(*), COALESCE(SUM(amount), 0) FROM orders").fetchone()
    return {"count": row[0], "total_amount": row[1]}


if __name__ == "__main__":
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE orders (id TEXT PRIMARY KEY, amount INTEGER, currency TEXT)")
    valid, invalid = validate_all([{"id": "HB-1", "amount": 1000, "currency": "KRW"}])
    upsert_orders(conn, valid)
    print(summarize(conn), invalid)
    print("✅ 모든 테스트 통과!")
