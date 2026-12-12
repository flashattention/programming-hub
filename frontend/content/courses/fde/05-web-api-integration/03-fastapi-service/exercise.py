"""과제: FastAPI 주문 API 를 완성하세요.

`create_app()` 안에 다음 경로를 구현합니다.
- GET  /health                -> {"ok": True}
- GET  /orders/{order_id}     -> 200 OrderOut, 없으면 404
- POST /orders                -> 201 OrderOut, 중복이면 409
- GET  /orders?limit=&offset= -> list[OrderOut], limit 은 1~100

실행: python exercise.py
정답: solution.py
"""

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

    # TODO 1: GET /health
    # TODO 2: GET /orders/{order_id} (response_model=OrderOut, 404)
    # TODO 3: POST /orders (response_model=OrderOut, status_code=201, 409)
    # TODO 4: GET /orders (response_model=list[OrderOut], limit Query(ge=1, le=100), offset ge=0)

    return app


if __name__ == "__main__":
    try:
        client = TestClient(create_app())

        assert client.get("/health").json() == {"ok": True}, "GET /health 가 {'ok': True} 를 반환해야 합니다"

        got = client.get("/orders/HB-8001")
        assert got.status_code == 200 and got.json()["qty"] == 2, f"GET /orders/HB-8001: {got.status_code} {got.text}"
        assert client.get("/orders/HB-9999").status_code == 404, "없는 주문은 404 여야 합니다"

        payload = {"order_id": "HB-9002", "product_id": "P-200", "qty": 2}
        created = client.post("/orders", json=payload)
        assert created.status_code == 201, f"POST /orders: {created.status_code} {created.text}"
        assert created.json()["status"] == "PENDING", "새 주문의 상태는 PENDING 이어야 합니다"

        duplicate = client.post("/orders", json=payload)
        assert duplicate.status_code == 409, f"중복 주문은 409 여야 합니다 (현재 {duplicate.status_code})"

        invalid = client.post("/orders", json={"order_id": "HB-9003", "product_id": "P-200", "qty": 0})
        assert invalid.status_code == 422, "qty=0 은 422 검증 오류여야 합니다"

        listed = client.get("/orders?limit=1")
        assert listed.status_code == 200 and len(listed.json()) == 1, "limit=1 목록은 1건이어야 합니다"
        assert client.get("/orders?limit=0").status_code == 422, "limit=0 은 422 여야 합니다"

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
