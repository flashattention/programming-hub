"""과제: Polars 표현식과 lazy 파이프라인을 완성하세요.

구현할 함수
1) enrich_orders(lf) -> pl.DataFrame
   - net = qty * unit_price * (1 - discount)
   - net > 0 행만 유지
   - region별 revenue 합계와 orders 개수(pl.len)
   - region 오름차순 정렬 후 collect
   - 결과 열: region, revenue, orders
2) top_customers(lf, n=2) -> pl.DataFrame
   - net을 계산하고 양수만 유지
   - customer_id별 revenue 합계
   - revenue 내림차순 상위 n개
   - 결과 열: customer_id, revenue
3) add_tier(df) -> pl.DataFrame
   - net >= 3000 -> "high"
   - net >= 1000 -> "mid"
   - 그 외 -> "low"
   - 기존 열 유지, tier 열 추가
4) attach_customers(orders, customers) -> pl.DataFrame
   - customer_id 기준 left join
   - customers는 LazyFrame으로 변환해 join (Polars 2.x 규칙)
   - segment 결측은 "unknown"
   - collect해서 반환

실행: python exercise.py
정답: solution.py
"""

from __future__ import annotations

import polars as pl


def enrich_orders(lf: pl.LazyFrame) -> pl.DataFrame:
    # TODO
    return pl.DataFrame()


def top_customers(lf: pl.LazyFrame, n: int = 2) -> pl.DataFrame:
    # TODO
    return pl.DataFrame()


def add_tier(df: pl.DataFrame) -> pl.DataFrame:
    # TODO
    return df


def attach_customers(orders: pl.LazyFrame, customers: pl.DataFrame) -> pl.DataFrame:
    # TODO
    return orders.collect()


# ---- 자가 채점 (exercise.py와 solution.py가 동일해야 합니다)
if __name__ == "__main__":
    try:
        raw = {
            "order_id": ["HB-1", "HB-2", "HB-3", "HB-4"],
            "customer_id": ["C-1", "C-2", "C-1", "C-3"],
            "region": ["서울", "부산", "서울", "대구"],
            "qty": [2, 1, 3, 0],
            "unit_price": [1000, 2500, 800, 1500],
            "discount": [0.1, 0.0, 0.5, 0.0],
        }
        lf = pl.LazyFrame(raw)

        summary = enrich_orders(lf)
        assert summary.columns == ["region", "revenue", "orders"], "결과 열과 순서를 확인하세요"
        assert summary.sort("region").rows() == [
            ("부산", 2500.0, 1),
            ("서울", 3000.0, 2),
        ], "지역별 순매출과 주문 수를 확인하세요"
        assert summary.schema["revenue"] == pl.Float64, "revenue는 Float64여야 합니다"

        top = top_customers(lf, 2)
        assert top.columns == ["customer_id", "revenue"], "top_customers 결과 열을 확인하세요"
        assert top.rows() == [("C-1", 3000.0), ("C-2", 2500.0)], "상위 고객 순서를 확인하세요"
        assert top_customers(lf, 0).height == 0, "n=0이면 빈 결과여야 합니다"

        tiered = add_tier(pl.DataFrame({"net": [500, 1500, 3000, 4000]}))
        assert tiered["tier"].to_list() == ["low", "mid", "high", "high"], "등급 경계를 확인하세요"

        customers = pl.DataFrame({"customer_id": ["C-1", "C-2"], "segment": ["VIP", "일반"]})
        joined = attach_customers(lf, customers)
        assert joined.height == 4, "left join은 왼쪽 행 수를 유지해야 합니다"
        missing = joined.filter(pl.col("customer_id") == "C-3")["segment"].to_list()
        assert missing == ["unknown"], "결측 segment를 unknown으로 채워야 합니다"
        vip = joined.filter(pl.col("customer_id") == "C-1")["segment"].unique().to_list()
        assert vip == ["VIP"], "기존 segment를 유지해야 합니다"

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
