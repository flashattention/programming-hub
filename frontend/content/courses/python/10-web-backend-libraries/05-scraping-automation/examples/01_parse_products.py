"""예제 1: 상품 카드 파싱과 가격·재고 정규화"""

import re

from bs4 import BeautifulSoup

PRICE = re.compile(r"([\d,]+)\s*원")
HTML = """
<section class="products">
  <article class="product" data-id="P-100">
    <h3 class="name">  무선   키보드 </h3>
    <span class="price">39,000원</span>
  </article>
  <article class="product" data-id="P-200">
    <h3 class="name">USB-C 허브</h3>
    <span class="price">25,500원</span>
    <span class="badge">품절</span>
  </article>
  <article class="product" data-id="P-300">
    <h3 class="name">노트북 거치대</h3>
    <span class="badge">예약 판매</span>
  </article>
</section>
"""


def parse_price(text: str | None) -> int | None:
    if not text:
        return None
    match = PRICE.search(text)
    if match is None:
        return None
    return int(match.group(1).replace(",", ""))


def parse_card(card) -> dict:
    name_el = card.select_one("h3.name")
    price_el = card.select_one("span.price")
    badge = card.select_one("span.badge")
    name = " ".join(name_el.get_text(" ", strip=True).split()) if name_el else None
    return {
        "id": card.get("data-id"),
        "name": name,
        "price_cents": parse_price(price_el.get_text(" ", strip=True) if price_el else None),
        "in_stock": badge is None,
    }


def main() -> None:
    soup = BeautifulSoup(HTML, "html.parser")
    items = [parse_card(card) for card in soup.select("article.product")]
    for item in items:
        print(item)

    assert items[0]["price_cents"] == 39000
    assert items[2]["price_cents"] is None
    assert items[1]["in_stock"] is False
    print("파싱한 상품 수:", len(items))


if __name__ == "__main__":
    main()
