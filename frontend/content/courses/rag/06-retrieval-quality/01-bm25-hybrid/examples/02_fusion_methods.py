"""점수 융합 비교 — 원점수, Min-Max, RRF.

dense 점수는 0~1, BM25 점수는 수십 규모다.
그대로 더하면 BM25가 순위를 지배한다.
"""

DENSE = {"a": 0.90, "b": 0.80, "c": 0.70, "d": 0.60}
BM25 = {"b": 30.0, "c": 25.0, "a": 5.0, "d": 1.0}


def rank(scores):
    return sorted(scores, key=lambda doc: (-scores[doc], doc))


def minmax(scores):
    lo, hi = min(scores.values()), max(scores.values())
    if hi == lo:
        return {doc: 0.0 for doc in scores}
    return {doc: (value - lo) / (hi - lo) for doc, value in scores.items()}


def rrf(rankings, k=60):
    fused: dict[str, float] = {}
    for ranking in rankings:
        for rank_no, doc in enumerate(ranking, start=1):
            fused[doc] = fused.get(doc, 0.0) + 1.0 / (k + rank_no)
    return fused


dense_rank = rank(DENSE)
bm25_rank = rank(BM25)

print("[1] 각 검색의 순위")
print("  dense:", dense_rank)
print("  BM25 :", bm25_rank)

print("\n[2] 원점수 합 — BM25 스케일이 지배")
raw = {doc: DENSE[doc] + BM25[doc] for doc in DENSE}
for doc in rank(raw):
    print(f"  {doc}: dense {DENSE[doc]:.2f} + bm25 {BM25[doc]:5.1f} = {raw[doc]:6.2f}")

print("\n[3] Min-Max 정규화 후 합")
dn, bn = minmax(DENSE), minmax(BM25)
norm = {doc: dn[doc] + bn[doc] for doc in DENSE}
for doc in rank(norm):
    print(f"  {doc}: {dn[doc]:.2f} + {bn[doc]:.2f} = {norm[doc]:.2f}")

print("\n[4] RRF — 순위만 사용")
fused = rrf([dense_rank, bm25_rank])
for doc in rank(fused):
    print(f"  {doc}: {fused[doc]:.4f}")

print("\n[5] 가중 RRF (BM25 2배)")
weighted: dict[str, float] = {}
for ranking, weight in ((dense_rank, 1.0), (bm25_rank, 2.0)):
    for rank_no, doc in enumerate(ranking, start=1):
        weighted[doc] = weighted.get(doc, 0.0) + weight / (60 + rank_no)
for doc in rank(weighted):
    print(f"  {doc}: {weighted[doc]:.4f}")

print("""
[읽을 것]
 - 원점수 합에서는 BM25 30점을 받은 b가 압도한다. dense 1등 a는 3위로 밀린다.
 - Min-Max 는 범위를 맞추지만 질의별 점수 분포 차이를 없앤다. 두 검색의 1등이 모두 1이 된다.
 - RRF 는 두 검색의 1·2등을 함께 평가해 a와 b를 상위에 올린다. 점수 스케일 문제가 없다.
 - 가중 RRF 는 정확 토큰이 중요한 도메인에서 BM25 비중을 높이는 식으로 조정한다.
 - 가중치는 검증셋으로 정한다. 감으로 올리면 특정 질의 유형에 과적합된다.""")
