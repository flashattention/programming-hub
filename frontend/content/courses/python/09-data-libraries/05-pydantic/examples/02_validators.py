"""예제 2: validator·computed_field·Discriminator를 확인합니다."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    Discriminator,
    Field,
    TypeAdapter,
    computed_field,
    field_validator,
    model_validator,
)


class Item(BaseModel):
    sku: str
    qty: int = Field(gt=0)
    unit_price: int = Field(ge=0)

    @field_validator("sku")
    @classmethod
    def normalize_sku(cls, value: str) -> str:
        value = value.strip().upper()
        if not value.startswith("HB-"):
            raise ValueError("SKU는 HB-로 시작해야 합니다")
        return value


class Order(BaseModel):
    items: list[Item] = Field(min_length=1)
    discount: float = Field(default=0.0, ge=0, le=0.5)

    @model_validator(mode="after")
    def check_duplicates(self) -> "Order":
        skus = [item.sku for item in self.items]
        if len(skus) != len(set(skus)):
            raise ValueError("중복 SKU가 있습니다")
        return self

    @computed_field
    @property
    def total(self) -> float:
        subtotal = sum(item.qty * item.unit_price for item in self.items)
        return round(subtotal * (1 - self.discount), 2)


order = Order.model_validate(
    {
        "discount": 0.1,
        "items": [
            {"sku": " hb-1 ", "qty": 2, "unit_price": 1000},
            {"sku": "HB-2", "qty": 1, "unit_price": 2500},
        ],
    }
)
print("정규화된 SKU:", [item.sku for item in order.items])
print("총액:", order.total)
print("dump:", order.model_dump())

try:
    Order.model_validate(
        {
            "items": [
                {"sku": "HB-1", "qty": 1, "unit_price": 1000},
                {"sku": "hb-1", "qty": 2, "unit_price": 1000},
            ]
        }
    )
except ValueError as exc:
    print("\n중복 검증:", str(exc).splitlines()[0])


class CardPayment(BaseModel):
    method: Literal["card"]
    card_token: str


class TransferPayment(BaseModel):
    method: Literal["transfer"]
    bank: str


Payment = Annotated[CardPayment | TransferPayment, Discriminator("method")]
adapter = TypeAdapter(Payment)
for payload in (
    {"method": "card", "card_token": "tok_123"},
    {"method": "transfer", "bank": "국민"},
):
    payment = adapter.validate_python(payload)
    print("\n결제:", payment.method, payment.model_dump())
