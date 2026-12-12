"""예제 1: BaseModel·Field·중첩 검증·직렬화를 확인합니다."""

from __future__ import annotations

from pydantic import BaseModel, Field, ValidationError

class OrderItem(BaseModel):
    sku: str = Field(min_length=3, max_length=20)
    qty: int = Field(gt=0, le=100)
    unit_price: int = Field(ge=0)


class Order(BaseModel):
    order_id: str = Field(pattern=r"^HB-\d+$")
    currency: str = "KRW"
    discount: float = Field(default=0.0, ge=0, le=0.5)
    items: list[OrderItem] = Field(min_length=1)


payload = {
    "order_id": "HB-100",
    "discount": 0.1,
    "items": [
        {"sku": "AB-1", "qty": 2, "unit_price": 1000},
        {"sku": "CD-2", "qty": 1, "unit_price": 2500},
    ],
}
order = Order.model_validate(payload)
print("items:", [item.sku for item in order.items])
print("discount:", order.discount)
print("model_dump:", order.model_dump())
print("JSON:", order.model_dump_json(indent=2))

print("\n검증 실패:")
try:
    Order.model_validate(
        {
            "order_id": "bad",
            "items": [{"sku": "X", "qty": 0, "unit_price": -1}],
        }
    )
except ValidationError as exc:
    print("오류 수:", exc.error_count())
    for error in exc.errors():
        print(" ", error["loc"], error["type"])

from pydantic import TypeAdapter

tags = TypeAdapter(list[str]).validate_python(["python", "data"])
print("\nTypeAdapter:", tags)
print("스키마 제목:", Order.model_json_schema()["title"])
