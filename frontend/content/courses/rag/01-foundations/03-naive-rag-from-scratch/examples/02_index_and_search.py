"""색인과 검색 — 문서를 청크로 나눠 임베딩 행렬을 만들고, 질문과 가까운 청크 top-k 를 찾는다.

'벡터 DB' 가 하는 일의 핵심이 이 파일에 전부 있다: (n, d) 행렬 하나와 행렬 곱 한 번.
"""

import re
import time
from pathlib import Path

import numpy as np

from hublab import embed

# ------------------------------------------------------------ 1. 문서 → 청크
text = Path("data/handbook.txt").read_text(encoding="utf-8")
chunks = [p.strip() for p in text.split("\n\n")]  # 빈 줄 기준으로 단락을 나눈다
chunks = [c for c in chunks if len(c) >= 40]  # 제목처럼 너무 짧은 조각은 뺀다
print(f"[1] 문서 {len(text)}자 → 청크 {len(chunks)}개 (평균 {sum(map(len, chunks)) // len(chunks)}자)")
print("    예:", chunks[3].replace("\n", " / ")[:60], "…")

# ------------------------------------------------------------ 2. 청크 → 임베딩 행렬 (색인)
t0 = time.perf_counter()
index = embed.encode(chunks)  # (청크 수, 384). 이 행렬이 곧 '벡터 인덱스'다
print(f"\n[2] 색인 완료: 행렬 모양 {index.shape}, {index.nbytes / 1024:.0f} KB, {time.perf_counter() - t0:.2f}초")
print("    색인은 문서가 바뀔 때만 다시 한다. 질문이 올 때마다 하는 일이 아니다.")


# ------------------------------------------------------------ 3. 검색
def search(question: str, k: int = 3) -> list[tuple[int, float]]:
    q = embed.encode(question, kind="query")[0]  # 질문도 같은 모델로 임베딩한다
    scores = index @ q  # 모든 청크와의 코사인 유사도 (벡터가 정규화되어 있으므로 내적)
    top = np.argsort(-scores)[:k]  # 점수가 큰 순서로 k 개의 위치
    return [(int(i), float(scores[i])) for i in top]


def title(i: int) -> str:
    return chunks[i].split("\n")[0]


def bigrams(s: str) -> set[str]:
    out: set[str] = set()
    for w in re.findall(r"[0-9A-Za-z가-힣]+", s):
        out |= {w[i : i + 2] for i in range(len(w) - 1)} or {w}
    return out


def keyword_top1(question: str) -> str:
    """1강의 글자 겹침 검색. 비교용."""
    q = bigrams(question)
    scores = [len(q & bigrams(c)) for c in chunks]
    return title(int(np.argmax(scores))) if max(scores) > 0 else "(없음)"


print("\n[3] 질문별 검색 결과 (임베딩 top-3 / 글자 겹침 1위)")
questions = [
    ("아이디가 잠겼는데 어떻게 풀어요?", "[계정과 비밀번호]"),
    ("주말에도 문의할 수 있나요?", "[고객센터 운영 시간]"),
    ("상한 과일이 왔어요", "[교환]"),
    ("카드 말고 다른 방법으로 돈을 낼 수 있어요?", "[결제 수단]"),
    ("섬에 살면 돈을 더 내나요?", "[배송비]"),
    ("마일리지 유효기간", "[적립금]"),
]
for question, gold in questions:
    hits = search(question)
    names = [title(i) for i, _ in hits]
    rank = names.index(gold) + 1 if gold in names else None
    print(f"\n  Q. {question}   (정답 청크: {gold})")
    for i, s in hits:
        print(f"     {s:.3f}  {title(i)}")
    print(f"     → 임베딩: 정답이 {f'{rank}위' if rank else 'top-3 밖'} / 글자 겹침 1위: {keyword_top1(question)}")

print("""
[4] 관찰
 - 앞의 네 질문: 문서와 낱말이 거의 겹치지 않는데도 임베딩은 정답 청크를 1위로 찾는다.
   글자 겹침 검색은 엉뚱한 청크를 고르거나 아무것도 찾지 못한다.
 - 1위와 2위의 점수 차이는 0.01~0.05 정도로 작다. 순위가 중요하고 절댓값은 덜 중요하다.
 - '섬에 살면' 질문은 정답이 1위가 아니라 2위다. 그래서 1개가 아니라 k 개를 가져온다.
   k 를 늘리면 정답을 놓칠 확률이 줄지만, 관계없는 청크도 함께 프롬프트에 들어간다.
 - '마일리지' 는 문서의 '적립금' 과 같은 뜻인데도 top-3 에 들지 못했다. 임베딩 검색도 틀린다.
   작은 모델일수록, 질문이 짧을수록 자주 틀린다. 이것을 줄이는 방법들이 이 코스의 나머지다.""")
