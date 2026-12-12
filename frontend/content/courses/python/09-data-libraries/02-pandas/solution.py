"""정답: pandas로 주문 데이터를 정리·집계·결합합니다."""

from __future__ import annotations

import pandas as pd


def clean_orders(df: pd.DataFrame) -> pd.DataFrame:
    result = df.copy()
    result = result[result["qty"] > 0]
    result = result.drop_duplicates(subset="order_id", keep="last")
    return result.reset_index(drop=True)


def revenue_by_region(df: pd.DataFrame) -> pd.DataFrame:
    result = df.copy()
    result["net"] = result["qty"] * result["unit_price"] * (1 - result["discount"])
    return (
        result.groupby("region", as_index=False)
        .agg(revenue=("net", "sum"))
        .sort_values("region")
        .reset_index(drop=True)
    )


def attach_customer(df: pd.DataFrame, customers: pd.DataFrame) -> pd.DataFrame:
    merged = df.merge(customers, on="customer_id", how="left", validate="many_to_one")
    merged["segment"] = merged["segment"].fillna("unknown")
    return merged


def daily_revenue(df: pd.DataFrame) -> pd.Series:
    result = df.copy()
    result["ordered_at"] = pd.to_datetime(result["ordered_at"])
    result["net"] = result["qty"] * result["unit_price"] * (1 - result["discount"])
    return result.set_index("ordered_at")["net"].resample("D").sum()


# ---- 자가 채점 (exercise.py와 solution.py가 동일해야 합니다)
if __name__ == "__main__":
    try:
        raw = pd.DataFrame(
            {
                "order_id": ["A", "A", "B", "B", "C"],
                "region": ["서울", "서울", "부산", "부산", "대구"],
                "customer_id": ["C-1", "C-1", "C-2", "C-2", "C-9"],
                "qty": [0, 2, 1, 0, 3],
                "unit_price": [1000, 1000, 2500, 2500, 800],
                "discount": [0.0, 0.1, 0.0, 0.0, 0.5],
                "ordered_at": ["2026-12-01", "2026-12-01", "2026-12-01", "2026-12-01", "2026-12-03"],
            }
        )
        before = raw.copy()

        cleaned = clean_orders(raw)
        assert list(cleaned["order_id"]) == ["A", "B", "C"], "qty>0 필터와 중복 제거 순서를 확인하세요"
        assert list(cleaned["qty"]) == [2, 1, 3], "중복 order_id는 마지막 행을 남겨야 합니다"
        assert list(cleaned.index) == [0, 1, 2], "인덱스를 0부터 다시 매겨야 합니다"
        pd.testing.assert_frame_equal(raw, before)

        by_region = revenue_by_region(raw)
        assert list(by_region.columns) == ["region", "revenue"], "결과 열 이름을 확인하세요"
        assert list(by_region["region"]) == ["대구", "부산", "서울"], "region 오름차순이어야 합니다"
        assert by_region["revenue"].round(2).tolist() == [1200.0, 2500.0, 1800.0], "할인 후 순매출 합계를 확인하세요"
        pd.testing.assert_frame_equal(raw, before)

        customers = pd.DataFrame({"customer_id": ["C-1", "C-2"], "segment": ["VIP", "일반"]})
        joined = attach_customer(raw, customers)
        assert len(joined) == len(raw), "left merge는 왼쪽 행 수를 유지해야 합니다"
        assert joined.loc[joined["customer_id"] == "C-9", "segment"].tolist() == ["unknown"], "결측 segment를 채워야 합니다"
        assert set(joined.loc[joined["customer_id"] == "C-1", "segment"]) == {"VIP"}, "기존 segment를 유지해야 합니다"
        pd.testing.assert_frame_equal(raw, before)

        daily = daily_revenue(raw)
        assert isinstance(daily, pd.Series), "daily_revenue는 Series를 반환해야 합니다"
        assert daily.name == "net", "Series 이름은 net입니다"
        assert len(daily) == 3, "12월 1일~3일의 일별 인덱스가 만들어져야 합니다"
        assert daily.round(2).tolist() == [4300.0, 0.0, 1200.0], "일별 순매출 합계를 확인하세요"

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
