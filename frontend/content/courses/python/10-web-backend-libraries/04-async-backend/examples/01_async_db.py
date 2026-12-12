"""예제 1: aiosqlite로 비동기 CRUD와 명시적 트랜잭션 익히기"""

import asyncio

import aiosqlite


async def main() -> None:
    async with aiosqlite.connect(":memory:") as db:
        await db.executescript(
            """
            CREATE TABLE orders (
                id INTEGER PRIMARY KEY,
                customer TEXT NOT NULL,
                amount_cents INTEGER NOT NULL
            );
            """
        )
        await db.executemany(
            "INSERT INTO orders (customer, amount_cents) VALUES (?, ?)",
            [("김하늘", 12000), ("이바다", 8000), ("김하늘", 5000)],
        )
        await db.commit()

        async with db.execute(
            "SELECT customer, SUM(amount_cents) FROM orders GROUP BY customer ORDER BY 2 DESC"
        ) as cursor:
            rows = await cursor.fetchall()
        print("고객별 합계:", rows)

        # 명시적 트랜잭션: 예외가 나면 rollback 한다.
        try:
            await db.execute("BEGIN")
            await db.execute(
                "INSERT INTO orders (customer, amount_cents) VALUES (?, ?)",
                ("박달", 3000),
            )
            raise RuntimeError("저장 실패를 가정합니다")
        except RuntimeError as exc:
            await db.rollback()
            print("롤백:", exc)

        async with db.execute("SELECT COUNT(*) FROM orders") as cursor:
            print("롤백 후 주문 수:", (await cursor.fetchone())[0])


if __name__ == "__main__":
    asyncio.run(main())
