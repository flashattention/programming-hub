"""예제 3: asyncio.Queue 워커, 재시도, 데드 레터"""

import asyncio

ATTEMPTS: dict[str, int] = {}


async def handle(job: dict) -> str:
    job_id = job["id"]
    ATTEMPTS[job_id] = ATTEMPTS.get(job_id, 0) + 1
    await asyncio.sleep(0)

    if job_id == "job-1" and ATTEMPTS[job_id] == 1:
        raise ConnectionError("일시적인 연결 오류")
    if job_id == "job-3":
        raise ValueError("재시도해도 실패하는 잘못된 작업")
    return f"processed:{job['payload']}"


async def run_jobs(jobs: list[dict], *, max_attempts: int = 3, workers: int = 2):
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
                        results[job["id"]] = await handle(job)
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
    jobs = [
        {"id": "job-1", "payload": "이메일"},
        {"id": "job-2", "payload": "리포트"},
        {"id": "job-3", "payload": "잘못된 요청"},
    ]
    results, dead = await run_jobs(jobs, max_attempts=2, workers=2)
    print("성공:", dict(sorted(results.items())))
    print("데드 레터:", dead)
    print("시도 횟수:", dict(sorted(ATTEMPTS.items())))


if __name__ == "__main__":
    asyncio.run(main())
