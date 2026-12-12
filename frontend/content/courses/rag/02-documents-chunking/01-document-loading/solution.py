"""실습: 도움말 페이지 파서 — HTML 을 '제목 + 절' 구조의 깨끗한 문서로 바꾸기

고객센터 도움말 페이지(HTML)를 RAG 에 넣기 좋은 구조로 파싱하세요. BeautifulSoup 을 씁니다.

1. parse_help_page(html) → {"title": str, "sections": [{"heading": str, "text": str}, ...]}
   a. 본문이 아닌 요소를 먼저 제거: script, style, nav, header, footer, aside
   b. <main> 이 있으면 그 안만, 없으면 <body> 를 본문으로 삼습니다
   c. title 은 본문의 <h1> 글 (없으면 "")
   d. 본문에서 h2, p, li, table 을 문서 순서대로 훑습니다
        - h2    : 새 절을 시작합니다. heading 은 h2 의 글
        - p     : 글을 한 줄로 추가
        - li    : "- " + 글 을 한 줄로 추가
        - table : 데이터 행(td 가 있는 tr)마다 "머리글1: 값1, 머리글2: 값2" 를 한 줄로 추가 (머리글은 th 들)
      첫 h2 보다 앞에 나온 내용은 heading 이 "" 인 절에 담습니다 (내용이 없으면 그 절은 만들지 않습니다)
   e. 절의 text 는 그 절의 줄들을 "\\n" 으로 이은 것
   모든 글은 clean() 으로 공백을 정리합니다(줄바꿈·연속 공백 → 한 칸). 표 안에 p 나 li 는 없다고 가정합니다.

2. to_chunks(doc) → list[str]
   - 절 하나가 청크 하나입니다. 각 청크 앞에 문서 제목과 절 제목을 붙입니다
   - heading 이 있으면  "[제목 > 절 제목]\\n본문"
     heading 이 "" 이면 "[제목]\\n본문"
"""

from pathlib import Path

from bs4 import BeautifulSoup

NOISE_TAGS = ["script", "style", "nav", "header", "footer", "aside"]


def clean(el) -> str:
    """요소 안의 글을 꺼내 줄바꿈·연속 공백을 한 칸으로 줄인다."""
    return " ".join(el.get_text(" ").split())


# 1. 파싱
def parse_help_page(html: str) -> dict:
    soup = BeautifulSoup(html, "lxml")
    for tag in soup(NOISE_TAGS):
        tag.decompose()
    main = soup.find("main") or soup.body
    h1 = main.find("h1")
    sections: list[dict] = []
    heading, lines = "", []

    def flush() -> None:
        if heading or lines:
            sections.append({"heading": heading, "text": "\n".join(lines)})

    for el in main.find_all(["h2", "p", "li", "table"]):
        if el.name == "h2":
            flush()
            heading, lines = clean(el), []
        elif el.name == "p":
            lines.append(clean(el))
        elif el.name == "li":
            lines.append("- " + clean(el))
        else:
            header = [clean(th) for th in el.find_all("th")]
            for tr in el.find_all("tr"):
                cells = [clean(td) for td in tr.find_all("td")]
                if cells:
                    lines.append(", ".join(f"{h}: {v}" for h, v in zip(header, cells)))
    flush()
    return {"title": clean(h1) if h1 else "", "sections": sections}


# 2. 청크 만들기
def to_chunks(doc: dict) -> list[str]:
    chunks = []
    for sec in doc["sections"]:
        label = f"{doc['title']} > {sec['heading']}" if sec["heading"] else doc["title"]
        chunks.append(f"[{label}]\n{sec['text']}")
    return chunks


if __name__ == "__main__":
    html = Path("data/help_page.html").read_text(encoding="utf-8")
    doc = parse_help_page(html)
    print("제목:", doc["title"])
    for chunk in to_chunks(doc):
        print("-" * 50)
        print(chunk)

    # ------------------------------------------------------------------ 자가 채점
    assert doc["title"] == "회원 등급 안내", f"title 은 h1 의 글이어야 합니다: {doc['title']!r}"
    heads = [s["heading"] for s in doc["sections"]]
    assert heads == ["", "등급별 혜택", "등급 유지 조건", "자주 묻는 질문"], f"절 제목 목록이 다릅니다: {heads}"
    intro, benefit, keep, faq = doc["sections"]
    assert intro["text"] == "한빛마켓은 최근 6개월 구매 금액에 따라 회원 등급을 정합니다. 등급은 매달 1일에 다시 계산합니다.", (
        f"첫 h2 앞의 문단은 heading 이 빈 절에 담고, 문단 안의 줄바꿈은 한 칸으로 줄이세요: {intro['text']!r}"
    )
    assert benefit["text"].split("\n") == [
        "등급: 일반, 구매 금액 기준: 30만 원 미만, 적립률: 1%, 무료 배송: 5만 원 이상 주문 시",
        "등급: 골드, 구매 금액 기준: 30만 원 이상, 적립률: 2%, 무료 배송: 매달 쿠폰 2장",
        "등급: VIP, 구매 금액 기준: 100만 원 이상, 적립률: 3%, 무료 배송: 모든 주문",
    ], f"표는 데이터 행마다 '머리글: 값' 을 쉼표로 이은 한 줄이어야 합니다:\n{benefit['text']}"
    assert keep["text"].split("\n") == [
        "등급은 6개월 동안 유지됩니다. 기간 안에 기준 금액을 채우지 못하면 한 단계 내려갑니다.",
        "- 취소·반품한 주문은 구매 금액에서 뺍니다.",
        "- 적립금으로 결제한 금액도 구매 금액에 포함합니다.",
    ], f"p 는 그대로, li 는 '- ' 를 붙여 한 줄씩 담으세요:\n{keep['text']}"
    everything = doc["title"] + "\n".join(s["heading"] + s["text"] for s in doc["sections"])
    for noise in ["장바구니", "쿠키", "사업자등록번호", "dataLayer", "display"]:
        assert noise not in everything, f"본문이 아닌 요소가 남아 있습니다: {noise!r} (script/style/nav/header/footer/aside 를 제거하세요)"

    # 다른 모양의 페이지: <main> 이 없고, 첫 h2 앞에 내용이 없고, h1 이 없다
    other = """<html><body>
      <nav><p>메뉴: 홈 | 고객센터</p></nav>
      <div class="content">
        <h2>배송   조회</h2>
        <p>주문 조회 화면에서
           송장 번호를 누르세요.</p>
        <div><h2>배송 지연 보상</h2>
          <table><tr><th>지연 일수</th><th>보상</th></tr>
                 <tr><td>3일 이상</td><td>적립금 2,000원</td></tr>
                 <tr><td>7일 이상</td><td>적립금 5,000원</td></tr></table>
          <ul><li>천재지변은 <b>제외</b>합니다.</li></ul>
        </div>
      </div>
      <footer><p>고객센터 1500-0000</p></footer>
    </body></html>"""
    d2 = parse_help_page(other)
    assert d2["title"] == "", "h1 이 없으면 title 은 빈 문자열입니다"
    assert d2["sections"] == [
        {"heading": "배송 조회", "text": "주문 조회 화면에서 송장 번호를 누르세요."},
        {"heading": "배송 지연 보상", "text": "지연 일수: 3일 이상, 보상: 적립금 2,000원\n지연 일수: 7일 이상, 보상: 적립금 5,000원\n- 천재지변은 제외 합니다."},
    ], f"<main> 이 없으면 <body> 전체에서, 내용이 없는 머리 절은 만들지 않습니다:\n{d2['sections']}"

    chunks = to_chunks(doc)
    assert len(chunks) == 4, "절 하나가 청크 하나입니다"
    assert chunks[0] == "[회원 등급 안내]\n" + intro["text"], f"heading 이 없으면 '[제목]\\n본문' 입니다: {chunks[0]!r}"
    assert chunks[3] == "[회원 등급 안내 > 자주 묻는 질문]\nVIP 전용 상담 전화는 평일 오전 9시부터 오후 8시까지 운영합니다.", (
        f"heading 이 있으면 '[제목 > 절 제목]\\n본문' 입니다: {chunks[3]!r}"
    )
    assert to_chunks({"title": "T", "sections": [{"heading": "H", "text": "x\ny"}]}) == ["[T > H]\nx\ny"], "to_chunks 는 인자로 받은 doc 만 사용해야 합니다"

    print("✅ 모든 테스트 통과!")
