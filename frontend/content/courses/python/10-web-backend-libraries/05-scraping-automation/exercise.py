"""과제: 상품 카드와 주문 표를 파싱하고 중복을 제거하세요.

1) parse_products(html) -> list[dict]
   - article.product 카드마다 다음 키를 가진 dict 를 만듭니다.
     {"id": data-id, "name": 이름, "price_cents": 가격(원 단위 int 또는 None), "in_stock": bool}
   - 이름은 앞뒤·중복 공백을 정리합니다.
   - .price 가 없으면 price_cents 는 None 입니다.
   - .badge 가 있으면 품절로 보고 in_stock 은 False 입니다.

2) parse_table(html) -> list[dict]
   - table.orders tbody tr 을 읽어
     {"order_id", "customer", "amount_cents", "status"} 를 만듭니다.
   - 셀이 4개 미만인 행은 건너뜁니다.
   - 금액의 쉼표와 "원"을 제거해 int 로 바꿉니다.

3) dedupe_items(items) -> list[dict]
   - id 가 같은 항목은 첫 번째만 남기고 순서를 유지합니다.
   - id 가 없거나 빈 문자열인 항목은 버립니다.

실행: python exercise.py
정답: solution.py
"""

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


def parse_products(html: str) -> list[dict]:
    # TODO: 카드별 이름·가격·재고를 추출하세요.
    return []


def parse_table(html: str) -> list[dict]:
    # TODO: 표 행을 레코드로 바꾸고 짧은 행은 건너뛰세요.
    return []


def dedupe_items(items: list[dict]) -> list[dict]:
    # TODO: id 기준으로 첫 항목만 남기세요.
    return []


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
