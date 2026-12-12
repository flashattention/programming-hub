"""예제 1: 지저분한 CSV 를 읽고 프로파일링하기

- 모양(행·열), 타입, 결측, 중복, 값의 종류를 먼저 본다.
- "고치기 전에 무엇이 잘못됐는지"를 숫자로 확인한다.
"""

from pathlib import Path

import pandas as pd

path = Path("data/messy_orders.csv")
df = pd.read_csv(path, encoding="utf-8")

print("=== 모양 ===")
print(df.shape)

print("\n=== 열별 타입과 결측 ===")
profile = pd.DataFrame({
    "dtype": df.dtypes.astype(str),
    "nulls": df.isna().sum(),
    "unique": df.nunique(dropna=True),
})
print(profile)

print("\n=== 주문 ID 중복 ===")
dups = df[df.duplicated("order_id", keep=False)].sort_values("order_id")
print(dups[["order_id", "order_date", "amount", "status"]])

print("\n=== 값의 종류 ===")
for col in ["unit", "status", "region"]:
    print(f"- {col}: {sorted(df[col].dropna().unique().tolist())}")

print("\n=== 수량이 0 이하인 행 ===")
print(df[df["qty"] <= 0][["order_id", "qty", "status"]])

print("\n=== 금액에 쉼표가 있는 행 ===")
print(df[df["amount"].astype(str).str.contains(",")][["order_id", "amount"]])

print("\n=== 날짜 형식이 섞여 있는지 ===")
print(df["order_date"].head(8).tolist())
