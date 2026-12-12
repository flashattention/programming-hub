"""2단계 검색 예산 — N을 늘리면 품질과 비용이 어떻게 변하는가.

실제 모델 대신 점수 잡음으로 1차 검색과 리랭커를 모사한다.
1차 점수는 잡음이 크고, 리랭커 점수는 잡음이 작다.
"""

import math

import numpy as np

rng = np.random.default_rng(21)
N_DOCS = 120
N_TOPICS = 20
TOPIC_NAMES = [f"주제{i:02d}" for i in range(N_TOPICS)]

# 문서 0~119: 토픽 하나에 속하고, 6개 문서만 각 토픽의 정답이 된다.
doc_topics = rng.integers(0, N_TOPICS, size=N_DOCS)
doc_len = rng.integers(40, 220, size=N_DOCS)  # 토큰 수 가정
QUERIES = [
    {"topic": 3, "relevant": {i for i in range(N_DOCS) if doc_topics[i] == 3}},
    {"topic": 7, "relevant": {i for i in range(N_DOCS) if doc_topics[i] == 7}},
    {"topic": 11, "relevant": {i for i in range(N_DOCS) if doc_topics[i] == 11}},
    {"topic": 15, "relevant": {i for i in range(N_DOCS) if doc_topics[i] == 15}},
]


def scores_for(query):
    truth = np.array([1.0 if i in query["relevant"] else 0.1 for i in range(N_DOCS)])
    first = truth + rng.normal(0, 0.55, size=N_DOCS)
    second = truth + rng.normal(0, 0.12, size=N_DOCS)
    return first, second


def ndcg_at_k(ranked, relevant, k):
    dcg = sum(1 / math.log2(i + 2) for i, doc in enumerate(ranked[:k]) if doc in relevant)
    ideal = sum(1 / math.log2(i + 2) for i in range(min(len(relevant), k)))
    return dcg / ideal if ideal else 0.0


print(f"{'N':>5}{'recall@N':>10}{'nDCG@5':>9}{'리랭킹 토큰':>13}{'지연(ms)':>10}")
for N in (5, 10, 20, 50, 100):
    recalls, ndcgs, tokens = [], [], []
    for query in QUERIES:
        first, second = scores_for(query)
        top_n = list(np.argsort(-first)[:N])
        reranked = sorted(top_n, key=lambda i: (-second[i], i))
        recalls.append(len(set(top_n) & query["relevant"]) / len(query["relevant"]))
        ndcgs.append(ndcg_at_k(reranked, query["relevant"], 5))
        tokens.append(int(doc_len[top_n].sum()))
    print(f"{N:>5}{np.mean(recalls):>10.3f}{np.mean(ndcgs):>9.3f}{np.mean(tokens):>13,.0f}{N * 2.5:>10.1f}")

print("""
[읽을 것]
 - N을 늘리면 recall@N 이 오르지만, nDCG@5 는 어느 지점에서 포화된다.
 - 리랭킹 토큰은 N에 거의 선형으로 늘어난다. 지연·비용도 함께 늘어난다.
 - N=50 과 N=100 의 품질 차이가 작다면, 100을 쓸 이유가 없다.
 - 1차 검색의 recall@N 이 상한이다. 리랭커는 후보 밖의 정답을 살릴 수 없다.
 - 실제 토큰 수·지연은 모델·하드웨어·배치에 따라 다르다. 자기 환경에서 측정한다.""")
