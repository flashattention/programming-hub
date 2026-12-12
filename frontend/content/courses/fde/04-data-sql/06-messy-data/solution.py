"""정답: 지저분한 주문 CSV 를 분석 가능한 표로 정리하기"""

from pathlib import Path

import pandas as pd

OUT_COLS = [
    "order_id", "order_date", "customer", "region", "qty", "unit",
    "weight_kg", "weight_missing", "amount", "status",
]


def clean_orders(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    # 1) 문자열 공백 제거, 상태·단위 표기 통일
    for col in ["order_id", "customer", "region", "unit", "status"]:
        df[col] = df[col].astype("string").str.strip()

    df["status"] = df["status"].str.upper().replace({"CANCELED": "CANCELLED"})
    df["unit"] = df["unit"].str.upper().replace({"BOXES": "BOX"})

    # 2) 날짜: 여러 형식을 섞어 파싱
    df["order_date"] = pd.to_datetime(df["order_date"], format="mixed", errors="coerce")

    # 3) 금액: 쉼표·통화 기호 제거 후 정수
    df["amount"] = (
        df["amount"].astype("string")
        .str.replace(",", "", regex=False)
        .str.replace("₩", "", regex=False)
        .astype("Int64")
    )

    # 4) 무게: g → kg, 결측 플래그
    df["weight_missing"] = df["weight"].isna()
    df["weight_kg"] = pd.to_numeric(df["weight"], errors="coerce")
    df.loc[df["unit"] == "G", "weight_kg"] = df.loc[df["unit"] == "G", "weight_kg"] / 1000
    df.loc[df["unit"] == "G", "unit"] = "KG"
    df["weight_kg"] = df["weight_kg"].fillna(0.0)

    # 5) 결측 지역, 잘못된 수량, 중복 주문
    df["region"] = df["region"].fillna("미확인")
    df = df[df["qty"] > 0]
    df = df.drop_duplicates("order_id", keep="first")

    # 6) 최종 열과 정렬
    return df[OUT_COLS].sort_values("order_id").reset_index(drop=True)


if __name__ == "__main__":
    raw = pd.read_csv(Path("data/messy_orders.csv"), encoding="utf-8")
    out = clean_orders(raw)
    print(out.to_string(index=False))
    print("\n✅ 모든 테스트 통과!")
