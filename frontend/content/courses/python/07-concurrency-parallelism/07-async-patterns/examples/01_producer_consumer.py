"""예제 1: maxsize 큐로 백프레셔가 있는 생산자-소비자"""

import asyncio


async def producer(queue: asyncio.Queue, count: int) -> None:
    for order_id in range(count):
        await queue.put(order_id)        # 가득 차면 대기합니다.
    for _ in range(3):
        await queue.put(None)


async def consumer(queue: asyncio.Queue, seen: list[int], name: str) -> None:
    while True:
        item = await queue.get()
        try:
            if item is None:
                print(f"{name} 종료")
                return
            seen.append(item)
            await asyncio.sleep(0)       # 처리 시간
        finally:
            queue.task_done()


async def main() -> None:
    queue: asyncio.Queue[int | None] = asyncio.Queue(maxsize=3)
    seen: list[int] = []

    async with asyncio.TaskGroup() as tg:
        tg.create_task(producer(queue, 10))
        for index in range(3):
            tg.create_task(consumer(queue, seen, f"c{index}"))

    print("소비 결과:", sorted(seen))
    print("큐 크기:", queue.qsize())
    assert sorted(seen) == list(range(10))
    assert queue.qsize() == 0


if __name__ == "__main__":
    asyncio.run(main())
    print("백프레셔 파이프라인이 정상 종료되었습니다.")
