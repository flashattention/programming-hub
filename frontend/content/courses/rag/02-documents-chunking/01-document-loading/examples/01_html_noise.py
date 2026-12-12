"""HTML 에서 본문만 꺼내기 — 태그를 벗기는 것과 '문서를 파싱하는 것'의 차이를 본다.

웹 페이지의 HTML 에는 본문보다 본문 아닌 것이 더 많다: 메뉴, 쿠키 배너, 스크립트, 바닥글.
그대로 색인하면 모든 페이지의 청크에 '홈 주문 조회 장바구니 로그인'이 섞여 들어간다.
"""

from pathlib import Path

from bs4 import BeautifulSoup

html = Path("data/help_page.html").read_text(encoding="utf-8")
print(f"[0] 원본 HTML: {len(html)}자")

# ------------------------------------------------------------ 1. 가장 흔한 방법: 태그만 벗긴다
naive = BeautifulSoup(html, "lxml").get_text()
print(f"\n[1] get_text() 그대로: {len(naive)}자 (공백 포함)")
print("    앞부분:", repr(" ".join(naive.split())[:150]))
for noise in ["장바구니", "쿠키를 사용합니다", "사업자등록번호", "등급구매 금액 기준적립률"]:
    print(f"    {'섞임' if noise in naive else '없음'}  {noise}")
print("    → 메뉴, 쿠키 배너, 바닥글이 본문과 한 덩어리가 된다. (요즘 BeautifulSoup 은 <script>·<style> 안의 코드는 빼 준다)")
print("    → 표의 칸 사이에 구분자가 없어 '등급구매 금액 기준적립률' 처럼 낱말이 붙어 버렸다.")

# ------------------------------------------------------------ 2. 본문이 아닌 요소를 먼저 지운다
soup = BeautifulSoup(html, "lxml")
for tag in soup(["script", "style", "nav", "header", "footer", "aside"]):
    tag.decompose()  # 트리에서 통째로 제거
main = soup.find("main") or soup.body  # 본문 영역이 표시되어 있으면 그것만 쓴다
cleaned = " ".join(main.get_text(" ").split())
print(f"\n[2] 잡음 요소 제거 후: {len(cleaned)}자")
print("   ", cleaned[:160], "…")
print("    → 잡음은 사라졌다. 하지만 제목·문단·표의 구분이 없는 한 줄짜리 글이 되었다.")
print("      '일반 30만 원 미만 1% … 골드 30만 원 이상 2%' 에서 어느 숫자가 어느 열인지 알 수 없다.")


# ------------------------------------------------------------ 3. 구조를 살려서 꺼낸다
def text_of(el) -> str:
    return " ".join(el.get_text(" ").split())  # 요소 안의 줄바꿈·연속 공백을 한 칸으로


lines: list[str] = []
for el in main.find_all(["h1", "h2", "h3", "p", "li", "table"]):
    if el.name in ("h1", "h2", "h3"):
        lines.append("\n" + "#" * int(el.name[1]) + " " + text_of(el))  # 제목 수준을 # 개수로 남긴다
    elif el.name == "li":
        lines.append("- " + text_of(el))
    elif el.name == "table":
        lines.append("(표: 다음 예제에서 다룬다)")
    else:
        lines.append(text_of(el))
structured = "\n".join(lines).strip()
print(f"\n[3] 구조를 살린 추출: {len(structured)}자")
print("-" * 60)
print(structured)
print("-" * 60)
print("    → 제목이 남아 있으면 다음 단계(청킹)가 '절' 단위로 자를 수 있고,")
print("      각 청크에 '어느 절의 내용인지'를 붙일 수 있다.")

# ------------------------------------------------------------ 4. 메타데이터는 본문과 따로 챙긴다
full = BeautifulSoup(html, "lxml")
meta = {"title": full.title.get_text(strip=True), "lang": full.html.get("lang"), "source": "data/help_page.html"}
print("\n[4] 메타데이터:", meta)
print(f"\n요약: 원본 {len(html)}자 → 본문 {len(structured)}자. 나머지는 검색에 방해만 되는 글자였다.")
