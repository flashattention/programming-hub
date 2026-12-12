"""예제 1: MockTransport로 수집하고 pydantic으로 검증"""

import asyncio

import httpx
from pydantic import BaseModel, Field, ValidationError


class OrderIn(BaseModel):
    id: str = Field(min_length=1)
    amount: int = Field(ge=0)
    currency: str = Field(min_length=3, max_length=3)


class Order(BaseModel):
    id: str
    amount: int
    currency: str


def handler(request: httpx.Request) -> httpx.Response:
    page = int(request.url.params["page"])
    items = [
        {"id": f"HB-{page}-1", "amount": 1000 * page, "currency": "KRW"},
        {"id": f"HB-{page}-2", "amount": -1, "currency": "KRW"},
    ]
    return httpx.Response(200, json={"items": items})


async def fetch_page(client: httpx.AsyncClient, page: int) -> list[dict]:
    response = await client.get(f"/orders?page={page}")
    response.raise_for_status()
    return response.json()["items"]


async def collect(pages: int = 3) -> list[dict]:
    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport, base_url="https://api.example") as client:
        results = await asyncio.gather(*(fetch_page(client, p) for p in range(1, pages + 1)))
    return [item for page in results for item in page]


def validate_all(rows: list[dict]) -> tuple[list[Order], list[dict]]:
    valid: list[Order] = []
    invalid: list[dict] = []
    for row in rows:
        try:
            valid.append(Order(**OrderIn(**row).model_dump()))
        except ValidationError as e:
            invalid.append({"raw": row, "errors": e.errors()})
    return valid, invalid


rows = asyncio.run(collect())
valid, invalid = validate_all(rows)
print("collected:", len(rows))
print("valid:", [o.id for o in valid])
print("invalid:", [item["raw"]["id"] for item in invalid])
