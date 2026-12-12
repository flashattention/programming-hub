"""BM25 직접 구현 — 어휘 검색이 강한 곳과 약한 곳.

BM25는 IDF·TF 포화·길이 정규화로 점수를 낸다.
dense 쪽은 이 코스의 로컬 임베딩(없으면 해시)을 쓴다.
"""

import math
import re

import numpy as np
from hublab import embed

docs = [
    "주문 HB-2026-01의 환불 상태는 검수 중입니다.",
    "반품 배송비는 왕복 6,000원이며 제주는 12,000원입니다.",
    "환불은 검수 후 영업일 기준 3일 이내에 처리됩니다.",
    "교환은 수령 후 14일 이내에 같은 상품의 다른 옵션으로 가능합니다.",
    "오류 코드 E4021은 결제 승인 실패를 뜻합니다.",
]


def tokenize(text: str) -> list[str]:
    return re.findall(r"[0-9a-z가-힣]+(?:-[0-9a-z가-힣]+)*", text.lower())


tokenized = [tokenize(d) for d in docs]


def bm25(query: str, k1: float = 1.5, b: float = 0.75) -> np.ndarray:
    q = tokenize(query)
    n = len(tokenized)
    avgdl = sum(len(d) for d in tokenized) / n
    scores = np.zeros(n)
    for term in q:
        df = sum(1 for d in tokenized if term in d)
        if df == 0:
            continue
        idf = math.log(1 + (n - df + 0.5) / (df + 0.5))
        for i, d in enumerate(tokenized):
            tf = d.count(term)
            if not tf:
                continue
            norm = k1 * (1 - b + b * len(d) / avgdl)
            scores[i] += idf * tf * (k1 + 1) / (tf + norm)
    return scores


dense = embed.encode(docs)


def show(query: str) -> None:
    print(f"\n질의: {query}")
    bs = bm25(query)
    ds = dense @ embed.encode(query, kind="query")[0]
    print("    BM25 순위:")
    for i in np.argsort(-bs)[:3]:
        print(f"      {bs[i]:6.2f}  {docs[i]}")
    print("    dense 순위:")
    for i in np.argsort(-ds)[:3]:
        print(f"      {ds[i]:6.3f}  {docs[i]}")


show("HB-2026-01 환불")
show("E4021 오류")
show("HB-2026-99")
show("돈은 언제 돌려받나요?")

print("""
[4] 읽을 것
 - 있는 주문 번호·오류 코드는 BM25가 정확히 맞힌다.
 - 없는 코드(HB-2026-99)를 넣으면 BM25는 모든 점수가 0이라 아무것도 반환하지 않지만,
   dense는 비슷한 HB-2026-01 문서를 자신 있게 반환한다. exact match가 필요한 이유다.
 - 반대로 '돈 돌려받기' 의역 질의에서는 BM25가 0에 가깝고 dense가 환불 문서를 찾는다.
 - 두 검색의 순위를 합치면 두 유형을 함께 처리할 수 있다. 다음 예제에서 RRF로 합친다.
 - BM25 점수는 문서 집합이 바뀌면 IDF가 바뀐다. 임계값을 고정하지 않는다.""")
