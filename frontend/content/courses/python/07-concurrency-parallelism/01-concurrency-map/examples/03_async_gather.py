"""예제 3: asyncio.gather 로 대량의 I/O 대기를 한 번에 겹칩니다.

스레드보다 가볍게 많은 요청을 동시에 보내는 모습을 확인합니다.
"""

import asyncio
import time


async def fetch_customer(customer_id: int) -> dict[str, object]:
    """고객 조회 API 대기를 흉내 냅니다."""
    await asyncio.sleep(0.02)
    return {"id": customer_id, "tier": "gold" if customer_id % 2 == 0 else "basic"}


async def main() -> None:
    customer_ids = list(range(1, 21))

    start = time.perf_counter()
    customers = await asyncio.gather(*(fetch_customer(cid) for cid in customer_ids))
    elapsed = time.perf_counter() - start

    print(f"{len(customers)}건 조회: {elapsed:.2f}초")
    print("첫 3건:", customers[:3])
    print("마지막 3건:", customers[-3:])

    # gather 는 입력 순서를 유지합니다.
    assert [c["id"] for c in customers] == customer_ids
    assert sum(1 for c in customers if c["tier"] == "gold") == 10
    print("순서와 건수가 정확합니다.")


if __name__ == "__main__":
    asyncio.run(main())
