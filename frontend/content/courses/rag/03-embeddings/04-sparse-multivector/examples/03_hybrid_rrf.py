"""BM25 + dense + RRF — 점수 스케일이 다른 두 검색기를 순위로 합친다.

BM25는 정확한 코드·용어에 강하고, dense는 의역에 강하다.
RRF는 각 검색기의 순위만 사용해 점수 스케일 문제를 피한다.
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
    "제주 지역은 일반 배송비와 반품 배송비가 모두 추가됩니다.",
]


def tokenize(text: str) -> list[str]:
    return re.findall(r"[0-9a-z가-힣]+(?:-[0-9a-z가-힣]+)*", text.lower())


tokenized = [tokenize(d) for d in docs]


def bm25(query: str, k1: float = 1.5, b: float = 0.75) -> np.ndarray:
    q = tokenize(query)
    n = len(tokenized)
    avgdl = sum(map(len, tokenized)) / n
    scores = np.zeros(n)
    for term in q:
        df = sum(1 for d in tokenized if term in d)
        if df == 0:
            continue
        idf = math.log(1 + (n - df + 0.5) / (df + 0.5))
        for i, d in enumerate(tokenized):
            tf = d.count(term)
            if tf:
                norm = k1 * (1 - b + b * len(d) / avgdl)
                scores[i] += idf * tf * (k1 + 1) / (tf + norm)
    return scores


dense = embed.encode(docs)


def rrf(rankings: list[list[int]], k: int = 60, weights: list[float] | None = None) -> list[int]:
    weights = weights or [1.0] * len(rankings)
    score: dict[int, float] = {}
    for ranking, w in zip(rankings, weights):
        for rank, doc in enumerate(ranking, start=1):
            score[doc] = score.get(doc, 0.0) + w / (k + rank)
    return sorted(score, key=lambda d: (-score[d], d))


def search(query: str) -> None:
    bs = bm25(query)
    ds = dense @ embed.encode(query, kind="query")[0]
    b_rank = [int(i) for i in np.argsort(-bs, kind="stable")]
    d_rank = [int(i) for i in np.argsort(-ds, kind="stable")]
    fused = rrf([b_rank, d_rank], weights=[1.0, 1.0])

    print(f"\n질의: {query}")
    print("    BM25 top-3 :", [(int(i), round(float(bs[i]), 2)) for i in b_rank[:3]])
    print("    dense top-3:", [(int(i), round(float(ds[i]), 3)) for i in d_rank[:3]])
    print("    RRF top-3  :", fused[:3])
    for i in fused[:3]:
        print(f"      [{i}] {docs[i]}")


search("E4021 환불")
search("돈은 언제 돌려받나요?")
search("HB-2026-99")

print("""
[4] 읽을 것
 - BM25는 코드·오류 번호가 정확히 맞는 문서를 올리고, dense는 의역 질의에서 강하다.
 - RRF는 두 순위를 합쳐 한쪽이 놓친 문서를 다른 쪽이 살린다.
 - 점수를 그대로 더하지 않는 이유: BM25는 수십, 코사인은 0~1이라 스케일이 다르다.
 - 가중치 [1,1]에서 시작해 골든셋으로 조정한다. 코드 질의가 많으면 BM25 가중을 올린다.
 - RRF는 순위만 보므로 검색기별 점수 분포가 바뀌어도 상대적으로 안정적이다.""")
