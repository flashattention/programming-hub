"""과제: 캡스톤 파이프라인의 검증·저장·요약을 완성하세요.

1) OrderIn/Order pydantic 모델
   - OrderIn: id(str, min_length=1), amount(int, ge=0), currency(3자)
   - Order: 같은 필드
2) validate_all(rows) -> (valid: list[Order], invalid: list[dict])
   - OrderIn으로 검증 후 Order로 변환
   - 실패는 {"raw": row, "errors": e.errors()}
3) upsert_orders(conn, orders) -> int
   - orders 테이블(id PK, amount, currency)에 upsert
   - 저장 건수 반환
4) summarize(conn) -> dict
   - {"count": 행 수, "total_amount": 합계}

실행: python exercise.py
정답: solution.py
"""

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
    # TODO
    return [], []


def upsert_orders(conn: sqlite3.Connection, orders: list[Order]) -> int:
    # TODO
    return 0


def summarize(conn: sqlite3.Connection) -> dict:
    # TODO
    return {"count": 0, "total_amount": 0}


if __name__ == "__main__":
    try:
        rows = [
            {"id": "HB-1", "amount": 1000, "currency": "KRW"},
            {"id": "HB-2", "amount": 2500, "currency": "KRW"},
            {"id": "", "amount": 1000, "currency": "KRW"},
            {"id": "HB-3", "amount": -1, "currency": "KRW"},
            {"id": "HB-4", "amount": 1000, "currency": "WON"},
        ]
        valid, invalid = validate_all(rows)
        assert [o.id for o in valid] == ["HB-1", "HB-2"], valid
        assert len(invalid) == 3, invalid
        assert all("errors" in item and "raw" in item for item in invalid)

        conn = sqlite3.connect(":memory:")
        conn.executescript(
            """
            CREATE TABLE orders (
                id TEXT PRIMARY KEY,
                amount INTEGER NOT NULL,
                currency TEXT NOT NULL
            );
            """
        )
        assert upsert_orders(conn, valid) == 2
        assert summarize(conn) == {"count": 2, "total_amount": 3500}, summarize(conn)

        assert upsert_orders(conn, [Order(id="HB-1", amount=1200, currency="KRW")]) == 1
        assert summarize(conn) == {"count": 2, "total_amount": 3700}, summarize(conn)

        assert upsert_orders(conn, []) == 0
        assert summarize(conn)["count"] == 2
        conn.close()

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
