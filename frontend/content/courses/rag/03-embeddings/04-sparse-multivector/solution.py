"""실습: BM25 점수, ColBERT MaxSim, RRF 융합

1. bm25_scores(query_tokens, docs_tokens, k1=1.5, b=0.75)
   문서별 BM25 점수를 (n,) numpy 배열로 돌려줍니다.
   - N = 문서 수, avgdl = 평균 문서 길이(토큰 수)
   - 각 질의 토큰 t 에 대해:
       df = t 를 포함한 문서 수
       idf = log(1 + (N - df + 0.5) / (df + 0.5))
       tf = 문서에서 t 의 빈도
       norm = k1 * (1 - b + b * len(doc) / avgdl)
       score += idf * tf * (k1 + 1) / (tf + norm)
   - df 가 0인 토큰은 건너뜁니다. 질의에 같은 토큰이 두 번 있으면 두 번 더합니다.
   - docs_tokens 가 비면 빈 배열을 돌려줍니다.

2. maxsim(query_token_vecs, doc_token_vecs)
   질의 토큰마다 문서 토큰과의 내적 최댓값을 구해 모두 더한 float.
   두 입력은 (토큰 수, 차원) 배열이며 정규화되어 있다고 가정합니다.
   어느 한쪽이 비면 0.0.

3. rrf_fuse(rankings, k=60, weights=None)
   rankings: 검색기별 문서 ID 순위 리스트의 리스트(1위부터).
   weights: 검색기별 가중치, 없으면 모두 1.0.
   각 문서 점수 = sum(weights[r] / (k + rank)).
   점수 내림차순, 동점이면 문서 ID 오름차순으로 정렬한 리스트를 돌려줍니다.
"""

import math

import numpy as np
from hublab import embed


def bm25_scores(query_tokens: list[str], docs_tokens: list[list[str]], k1: float = 1.5, b: float = 0.75) -> np.ndarray:
    n = len(docs_tokens)
    if n == 0:
        return np.zeros(0)
    avgdl = sum(len(d) for d in docs_tokens) / n
    scores = np.zeros(n, dtype=float)
    for term in query_tokens:
        df = sum(1 for d in docs_tokens if term in d)
        if df == 0:
            continue
        idf = math.log(1 + (n - df + 0.5) / (df + 0.5))
        for i, doc in enumerate(docs_tokens):
            tf = doc.count(term)
            if tf == 0:
                continue
            norm = k1 * (1 - b + b * len(doc) / avgdl)
            scores[i] += idf * tf * (k1 + 1) / (tf + norm)
    return scores


def maxsim(query_token_vecs, doc_token_vecs) -> float:
    q = np.asarray(query_token_vecs, dtype=float)
    d = np.asarray(doc_token_vecs, dtype=float)
    if q.size == 0 or d.size == 0:
        return 0.0
    return float(sum(np.max(d @ qt) for qt in q))


def rrf_fuse(rankings: list[list[int]], k: int = 60, weights: list[float] | None = None) -> list[int]:
    weights = weights or [1.0] * len(rankings)
    score: dict[int, float] = {}
    for ranking, weight in zip(rankings, weights):
        for rank, doc_id in enumerate(ranking, start=1):
            score[doc_id] = score.get(doc_id, 0.0) + weight / (k + rank)
    return sorted(score, key=lambda doc_id: (-score[doc_id], doc_id))


def mock_encode(texts, kind: str = "passage"):
    return embed.encode(texts, kind=kind, backend="hash")


if __name__ == "__main__":
    docs = [["반품", "배송비"], ["반품", "교환"], ["배송비"]]
    print("BM25:", bm25_scores(["배송비"], docs))
    print("MaxSim:", maxsim(np.array([[1.0, 0.0]]), np.array([[1.0, 0.0], [0.0, 1.0]])))
    print("RRF:", rrf_fuse([[1, 2, 3], [2, 1, 3]]))

    # ------------------------------------------------------------------ 자가 채점
    # 1) BM25
    docs = [["반품", "배송비"], ["반품", "반품", "교환"], ["배송비"]]
    s = bm25_scores(["배송비"], docs)
    assert s.shape == (3,), f"문서 수만큼 점수: {s.shape}"
    assert s[2] > s[0] > s[1] == 0.0, f"짧은 문서가 길이 정규화로 더 높고, 없는 문서는 0: {s}"
    rare = bm25_scores(["E4021"], [["E4021", "오류"], ["반품", "배송비"], ["교환"]])
    assert rare[0] > 0 and rare[1] == rare[2] == 0, f"희귀 토큰은 포함 문서만 점수를 받습니다: {rare}"
    dup = bm25_scores(["반품", "반품"], docs)
    once = bm25_scores(["반품"], docs)
    assert np.allclose(dup, once * 2), f"질의에 같은 토큰이 두 번이면 두 번 더합니다: {dup} vs {once}"
    assert len(bm25_scores(["반품"], [])) == 0, "문서가 없으면 빈 배열"

    # 2) MaxSim
    q = np.array([[1.0, 0.0], [0.0, 1.0]])
    full = np.array([[1.0, 0.0], [0.0, 1.0]])
    partial = np.array([[1.0, 0.0], [0.7, -0.7]])
    assert abs(maxsim(q, full) - 2.0) < 1e-9, f"두 질의 토큰이 모두 맞으면 2: {maxsim(q, full)}"
    assert abs(maxsim(q, partial) - 1.0) < 1e-9, f"두 번째 질의 토큰의 최대 내적이 0: {maxsim(q, partial)}"
    assert maxsim(np.empty((0, 2)), full) == 0.0, "빈 질의는 0.0"
    assert maxsim(q, np.empty((0, 2))) == 0.0, "빈 문서는 0.0"

    # 3) RRF
    assert rrf_fuse([[1, 2, 3], [2, 1, 3]], k=60) == [1, 2, 3], "동점이면 ID 오름차순"
    assert rrf_fuse([[1, 2], [3, 4]], k=60) == [1, 3, 2, 4], "한 검색기에만 있어도 포함되고 동점은 ID 순"
    a = rrf_fuse([[1, 2, 3], [2, 1, 3]], k=60, weights=[2.0, 1.0])
    assert a[0] == 1 and a[1] == 2, f"가중치를 주면 1위가 더 강해집니다: {a}"
    assert rrf_fuse([], k=60) == [], "검색기가 없으면 빈 리스트"

    # 실제 해시 임베딩과 BM25를 RRF로 합쳐 보기
    texts = ["반품 배송비 6,000원", "교환은 14일 이내", "환불은 3일 이내"]
    vecs = mock_encode(texts)
    qv = mock_encode("반품 배송비", kind="query")[0]
    dense_rank = list(np.argsort(-(vecs @ qv), kind="stable"))
    bm_rank = list(np.argsort(-bm25_scores(["반품", "배송비"], [t.split() for t in texts]), kind="stable"))
    fused = rrf_fuse([bm_rank, dense_rank])
    assert set(fused) == {0, 1, 2}, fused

    print("✅ 모든 테스트 통과!")
