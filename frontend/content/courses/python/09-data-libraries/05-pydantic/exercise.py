"""과제: Pydantic 모델로 주문 입력을 검증하고 직렬화하세요.

구현할 모델/함수
1) OrderItem
   - model_config = ConfigDict(str_strip_whitespace=True)
   - sku: str, Field(min_length=3, max_length=20)
   - qty: int, Field(gt=0, le=100)
   - unit_price: int, Field(ge=0)
   - field_validator("sku"): strip().upper(), "HB-"로 시작하지 않으면 ValueError
2) Order
   - model_config = ConfigDict(extra="forbid")
   - order_id: Field(pattern=r"^HB-\\d+$")
   - currency: Literal["KRW", "USD"] = "KRW"
   - discount: Field(default=0.0, ge=0, le=0.5)
   - customer: str | None = None
   - items: list[OrderItem] = Field(min_length=1)
   - model_validator(mode="after"): 중복 SKU가 있으면 ValueError
   - computed_field total: round(sum(qty * unit_price) * (1 - discount), 2)
3) build_order(payload) -> Order
   - Order.model_validate(payload)
4) order_json(order) -> str
   - order.model_dump_json(exclude_none=True)
5) parse_orders(payloads) -> list[Order]
   - TypeAdapter(list[Order]).validate_python(payloads)

실행: python exercise.py
정답: solution.py
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, computed_field, field_validator, model_validator


class OrderItem(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    # TODO: Field 제약과 sku validator를 추가하세요.
    sku: str
    qty: int
    unit_price: int = Field(ge=0)


class Order(BaseModel):
    # TODO: ConfigDict(extra="forbid")와 필드 제약을 추가하세요.
    order_id: str
    currency: Literal["KRW", "USD"] = "KRW"
    discount: float = 0.0
    customer: str | None = None
    items: list[OrderItem] = Field(default_factory=list)

    @computed_field
    @property
    def total(self) -> float:
        # TODO
        return 0.0


def build_order(payload: dict) -> Order:
    # TODO
    return Order.model_validate(payload)


def order_json(order: Order) -> str:
    # TODO
    return order.model_dump_json()


def parse_orders(payloads: list[dict]) -> list[Order]:
    # TODO
    return [Order.model_validate(payload) for payload in payloads]


# ---- 자가 채점 (exercise.py와 solution.py가 동일해야 합니다)
if __name__ == "__main__":
    import json

    from pydantic import ValidationError

    payload = {
        "order_id": "HB-100",
        "customer": None,
        "discount": 0.1,
        "items": [
            {"sku": " hb-1 ", "qty": 2, "unit_price": 1000},
            {"sku": "HB-2", "qty": 1, "unit_price": 2500},
        ],
    }

    try:
        order = build_order(payload)
        assert [item.sku for item in order.items] == ["HB-1", "HB-2"], "SKU를 strip·upper 정규화해야 합니다"
        assert order.currency == "KRW", "currency 기본값은 KRW입니다"
        assert order.total == 4050.0, "총액 = (2*1000 + 1*2500) * 0.9 입니다"

        text = order_json(order)
        data = json.loads(text)
        assert "customer" not in data, "exclude_none=True로 None 필드를 제외해야 합니다"
        assert data["total"] == 4050.0, "computed_field가 직렬화에 포함되어야 합니다"

        for bad, message in [
            ({**payload, "items": [{"sku": "HB-1", "qty": 0, "unit_price": 1000}]}, "qty는 1 이상이어야 합니다"),
            ({**payload, "items": [{"sku": "X", "qty": 1, "unit_price": 1000}]}, "SKU는 3자 이상이어야 합니다"),
            ({**payload, "order_id": "bad"}, "order_id 패턴을 확인하세요"),
            ({**payload, "currency": "JPY"}, "currency는 KRW/USD만 허용합니다"),
            ({**payload, "discount": 0.9}, "discount는 0~0.5입니다"),
            ({**payload, "extra": 1}, "extra=forbid는 알 수 없는 필드를 거부합니다"),
        ]:
            try:
                build_order(bad)
            except ValidationError:
                pass
            else:
                raise AssertionError(message)

        duplicate = {
            **payload,
            "items": [
                {"sku": "HB-1", "qty": 1, "unit_price": 1000},
                {"sku": "hb-1", "qty": 2, "unit_price": 1000},
            ],
        }
        try:
            build_order(duplicate)
        except (ValidationError, ValueError):
            pass
        else:
            raise AssertionError("중복 SKU는 거부해야 합니다")

        orders = parse_orders([payload, {**payload, "order_id": "HB-101"}])
        assert len(orders) == 2 and orders[1].order_id == "HB-101", "여러 주문을 한 번에 검증해야 합니다"

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
