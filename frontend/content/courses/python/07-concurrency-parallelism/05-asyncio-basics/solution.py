"""정답: gather 동시 실행과 첫 결과에서의 취소"""

from __future__ import annotations

import asyncio


async def fetch_all(ids: list[int], fetcher) -> list:
    return await asyncio.gather(*(fetcher(value) for value in ids))


async def fetch_settled(ids: list[int], fetcher) -> list:
    return await asyncio.gather(*(fetcher(value) for value in ids), return_exceptions=True)


async def first_result(ids: list[int], fetcher):
    if not ids:
        raise ValueError("ids 가 비어 있습니다")
    tasks = [asyncio.create_task(fetcher(value)) for value in ids]
    done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
    for task in pending:
        task.cancel()
    await asyncio.gather(*pending, return_exceptions=True)
    return next(iter(done)).result()


# ---- 자가 채점 ----------------------------------------------------------
async def main() -> None:
    active = 0
    max_active = 0

    async def fetcher(value: int) -> str:
        nonlocal active, max_active
        active += 1
        max_active = max(max_active, active)
        await asyncio.sleep(0.01)
        active -= 1
        return f"v{value}"

    results = await fetch_all([1, 2, 3], fetcher)
    assert results == ["v1", "v2", "v3"], f"결과 순서가 틀렸습니다: {results}"
    assert max_active == 3, f"gather 는 세 작업을 동시에 시작해야 합니다 (max={max_active})"

    assert await fetch_all([], fetcher) == []

    async def flaky(value: int) -> int:
        await asyncio.sleep(0)
        if value == 2:
            raise ValueError("bad 2")
        return value * 10

    settled = await fetch_settled([1, 2, 3], flaky)
    assert settled[0] == 10
    assert isinstance(settled[1], ValueError)
    assert settled[2] == 30

    cancelled: list[int] = []

    async def mixed(value: int) -> str:
        try:
            if value == 0:
                return "first"
            await asyncio.sleep(10)
            return f"late{value}"
        except asyncio.CancelledError:
            cancelled.append(value)
            raise

    result = await first_result([0, 1, 2], mixed)
    assert result == "first", f"첫 결과가 틀렸습니다: {result}"
    assert sorted(cancelled) == [1, 2], f"나머지 작업이 취소되지 않았습니다: {cancelled}"

    try:
        await first_result([], fetcher)
    except ValueError:
        pass
    else:
        raise AssertionError("빈 ids 는 ValueError 여야 합니다")


if __name__ == "__main__":
    try:
        asyncio.run(main())
        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
