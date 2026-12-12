"""예제 1: 순수 변환 함수로 KPI와 상품별 매출 계산하기"""

import pandas as pd

ORDERS = pd.DataFrame(
    [
        {"order_id": "ORD-1", "customer_id": "C-1", "product": "키보드", "region": "서울", "status": "paid", "amount_cents": 39000},
        {"order_id": "ORD-2", "customer_id": "C-2", "product": "허브", "region": "부산", "status": "paid", "amount_cents": 25500},
        {"order_id": "ORD-3", "customer_id": "C-1", "product": "키보드", "region": "서울", "status": "pending", "amount_cents": 39000},
        {"order_id": "ORD-4", "customer_id": "C-3", "product": "거치대", "region": "서울", "status": "paid", "amount_cents": 18500},
        {"order_id": "ORD-5", "customer_id": "C-2", "product": "허브", "region": "부산", "status": "cancelled", "amount_cents": 25500},
    ]
)


def filter_orders(df: pd.DataFrame, region: str | None = None, status: str | None = None) -> pd.DataFrame:
    out = df
    if region:
        out = out[out["region"] == region]
    if status:
        out = out[out["status"] == status]
    return out.copy()


def kpis(df: pd.DataFrame) -> dict:
    revenue = int(df["amount_cents"].sum())
    count = int(len(df))
    return {
        "orders": count,
        "revenue_cents": revenue,
        "avg_order_cents": revenue // count if count else 0,
        "customers": int(df["customer_id"].nunique()),
    }


def revenue_by_product(df: pd.DataFrame) -> pd.DataFrame:
    grouped = (
        df.groupby("product", as_index=False)["amount_cents"]
        .sum()
        .sort_values(["amount_cents", "product"], ascending=[False, True])
        .reset_index(drop=True)
    )
    return grouped


def main() -> None:
    paid = filter_orders(ORDERS, status="paid")
    print("결제 완료 KPI:", kpis(paid))
    print("상품별 매출:\n", revenue_by_product(paid).to_string(index=False))

    seoul = filter_orders(ORDERS, region="서울", status="paid")
    print("서울 결제 KPI:", kpis(seoul))

    empty = filter_orders(ORDERS, region="제주")
    print("빈 결과 KPI:", kpis(empty))
    assert kpis(empty)["avg_order_cents"] == 0
    assert kpis(paid)["orders"] == 3
    assert revenue_by_product(paid).iloc[0]["product"] == "키보드"


if __name__ == "__main__":
    main()
