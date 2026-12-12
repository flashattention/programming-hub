"""recall@k, precision@k, MRR, nDCG@k를 직접 계산해 두 검색 시스템을 비교한다."""

import math

GOLDEN = [
    {"q": "반품 기간", "relevant": {"d1", "d2"}, "grades": {"d1": 3, "d2": 1}},
    {"q": "배송비", "relevant": {"d3"}, "grades": {"d3": 3}},
    {"q": "충전기 발열", "relevant": {"d4", "d5", "d6"}, "grades": {"d4": 3, "d5": 2, "d6": 1}},
    {"q": "교환 절차", "relevant": {"d7"}, "grades": {"d7": 2}},
]

SYSTEM_A = {
    "반품 기간": ["d1", "d9", "d2", "d8"],
    "배송비": ["d3", "d10", "d11"],
    "충전기 발열": ["d8", "d4", "d12", "d5", "d6"],
    "교환 절차": ["d9", "d10", "d7"],
}

SYSTEM_B = {
    "반품 기간": ["d1", "d2", "d9"],
    "배송비": ["d10", "d3", "d11"],
    "충전기 발열": ["d4", "d5", "d6", "d8"],
    "교환 절차": ["d7", "d9"],
}


def recall_at_k(ranked, relevant, k):
    if not relevant:
        return 0.0
    return len(set(ranked[:k]) & relevant) / len(relevant)


def precision_at_k(ranked, relevant, k):
    if k == 0:
        return 0.0
    return len(set(ranked[:k]) & relevant) / k


def mrr(ranked, relevant):
    for rank, doc in enumerate(ranked, start=1):
        if doc in relevant:
            return 1.0 / rank
    return 0.0


def ndcg_at_k(ranked, grades, k):
    dcg = 0.0
    for rank, doc in enumerate(ranked[:k], start=1):
        rel = grades.get(doc, 0)
        dcg += (2**rel - 1) / math.log2(rank + 1)
    ideal = sorted(grades.values(), reverse=True)[:k]
    idcg = sum((2**rel - 1) / math.log2(rank + 1) for rank, rel in enumerate(ideal, start=1))
    return 0.0 if idcg == 0 else dcg / idcg


def evaluate(system):
    rows = []
    for item in GOLDEN:
        ranked = system[item["q"]]
        rows.append(
            {
                "q": item["q"],
                "recall@3": recall_at_k(ranked, item["relevant"], 3),
                "precision@3": precision_at_k(ranked, item["relevant"], 3),
                "mrr": mrr(ranked, item["relevant"]),
                "ndcg@3": ndcg_at_k(ranked, item["grades"], 3),
            }
        )
    return rows


def mean(rows, key):
    return sum(row[key] for row in rows) / len(rows)


print("[1] 시스템 A 질문별 지표")
for row in evaluate(SYSTEM_A):
    print(f"  {row['q']:<8} recall@3={row['recall@3']:.2f} precision@3={row['precision@3']:.2f} "
          f"MRR={row['mrr']:.3f} nDCG@3={row['ndcg@3']:.3f}")

print("\n[2] 시스템 A vs B 평균")
a, b = evaluate(SYSTEM_A), evaluate(SYSTEM_B)
for key in ["recall@3", "precision@3", "mrr", "ndcg@3"]:
    print(f"  {key:<12} A={mean(a, key):.3f}  B={mean(b, key):.3f}")

print("\n[3] 읽을 것")
print("  - B는 배송비 첫 정답이 2위라 MRR이 낮다. recall만 보면 놓친다.")
print("  - A는 충전기 질문에서 정답을 모두 찾았지만 상위에 잡음이 많아 precision이 낮다.")
print("  - nDCG는 등급을 반영하므로 '직접 답'이 위에 오는 시스템을 더 높게 평가한다.")
print("  - 어떤 지표를 우선할지는 제품 목표에 따라 다르다. 여러 지표를 함께 본다.")
