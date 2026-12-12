"""과제: 필터 상태와 캐시를 가진 데이터 앱 코어를 완성하세요.

1) filter_orders(df, region=None, status=None)
   - region/status 가 주어지면 해당 값으로 필터링한 복사본을 반환합니다.
   - None 이면 그 조건은 적용하지 않습니다.

2) kpis(df)
   - {"orders", "revenue_cents", "avg_order_cents", "customers"} 를 반환합니다.
   - revenue_cents 는 현재 뷰의 amount_cents 합입니다.
   - avg_order_cents 는 revenue_cents // orders 이고, orders 가 0이면 0입니다.
   - customers 는 customer_id 의 고유 개수입니다.

3) top_products(df, n=3)
   - 상품별 amount_cents 합을 큰 순서로, 같으면 상품명 오름차순으로 정렬해
     [(상품명, 합계), ...] 를 최대 n 개 반환합니다.

4) SalesApp
   - set_region/set_status 는 값이 실제로 바뀔 때만 캐시를 무효화합니다.
   - refresh(data_version) 는 데이터 버전을 바꾸고 캐시를 비웁니다.
   - summary() 와 top_products() 는 같은 캐시를 공유합니다.
   - _aggregate() 는 캐시가 없을 때만 compute_count 를 1 증가시키고 계산합니다.

실행: python exercise.py
정답: solution.py
"""

from __future__ import annotations

from dataclasses import dataclass, replace

import pandas as pd

ORDERS = pd.DataFrame(
    [
        {"order_id": "ORD-1", "customer_id": "C-1", "product": "키보드", "region": "서울", "status": "paid", "amount_cents": 39000},
        {"order_id": "ORD-2", "customer_id": "C-2", "product": "허브", "region": "부산", "status": "paid", "amount_cents": 25500},
        {"order_id": "ORD-3", "customer_id": "C-1", "product": "키보드", "region": "서울", "status": "pending", "amount_cents": 39000},
        {"order_id": "ORD-4", "customer_id": "C-3", "product": "거치대", "region": "서울", "status": "paid", "amount_cents": 18500},
        {"order_id": "ORD-5", "customer_id": "C-2", "product": "허브", "region": "부산", "status": "cancelled", "amount_cents": 25500},
        {"order_id": "ORD-6", "customer_id": "C-4", "product": "키보드", "region": "서울", "status": "paid", "amount_cents": 39000},
    ]
)


@dataclass(frozen=True)
class Filters:
    region: str = "전체"
    status: str = "전체"


def filter_orders(df: pd.DataFrame, region: str | None = None, status: str | None = None) -> pd.DataFrame:
    # TODO: 조건별 필터링을 구현하세요.
    return df.copy()


def kpis(df: pd.DataFrame) -> dict:
    # TODO: 지표를 계산하세요.
    return {"orders": 0, "revenue_cents": 0, "avg_order_cents": 0, "customers": 0}


def top_products(df: pd.DataFrame, n: int = 3) -> list[tuple[str, int]]:
    # TODO: 상품별 매출 상위 n개를 반환하세요.
    return []


class SalesApp:
    def __init__(self, df: pd.DataFrame, data_version: str = "v1") -> None:
        self.df = df
        self.filters = Filters()
        self.data_version = data_version
        self._cache: dict | None = None
        self.compute_count = 0

    def set_region(self, region: str) -> None:
        # TODO: 값이 바뀔 때만 필터를 갱신하고 캐시를 비우세요.
        return None

    def set_status(self, status: str) -> None:
        # TODO: 값이 바뀔 때만 필터를 갱신하고 캐시를 비우세요.
        return None

    def refresh(self, data_version: str) -> None:
        # TODO: 데이터 버전을 갱신하고 캐시를 비우세요.
        return None

    def _aggregate(self) -> dict:
        # TODO: 캐시가 없을 때만 계산하고 compute_count 를 증가시키세요.
        view = filter_orders(
            self.df,
            None if self.filters.region == "전체" else self.filters.region,
            None if self.filters.status == "전체" else self.filters.status,
        )
        return {"kpis": kpis(view), "top": top_products(view)}

    def summary(self) -> dict:
        return dict(self._aggregate()["kpis"])

    def top_products(self, n: int = 3) -> list[tuple[str, int]]:
        return list(self._aggregate()["top"][:n])


if __name__ == "__main__":
    try:
        app = SalesApp(ORDERS)
        assert app.summary() == {
            "orders": 6,
            "revenue_cents": 186500,
            "avg_order_cents": 31083,
            "customers": 4,
        }, f"초기 KPI가 다릅니다: {app.summary()}"
        assert app.compute_count == 1, f"첫 계산은 1회여야 합니다: {app.compute_count}"

        app.summary()
        assert app.compute_count == 1, "같은 필터는 캐시를 써야 합니다"

        app.set_region("서울")
        seoul = app.summary()
        assert seoul == {
            "orders": 4,
            "revenue_cents": 135500,
            "avg_order_cents": 33875,
            "customers": 3,
        }, f"서울 KPI가 다릅니다: {seoul}"
        assert app.compute_count == 2, f"필터 변경 후 재계산해야 합니다: {app.compute_count}"

        app.set_region("서울")
        app.summary()
        assert app.compute_count == 2, "같은 값으로 설정하면 캐시를 유지해야 합니다"

        app.set_status("paid")
        paid = app.summary()
        assert paid == {
            "orders": 3,
            "revenue_cents": 96500,
            "avg_order_cents": 32166,
            "customers": 3,
        }, f"서울/결제 KPI가 다릅니다: {paid}"
        assert app.compute_count == 3

        top = app.top_products(2)
        assert top == [("키보드", 78000), ("거치대", 18500)], f"상위 상품이 다릅니다: {top}"
        assert app.compute_count == 3, "summary와 top_products는 캐시를 공유해야 합니다"

        app.refresh("2026-12-14")
        app.summary()
        assert app.compute_count == 4, f"데이터 버전 변경 후 재계산해야 합니다: {app.compute_count}"

        print("✅ 모든 테스트 통과!")
    except Exception as exc:
        print(f"❌ 아직 통과하지 못했습니다: {exc}")
        raise SystemExit(1)
