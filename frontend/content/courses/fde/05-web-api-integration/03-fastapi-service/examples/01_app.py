"""예제 1: 작은 주문 API 와 TestClient

- 경로 파라미터, 본문 모델, response_model, 201/404/409
- TestClient 로 실제 HTTP 처럼 호출한다.
"""

from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field


class OrderIn(BaseModel):
    order_id: str = Field(min_length=3, max_length=20)
    product_id: str
    qty: int = Field(gt=0, le=1000)


class OrderOut(OrderIn):
    status: str


def create_app() -> FastAPI:
    app = FastAPI(title="한빛물류 주문 API")
    orders: dict[str, dict] = {
        "HB-8001": {"order_id": "HB-8001", "product_id": "P-100", "qty": 2, "status": "PAID"}
    }

    @app.get("/health")
    def health():
        return {"ok": True}

    @app.get("/orders/{order_id}", response_model=OrderOut)
    def get_order(order_id: str):
        if order_id not in orders:
            raise HTTPException(status_code=404, detail="order not found")
        return orders[order_id]

    @app.post("/orders", response_model=OrderOut, status_code=201)
    def create_order(body: OrderIn):
        if body.order_id in orders:
            raise HTTPException(status_code=409, detail="order already exists")
        record = {**body.model_dump(), "status": "PENDING"}
        orders[body.order_id] = record
        return record

    @app.get("/orders", response_model=list[OrderOut])
    def list_orders(limit: int = 20, offset: int = 0):
        if not (1 <= limit <= 100) or offset < 0:
            raise HTTPException(status_code=422, detail="invalid pagination")
        return list(orders.values())[offset : offset + limit]

    return app


if __name__ == "__main__":
    client = TestClient(create_app())

    print("health:", client.get("/health").json())
    print("get:", client.get("/orders/HB-8001").status_code, client.get("/orders/HB-8001").json())
    print("missing:", client.get("/orders/HB-9999").status_code, client.get("/orders/HB-9999").json())

    created = client.post("/orders", json={"order_id": "HB-9002", "product_id": "P-200", "qty": 2})
    print("create:", created.status_code, created.json())

    duplicate = client.post("/orders", json={"order_id": "HB-9002", "product_id": "P-200", "qty": 2})
    print("duplicate:", duplicate.status_code, duplicate.json())

    invalid = client.post("/orders", json={"order_id": "HB-9003", "product_id": "P-200", "qty": 0})
    print("invalid:", invalid.status_code, invalid.json())
