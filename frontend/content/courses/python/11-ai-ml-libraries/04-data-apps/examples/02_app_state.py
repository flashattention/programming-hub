"""예제 2: 필터 상태 리듀서와 데이터 버전이 있는 캐시"""

from dataclasses import dataclass, replace

import pandas as pd

ORDERS = pd.DataFrame(
    [
        {"order_id": "ORD-1", "customer_id": "C-1", "product": "키보드", "region": "서울", "status": "paid", "amount_cents": 39000},
        {"order_id": "ORD-2", "customer_id": "C-2", "product": "허브", "region": "부산", "status": "paid", "amount_cents": 25500},
        {"order_id": "ORD-3", "customer_id": "C-1", "product": "키보드", "region": "서울", "status": "pending", "amount_cents": 39000},
        {"order_id": "ORD-4", "customer_id": "C-3", "product": "거치대", "region": "서울", "status": "paid", "amount_cents": 18500},
    ]
)


@dataclass(frozen=True)
class Filters:
    region: str = "전체"
    status: str = "전체"
    page: int = 1


def apply_action(filters: Filters, action: dict) -> Filters:
    if action["type"] == "set_region":
        return replace(filters, region=action["value"], page=1)
    if action["type"] == "set_status":
        return replace(filters, status=action["value"], page=1)
    if action["type"] == "set_page":
        return replace(filters, page=max(1, action["value"]))
    return filters


def query(df: pd.DataFrame, filters: Filters) -> pd.DataFrame:
    out = df
    if filters.region != "전체":
        out = out[out["region"] == filters.region]
    if filters.status != "전체":
        out = out[out["status"] == filters.status]
    return out.copy()


class KpiCache:
    def __init__(self, data_version: str) -> None:
        self.data_version = data_version
        self.store: dict[tuple, dict] = {}
        self.computes = 0

    def get(self, df: pd.DataFrame, filters: Filters) -> dict:
        key = (filters.region, filters.status, self.data_version)
        if key not in self.store:
            self.computes += 1
            view = query(df, filters)
            self.store[key] = {
                "orders": int(len(view)),
                "revenue_cents": int(view["amount_cents"].sum()),
            }
        return self.store[key]

    def invalidate(self, new_version: str) -> None:
        self.data_version = new_version
        self.store.clear()


def main() -> None:
    filters = Filters()
    filters = apply_action(filters, {"type": "set_region", "value": "서울"})
    filters = apply_action(filters, {"type": "set_status", "value": "paid"})
    print("현재 필터:", filters)

    cache = KpiCache(data_version="2026-12-13")
    first = cache.get(ORDERS, filters)
    second = cache.get(ORDERS, filters)
    print("KPI:", first, "재계산 횟수:", cache.computes)
    assert first == second == {"orders": 2, "revenue_cents": 57500}
    assert cache.computes == 1

    cache.invalidate("2026-12-14")
    third = cache.get(ORDERS, filters)
    print("버전 변경 후:", third, "재계산 횟수:", cache.computes)
    assert cache.computes == 2


if __name__ == "__main__":
    main()
