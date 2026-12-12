"""구조 기반 청킹 — 마크다운 제목으로 자르고, 제목 경로를 청크에 남긴다.

재귀 분할은 '빈 줄'과 '줄바꿈'만 안다. 그래서 다음 절의 제목이 앞 조각 끝에 붙는다.
문서에 제목 구조가 있으면 그 구조가 가장 좋은 경계다.
"""

import re
from pathlib import Path

from langchain_text_splitters import MarkdownHeaderTextSplitter, RecursiveCharacterTextSplitter

md = Path("data/policy.md").read_text(encoding="utf-8")

# ------------------------------------------------------------ 1. 재귀 분할의 결과를 다시 보기
rec = RecursiveCharacterTextSplitter(chunk_size=300, chunk_overlap=0, separators=["\n\n", "\n", ". ", " ", ""]).split_text(md)
print(f"[1] 재귀 분할(300자) → 조각 {len(rec)}개. 제목으로 끝나거나 제목만 있는 조각:")
for i, c in enumerate(rec):
    last = c.strip().splitlines()[-1]
    if last.startswith("#"):
        print(f"    [{i}] …{c.strip()[-60:]!r}")
print("    제목이 앞 절의 끝에 붙거나 홀로 남는다. 제목이 가리키는 본문과 같은 조각에 있어야 의미가 있다.")

# ------------------------------------------------------------ 2. 제목 단위로 자르기 (직접 구현)
HEADER = re.compile(r"^(#{1,6})\s+(.+?)\s*$")


def split_markdown(md: str, max_level: int = 3) -> list[dict]:
    """제목(#~###)을 만날 때마다 새 절을 시작한다. 각 절에 '제목 경로'를 붙인다."""
    sections, path, body, in_code = [], [], [], False

    def flush():
        text = "\n".join(body).strip()
        if text:
            sections.append({"path": [title for _, title in path], "text": text})
        body.clear()

    for line in md.splitlines():
        if line.strip().startswith("```"):  # 코드 블록 안의 '#' 은 제목이 아니다 (셸 주석, 파이썬 주석)
            in_code = not in_code
        m = None if in_code else HEADER.match(line)
        if m and len(m.group(1)) <= max_level:
            flush()
            level = len(m.group(1))
            while path and path[-1][0] >= level:  # 같거나 더 깊은 수준의 제목은 걷어 내고
                path.pop()
            path.append((level, m.group(2)))  # 새 제목을 쌓는다
        else:
            body.append(line)
    flush()
    return sections


sections = split_markdown(md)
print(f"\n[2] 제목 단위 분할 → 절 {len(sections)}개")
for s in sections:
    print(f"    {' > '.join(s['path']):<44} {len(s['text']):>4}자  {s['text'][:24].replace(chr(10), ' ')}…")
print("    '### 결제 수단별 환불' 의 경로에는 상위 제목 '4. 환불 절차와 기간' 이 함께 남는다.")
print("    표(6. 문의)와 목록(3.)이 한 절 안에 통째로 들어간다. 재귀 분할은 이것을 보장하지 못한다.")

# ------------------------------------------------------------ 3. 코드 블록을 무시하지 않으면
naive = [line for line in md.splitlines() if HEADER.match(line)]
print(f"\n[3] 코드 블록을 고려하지 않고 '#' 로 시작하는 줄을 모두 제목으로 보면 제목이 {len(naive)}개:")
print("   ", [h for h in naive if "조회" in h], "← bash 주석이 제목으로 둔갑해 절이 엉뚱하게 갈라진다")

# ------------------------------------------------------------ 4. 라이브러리
lc = MarkdownHeaderTextSplitter(headers_to_split_on=[("#", "h1"), ("##", "h2"), ("###", "h3")]).split_text(md)
print(f"\n[4] LangChain MarkdownHeaderTextSplitter → 조각 {len(lc)}개. 제목은 본문에서 빠지고 metadata 로 간다:")
for d in lc[5:8]:
    print(f"    metadata={d.metadata}\n      본문: {d.page_content[:40]!r}…")

# ------------------------------------------------------------ 5. 제목 경로를 본문 앞에 붙인다 (breadcrumb)
print("\n[5] 청크를 임베딩할 때는 제목 경로를 본문 앞에 붙인다")
s = next(s for s in sections if s["path"][-1] == "결제 수단별 환불")
print("    본문만      :", s["text"][:50], "…")
print("    경로를 붙이면:", f"[{' > '.join(s['path'])}] " + s["text"][:30], "…")
print("    본문에는 '반품' 이라는 낱말이 한 번도 없다:", "반품" not in s["text"])
print("    '반품하면 카드 취소는 언제 돼요?' 같은 질문과 이 청크를 이어 주는 것은 경로('교환·반품 정책 > 환불 절차')다.")
print("    절 안의 문장을 더 잘게 나눠도, 조각마다 같은 경로를 붙이면 '어디의 무슨 내용인지' 를 잃지 않는다.")

too_long = [s for s in sections if len(s["text"]) > 200]
print(f"\n    200자를 넘는 절: {[s['path'][-1] for s in too_long]} → 이런 절만 문장 경계로 한 번 더 나눈다 (구조 먼저, 크기는 나중)")
tiny = [s["path"][-1] for s in sections if len(s["text"]) < 100]
print(f"    100자도 안 되는 절: {tiny} → 너무 작은 절은 이웃 절과 합치는 것도 고려한다")
