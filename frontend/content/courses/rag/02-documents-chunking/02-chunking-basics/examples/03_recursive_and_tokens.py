"""재귀 문자 분할과 토큰 기준 분할 — '자를 곳을 고르는' 청킹.

고정 크기는 아무 데서나 자른다. 재귀 분할은 큰 경계부터 시도한다:
  빈 줄(문단) → 줄바꿈 → 문장 끝 → 띄어쓰기 → (어쩔 수 없으면) 글자
조각이 크기 제한에 들어갈 때까지만 더 잘게 내려간다.
"""

import os
import re
from pathlib import Path

from langchain_text_splitters import RecursiveCharacterTextSplitter
from tokenizers import Tokenizer

text = Path("data/policy.txt").read_text(encoding="utf-8")
SEPARATORS = ["\n\n", "\n", ". ", " ", ""]


def split_keep(text: str, sep: str) -> list[str]:
    """sep 로 나누되 구분자를 앞 조각 끝에 붙여 둔다. 이어 붙이면 원문이 그대로 나온다."""
    parts = text.split(sep)
    return [p + sep for p in parts[:-1]] + ([parts[-1]] if parts[-1] else [])


def recursive_split(text: str, chunk_size: int, separators: list[str] = SEPARATORS, length=len) -> list[str]:
    if length(text) <= chunk_size:
        return [text] if text else []
    sep, rest = separators[0], separators[1:]
    if sep == "":  # 마지막 수단: 글자 단위로 자른다
        pieces, cur = [], ""
        for ch in text:
            if cur and length(cur + ch) > chunk_size:
                pieces.append(cur)
                cur = ""
            cur += ch
        return pieces + [cur]
    small: list[str] = []
    for part in split_keep(text, sep):  # 1) 지금 구분자로 나누고
        small += [part] if length(part) <= chunk_size else recursive_split(part, chunk_size, rest, length)  # 2) 큰 것만 더 잘게
    merged, cur = [], ""
    for piece in small:  # 3) 이웃한 작은 조각을 크기 제한까지 다시 합친다
        if cur and length(cur + piece) > chunk_size:
            merged.append(cur)
            cur = ""
        cur += piece
    return merged + ([cur] if cur else [])


def preview(chunks: list[str], n: int = 5) -> None:
    for i, c in enumerate(chunks[:n]):
        one = c.strip().replace("\n", "⏎")
        print(f"   [{i}] {len(c):>3}자  {one[:30]} … {one[-26:]}")
    if len(chunks) > n:
        print(f"   … (전체 {len(chunks)}개)")


# ------------------------------------------------------------ 1. 고정 크기와 비교
sentences = [s.strip() for s in re.split(r"(?<=[.])\s+|\n+", text) if len(s.strip()) > 10]


def broken(chunks: list[str]) -> int:
    return sum(not any(s in c for c in chunks) for s in sentences)


fixed = [text[i : i + 200] for i in range(0, len(text), 200)]
rec = recursive_split(text, 200)
print("[1] 같은 200자 제한")
print(f"    고정 크기 : 조각 {len(fixed)}개, 갈라진 문장 {broken(fixed)}개")
print(f"    재귀 분할 : 조각 {len(rec)}개, 갈라진 문장 {broken(rec)}개  (겹침 없이)")
preview(rec)
print("    조각의 끝이 문단 끝이나 문장 끝이다. 이어 붙이면 원문과 같은가:", "".join(rec) == text)
print("    단, [2]·[3] 의 끝을 보라. 다음 절의 제목('3. 반품할 수 없는 경우')이 앞 조각 끝에 붙어 본문과 떨어졌다.")
print("    재귀 분할은 '글자 모양'의 경계만 안다. 제목과 본문이 한 묶음이라는 것은 모른다 → 구조 기반 청킹(다음 강의).")

# ------------------------------------------------------------ 2. 재귀가 내려가는 모습
long_para = next(p for p in text.split("\n\n") if len(p) > 300)
print(f"\n[2] 가장 긴 문단({len(long_para)}자)은 문단 경계로는 200자에 맞출 수 없다 → 문장 경계로 내려간다")
for c in recursive_split(long_para, 200):
    print(f"    {len(c):>3}자  …{c.strip()[-32:]}")

# ------------------------------------------------------------ 3. 라이브러리와 비교
lc = RecursiveCharacterTextSplitter(chunk_size=200, chunk_overlap=0, separators=SEPARATORS).split_text(text)
print(f"\n[3] LangChain RecursiveCharacterTextSplitter (같은 설정) → 조각 {len(lc)}개")
preview(lc, 4)
tiny = [c for c in lc if len(c) < 20]
print(f"    세부 동작은 구현마다 다르다. 여기서는 제목만 홀로 남은 조각이 {len(tiny)}개 생겼다: {tiny[:3]}")
print("    '2. 반품 배송비' 만 담긴 조각은 검색에 걸리기만 하고 답할 내용이 없다. 라이브러리 결과도 눈으로 확인해야 한다.")

# ------------------------------------------------------------ 4. 글자 수가 아니라 토큰 수로
tok = Tokenizer.from_file(os.environ["HUB_MODEL_DIR"] + "/multilingual-e5-small/tokenizer.json")


def n_tokens(s: str) -> int:
    return len(tok.encode(s, add_special_tokens=False).ids)


korean = "반품 상품이 물류센터에 도착하면 영업일 기준 2일 안에 검수를 마칩니다."
english = "Returned items are inspected within two business days of arrival."
code = "SELECT order_id, SUM(amount) FROM refunds WHERE status = 'done' GROUP BY 1;"
print("\n[4] 같은 글자 수라도 토큰 수는 글의 종류에 따라 다르다 (임베딩 모델의 토크나이저 기준)")
for name, s in [("한국어", korean), ("영어", english), ("SQL", code)]:
    print(f"    {name:<4} {len(s):>3}자 = {n_tokens(s):>3} 토큰  (글자당 {n_tokens(s) / len(s):.2f})")
print("    모델의 한계(임베딩 512 토큰, LLM 컨텍스트)와 비용은 모두 토큰으로 센다. 그래서 길이도 토큰으로 재는 편이 안전하다.")
print("    토크나이저는 모델마다 다르다. 같은 한국어 문장이 다른 모델에서는 두 배 가까운 토큰이 되기도 한다. 쓰는 모델의 것으로 센다.")

by_tokens = recursive_split(text, 120, length=n_tokens)  # 길이 함수만 바꾸면 토큰 기준 분할이 된다
print(f"\n    토큰 120개 제한으로 분할 → 조각 {len(by_tokens)}개")
print("    조각별 토큰 수:", [n_tokens(c) for c in by_tokens])
print("    조각별 글자 수:", [len(c) for c in by_tokens])

# ------------------------------------------------------------ 5. 크기를 바꾸면
print("\n[5] 크기에 따른 변화 (재귀 분할, 글자 기준)")
print("    크기 | 조각 수 | 평균 글자 | 최대 토큰 | 갈라진 문장")
for size in [60, 120, 200, 400, 800]:
    cs = recursive_split(text, size)
    print(f"    {size:>4} | {len(cs):>7} | {sum(map(len, cs)) // len(cs):>9} | {max(map(n_tokens, cs)):>9} | {broken(cs):>6}")
print("""    작게: 조각 하나가 한 가지 사실만 담아 검색은 정밀해지지만, 문장이 갈라지고 앞뒤 맥락이 사라진다.
    크게: 맥락은 충분하지만 여러 주제가 섞여 검색이 무뎌지고, 프롬프트에 관계없는 글이 많이 들어간다.
    최대 토큰 열을 보라. 이 토크나이저로 한국어 800자는 300 토큰을 넘는다. 1,500자쯤이면 임베딩 모델의 한계(512)를 넘어 뒷부분이 잘린다.""")
