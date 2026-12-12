"""표를 텍스트로 — 표는 '칸의 위치'가 뜻이다. 한 줄로 펴면 뜻이 사라진다.

같은 표를 네 가지 방식으로 텍스트로 바꿔 보고, 표가 커졌을 때 각 방식의 토큰 수를 비교한다.
"""

from pathlib import Path

from bs4 import BeautifulSoup

import tiktoken

soup = BeautifulSoup(Path("data/help_page.html").read_text(encoding="utf-8"), "lxml")
table = soup.find("table")


def cell(el) -> str:
    return " ".join(el.get_text(" ").split())


header = [cell(th) for th in table.find_all("th")]
rows = [[cell(td) for td in tr.find_all("td")] for tr in table.find_all("tr") if tr.find("td")]
print("머리글:", header)
print("행    :", rows)

# ------------------------------------------------------------ 1. 한 줄로 펴기 (get_text 의 결과)
flat = " ".join(header + [c for r in rows for c in r])
print("\n[1] 한 줄로 펴기")
print("   ", flat)
print("    → '2%' 가 골드의 적립률이라는 것은 '네 칸마다 줄이 바뀐다'는 것을 아는 사람만 읽을 수 있다.")

# ------------------------------------------------------------ 2. 마크다운 표
md = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
md += ["| " + " | ".join(r) + " |" for r in rows]
markdown = "\n".join(md)
print("\n[2] 마크다운 표 (표 전체를 한 청크로 유지할 때)")
print(markdown)
print("    → LLM 은 마크다운 표를 잘 읽는다. 표가 작으면 이 형태로 통째로 넣는 것이 가장 좋다.")

# ------------------------------------------------------------ 3. 행 단위 문장 (머리글을 행마다 반복)
sentences = [", ".join(f"{h}: {v}" for h, v in zip(header, r)) for r in rows]
print("\n[3] 행마다 '머리글: 값' 으로 풀기 (표가 커서 행 단위로 잘라야 할 때)")
for s in sentences:
    print("   ", s)
print("    → 행 하나만 떼어 놓아도 뜻이 통한다. 수백 행짜리 표는 이렇게 해야 검색된 행만 프롬프트에 넣을 수 있다.")

# ------------------------------------------------------------ 4. 머리글 없이 행만 자르면?
bare = [" ".join(r) for r in rows]
print("\n[4] 흔한 실수: 머리글 없이 행만 잘라 청크로 만들기")
for s in bare:
    print("   ", s)
print("    → '골드 30만 원 이상 2% 매달 쿠폰 2장' 에서 2% 가 무엇의 비율인지 알 수 없다.")

# ------------------------------------------------------------ 5. 표가 커지면: 토큰 수 비교
enc = tiktoken.get_encoding("cl100k_base")
big = [[f"상품{i:03d}", f"{(i * 37) % 90 + 10},000원", f"{i % 5 + 1}%", "무료" if i % 3 == 0 else "3,000원"] for i in range(200)]
big_header = ["상품명", "가격", "적립률", "배송비"]
as_markdown = "\n".join(["| " + " | ".join(big_header) + " |"] + ["| " + " | ".join(r) + " |" for r in big])
as_sentences = [", ".join(f"{h}: {v}" for h, v in zip(big_header, r)) for r in big]
n_md = len(enc.encode(as_markdown))
n_row = len(enc.encode(as_sentences[0]))
print("\n[5] 200행짜리 가격표라면")
print(f"    마크다운 표 전체: {n_md:,} 토큰 → 질문 하나에 표 전체를 프롬프트에 넣어야 한다")
print(f"    행 단위 문장   : 행 하나에 약 {n_row} 토큰 → 검색된 5행만 넣으면 약 {n_row * 5} 토큰")
print(f"    행 단위 전체 합: {sum(len(enc.encode(s)) for s in as_sentences):,} 토큰 (머리글을 반복한 만큼 색인은 커진다)")
print("    작은 표는 통째로, 큰 표는 머리글을 붙인 행 단위로. '합계·평균' 같은 계산 질문은 어느 쪽도 아니고 SQL 이 맞다.")
