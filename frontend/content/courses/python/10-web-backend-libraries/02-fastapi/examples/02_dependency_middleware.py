"""예제 2: 의존성 주입, 미들웨어, 도메인 오류 처리"""

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient

app = FastAPI(title="Dependency demo")


class DomainError(Exception):
    code = "domain_error"
    status_code = 400


class OrderNotFound(DomainError):
    code = "order_not_found"
    status_code = 404


class FakeRepo:
    def __init__(self) -> None:
        self.rows = {"ORD-1": {"id": "ORD-1", "status": "pending"}}

    def get(self, order_id: str) -> dict:
        if order_id not in self.rows:
            raise OrderNotFound(f"주문 {order_id} 이(가) 없습니다")
        return self.rows[order_id]


def get_repo() -> FakeRepo:
    return FakeRepo()


def require_api_key(x_api_key: str | None = Header(default=None)) -> str:
    if x_api_key != "dev-secret":
        raise HTTPException(status_code=401, detail="API 키가 필요합니다")
    return x_api_key


@app.middleware("http")
async def add_request_id(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Request-ID"] = request.headers.get("X-Request-ID", "generated-id")
    return response


@app.exception_handler(DomainError)
async def handle_domain_error(request: Request, exc: DomainError):
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": {"code": exc.code, "message": str(exc)}},
    )


@app.get("/orders/{order_id}")
def get_order(order_id: str, repo: FakeRepo = Depends(get_repo), _key: str = Depends(require_api_key)):
    return repo.get(order_id)


def main() -> None:
    client = TestClient(app)

    ok = client.get("/orders/ORD-1", headers={"X-API-Key": "dev-secret", "X-Request-ID": "req-42"})
    print("정상:", ok.status_code, ok.json(), "request-id:", ok.headers["x-request-id"])

    unauthorized = client.get("/orders/ORD-1")
    print("인증 실패:", unauthorized.status_code, unauthorized.json())

    missing = client.get("/orders/ORD-404", headers={"X-API-Key": "dev-secret"})
    print("도메인 오류:", missing.status_code, missing.json())

    # 테스트에서 저장소 의존성을 교체한다.
    app.dependency_overrides[get_repo] = lambda: type(
        "OverrideRepo",
        (),
        {"get": lambda self, order_id: {"id": order_id, "status": "paid"}},
    )()
    overridden = client.get("/orders/ORD-777", headers={"X-API-Key": "dev-secret"})
    print("오버라이드:", overridden.status_code, overridden.json())
    app.dependency_overrides.clear()


if __name__ == "__main__":
    main()
