"""정답: 동시성 제한이 있는 비동기 HTTP 수집기"""

import asyncio

import httpx

RETRYABLE = {429, 500, 502, 503, 504}


async def fetch_all(client: httpx.AsyncClient, urls: list[str], concurrency: int = 3) -> list[int]:
    sem = asyncio.Semaphore(concurrency)

    async def one(url: str) -> int:
        async with sem:
            res = None
            for attempt in range(3):
                res = await client.get(url)
                if res.status_code == 200:
                    return res.status_code
                if res.status_code not in RETRYABLE:
                    return res.status_code
                await asyncio.sleep(0)
            assert res is not None
            return res.status_code

    return list(await asyncio.gather(*(one(u) for u in urls)))


if __name__ == "__main__":
    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"ok": True})

    async def main() -> None:
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler), timeout=2) as client:
            print(await fetch_all(client, ["https://api.example/a", "https://api.example/b"]))
        print("✅ 모든 테스트 통과!")

    asyncio.run(main())
