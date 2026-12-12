"""정답: TaskGroup 기반 동시성 제한, 타임아웃, 비동기 컨텍스트 매니저"""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager


async def bounded_map(fn, items, limit: int = 4) -> list:
    if limit < 1:
        raise ValueError("limit 은 1 이상이어야 합니다")
    results: list = [None] * len(items)
    semaphore = asyncio.Semaphore(limit)

    async def run(index: int, item) -> None:
        async with semaphore:
            results[index] = await fn(item)

    async with asyncio.TaskGroup() as tg:
        for index, item in enumerate(items):
            tg.create_task(run(index, item))
    return results


async def with_timeout(coro, seconds: float):
    async with asyncio.timeout(seconds):
        return await coro


@asynccontextmanager
async def tracked(log: list[str], name: str):
    log.append(f"{name}:enter")
    try:
        yield name
    finally:
        log.append(f"{name}:exit")


# ---- 자가 채점 ----------------------------------------------------------
async def main() -> None:
    active = 0
    max_active = 0

    async def square(value: int) -> int:
        nonlocal active, max_active
        active += 1
        max_active = max(max_active, active)
        await asyncio.sleep(0.01)
        active -= 1
        return value * value

    result = await bounded_map(square, list(range(6)), limit=2)
    assert result == [0, 1, 4, 9, 16, 25], f"결과 순서가 틀렸습니다: {result}"
    assert max_active <= 2, f"동시 실행 수가 limit 을 넘었습니다: {max_active}"

    assert await bounded_map(square, [], limit=2) == []

    try:
        await bounded_map(square, [1], limit=0)
    except ValueError:
        pass
    else:
        raise AssertionError("limit < 1 은 ValueError 여야 합니다")

    async def boom(value: int) -> int:
        await asyncio.sleep(0)
        raise ValueError(f"실패:{value}")

    try:
        await bounded_map(boom, [1, 2, 3], limit=2)
    except* ValueError as group:
        assert len(group.exceptions) >= 1
    else:
        raise AssertionError("작업 예외는 ExceptionGroup 으로 전파되어야 합니다")

    async def ok() -> str:
        await asyncio.sleep(0)
        return "ok"

    assert await with_timeout(ok(), 1.0) == "ok"

    try:
        await with_timeout(asyncio.sleep(0.2), 0.02)
    except TimeoutError:
        pass
    else:
        raise AssertionError("시간이 지나면 TimeoutError 여야 합니다")

    log: list[str] = []
    async with tracked(log, "outer") as name:
        assert name == "outer"
        async with tracked(log, "inner"):
            assert log == ["outer:enter", "inner:enter"], log

    assert log == ["outer:enter", "inner:enter", "inner:exit", "outer:exit"], log

    log2: list[str] = []
    try:
        async with tracked(log2, "fail"):
            raise RuntimeError("본문 실패")
    except RuntimeError:
        pass
    assert log2 == ["fail:enter", "fail:exit"], "예외가 나도 종료 기록이 남아야 합니다"


if __name__ == "__main__":
    try:
        asyncio.run(main())
        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
