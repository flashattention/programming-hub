"""예제 3: Semaphore 로 동시성 제한, Queue 로 생산자-소비자"""

import asyncio


async def main() -> None:
    limit = asyncio.Semaphore(2)
    active = 0
    max_active = 0

    async def call(call_id: int) -> str:
        nonlocal active, max_active
        async with limit:
            active += 1
            max_active = max(max_active, active)
            await asyncio.sleep(0.01)
            active -= 1
            return f"ok:{call_id}"

    async with asyncio.TaskGroup() as tg:
        tasks = [tg.create_task(call(i)) for i in range(8)]

    print("결과 수:", len(tasks))
    print("최대 동시 실행:", max_active)
    assert max_active <= 2, f"Semaphore(2) 를 넘었습니다: {max_active}"
    assert [t.result() for t in tasks] == [f"ok:{i}" for i in range(8)]

    queue: asyncio.Queue[int | None] = asyncio.Queue(maxsize=2)
    consumed: list[int] = []

    async def produce() -> None:
        for value in range(5):
            await queue.put(value)
        for _ in range(2):          # 소비자 수만큼 종료 신호를 보냅니다.
            await queue.put(None)

    async def consume(name: str) -> None:
        while True:
            item = await queue.get()
            if item is None:
                return
            consumed.append(item)
            await asyncio.sleep(0)

    async with asyncio.TaskGroup() as tg:
        tg.create_task(produce())
        tg.create_task(consume("c1"))
        tg.create_task(consume("c2"))

    print("소비 결과:", sorted(consumed))
    assert sorted(consumed) == [0, 1, 2, 3, 4]


if __name__ == "__main__":
    asyncio.run(main())
    print("Semaphore 와 Queue 가 상한을 지켰습니다.")
