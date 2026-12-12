"""과제: 동시성 제한이 있는 비동기 HTTP 수집기를 완성하세요.

`async def fetch_all(client, urls, concurrency=3)`
- Semaphore 로 동시에 최대 concurrency 개 요청
- 429·500·502·503·504 는 최대 3회 재시도
- 성공/최종 상태 코드를 urls 순서대로 반환

실행: python exercise.py
정답: solution.py
"""

import asyncio

import httpx

RETRYABLE = {429, 500, 502, 503, 504}


async def fetch_all(client: httpx.AsyncClient, urls: list[str], concurrency: int = 3) -> list[int]:
    # TODO: Semaphore + gather + 재시도
    return []


if __name__ == "__main__":
    try:
        async def main() -> None:
            active = 0
            max_active = 0
            retry_calls = 0

            async def handler(request: httpx.Request) -> httpx.Response:
                nonlocal active, max_active, retry_calls
                active += 1
                max_active = max(max_active, active)
                try:
                    await asyncio.sleep(0.01)
                    if request.url.path == "/retry":
                        retry_calls += 1
                        if retry_calls == 1:
                            return httpx.Response(503, json={"error": "temporary"})
                    return httpx.Response(200, json={"ok": True})
                finally:
                    active -= 1

            urls = [f"https://api.example/orders/{i}" for i in range(5)] + ["https://api.example/retry"]
            async with httpx.AsyncClient(transport=httpx.MockTransport(handler), timeout=2) as client:
                statuses = await fetch_all(client, urls, concurrency=3)
            assert statuses == [200] * 6, statuses
            assert max_active <= 3, f"동시성이 {max_active}까지 올라갔습니다"
            assert retry_calls == 2, f"retry 호출이 {retry_calls}번입니다"
            print("✅ 모든 테스트 통과!")

        asyncio.run(main())
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
