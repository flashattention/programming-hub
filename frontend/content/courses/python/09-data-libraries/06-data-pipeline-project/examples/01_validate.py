"""예제 1: CSV 원본을 파싱하고 Pydantic으로 행 단위 검증을 수행합니다."""

from __future__ import annotations

import csv
import io
from datetime import date

from pydantic import BaseModel, Field, ValidationError

RAW = '''order_id,region,qty,unit_price,discount,ordered_at
HB-1,서울,2,1000,0.1,2026-12-01
HB-2,"서울,강남",1,2500,0.0,2026-12-01
BAD,서울,0,1000,0.0,2026-12-02
HB-3,부산,3,800,0.5,2026-12-03
'''


class Order(BaseModel):
    order_id: str = Field(pattern=r"^HB-\d+$")
    region: str = Field(min_length=1)
    qty: int = Field(gt=0)
    unit_price: int = Field(ge=0)
    discount: float = Field(ge=0, le=0.5)
    ordered_at: date


def parse_csv(text: str) -> list[dict]:
    return [dict(row) for row in csv.DictReader(io.StringIO(text))]


def validate_rows(rows: list[dict]) -> tuple[list[Order], list[dict]]:
    valid: list[Order] = []
    rejected: list[dict] = []
    for line_no, row in enumerate(rows, start=2):
        try:
            valid.append(Order.model_validate(row))
        except ValidationError as exc:
            rejected.append(
                {
                    "line": line_no,
                    "order_id": row.get("order_id"),
                    "errors": [
                        {"field": ".".join(str(part) for part in err["loc"]), "type": err["type"]}
                        for err in exc.errors()
                    ],
                }
            )
    return valid, rejected


rows = parse_csv(RAW)
print("파싱된 행:", len(rows))
print("따옴표 안 쉼표:", rows[1]["region"])

valid, rejected = validate_rows(rows)
print("\n검증 통과:", len(valid))
for order in valid:
    print(" ", order.order_id, order.region, order.qty, order.ordered_at)

print("\n거부:", len(rejected))
for item in rejected:
    print(" ", item)
