"""과제: pandas로 주문 데이터를 정리·집계·결합하세요.

구현할 함수
1) clean_orders(df) -> DataFrame
   - qty > 0인 행만 유지
   - order_id 중복은 마지막 행을 남김(keep="last")
   - 인덱스를 0부터 다시 매김
   - 입력 df는 수정하지 않음
2) revenue_by_region(df) -> DataFrame
   - net = qty * unit_price * (1 - discount)
   - region별 revenue 합계
   - 결과 열: region, revenue / region 오름차순 / 인덱스 초기화
3) attach_customer(df, customers) -> DataFrame
   - customer_id 기준 left merge, validate="many_to_one"
   - segment가 결측이면 "unknown"으로 채움
   - 입력 df는 수정하지 않음
4) daily_revenue(df) -> Series
   - ordered_at을 datetime으로 변환
   - net = qty * unit_price * (1 - discount)
   - 날짜별(일) 합계 Series (인덱스는 날짜, 이름은 net)

실행: python exercise.py
정답: solution.py
"""

from __future__ import annotations

import pandas as pd


def clean_orders(df: pd.DataFrame) -> pd.DataFrame:
    # TODO
    return df.copy()


def revenue_by_region(df: pd.DataFrame) -> pd.DataFrame:
    # TODO
    return pd.DataFrame({"region": [], "revenue": []})


def attach_customer(df: pd.DataFrame, customers: pd.DataFrame) -> pd.DataFrame:
    # TODO
    return df.copy()


def daily_revenue(df: pd.DataFrame) -> pd.Series:
    # TODO
    return pd.Series(dtype="float64", name="net")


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
