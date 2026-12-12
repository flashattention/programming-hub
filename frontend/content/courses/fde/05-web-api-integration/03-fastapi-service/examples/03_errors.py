"""예제 3: 일관된 오류 응답 만들기

- 도메인 예외를 HTTP 응답으로 매핑한다.
- 검증 오류도 같은 error.code 형식으로 감싼다.
"""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field


class OrderIn(BaseModel):
    order_id: str
    qty: int = Field(gt=0)


class OrderNotFound(Exception):
    def __init__(self, order_id: str):
        self.order_id = order_id


app = FastAPI()


@app.exception_handler(OrderNotFound)
async def order_not_found(request: Request, exc: OrderNotFound):
    return JSONResponse(
        status_code=404,
        content={"error": {"code": "ORDER_NOT_FOUND", "message": f"주문 {exc.order_id} 이 없습니다"}},
    )


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content={"error": {"code": "VALIDATION_ERROR", "details": exc.errors()}},
    )


@app.get("/orders/{order_id}")
def get_order(order_id: str):
    raise OrderNotFound(order_id)


@app.post("/orders")
def create_order(body: OrderIn):
    return {"order_id": body.order_id, "qty": body.qty}


if __name__ == "__main__":
    client = TestClient(app)
    print("404:", client.get("/orders/HB-9999").status_code, client.get("/orders/HB-9999").json())
    print("422:", client.post("/orders", json={"order_id": "HB-9002", "qty": 0}).status_code)
    print(client.post("/orders", json={"order_id": "HB-9002", "qty": 0}).json())
