"""벡터 순위와 그래프 순위를 RRF로 합친다.

두 검색기의 점수 스케일이 달라도 순위만으로 합칠 수 있다는 점을 확인한다.
"""

VECTOR_RANKING = ["d2", "d1", "d4", "d3"]
GRAPH_RANKING = ["d1", "d4", "d2", "d5"]

VECTOR_SCORES = {"d2": 0.82, "d1": 0.78, "d4": 0.61, "d3": 0.55, "d5": 0.10}
GRAPH_SCORES = {"d1": 1.0, "d4": 0.9, "d2": 0.5, "d5": 0.4, "d3": 0.1}


def rrf(rankings, k=60):
    scores = {}
    for ranking in rankings:
        for rank, doc in enumerate(ranking, start=1):
            scores[doc] = scores.get(doc, 0.0) + 1.0 / (k + rank)
    return sorted(scores.items(), key=lambda pair: (-pair[1], pair[0]))


def normalize(scores):
    lo, hi = min(scores.values()), max(scores.values())
    if hi == lo:
        return {k: 1.0 for k in scores}
    return {k: (v - lo) / (hi - lo) for k, v in scores.items()}


rrf_result = rrf([VECTOR_RANKING, GRAPH_RANKING])
print("[1] RRF 융합")
for doc, score in rrf_result:
    print(f"  {doc}  {score:.5f}")

v = normalize(VECTOR_SCORES)
g = normalize(GRAPH_SCORES)
all_docs = sorted(set(v) | set(g))
weighted = [(doc, round(0.6 * v.get(doc, 0) + 0.4 * g.get(doc, 0), 4)) for doc in all_docs]
weighted.sort(key=lambda pair: (-pair[1], pair[0]))
print("\n[2] 정규화 후 가중 합 — 벡터 0.6, 그래프 0.4")
for doc, score in weighted:
    print(f"  {doc}  {score:.4f}")

print("\n[3] 순위 비교")
print("  RRF   :", [doc for doc, _ in rrf_result])
print("  가중합:", [doc for doc, _ in weighted])
print("  벡터  :", VECTOR_RANKING)
print("  그래프:", GRAPH_RANKING)

print("\n[4] 읽을 것")
print("  - RRF는 점수 크기를 버리고 순위만 쓰므로 스케일 차이에 덜 민감하다.")
print("  - 가중 합은 정규화 방식에 따라 결과가 달라진다. 검증 세트 없이 가중치를 정하지 말 것.")
print("  - 두 목록에 없는 문서는 한쪽 점수만으로 평가되므로, 후보 합집합 정책을 정해야 한다.")
