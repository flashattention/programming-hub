"""예제 2: pandera DataFrame 스키마로 여러 행을 한 번에 검증하기"""

import pandas as pd
import pandera.pandas as pa

schema = pa.DataFrameSchema(
    {
        "order_id": pa.Column(str, pa.Check.str_matches(r"^HB-\d{4}$"), unique=True),
        "order_date": pa.Column(pa.DateTime),
        "customer": pa.Column(str, pa.Check.str_length(min_value=1)),
        "amount_cents": pa.Column("Int64", pa.Check.ge(0)),
        "status": pa.Column(str, pa.Check.isin(["PAID", "SHIPPED", "DELIVERED", "CANCELLED"])),
    },
    strict=True,
)

df = pd.read_csv("data/orders.csv", dtype={"amount_cents": "Int64"})
df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce")

try:
    schema.validate(df, lazy=True)
    print("검증 통과")
except pa.errors.SchemaErrors as e:
    print("검증 실패 건수:", len(e.failure_cases))
    print(e.failure_cases[["index", "column", "check", "failure_case"]].head(20).to_string(index=False))
