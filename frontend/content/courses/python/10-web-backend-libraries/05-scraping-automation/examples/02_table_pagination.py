"""예제 2: 표 파싱, 다음 페이지 링크, 중복 제거"""

from urllib.parse import urljoin

from bs4 import BeautifulSoup

BASE = "https://shop.example/orders"
PAGE_1 = """
<html><body>
<table class="orders">
  <thead><tr><th>주문</th><th>고객</th><th>금액</th><th>상태</th></tr></thead>
  <tbody>
    <tr><td>ORD-1</td><td>김하늘</td><td>12,000원</td><td>결제 완료</td></tr>
    <tr><td>ORD-2</td><td>이바다</td><td>8,000원</td><td>배송 중</td></tr>
  </tbody>
</table>
<a rel="next" href="/orders?page=2">다음</a>
</body></html>
"""
PAGE_2 = """
<html><body>
<table class="orders">
  <tbody>
    <tr><td>ORD-2</td><td>이바다</td><td>8,000원</td><td>배송 중</td></tr>
    <tr><td>ORD-3</td><td>박달</td><td>5,000원</td><td>취소</td></tr>
    <tr><td>깨진 행</td><td>값 없음</td></tr>
  </tbody>
</table>
</body></html>
"""


def parse_amount(text: str) -> int:
    return int(text.replace(",", "").replace("원", "").strip())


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
                "amount_cents": parse_amount(cells[2]),
                "status": cells[3],
            }
        )
    return rows


def main() -> None:
    pages = [PAGE_1, PAGE_2]
    seen: dict[str, dict] = {}
    next_url = BASE

    for html in pages:
        soup = BeautifulSoup(html, "html.parser")
        for row in parse_table(html):
            seen.setdefault(row["order_id"], row)
        link = soup.select_one('a[rel="next"]')
        next_url = urljoin(BASE, link["href"]) if link else ""

    print("다음 페이지 URL:", next_url or "(없음)")
    print("중복 제거 결과:", list(seen.values()))
    assert [row["order_id"] for row in seen.values()] == ["ORD-1", "ORD-2", "ORD-3"]


if __name__ == "__main__":
    main()
