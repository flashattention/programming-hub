"""과제: 지저분한 주문 CSV 를 분석 가능한 표로 정리하세요.

`clean_orders(df)` 를 완성하면 아래 자가 채점이 통과합니다.
- 원본 `data/messy_orders.csv` 를 읽어 정리합니다.
- 실행: python exercise.py
- 정답: solution.py

정리 규칙
1) 문자열 열의 앞뒤 공백 제거
2) status: 대문자, CANCELED → CANCELLED
3) unit: 대문자, BOXES → BOX, G → KG (무게를 kg 로 변환)
4) order_date: 여러 형식을 파싱해 datetime 으로
5) amount: 쉼표·통화 기호 제거 후 정수
6) weight_kg: 숫자로, G 는 ÷1000, 결측은 0.0 + weight_missing=True
7) region 결측은 "미확인"
8) qty <= 0 행 제거, order_id 중복은 첫 행 유지
9) 열 순서와 정렬을 맞춘다
"""

from pathlib import Path

import pandas as pd

OUT_COLS = [
    "order_id", "order_date", "customer", "region", "qty", "unit",
    "weight_kg", "weight_missing", "amount", "status",
]


def clean_orders(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    # TODO 1: 문자열 공백 제거, status·unit 표기 통일
    # TODO 2: order_date 를 datetime 으로 (format="mixed", errors="coerce")
    # TODO 3: amount 의 쉼표·통화 기호 제거 후 정수
    # TODO 4: weight_kg 계산, G → KG 변환, weight_missing 플래그
    # TODO 5: region 결측 채우기, qty <= 0 제거, order_id 중복 제거
    # TODO 6: OUT_COLS 순서로 선택하고 order_id 로 정렬

    return df


if __name__ == "__main__":
    try:
        raw = pd.read_csv(Path("data/messy_orders.csv"), encoding="utf-8")
        out = clean_orders(raw)

        assert list(out.columns) == OUT_COLS, "열 이름과 순서가 OUT_COLS 와 다릅니다"
        assert len(out) == 10, f"정리 후 행이 10개여야 합니다 (현재 {len(out)})"
        assert out["order_id"].is_unique, "order_id 중복이 남아 있습니다"
        assert "HB-6004" not in set(out["order_id"]), "수량이 0 이하인 HB-6004 가 남아 있습니다"

        o = out.set_index("order_id")
        assert o.loc["HB-6001"].shape[0] == 1, "HB-6001 중복이 제거되지 않았습니다"
        assert o.loc["HB-6002", "unit"] == "KG", "HB-6002 의 g 단위가 KG 로 바뀌어야 합니다"
        assert abs(o.loc["HB-6002", "weight_kg"] - 0.5) < 1e-9, "500g 은 0.5kg 입니다"
        assert o.loc["HB-6003", "unit"] == "BOX", "boxes 는 BOX 로 통일합니다"
        assert o.loc["HB-6005", "weight_kg"] == 1.0, "1000g 은 1.0kg 입니다"
        assert o.loc["HB-6006", "region"] == "미확인", "지역 결측은 '미확인' 으로 표시합니다"
        assert bool(o.loc["HB-6006", "weight_missing"]) is True, "무게 결측 플래그가 필요합니다"
        assert o.loc["HB-6007", "amount"] == 9900, "쉼표가 있는 금액을 정수로 바꿉니다"
        assert o.loc["HB-6009", "status"] == "SHIPPED", "status 는 대문자로 통일합니다"
        assert o.loc["HB-6011", "status"] == "CANCELLED", "canceled 는 CANCELLED 로 통일합니다"
        assert pd.Timestamp(o.loc["HB-6001", "order_date"]).strftime("%Y-%m-%d") == "2026-04-01"

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
