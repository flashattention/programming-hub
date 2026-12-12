"""BM25: 단어 빈도 포화와 문서 길이 정규화를 넣은 검색 점수.

같은 질의를 TF-IDF 코사인, LSA, BM25로 검색해 순위를 비교한다.
이어서 단어를 반복한 긴 문서가 각 방법에서 어떻게 취급되는지 확인한다.
"""

from pathlib import Path

import numpy as np

DOCS = [line.split() for line in (Path(__file__).parent.parent / "documents.txt").read_text(encoding="utf-8").strip().split("\n")]
VOCAB = sorted({w for d in DOCS for w in d})
W2I = {w: i for i, w in enumerate(VOCAB)}


def bm25_scores(query, docs, k1=1.5, b=0.75):
    N = len(docs)
    avgdl = sum(len(d) for d in docs) / N
    scores = np.zeros(N)
    for t in query:
        df = sum(t in d for d in docs)
        idf = np.log(1 + (N - df + 0.5) / (df + 0.5))
        for i, d in enumerate(docs):
            f = d.count(t)
            denom = f + k1 * (1 - b + b * len(d) / avgdl)
            scores[i] += idf * f * (k1 + 1) / denom
    return scores


def tfidf(docs):
    X = np.zeros((len(docs), len(VOCAB)))
    for i, doc in enumerate(docs):
        for w in doc:
            X[i, W2I[w]] += 1
    X = np.where(X > 0, 1 + np.log(np.clip(X, 1, None)), 0)
    df = (X > 0).sum(axis=0)
    X = X * (np.log((1 + len(docs)) / (1 + df)) + 1)
    return X / np.clip(np.linalg.norm(X, axis=1, keepdims=True), 1e-12, None)


def rank(scores, n=3):
    return [(int(i + 1), round(float(scores[i]), 3)) for i in np.argsort(-scores)[:n]]


X = tfidf(DOCS)
U, S, Vt = np.linalg.svd(X, full_matrices=False)
docs_lsa = U[:, :3] * S[:3]
terms_lsa = Vt[:3].T

for query in ["택배 배송 지연", "환불 금액", "카드 결제 승인"]:
    q = query.split()
    q_raw = np.zeros(len(VOCAB))
    for w in q:
        if w in W2I:
            q_raw[W2I[w]] += 1

    cos = X @ (q_raw / max(np.linalg.norm(q_raw), 1e-12))
    q_lat = q_raw @ terms_lsa
    lsa_scores = docs_lsa @ q_lat / np.clip(np.linalg.norm(docs_lsa, axis=1) * np.linalg.norm(q_lat), 1e-12, None)
    bm = bm25_scores(q, DOCS)

    print(f"\n=== 질의: {query} ===")
    print("TF-IDF 코사인:", rank(cos))
    print("LSA          :", rank(lsa_scores))
    print("BM25         :", rank(bm))

print("\n=== 단어 반복과 문서 길이의 영향 ===")
short = "환불 금액 이 덜 들어왔 어요".split()
long_repeat = short + "환불".split() * 20
long_filler = short + "안내".split() * 20
docs2 = [short, long_repeat, long_filler]
q = ["환불"]
bm = bm25_scores(q, docs2)
raw_tf = np.array([d.count("환불") for d in docs2], dtype=float)
print("문서 길이      :", [len(d) for d in docs2])
print("단어 '환불' 빈도:", [int(x) for x in raw_tf])
print("BM25 점수      :", np.round(bm, 3))
print("→ 같은 단어를 20번 반복해도 BM25 점수는 포화하고, 쓸모없는 단어로 길이만 늘린 문서는 더 낮습니다.")
print("→ TF-IDF 에서 tf 를 그대로 쓰면 반복 문서가 순위를 독식할 수 있습니다.")
