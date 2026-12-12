"""과제: 작은 주문 API를 FastAPI로 완성하세요.

`build_app()` 이 다음 계약을 만족하는 FastAPI 앱을 반환해야 합니다.

- POST /orders
    * 헤더 X-API-Key 가 "dev-secret" 이 아니면 401
    * 본문은 customer_id(3자 이상), amount_cents(1 이상) 를 검증하고 위반 시 422
    * 성공 시 201, id 는 ORD-001 형식, status 는 "pending"
    * 응답에는 id, customer_id, amount_cents, status 만 포함
- GET /orders/{order_id}
    * 없으면 404, 있으면 200
- GET /orders?status=pending&limit=1
    * status 로 필터링하고 limit 개까지만 반환
- 저장소는 앱 인스턴스마다 독립적이어야 합니다.

실행: python exercise.py
정답: solution.py
"""

from __future__ import annotations

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.testclient import TestClient
from pydantic import BaseModel, ConfigDict, Field


class OrderIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    customer_id: str = Field(min_length=3, max_length=32)
    amount_cents: int = Field(gt=0)


class OrderOut(BaseModel):
    id: str
    customer_id: str
    amount_cents: int
    status: str


class OrderRepo:
    def __init__(self) -> None:
        self.rows: dict[str, dict] = {}
        self.next_number = 1

    def create(self, payload: OrderIn) -> dict:
        order_id = f"ORD-{self.next_number:03d}"
        self.next_number += 1
        order = {
            "id": order_id,
            "customer_id": payload.customer_id,
            "amount_cents": payload.amount_cents,
            "status": "pending",
        }
        self.rows[order_id] = order
        return order


def require_api_key(x_api_key: str | None = Header(default=None)) -> str:
    if x_api_key != "dev-secret":
        raise HTTPException(status_code=401, detail="API 키가 필요합니다")
    return x_api_key


def build_app(repo: OrderRepo | None = None) -> FastAPI:
    app = FastAPI(title="Hanbit Orders")
    store = repo or OrderRepo()

    # TODO: POST /orders, GET /orders/{order_id}, GET /orders 를 등록하세요.
    #       인증은 Depends(require_api_key) 로 연결하고,
    #       응답은 response_model=OrderOut / list[OrderOut] 로 제한하세요.

    return app


if __name__ == "__main__":
    try:
        app = build_app()
        with TestClient(app) as client:
            unauthorized = client.post(
                "/orders", json={"customer_id": "C-001", "amount_cents": 1000}
            )
            assert unauthorized.status_code == 401, (
                f"API 키가 없으면 401 이어야 합니다: {unauthorized.status_code}"
            )

            invalid = client.post(
                "/orders",
                json={"customer_id": "C-001", "amount_cents": 0},
                headers={"X-API-Key": "dev-secret"},
            )
            assert invalid.status_code == 422, (
                f"금액 0은 422여야 합니다: {invalid.status_code}"
            )

            first = client.post(
                "/orders",
                json={"customer_id": "C-001", "amount_cents": 12000},
                headers={"X-API-Key": "dev-secret"},
            )
            assert first.status_code == 201, f"생성은 201이어야 합니다: {first.status_code}"
            body = first.json()
            assert body["id"] == "ORD-001", f"첫 주문 ID가 다릅니다: {body}"
            assert body["status"] == "pending", f"초기 상태가 다릅니다: {body}"
            assert set(body) == {"id", "customer_id", "amount_cents", "status"}, (
                f"응답 필드가 계약과 다릅니다: {sorted(body)}"
            )

            second = client.post(
                "/orders",
                json={"customer_id": "C-002", "amount_cents": 5000},
                headers={"X-API-Key": "dev-secret"},
            )
            assert second.status_code == 201
            assert second.json()["id"] == "ORD-002", "두 번째 주문 ID가 다릅니다"

            fetched = client.get("/orders/ORD-001", headers={"X-API-Key": "dev-secret"})
            assert fetched.status_code == 200 and fetched.json()["amount_cents"] == 12000

            missing = client.get("/orders/ORD-999", headers={"X-API-Key": "dev-secret"})
            assert missing.status_code == 404, f"없는 주문은 404여야 합니다: {missing.status_code}"

            listed = client.get(
                "/orders",
                params={"status": "pending", "limit": 1},
                headers={"X-API-Key": "dev-secret"},
            )
            assert listed.status_code == 200
            assert len(listed.json()) == 1, f"limit=1 이어야 합니다: {listed.json()}"

        print("✅ 모든 테스트 통과!")
    except Exception as exc:
        print(f"❌ 아직 통과하지 못했습니다: {exc}")
        raise SystemExit(1)
