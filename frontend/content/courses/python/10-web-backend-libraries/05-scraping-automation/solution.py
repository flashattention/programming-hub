"""정답: 상품 카드·표 파싱과 중복 제거"""

from __future__ import annotations

import re

from bs4 import BeautifulSoup

PRICE = re.compile(r"([\d,]+)\s*원")

PRODUCT_HTML = """
<section class="products">
  <article class="product" data-id="P-1">
    <h3 class="name">  무선   키보드 </h3>
    <span class="price">39,000원</span>
  </article>
  <article class="product" data-id="P-2">
    <h3 class="name">USB-C 허브</h3>
  </article>
  <article class="product" data-id="P-3">
    <h3 class="name">노트북 거치대</h3>
    <span class="price">18,500원</span>
    <span class="badge">품절</span>
  </article>
</section>
"""

TABLE_HTML = """
<table class="orders">
  <tbody>
    <tr><td>ORD-1</td><td>김하늘</td><td>12,000원</td><td>결제 완료</td></tr>
    <tr><td>깨진 행</td><td>값 없음</td></tr>
    <tr><td>ORD-2</td><td>이바다</td><td>8,000원</td><td>배송 중</td></tr>
  </tbody>
</table>
"""


def parse_price(text: str | None) -> int | None:
    if not text:
        return None
    match = PRICE.search(text)
    if match is None:
        return None
    return int(match.group(1).replace(",", ""))


def parse_products(html: str) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    products = []
    for card in soup.select("article.product"):
        name_el = card.select_one("h3.name")
        price_el = card.select_one("span.price")
        name = " ".join(name_el.get_text(" ", strip=True).split()) if name_el else None
        products.append(
            {
                "id": card.get("data-id"),
                "name": name,
                "price_cents": parse_price(price_el.get_text(" ", strip=True) if price_el else None),
                "in_stock": card.select_one("span.badge") is None,
            }
        )
    return products


def parse_table(html: str) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    rows = []
    for tr in soup.select("table.orders tbody tr"):
        cells = [td.get_text(strip=True) for td in tr.select("td")]
        if len(cells) < 4:
            continue
        rows.append(
            {
                "order_id": cells[0],
                "customer": cells[1],
                "amount_cents": parse_price(cells[2]) or 0,
                "status": cells[3],
            }
        )
    return rows


def dedupe_items(items: list[dict]) -> list[dict]:
    seen: set[str] = set()
    out = []
    for item in items:
        item_id = item.get("id")
        if not item_id or item_id in seen:
            continue
        seen.add(item_id)
        out.append(item)
    return out


if __name__ == "__main__":
    try:
        products = parse_products(PRODUCT_HTML)
        assert len(products) == 3, f"상품은 3개여야 합니다: {products}"
        assert products[0] == {
            "id": "P-1",
            "name": "무선 키보드",
            "price_cents": 39000,
            "in_stock": True,
        }, f"첫 상품이 다릅니다: {products[0]}"
        assert products[1]["price_cents"] is None, "가격이 없으면 None 이어야 합니다"
        assert products[2]["in_stock"] is False, "badge 가 있으면 품절입니다"

        rows = parse_table(TABLE_HTML)
        assert rows == [
            {"order_id": "ORD-1", "customer": "김하늘", "amount_cents": 12000, "status": "결제 완료"},
            {"order_id": "ORD-2", "customer": "이바다", "amount_cents": 8000, "status": "배송 중"},
        ], f"표 파싱 결과가 다릅니다: {rows}"

        merged = dedupe_items(
            [
                {"id": "P-1", "name": "키보드", "price_cents": 39000},
                {"id": "P-2", "name": "허브", "price_cents": 25500},
                {"id": "P-1", "name": "키보드 할인", "price_cents": 35000},
                {"id": "", "name": "ID 없음"},
            ]
        )
        assert [item["id"] for item in merged] == ["P-1", "P-2"], merged
        assert merged[0]["price_cents"] == 39000, "중복은 첫 번째 항목을 유지해야 합니다"

        print("✅ 모든 테스트 통과!")
    except Exception as exc:
        print(f"❌ 아직 통과하지 못했습니다: {exc}")
        raise SystemExit(1)
