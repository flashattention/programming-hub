"""과제: cache-aside와 재시도 작업 큐를 완성하세요.

1) cache_get_or_load(redis, key, loader, ttl=60)
   - 캐시 키는 f"cache:{key}" 입니다.
   - 값이 있으면 json.loads 로 복원해 반환합니다.
   - 없으면 await loader() 로 원본을 읽고, JSON 문자열로 ttl 초 동안 저장한 뒤 반환합니다.
   - loader 가 예외를 내면 캐시에 아무것도 저장하지 않습니다.

2) invalidate(redis, key)
   - f"cache:{key}" 를 삭제합니다.

3) run_jobs(jobs, handler, *, max_attempts=3, workers=2)
   - asyncio.Queue 와 워커로 작업을 처리합니다.
   - handler(job) 이 예외를 내면 max_attempts 회까지 재시도합니다.
   - 성공한 작업은 {job_id: 결과}, 최종 실패는 [(job_id, 마지막 오류 메시지)] 로 반환합니다.
   - 데드 레터 목록은 job_id 오름차순으로 정렬합니다.

실행: python exercise.py
정답: solution.py
"""

from __future__ import annotations

import asyncio
import json

from fakeredis import aioredis


async def cache_get_or_load(redis, key: str, loader, ttl: int = 60):
    # TODO: 캐시 조회 → miss 시 loader 호출 → JSON 저장을 구현하세요.
    return await loader()


async def invalidate(redis, key: str) -> None:
    # TODO: 캐시 키를 삭제하세요.
    return None


async def run_jobs(jobs: list[dict], handler, *, max_attempts: int = 3, workers: int = 2):
    # TODO: asyncio.Queue, 재시도, 데드 레터를 구현하세요.
    results: dict[str, str] = {}
    dead: list[tuple[str, str]] = []
    for job in jobs:
        try:
            results[job["id"]] = await handler(job)
        except Exception as exc:
            dead.append((job["id"], str(exc)))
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
