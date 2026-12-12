"""예제 2: asyncio.timeout, 취소 정리, shield"""

import asyncio


async def slow() -> str:
    await asyncio.sleep(5)
    return "done"


async def cleanup_worker(closed: list[str]) -> None:
    try:
        await asyncio.sleep(10)
    except asyncio.CancelledError:
        closed.append("cancelled")
        raise
    finally:
        closed.append("finally")


async def main() -> None:
    try:
        async with asyncio.timeout(0.05):
            await slow()
    except TimeoutError:
        print("타임아웃 발생")

    closed: list[str] = []
    task = asyncio.create_task(cleanup_worker(closed))
    await asyncio.sleep(0.01)
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        print("취소 전파 확인")
    print("정리 순서:", closed)
    assert closed == ["cancelled", "finally"]

    shielded = asyncio.create_task(slow())
    try:
        async with asyncio.timeout(0.05):
            await asyncio.shield(shielded)
    except TimeoutError:
        print("shield 바깥만 타임아웃")
    assert not shielded.done(), "shield 는 안쪽 작업을 취소하지 않습니다"
    shielded.cancel()
    try:
        await shielded
    except asyncio.CancelledError:
        pass


if __name__ == "__main__":
    asyncio.run(main())
    print("타임아웃과 취소 정리가 정상 동작했습니다.")
