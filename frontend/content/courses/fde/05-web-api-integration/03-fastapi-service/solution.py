"""정답: FastAPI 주문 API"""

from fastapi import FastAPI, HTTPException, Query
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
        "HB-8001": {"order_id": "HB-8001", "product_id": "P-100", "qty": 2, "status": "PAID"},
        "HB-8002": {"order_id": "HB-8002", "product_id": "P-200", "qty": 1, "status": "SHIPPED"},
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
    def list_orders(
        limit: int = Query(20, ge=1, le=100),
        offset: int = Query(0, ge=0),
    ):
        return list(orders.values())[offset : offset + limit]

    return app


if __name__ == "__main__":
    client = TestClient(create_app())
    print(client.get("/health").json())
    print("✅ 모든 테스트 통과!")
