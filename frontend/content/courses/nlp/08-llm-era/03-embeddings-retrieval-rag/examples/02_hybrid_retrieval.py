"""BM25와 임베딩 검색을 결합한 하이브리드 검색.

BM25는 정확한 용어 일치에 강하고, 임베딩은 표현 변형에 강합니다.
두 순위를 Reciprocal Rank Fusion(RRF)으로 합칩니다.
"""

import math
from collections import Counter

import numpy as np

from hublab import embed

docs = [
    "환불은 상품 수령 후 7일 이내에 요청할 수 있습니다.",
    "단순 변심 환불은 왕복 배송비를 고객이 부담합니다.",
    "배송은 결제 후 2일 정도 걸립니다.",
    "도서산간 지역은 배송에 4일이 걸릴 수 있습니다.",
    "사이즈 교환은 수령 후 7일 이내 가능합니다.",
]
ids = [f"D{i}" for i in range(len(docs))]


def tokenize(text):
    return text.replace(".", " ").split()


class BM25:
    def __init__(self, docs, k1=1.5, b=0.75):
        self.docs = [tokenize(d) for d in docs]
        self.k1, self.b = k1, b
        self.avgdl = sum(len(d) for d in self.docs) / len(self.docs)
        self.df = Counter()
        for doc in self.docs:
            self.df.update(set(doc))
        self.N = len(docs)

    def score(self, query, i):
        doc = self.docs[i]
        tf = Counter(doc)
        score = 0.0
        for term in tokenize(query):
            if term not in tf:
                continue
            idf = math.log(1 + (self.N - self.df[term] + 0.5) / (self.df[term] + 0.5))
            denom = tf[term] + self.k1 * (1 - self.b + self.b * len(doc) / self.avgdl)
            score += idf * tf[term] * (self.k1 + 1) / denom
        return score

    def rank(self, query):
        scores = [self.score(query, i) for i in range(self.N)]
        return [i for i in np.argsort(-np.array(scores))]


def dense_rank(query):
    d = embed.encode(docs, backend="hash")
    q = embed.encode(query, kind="query", backend="hash")
    scores = d @ q[0]
    return [int(i) for i in np.argsort(-scores)]


def rrf(rankings, k=60):
    scores = {}
    for ranking in rankings:
        for rank, idx in enumerate(ranking):
            scores[idx] = scores.get(idx, 0.0) + 1.0 / (k + rank + 1)
    return sorted(scores, key=lambda i: (-scores[i], i))


bm25 = BM25(docs)
query = "환불 배송비는 누가 부담하나요?"
print("질의:", query)
print("BM25 순위:", [(ids[i], round(bm25.score(query, i), 3)) for i in bm25.rank(query)])
print("Dense 순위:", [ids[i] for i in dense_rank(query)])
fused = rrf([bm25.rank(query), dense_rank(query)])
print("RRF 순위:", [ids[i] for i in fused])
print()
print("상위 2개 문맥:")
for i in fused[:2]:
    print(f"  {ids[i]}: {docs[i]}")
print()
print("관찰:")
print("- BM25는 '환불', '배송비'가 정확히 등장하는 문서를 위로 올립니다.")
print("- dense(hash)는 글자 겹침이 약한 문서를 놓칠 수 있습니다.")
print("- RRF는 점수 스케일이 다른 두 순위를 순위만으로 합칩니다.")
print("- 실제 dense 모델(e5)을 쓰면 동의어·표현 변형에서 더 나은 재현율을 기대할 수 있습니다.")
