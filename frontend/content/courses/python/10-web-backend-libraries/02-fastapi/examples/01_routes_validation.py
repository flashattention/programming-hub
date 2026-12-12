"""예제 1: 경로·쿼리·본문 검증과 응답 모델"""

from fastapi import FastAPI, HTTPException, Query
from fastapi.testclient import TestClient
from pydantic import BaseModel, ConfigDict, Field

app = FastAPI(title="Hanbit Orders")

ORDERS: dict[str, dict] = {}
SEQUENCE = {"next": 1}


class OrderIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    customer_id: str = Field(min_length=3, max_length=32)
    amount_cents: int = Field(gt=0, le=10_000_000)
    note: str | None = Field(default=None, max_length=200)


class OrderOut(BaseModel):
    id: str
    customer_id: str
    amount_cents: int
    status: str


@app.post("/orders", response_model=OrderOut, status_code=201)
def create_order(payload: OrderIn) -> dict:
    order_id = f"ORD-{SEQUENCE['next']:03d}"
    SEQUENCE["next"] += 1
    order = {
        "id": order_id,
        "customer_id": payload.customer_id,
        "amount_cents": payload.amount_cents,
        "status": "pending",
        "internal_note": payload.note or "",
    }
    ORDERS[order_id] = order
    return order


@app.get("/orders/{order_id}", response_model=OrderOut)
def get_order(order_id: str) -> dict:
    order = ORDERS.get(order_id)
    if order is None:
        raise HTTPException(status_code=404, detail="주문을 찾을 수 없습니다")
    return order


@app.get("/orders", response_model=list[OrderOut])
def list_orders(
    status: str | None = None,
    limit: int = Query(default=20, ge=1, le=100),
) -> list[dict]:
    rows = [o for o in ORDERS.values() if status is None or o["status"] == status]
    return rows[:limit]


def main() -> None:
    client = TestClient(app)

    created = client.post(
        "/orders",
        json={"customer_id": "C-001", "amount_cents": 12000, "note": "내부 메모"},
    )
    print("생성:", created.status_code, created.json())
    print("내부 메모 노출 여부:", "internal_note" in created.json())

    invalid = client.post("/orders", json={"customer_id": "C-001", "amount_cents": 0})
    print("금액 0 검증:", invalid.status_code, invalid.json()["detail"][0]["loc"])

    missing = client.get("/orders/ORD-999")
    print("없는 주문:", missing.status_code, missing.json())

    listed = client.get("/orders", params={"status": "pending", "limit": 10})
    print("목록 개수:", len(listed.json()))


if __name__ == "__main__":
    main()
