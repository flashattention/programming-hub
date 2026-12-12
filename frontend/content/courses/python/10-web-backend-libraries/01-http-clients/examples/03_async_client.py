"""예제 3: AsyncClient와 세마포어로 동시 호출 제한하기"""

import asyncio

import httpx


def handler(request: httpx.Request) -> httpx.Response:
    order_id = request.url.path.rsplit("/", 1)[-1]
    return httpx.Response(200, json={"id": order_id, "amount": int(order_id[-1]) * 1000})


async def fetch_order(client: httpx.AsyncClient, order_id: str, semaphore: asyncio.Semaphore) -> dict:
    async with semaphore:
        response = await client.get(f"/orders/{order_id}")
        response.raise_for_status()
        return response.json()


async def main() -> None:
    semaphore = asyncio.Semaphore(2)
    order_ids = [f"ORD-{i}" for i in range(1, 6)]
    transport = httpx.MockTransport(handler)

    async with httpx.AsyncClient(transport=transport, base_url="https://api.example", timeout=5.0) as client:
        results = await asyncio.gather(*(fetch_order(client, oid, semaphore) for oid in order_ids))

    print("응답 개수:", len(results))
    print("첫 응답:", results[0])
    print("마지막 응답:", results[-1])
    print("입력 순서 보존:", [r["id"] for r in results] == order_ids)


if __name__ == "__main__":
    asyncio.run(main())
