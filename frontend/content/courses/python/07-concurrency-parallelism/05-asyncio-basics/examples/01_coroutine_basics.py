"""예제 1: 순차 await 와 gather 의 차이, Task 스케줄링"""

import asyncio
import time


async def fetch(order_id: int) -> str:
    await asyncio.sleep(0.03)
    return f"order-{order_id}"


async def sequential() -> list[str]:
    return [await fetch(i) for i in range(3)]


async def concurrent() -> list[str]:
    return await asyncio.gather(*(fetch(i) for i in range(3)))


async def main() -> None:
    start = time.perf_counter()
    seq = await sequential()
    print(f"순차 결과: {seq}, {time.perf_counter() - start:.2f}초")

    start = time.perf_counter()
    con = await concurrent()
    print(f"동시 결과: {con}, {time.perf_counter() - start:.2f}초")

    task = asyncio.create_task(fetch(99), name="fetch-99")
    print("생성 직후 done:", task.done())
    print("Task 이름:", task.get_name())
    print("Task 결과:", await task)
    assert task.done()

    assert seq == con
    assert [item for item in con] == ["order-0", "order-1", "order-2"]


if __name__ == "__main__":
    asyncio.run(main())
    print("순차 실행과 동시 실행의 결과가 같습니다.")
