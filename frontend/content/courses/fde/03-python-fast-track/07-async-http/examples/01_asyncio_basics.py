"""예제 1: asyncio.gather 로 대기를 겹치기 (네트워크 없이)"""

import asyncio
import time


async def work(name: str, delay: float) -> str:
    await asyncio.sleep(delay)
    return name


async def main() -> None:
    start = time.perf_counter()
    results = await asyncio.gather(
        work("a", 0.1),
        work("b", 0.1),
        work("c", 0.1),
    )
    elapsed = time.perf_counter() - start
    print("results:", results)
    print(f"elapsed: {elapsed:.2f}s (순차라면 약 0.30s)")


asyncio.run(main())
