"""예제 1: TaskGroup 성공/실패와 형제 작업 취소"""

import asyncio


async def fetch(order_id: int) -> str:
    await asyncio.sleep(0.01)
    return f"order-{order_id}"


async def fail() -> None:
    await asyncio.sleep(0.01)
    raise ValueError("주문 조회 실패")


async def slow(cancelled: list[str]) -> None:
    try:
        await asyncio.sleep(10)
    except asyncio.CancelledError:
        cancelled.append("slow")
        raise


async def success_demo() -> None:
    results: dict[int, str] = {}

    async def run(order_id: int) -> None:
        results[order_id] = await fetch(order_id)

    async with asyncio.TaskGroup() as tg:
        for order_id in range(3):
            tg.create_task(run(order_id))

    print("성공 결과:", [results[i] for i in range(3)])
    assert [results[i] for i in range(3)] == ["order-0", "order-1", "order-2"]


async def failure_demo() -> None:
    cancelled: list[str] = []
    try:
        async with asyncio.TaskGroup() as tg:
            tg.create_task(fail())
            tg.create_task(slow(cancelled))
    except* ValueError as group:
        print("ValueError 수:", len(group.exceptions))
        print("취소된 형제:", cancelled)

    assert cancelled == ["slow"], "실패한 작업의 형제는 취소되어야 합니다"


async def main() -> None:
    await success_demo()
    await failure_demo()


if __name__ == "__main__":
    asyncio.run(main())
    print("TaskGroup 이 형제 작업을 정리했습니다.")
