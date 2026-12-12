"""실습: 검색 품질 지표와 파레토 프런티어

1. recall_at_k(ranked_ids, relevant_ids, k)
   top-k 와 정답 집합의 교집합 크기를 |relevant| 로 나눈 float.
   relevant 가 비면 0.0.

2. mrr(ranked_ids, relevant_ids)
   첫 정답의 순위 역수. 정답이 없으면 0.0.

3. ndcg_at_k(ranked_ids, relevant_ids, k)
   이진 관련도 기준 nDCG@k.
   - DCG = sum(1 / log2(rank+1)) for rank 1..k, 정답인 경우만
   - IDCG = sum(1 / log2(i+1)) for i=1..min(|relevant|, k)
   - IDCG 가 0이면 0.0

4. percentile(values, p)
   numpy percentile(선형 보간)을 float 로 돌려줍니다. 빈 입력이면 0.0.

5. pareto_frontier(points)
   points: [(latency_ms, recall), ...] 리스트.
   지연 오름차순으로 보며, recall 이 지금까지의 최댓값보다 큰 점만 남깁니다.
   - 같은 지연에 여러 점이 있으면 recall 이 가장 큰 점만 남습니다.
   - 반환: [(latency_ms, recall), ...] — 지연 오름차순.
   - 빈 입력이면 [].
"""

import math

import numpy as np
from hublab import embed


def recall_at_k(ranked_ids, relevant_ids, k: int) -> float:
    relevant = set(relevant_ids)
    if not relevant or k <= 0:
        return 0.0
    return len(set(list(ranked_ids)[:k]) & relevant) / len(relevant)


def mrr(ranked_ids, relevant_ids) -> float:
    relevant = set(relevant_ids)
    for rank, doc_id in enumerate(ranked_ids, start=1):
        if doc_id in relevant:
            return 1.0 / rank
    return 0.0


def ndcg_at_k(ranked_ids, relevant_ids, k: int) -> float:
    relevant = set(relevant_ids)
    if not relevant or k <= 0:
        return 0.0
    dcg = sum(1.0 / math.log2(rank + 1) for rank, doc in enumerate(list(ranked_ids)[:k], start=1) if doc in relevant)
    ideal = sum(1.0 / math.log2(i + 1) for i in range(1, min(len(relevant), k) + 1))
    return dcg / ideal if ideal else 0.0


def percentile(values, p: float) -> float:
    if len(values) == 0:
        return 0.0
    return float(np.percentile(values, p))


def pareto_frontier(points: list[tuple[float, float]]) -> list[tuple[float, float]]:
    by_latency: dict[float, float] = {}
    for latency, recall in points:
        by_latency[latency] = max(by_latency.get(latency, -1.0), recall)
    front = []
    best_recall = -1.0
    for latency in sorted(by_latency):
        recall = by_latency[latency]
        if recall > best_recall:
            front.append((latency, recall))
            best_recall = recall
    return front


def mock_encode(texts, kind: str = "passage"):
    return embed.encode(texts, kind=kind, backend="hash")


if __name__ == "__main__":
    print("recall:", recall_at_k([0, 1, 2], [1, 5], 3))
    print("mrr:", mrr([0, 1, 2], [1, 5]))
    print("ndcg:", ndcg_at_k([0, 1, 2], [1, 5], 3))
    print("p95:", percentile([1, 2, 3, 4], 95))
    print("pareto:", pareto_frontier([(10, 0.8), (20, 0.9), (30, 0.88)]))

    # ------------------------------------------------------------------ 자가 채점
    # 1) recall
    assert recall_at_k([0, 1, 2, 3], [1, 3], 2) == 0.5, "top-2 에 1만 있음"
    assert recall_at_k([0, 1, 2, 3], [1, 3], 4) == 1.0, "top-4 에 둘 다"
    assert recall_at_k([0, 1], [], 2) == 0.0, "정답이 없으면 0.0"
    assert recall_at_k([0, 1], [0], 0) == 0.0, "k=0 이면 0.0"

    # 2) MRR
    assert mrr([5, 2, 9], [2, 9]) == 0.5, "첫 정답 2위"
    assert mrr([5, 2, 9], [9]) == 1 / 3, "첫 정답 3위"
    assert mrr([5, 2, 9], [7]) == 0.0, "정답 없음"

    # 3) nDCG
    assert ndcg_at_k([1, 2, 3], [1, 2], 3) == 1.0, "정답이 1,2위면 1.0"
    assert ndcg_at_k([3, 2, 1], [1, 2], 3) < ndcg_at_k([1, 2, 3], [1, 2], 3), "정답이 아래면 nDCG 하락"
    assert ndcg_at_k([1, 2, 3], [], 3) == 0.0, "정답 없으면 0.0"
    assert ndcg_at_k([1, 2, 3], [1, 9], 1) == 1.0, "k=1 에 정답이 있으면 1.0"

    # 4) percentile
    assert percentile([1, 2, 3, 4], 50) == 2.5, percentile([1, 2, 3, 4], 50)
    assert percentile([1, 2, 3, 4], 0) == 1.0 and percentile([1, 2, 3, 4], 100) == 4.0
    assert abs(percentile([1, 2, 3, 4], 95) - 3.85) < 1e-9, percentile([1, 2, 3, 4], 95)
    assert percentile([], 95) == 0.0, "빈 입력은 0.0"

    # 5) 파레토
    pts = [(10, 0.80), (20, 0.90), (20, 0.85), (30, 0.88), (40, 0.95)]
    assert pareto_frontier(pts) == [(10, 0.80), (20, 0.90), (40, 0.95)], pareto_frontier(pts)
    assert pareto_frontier([]) == [], "빈 입력"
    assert pareto_frontier([(5, 0.9)]) == [(5, 0.9)], "점 하나"

    # 실제 임베딩 결과에 지표 적용
    docs = ["반품은 7일 이내입니다.", "배송비는 6,000원입니다.", "환불은 3일 이내입니다."]
    vecs = mock_encode(docs)
    q = mock_encode("반품 기간", kind="query")[0]
    ranked = list(np.argsort(-(vecs @ q), kind="stable"))
    assert recall_at_k(ranked, [0], 3) == 1.0 and mrr(ranked, [0]) == 1.0, ranked

    print("✅ 모든 테스트 통과!")
