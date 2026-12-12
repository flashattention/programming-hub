"""예제 2: 프로파일링한 문제를 하나씩 고쳐 정규화된 표로 만들기

순서: 타입·문자열 정리 → 날짜 → 수량·금액 → 단위·무게 → 결측 → 중복 → 검증
"""

from pathlib import Path

import pandas as pd

df = pd.read_csv(Path("data/messy_orders.csv"), encoding="utf-8")

# 1) 문자열 공백 제거, 상태·단위 표기 통일
for col in ["order_id", "customer", "region", "unit", "status"]:
    df[col] = df[col].astype("string").str.strip()

df["status"] = df["status"].str.upper().replace({"CANCELED": "CANCELLED"})
df["unit"] = df["unit"].str.upper().replace({"BOXES": "BOX"})

# 2) 날짜: 여러 형식을 섞어서 파싱, 실패하면 NaT
df["order_date"] = pd.to_datetime(df["order_date"], format="mixed", errors="coerce")
print("날짜 파싱 실패:", df["order_date"].isna().sum())

# 3) 금액: 쉼표·통화 기호 제거 후 정수
df["amount"] = (
    df["amount"].astype("string")
    .str.replace(",", "", regex=False)
    .str.replace("₩", "", regex=False)
    .astype("Int64")
)

# 4) 무게: g → kg, 결측 표시
df["weight_missing"] = df["weight"].isna()
df["weight_kg"] = pd.to_numeric(df["weight"], errors="coerce")
df.loc[df["unit"] == "G", "weight_kg"] = df.loc[df["unit"] == "G", "weight_kg"] / 1000
df.loc[df["unit"] == "G", "unit"] = "KG"
df["weight_kg"] = df["weight_kg"].fillna(0.0)

# 5) 결측 지역
df["region"] = df["region"].fillna("미확인")

# 6) 잘못된 수량 제거, 주문 ID 중복 제거
df = df[df["qty"] > 0]
df = df.drop_duplicates("order_id", keep="first")

# 7) 최종 열과 정렬
df = df.rename(columns={"weight_kg": "weight_kg"})[
    ["order_id", "order_date", "customer", "region", "qty", "unit",
     "weight_kg", "weight_missing", "amount", "status"]
].sort_values("order_id").reset_index(drop=True)

print(df.to_string(index=False))
print("\n정리 후 행:", len(df))
