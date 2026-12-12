"""예제 2: fakeredis로 cache-aside와 TTL·무효화 익히기"""

import asyncio
import json

from fakeredis import aioredis

PRODUCTS = {"P-100": {"id": "P-100", "name": "무선 키보드", "price_cents": 39000}}
CALLS = {"loader": 0}


async def load_product(product_id: str) -> dict:
    CALLS["loader"] += 1
    await asyncio.sleep(0)
    return PRODUCTS[product_id]


async def get_product(redis, product_id: str) -> dict:
    key = f"v1:product:{product_id}"
    cached = await redis.get(key)
    if cached is not None:
        print("cache hit:", key)
        return json.loads(cached)

    print("cache miss:", key)
    value = await load_product(product_id)
    await redis.set(key, json.dumps(value, ensure_ascii=False), ex=120)
    return value


async def invalidate(redis, product_id: str) -> None:
    await redis.delete(f"v1:product:{product_id}")


async def main() -> None:
    redis = aioredis.FakeRedis(decode_responses=True)

    first = await get_product(redis, "P-100")
    second = await get_product(redis, "P-100")
    print("값 동일:", first == second, "loader 호출:", CALLS["loader"])
    print("TTL(초):", await redis.ttl("v1:product:P-100"))

    # 원본이 바뀌면 커밋 후 캐시를 지운다.
    PRODUCTS["P-100"]["price_cents"] = 35000
    await invalidate(redis, "P-100")
    third = await get_product(redis, "P-100")
    print("무효화 후 가격:", third["price_cents"], "loader 호출:", CALLS["loader"])

    await redis.aclose()


if __name__ == "__main__":
    asyncio.run(main())
