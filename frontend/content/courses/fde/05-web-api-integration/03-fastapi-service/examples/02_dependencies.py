"""예제 2: Depends 로 API 키·테넌트·페이지네이션 분리하기"""

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.testclient import TestClient


def require_api_key(x_api_key: str = Header(...)) -> str:
    if x_api_key != "dev-key":
        raise HTTPException(status_code=401, detail={"code": "INVALID_API_KEY"})
    return x_api_key


def tenant(x_tenant_id: str = Header(...)) -> str:
    if not x_tenant_id:
        raise HTTPException(status_code=400, detail={"code": "TENANT_REQUIRED"})
    return x_tenant_id


def pagination(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> tuple[int, int]:
    return limit, offset


app = FastAPI()


@app.get("/orders")
def list_orders(
    page: tuple[int, int] = Depends(pagination),
    tenant_id: str = Depends(tenant),
    _: str = Depends(require_api_key),
):
    limit, offset = page
    rows = [
        {"order_id": "HB-8001", "tenant": "hanbit", "amount": 42000},
        {"order_id": "HB-8002", "tenant": "hanbit", "amount": 17000},
        {"order_id": "HB-7001", "tenant": "other", "amount": 9900},
    ]
    visible = [r for r in rows if r["tenant"] == tenant_id]
    return {"limit": limit, "offset": offset, "data": visible[offset : offset + limit]}


if __name__ == "__main__":
    client = TestClient(app)
    print("no key:", client.get("/orders", headers={"X-Tenant-Id": "hanbit"}).status_code)
    print(
        "ok:",
        client.get(
            "/orders?limit=1",
            headers={"X-API-Key": "dev-key", "X-Tenant-Id": "hanbit"},
        ).json(),
    )
    print(
        "bad limit:",
        client.get(
            "/orders?limit=0",
            headers={"X-API-Key": "dev-key", "X-Tenant-Id": "hanbit"},
        ).status_code,
    )
