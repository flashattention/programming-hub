"""실습: 검색 평가와 모델 선택

1. recall_at_k(ranked_ids, relevant_ids, k)
   top-k 안의 정답 비율 = |top-k ∩ relevant| / |relevant|. relevant 가 비면 0.0.

2. mrr(ranked_ids, relevant_ids)
   첫 정답의 순위 역수(1/rank). 정답이 없으면 0.0.

3. evaluate_models(models, queries, docs, relevant, k=5)
   models: {이름: encode 함수}. encode(글 리스트, kind="passage"|"query") → (n, d) 벡터.
   각 모델에 대해 문서·질의를 임베딩하고 내적으로 순위를 매겨
   {이름: {"recall": recall@k 평균, "mrr": MRR 평균}} 을 돌려줍니다.
   relevant: 질의 순서와 같은 길이의 '정답 문서 인덱스 리스트' 리스트.

4. choose_model(results, min_recall=0.8, max_p95_ms=100)
   results: {이름: {"recall": ..., "mrr": ..., "p95_ms": ...}}.
   recall >= min_recall 이고 p95_ms <= max_p95_ms 인 모델 중
   recall 이 가장 높은 모델 이름을 돌려줍니다.
   recall 이 같으면 mrr, 그다음 p95_ms 가 낮은 쪽, 그래도 같으면 이름 사전순.
   조건을 만족하는 모델이 없으면 None.

5. storage_gb(n_vectors, dim, bytes_per_value=4)
   n_vectors × dim × bytes_per_value 바이트를 GB(10^9 바이트)로 환산한 float.
"""

import numpy as np
from hublab import embed


def recall_at_k(ranked_ids, relevant_ids, k: int) -> float:
    relevant = set(relevant_ids)
    if not relevant:
        return 0.0
    return len(set(list(ranked_ids)[:k]) & relevant) / len(relevant)


def mrr(ranked_ids, relevant_ids) -> float:
    relevant = set(relevant_ids)
    for rank, doc_id in enumerate(ranked_ids, start=1):
        if doc_id in relevant:
            return 1.0 / rank
    return 0.0


def evaluate_models(models: dict, queries: list[str], docs: list[str], relevant: list[list[int]], k: int = 5) -> dict:
    results: dict = {}
    if not queries:
        return {name: {"recall": 0.0, "mrr": 0.0} for name in models}
    for name, encode in models.items():
        D = encode(docs, kind="passage")
        Q = encode(queries, kind="query")
        ranked = np.argsort(-(Q @ D.T), axis=1)
        recalls = [recall_at_k(list(ranked[i]), relevant[i], k) for i in range(len(queries))]
        rrs = [mrr(list(ranked[i]), relevant[i]) for i in range(len(queries))]
        results[name] = {"recall": float(np.mean(recalls)), "mrr": float(np.mean(rrs))}
    return results


def choose_model(results: dict, min_recall: float = 0.8, max_p95_ms: float = 100):
    candidates = [
        name for name, row in results.items()
        if row["recall"] >= min_recall and row["p95_ms"] <= max_p95_ms
    ]
    if not candidates:
        return None
    return sorted(candidates, key=lambda n: (-results[n]["recall"], -results[n]["mrr"], results[n]["p95_ms"], n))[0]


def storage_gb(n_vectors: int, dim: int, bytes_per_value: float = 4.0) -> float:
    return float(n_vectors * dim * bytes_per_value / 1e9)


def mock_encode(texts, kind: str = "passage"):
    return embed.encode(texts, kind=kind, backend="hash")


if __name__ == "__main__":
    docs = ["반품은 7일 이내입니다.", "배송비는 6,000원입니다."]
    res = evaluate_models({"hash": mock_encode}, ["반품 기간"], docs, [[0]])
    print("평가:", res)
    print("선택:", choose_model({"a": {"recall": 0.9, "mrr": 0.8, "p95_ms": 30}}))

    # ------------------------------------------------------------------ 자가 채점
    # 1) recall@k, MRR
    ranked = [3, 1, 7, 0]
    assert recall_at_k(ranked, [1, 7], 2) == 0.5, "top-2 에 1만 있으므로 1/2"
    assert recall_at_k(ranked, [1, 7], 4) == 1.0, "top-4 에 둘 다 있다"
    assert recall_at_k(ranked, [], 3) == 0.0, "정답이 없으면 0.0"
    assert abs(mrr(ranked, [1, 7]) - 1 / 2) < 1e-9, "첫 정답이 2위이므로 1/2"
    assert abs(mrr(ranked, [7]) - 1 / 3) < 1e-9, "첫 정답이 3위이므로 1/3"
    assert mrr(ranked, [99]) == 0.0, "정답이 없으면 0.0"

    # 2) 모델 평가 — 4차원 원-핫 장난감 인코더
    docs = ["d0", "d1", "d2", "d3"]
    queries = ["q0", "q1", "q2"]
    relevant = [[0], [2], [3]]
    base = {f"d{i}": i for i in range(4)}
    base.update({"q0": 0, "q1": 2, "q2": 3})

    def make_encoder(doc_map, query_map=None):
        def enc(texts, kind="passage"):
            mapping = query_map if kind == "query" and query_map is not None else doc_map
            out = np.zeros((len(texts), 4), dtype=float)
            for row, text in enumerate(texts):
                out[row, mapping[text]] = 1.0
            return out
        return enc

    good = make_encoder(base)
    shifted = {k: (v + 1) % 4 for k, v in base.items()}
    bad = make_encoder(base, shifted)
    result = evaluate_models({"good": good, "bad": bad}, queries, docs, relevant, k=1)
    assert set(result) == {"good", "bad"}, result
    assert abs(result["good"]["recall"] - 1.0) < 1e-9 and abs(result["good"]["mrr"] - 1.0) < 1e-9, result["good"]
    assert result["bad"]["recall"] == 0.0 and result["bad"]["mrr"] < 0.5, result["bad"]

    # 3) 제약 기반 선택
    rows = {
        "fast-weak": {"recall": 0.70, "mrr": 0.60, "p95_ms": 10},
        "slow-strong": {"recall": 0.95, "mrr": 0.90, "p95_ms": 300},
        "balanced": {"recall": 0.88, "mrr": 0.80, "p95_ms": 40},
        "balanced2": {"recall": 0.88, "mrr": 0.82, "p95_ms": 35},
        "tiny": {"recall": 0.60, "mrr": 0.50, "p95_ms": 5},
    }
    assert choose_model(rows, min_recall=0.8, max_p95_ms=100) == "balanced2", "recall 0.88 동률이면 mrr 이 높은 쪽"
    assert choose_model(rows, min_recall=0.99, max_p95_ms=100) is None, "조건을 만족하는 모델이 없으면 None"
    assert choose_model(rows, min_recall=0.0, max_p95_ms=1000) == "slow-strong", "제약이 느슨하면 recall 최고"

    # 4) 저장량
    assert storage_gb(1_000_000, 384, 4) == 1.536, storage_gb(1_000_000, 384, 4)
    assert storage_gb(1_000_000, 384, 1) == 0.384, "int8"
    assert abs(storage_gb(1_000_000, 384, 1 / 8) - 0.048) < 1e-12, "binary 패킹"

    # 실제 해시 임베딩으로 평가 구조가 동작하는지
    docs = ["반품은 7일 이내입니다.", "배송비는 6,000원입니다.", "환불은 3일 이내입니다."]
    got = evaluate_models({"hash": mock_encode}, ["반품 기간", "환불 기간"], docs, [[0], [2]], k=2)
    assert got["hash"]["recall"] >= 0.0 and 0.0 <= got["hash"]["mrr"] <= 1.0, got

    print("✅ 모든 테스트 통과!")
