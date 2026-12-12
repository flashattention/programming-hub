"""예제 2: 도메인 오류를 FastAPI 상태 코드로 매핑하기"""

from dataclasses import dataclass

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field


class DomainError(Exception):
    code = "domain_error"


class OutOfStock(DomainError):
    code = "out_of_stock"


class UnknownSku(DomainError):
    code = "unknown_sku"


@dataclass
class Product:
    sku: str
    stock: int


class Catalog:
    def __init__(self) -> None:
        self.products = {"P-100": Product("P-100", stock=2)}

    def reserve(self, sku: str, quantity: int) -> None:
        product = self.products.get(sku)
        if product is None:
            raise UnknownSku(f"상품을 찾을 수 없습니다: {sku}")
        if product.stock < quantity:
            raise OutOfStock(f"재고가 부족합니다: {sku}")
        product.stock -= quantity


class CheckoutIn(BaseModel):
    sku: str = Field(min_length=1)
    quantity: int = Field(gt=0)


app = FastAPI(title="Checkout")
catalog = Catalog()

ERROR_STATUS = {"unknown_sku": 404, "out_of_stock": 409}


@app.exception_handler(DomainError)
async def handle_domain_error(request, exc: DomainError):
    return JSONResponse(
        status_code=ERROR_STATUS.get(exc.code, 400),
        content={"error": {"code": exc.code, "message": str(exc)}},
    )


@app.post("/checkout", status_code=201)
def checkout(payload: CheckoutIn) -> dict:
    catalog.reserve(payload.sku, payload.quantity)
    return {"sku": payload.sku, "quantity": payload.quantity}


def main() -> None:
    client = TestClient(app)

    ok = client.post("/checkout", json={"sku": "P-100", "quantity": 2})
    print("성공:", ok.status_code, ok.json())

    out = client.post("/checkout", json={"sku": "P-100", "quantity": 1})
    print("재고 부족:", out.status_code, out.json())

    unknown = client.post("/checkout", json={"sku": "P-999", "quantity": 1})
    print("없는 상품:", unknown.status_code, unknown.json())

    invalid = client.post("/checkout", json={"sku": "P-100", "quantity": 0})
    print("검증 오류:", invalid.status_code, invalid.json()["detail"][0]["loc"])


if __name__ == "__main__":
    main()
