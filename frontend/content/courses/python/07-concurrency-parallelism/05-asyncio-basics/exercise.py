"""과제: gather 로 동시에 실행하고, 첫 결과에서 나머지를 취소하세요.

구현할 것
1) fetch_all(ids, fetcher) -> list
   - fetcher(id) 코루틴들을 asyncio.gather 로 동시에 실행합니다.
   - 결과는 ids 순서를 유지합니다.
   - 빈 ids 는 빈 리스트
2) fetch_settled(ids, fetcher) -> list
   - 하나가 실패해도 전체를 중단하지 않고, 예외 객체를 결과에 섞습니다.
   - asyncio.gather(..., return_exceptions=True) 를 사용합니다.
3) first_result(ids, fetcher)
   - create_task 로 모두 스케줄하고, asyncio.wait(FIRST_COMPLETED) 로
     가장 먼저 끝난 작업의 결과를 반환합니다.
   - 남은 작업은 cancel() 하고, gather 로 회수해 취소가 완료되게 합니다.
   - 빈 ids 는 ValueError

실행: python exercise.py
정답: solution.py
"""

from __future__ import annotations

import asyncio


async def fetch_all(ids: list[int], fetcher) -> list:
    # TODO
    return []


async def fetch_settled(ids: list[int], fetcher) -> list:
    # TODO
    return []


async def first_result(ids: list[int], fetcher):
    # TODO
    raise NotImplementedError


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
