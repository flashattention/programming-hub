"""예제 1: Core로 파라미터 바인딩, 집계, 트랜잭션 롤백 익히기"""

from sqlalchemy import create_engine, text
from sqlalchemy.pool import StaticPool

engine = create_engine(
    "sqlite+pysqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

DDL = """
CREATE TABLE orders (
    id TEXT PRIMARY KEY,
    customer_name TEXT NOT NULL,
    amount_cents INTEGER NOT NULL,
    status TEXT NOT NULL
)
"""


def main() -> None:
    with engine.begin() as conn:
        conn.execute(text(DDL))
        conn.execute(
            text(
                "INSERT INTO orders (id, customer_name, amount_cents, status) "
                "VALUES (:id, :customer_name, :amount_cents, :status)"
            ),
            [
                {"id": "ORD-1", "customer_name": "김하늘", "amount_cents": 12000, "status": "paid"},
                {"id": "ORD-2", "customer_name": "이바다", "amount_cents": 8000, "status": "paid"},
                {"id": "ORD-3", "customer_name": "김하늘", "amount_cents": 5000, "status": "pending"},
            ],
        )

    with engine.connect() as conn:
        rows = conn.execute(
            text(
                "SELECT customer_name, SUM(amount_cents) AS total "
                "FROM orders GROUP BY customer_name ORDER BY total DESC"
            )
        ).all()
        print("고객별 합계:", [(r.customer_name, r.total) for r in rows])

    # 예외가 나면 engine.begin() 블록 전체가 롤백된다.
    try:
        with engine.begin() as conn:
            conn.execute(
                text("INSERT INTO orders VALUES (:id, :name, :amount, :status)"),
                {"id": "ORD-4", "name": "박달", "amount": 3000, "status": "paid"},
            )
            raise RuntimeError("저장 실패를 가정합니다")
    except RuntimeError as exc:
        print("롤백 발생:", exc)

    with engine.connect() as conn:
        count = conn.execute(text("SELECT COUNT(*) FROM orders")).scalar_one()
        print("롤백 후 주문 수:", count)


if __name__ == "__main__":
    main()
