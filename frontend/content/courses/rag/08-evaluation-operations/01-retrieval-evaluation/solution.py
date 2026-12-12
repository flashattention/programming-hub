"""실습: 검색 평가 지표 직접 구현

1. recall_at_k(ranked, relevant, k) -> float
   상위 k개에 포함된 정답 수 / 전체 정답 수.
   relevant 가 비어 있으면 0.0, k 가 0 이면 0.0.

2. mrr(ranked, relevant) -> float
   첫 번째 정답의 순위 r 에 대해 1/r. 정답이 없으면 0.0.
   순위는 1부터 센다.

3. ndcg_at_k(ranked, grades, k) -> float
   grades 는 {문서 ID: 관련도 등급} 이다. 등급이 없는 문서는 0으로 본다.
   DCG = sum((2**rel - 1) / log2(rank + 1)) for rank 1..k
   IDCG = 이상적으로 정렬했을 때의 DCG
   nDCG = DCG / IDCG. IDCG 가 0 이면 0.0.

힌트: math.log2 를 사용하고, 집합 연산으로 상위 k개와 정답의 교집합을 구합니다.
"""

import math


def recall_at_k(ranked: list[str], relevant: set[str], k: int) -> float:
    if not relevant or k <= 0:
        return 0.0
    return len(set(ranked[:k]) & relevant) / len(relevant)


def mrr(ranked: list[str], relevant: set[str]) -> float:
    for rank, doc in enumerate(ranked, start=1):
        if doc in relevant:
            return 1.0 / rank
    return 0.0


def ndcg_at_k(ranked: list[str], grades: dict[str, int], k: int) -> float:
    if k <= 0:
        return 0.0
    dcg = 0.0
    for rank, doc in enumerate(ranked[:k], start=1):
        rel = grades.get(doc, 0)
        dcg += (2**rel - 1) / math.log2(rank + 1)
    ideal = sorted(grades.values(), reverse=True)[:k]
    idcg = sum((2**rel - 1) / math.log2(rank + 1) for rank, rel in enumerate(ideal, start=1))
    return 0.0 if idcg == 0 else dcg / idcg


if __name__ == "__main__":
    print(recall_at_k(["a", "b", "c"], {"b", "d"}, 3))
    print(mrr(["x", "a", "b"], {"a"}))
    print(ndcg_at_k(["a", "b"], {"a": 2, "b": 1}, 2))

    # ------------------------------------------------------------------ 자가 채점
    assert recall_at_k(["a", "b", "c"], {"b", "d"}, 3) == 0.5, "정답 2개 중 1개를 찾았으므로 0.5"
    assert recall_at_k(["a", "b", "c"], {"b", "d"}, 1) == 0.0, "첫 결과에 정답이 없으면 0"
    assert recall_at_k(["a", "b"], {"a", "b"}, 5) == 1.0, "k가 목록보다 커도 정답을 모두 찾으면 1"
    assert recall_at_k(["a"], set(), 3) == 0.0, "정답이 없으면 0"
    assert recall_at_k(["a"], {"a"}, 0) == 0.0, "k=0 이면 0"

    assert mrr(["x", "a", "b"], {"a"}) == 0.5, "첫 정답이 2위면 1/2"
    assert mrr(["a", "b"], {"b"}) == 0.5, "2위 정답"
    assert mrr(["a", "b"], {"a", "b"}) == 1.0, "첫 정답이 1위"
    assert mrr(["x", "y"], {"a"}) == 0.0, "정답이 없으면 0"

    assert abs(ndcg_at_k(["a", "b"], {"a": 1, "b": 1}, 2) - 1.0) < 1e-9, "모두 같은 등급이고 순서가 이상적이면 1"
    assert abs(ndcg_at_k(["b", "a"], {"a": 2, "b": 0}, 2) - (3 / math.log2(3)) / 3) < 1e-9, "낮은 등급이 위에 있으면 할인"
    assert ndcg_at_k([], {"a": 3}, 3) == 0.0, "결과가 없으면 0"
    assert ndcg_at_k(["a"], {}, 3) == 0.0, "등급이 없으면 0"
    assert ndcg_at_k(["a", "b", "c"], {"a": 3, "b": 2, "c": 1}, 2) == ndcg_at_k(
        ["a", "b", "c"], {"a": 3, "b": 2, "c": 1}, 2
    ), "같은 입력은 같은 결과"

    ranked = ["d8", "d4", "d12", "d5", "d6"]
    grades = {"d4": 3, "d5": 2, "d6": 1}
    assert abs(ndcg_at_k(ranked, grades, 5) - ndcg_at_k(ranked, grades, 5)) < 1e-12, "결정적"
    assert ndcg_at_k(["d4", "d5", "d6"], grades, 3) > ndcg_at_k(ranked, grades, 5), "정답이 위에 있을수록 높다"

    print("✅ 모든 테스트 통과!")
