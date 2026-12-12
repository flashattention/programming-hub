"""예제 3: 503 재시도를 async 로 처리하기 (MockTransport)"""

import asyncio

import httpx

calls = 0


async def handler(request: httpx.Request) -> httpx.Response:
    global calls
    calls += 1
    if calls < 3:
        return httpx.Response(503, json={"error": "temporary"})
    return httpx.Response(200, json={"ok": True})


async def fetch(client: httpx.AsyncClient, url: str, attempts: int = 3) -> httpx.Response:
    res = None
    for attempt in range(attempts):
        res = await client.get(url)
        if res.status_code == 200:
            return res
        if res.status_code not in {429, 500, 502, 503, 504}:
            res.raise_for_status()
        await asyncio.sleep(0)
    assert res is not None
    return res


async def main() -> None:
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler), timeout=2) as client:
        res = await fetch(client, "https://api.example/orders")
        print("status:", res.status_code, "body:", res.json(), "attempts:", calls)


asyncio.run(main())
