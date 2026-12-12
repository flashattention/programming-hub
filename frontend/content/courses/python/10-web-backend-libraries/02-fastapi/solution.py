"""정답: 작은 주문 API"""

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

    def get(self, order_id: str) -> dict:
        order = self.rows.get(order_id)
        if order is None:
            raise HTTPException(status_code=404, detail="주문을 찾을 수 없습니다")
        return order

    def list(self, status: str | None, limit: int) -> list[dict]:
        rows = [o for o in self.rows.values() if status is None or o["status"] == status]
        return rows[:limit]


def require_api_key(x_api_key: str | None = Header(default=None)) -> str:
    if x_api_key != "dev-secret":
        raise HTTPException(status_code=401, detail="API 키가 필요합니다")
    return x_api_key


def build_app(repo: OrderRepo | None = None) -> FastAPI:
    app = FastAPI(title="Hanbit Orders")
    store = repo or OrderRepo()

    def get_repo() -> OrderRepo:
        return store

    @app.post(
        "/orders",
        response_model=OrderOut,
        status_code=201,
        dependencies=[Depends(require_api_key)],
    )
    def create_order(payload: OrderIn, repository: OrderRepo = Depends(get_repo)) -> dict:
        return repository.create(payload)

    @app.get(
        "/orders/{order_id}",
        response_model=OrderOut,
        dependencies=[Depends(require_api_key)],
    )
    def get_order(order_id: str, repository: OrderRepo = Depends(get_repo)) -> dict:
        return repository.get(order_id)

    @app.get(
        "/orders",
        response_model=list[OrderOut],
        dependencies=[Depends(require_api_key)],
    )
    def list_orders(
        status: str | None = None,
        limit: int = Query(default=20, ge=1, le=100),
        repository: OrderRepo = Depends(get_repo),
    ) -> list[dict]:
        return repository.list(status, limit)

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
