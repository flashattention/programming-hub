"""예제 3: 기준일과 데이터 버전이 있는 재현 가능한 리포트 렌더링"""

import json
from datetime import datetime

ORDERS = [
    {"order_id": "ORD-1", "product": "키보드", "region": "서울", "status": "paid", "amount_cents": 39000},
    {"order_id": "ORD-2", "product": "허브", "region": "부산", "status": "paid", "amount_cents": 25500},
    {"order_id": "ORD-3", "product": "키보드", "region": "서울", "status": "pending", "amount_cents": 39000},
]


def kpis(rows: list[dict]) -> dict:
    paid = [row for row in rows if row["status"] == "paid"]
    revenue = sum(row["amount_cents"] for row in paid)
    return {"paid_orders": len(paid), "revenue_cents": revenue}


def top_products(rows: list[dict], n: int = 2) -> list[tuple[str, int]]:
    totals: dict[str, int] = {}
    for row in rows:
        if row["status"] != "paid":
            continue
        totals[row["product"]] = totals.get(row["product"], 0) + row["amount_cents"]
    return sorted(totals.items(), key=lambda item: (-item[1], item[0]))[:n]


def render_markdown(rows: list[dict], *, data_version: str, generated_at: datetime) -> str:
    summary = kpis(rows)
    lines = [
        "# 일일 매출 리포트",
        "",
        f"- 데이터 버전: `{data_version}`",
        f"- 생성 시각: `{generated_at.isoformat()}`",
        f"- 결제 주문: {summary['paid_orders']}건",
        f"- 매출: {summary['revenue_cents']:,}원",
        "",
        "## 상품별 매출",
        "",
        "| 상품 | 매출(원) |",
        "|---|---:|",
    ]
    for product, revenue in top_products(rows):
        lines.append(f"| {product} | {revenue:,} |")
    return "\n".join(lines) + "\n"


def main() -> None:
    report = render_markdown(
        ORDERS,
        data_version="2026-12-13",
        generated_at=datetime(2026, 12, 13, 9, 0),
    )
    print(report)

    payload = {
        "data_version": "2026-12-13",
        "generated_at": "2026-12-13T09:00:00",
        "kpis": kpis(ORDERS),
        "top_products": top_products(ORDERS),
    }
    print(json.dumps(payload, ensure_ascii=False, sort_keys=True))
    assert "2026-12-13" in report
    assert payload["kpis"] == {"paid_orders": 2, "revenue_cents": 64500}


if __name__ == "__main__":
    main()
