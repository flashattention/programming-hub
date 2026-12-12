"""정답: cache-aside와 재시도 작업 큐"""

from __future__ import annotations

import asyncio
import json

from fakeredis import aioredis


async def cache_get_or_load(redis, key: str, loader, ttl: int = 60):
    cache_key = f"cache:{key}"
    cached = await redis.get(cache_key)
    if cached is not None:
        return json.loads(cached)
    value = await loader()
    await redis.set(cache_key, json.dumps(value, ensure_ascii=False), ex=ttl)
    return value


async def invalidate(redis, key: str) -> None:
    await redis.delete(f"cache:{key}")


async def run_jobs(jobs: list[dict], handler, *, max_attempts: int = 3, workers: int = 2):
    queue: asyncio.Queue[dict | None] = asyncio.Queue()
    results: dict[str, str] = {}
    dead: list[tuple[str, str]] = []

    for job in jobs:
        queue.put_nowait(job)
    for _ in range(workers):
        queue.put_nowait(None)

    async def worker() -> None:
        while True:
            job = await queue.get()
            try:
                if job is None:
                    return
                for attempt in range(1, max_attempts + 1):
                    try:
                        results[job["id"]] = await handler(job)
                        break
                    except Exception as exc:
                        if attempt == max_attempts:
                            dead.append((job["id"], str(exc)))
                        else:
                            await asyncio.sleep(0)
            finally:
                queue.task_done()

    tasks = [asyncio.create_task(worker()) for _ in range(workers)]
    await queue.join()
    await asyncio.gather(*tasks)
    return results, sorted(dead)


async def main() -> None:
    redis = aioredis.FakeRedis(decode_responses=True)
    calls = {"n": 0}

    async def loader() -> dict:
        calls["n"] += 1
        return {"id": "P-100", "version": calls["n"]}

    first = await cache_get_or_load(redis, "product:P-100", loader, ttl=60)
    second = await cache_get_or_load(redis, "product:P-100", loader, ttl=60)
    assert first == second == {"id": "P-100", "version": 1}, (first, second)
    assert calls["n"] == 1, f"두 번째 조회는 캐시 hit 이어야 합니다. loader 호출: {calls['n']}"
    ttl = await redis.ttl("cache:product:P-100")
    assert 0 < ttl <= 60, f"TTL 이 설정되어야 합니다: {ttl}"

    await invalidate(redis, "product:P-100")
    third = await cache_get_or_load(redis, "product:P-100", loader, ttl=60)
    assert third["version"] == 2, f"무효화 후 원본을 다시 읽어야 합니다: {third}"
    assert calls["n"] == 2, f"loader 호출 횟수가 다릅니다: {calls['n']}"

    attempts: dict[str, int] = {}

    async def handler(job: dict) -> str:
        job_id = job["id"]
        attempts[job_id] = attempts.get(job_id, 0) + 1
        await asyncio.sleep(0)
        if job_id == "j1" and attempts[job_id] == 1:
            raise ConnectionError("일시 오류")
        if job_id == "j3":
            raise ValueError("영구 오류")
        if job_id == "j4" and attempts[job_id] < 3:
            raise TimeoutError("느린 응답")
        return f"ok:{job_id}"

    jobs = [
        {"id": "j1"},
        {"id": "j2"},
        {"id": "j3"},
        {"id": "j4"},
    ]
    results, dead = await run_jobs(jobs, handler, max_attempts=3, workers=2)
    assert results == {"j1": "ok:j1", "j2": "ok:j2", "j4": "ok:j4"}, results
    assert dead == [("j3", "영구 오류")], dead
    assert attempts == {"j1": 2, "j2": 1, "j3": 3, "j4": 3}, attempts

    await redis.aclose()
    print("✅ 모든 테스트 통과!")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as exc:
        print(f"❌ 아직 통과하지 못했습니다: {exc}")
        raise SystemExit(1)
