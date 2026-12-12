"""검색 품질 지표 — recall@k, MRR, nDCG@k.

같은 정답 집합이라도 순위가 다르면 지표가 달라진다.
recall은 놓침을, MRR은 첫 정답 위치를, nDCG는 순위 전체의 품질을 본다.
"""

import math

rankings = [
    [2, 5, 1, 9, 0],      # 정답 {1,2} — 1위, 3위
    [5, 9, 0, 2, 1],      # 정답 {1,2} — 4위, 5위
    [7, 3, 4, 8, 6],      # 정답 {3} — 2위
]
relevant = [{1, 2}, {1, 2}, {3}]


def recall_at_k(ranked, rel, k):
    if not rel:
        return 0.0
    return len(set(ranked[:k]) & rel) / len(rel)


def mrr(ranked, rel):
    for rank, doc in enumerate(ranked, start=1):
        if doc in rel:
            return 1.0 / rank
    return 0.0


def ndcg_at_k(ranked, rel, k):
    dcg = sum(1.0 / math.log2(i + 1) for i, doc in enumerate(ranked[:k], start=1) if doc in rel)
    ideal = sum(1.0 / math.log2(i + 1) for i in range(1, min(len(rel), k) + 1))
    return dcg / ideal if ideal else 0.0


print("[1] 질의별 지표")
print("    q  recall@5  MRR    nDCG@5")
for i, (r, rel) in enumerate(zip(rankings, relevant), 1):
    print(f"    {i}  {recall_at_k(r, rel, 5):>8.2f}  {mrr(r, rel):>5.2f}  {ndcg_at_k(r, rel, 5):>6.2f}")

print("\n[2] recall은 같은데 nDCG는 다르다")
a = [1, 2, 9, 8, 7]
b = [9, 8, 7, 1, 2]
rel = {1, 2}
print("    A", a, "recall@5", recall_at_k(a, rel, 5), "MRR", mrr(a, rel), "nDCG", round(ndcg_at_k(a, rel, 5), 3))
print("    B", b, "recall@5", recall_at_k(b, rel, 5), "MRR", mrr(b, rel), "nDCG", round(ndcg_at_k(b, rel, 5), 3))
print("    → 둘 다 정답 2개를 포함하지만, A는 위에 있어 nDCG가 높다.")

print("\n[3] k를 바꾸면")
for k in (1, 3, 5):
    avg_r = sum(recall_at_k(r, rel, k) for r, rel in zip(rankings, relevant)) / len(rankings)
    avg_n = sum(ndcg_at_k(r, rel, k) for r, rel in zip(rankings, relevant)) / len(rankings)
    print(f"    k={k}: 평균 recall {avg_r:.2f}, 평균 nDCG {avg_n:.2f}")

print("""
[4] 읽을 것
 - recall은 정답을 놓쳤는지, MRR은 첫 정답이 얼마나 위인지, nDCG는 순위 전체를 본다.
 - RAG에서는 recall@k로 후보 누락을 먼저 보고, 리랭킹 품질은 MRR·nDCG로 본다.
 - 정답이 여러 개인 질문에서는 분모(|relevant|)를 명확히 해야 한다.
 - 지표 하나만 보면 다른 실패를 놓친다. 세 지표를 함께 보고한다.""")
