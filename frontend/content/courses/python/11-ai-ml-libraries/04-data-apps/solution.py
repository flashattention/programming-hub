"""정답: 필터 상태와 캐시를 가진 데이터 앱 코어"""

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
    out = df
    if region is not None:
        out = out[out["region"] == region]
    if status is not None:
        out = out[out["status"] == status]
    return out.copy()


def kpis(df: pd.DataFrame) -> dict:
    orders = int(len(df))
    revenue = int(df["amount_cents"].sum())
    return {
        "orders": orders,
        "revenue_cents": revenue,
        "avg_order_cents": revenue // orders if orders else 0,
        "customers": int(df["customer_id"].nunique()),
    }


def top_products(df: pd.DataFrame, n: int = 3) -> list[tuple[str, int]]:
    totals = df.groupby("product")["amount_cents"].sum()
    ordered = sorted(totals.items(), key=lambda item: (-int(item[1]), item[0]))
    return [(name, int(total)) for name, total in ordered[:n]]


class SalesApp:
    def __init__(self, df: pd.DataFrame, data_version: str = "v1") -> None:
        self.df = df
        self.filters = Filters()
        self.data_version = data_version
        self._cache: dict | None = None
        self.compute_count = 0

    def set_region(self, region: str) -> None:
        if self.filters.region != region:
            self.filters = replace(self.filters, region=region)
            self._cache = None

    def set_status(self, status: str) -> None:
        if self.filters.status != status:
            self.filters = replace(self.filters, status=status)
            self._cache = None

    def refresh(self, data_version: str) -> None:
        if self.data_version != data_version:
            self.data_version = data_version
        self._cache = None

    def _aggregate(self) -> dict:
        if self._cache is None:
            self.compute_count += 1
            view = filter_orders(
                self.df,
                None if self.filters.region == "전체" else self.filters.region,
                None if self.filters.status == "전체" else self.filters.status,
            )
            self._cache = {"kpis": kpis(view), "top": top_products(view)}
        return self._cache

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
