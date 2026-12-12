"""FAISS IndexFlat을 numpy로 축소 구현한다.

- train()이 없는 이유: Flat은 원본 벡터를 그대로 쓴다.
- search()가 (점수, ID)를 돌려주는 이유: ID로 원문을 찾아야 하기 때문이다.
- IP는 클수록, L2는 작을수록 좋다.
"""

import numpy as np
from hublab import embed


class MiniFlatIndex:
    """FAISS IndexFlatIP / IndexFlatL2의 최소 구현."""

    def __init__(self, dim: int, metric: str = "ip"):
        assert metric in ("ip", "l2"), "metric 은 'ip' 또는 'l2'"
        self.dim = dim
        self.metric = metric
        self.vectors = np.zeros((0, dim), dtype=np.float32)
        self.ids: list[int] = []
        self._next_id = 0

    def add(self, vectors: np.ndarray, ids: list[int] | None = None) -> list[int]:
        vectors = np.asarray(vectors, dtype=np.float32)
        assert vectors.ndim == 2 and vectors.shape[1] == self.dim
        if ids is None:
            ids = list(range(self._next_id, self._next_id + len(vectors)))
        self.ids.extend(ids)
        self._next_id = max(self._next_id, max(ids, default=-1) + 1)
        self.vectors = np.vstack([self.vectors, vectors]) if len(self.vectors) else vectors
        return ids

    def search(self, queries: np.ndarray, k: int):
        queries = np.asarray(queries, dtype=np.float32)
        if queries.ndim == 1:
            queries = queries[None, :]
        n = len(self.vectors)
        if self.metric == "ip":
            all_scores = queries @ self.vectors.T
            order = np.argsort(-all_scores, axis=1)
        else:
            all_scores = ((queries[:, None, :] - self.vectors[None, :, :]) ** 2).sum(axis=2)
            order = np.argsort(all_scores, axis=1)
        scores = np.full((len(queries), k), -np.inf if self.metric == "ip" else np.inf, dtype=np.float32)
        ids = np.full((len(queries), k), -1, dtype=np.int64)
        for row in range(len(queries)):
            for col in range(min(k, n)):
                idx = order[row, col]
                scores[row, col] = all_scores[row, idx]
                ids[row, col] = self.ids[idx]
        return scores, ids


docs = [
    "반품은 수령 후 7일 이내에 신청할 수 있습니다.",
    "반품 배송비는 왕복 6,000원입니다.",
    "교환은 14일 이내에 가능합니다.",
]
vectors = embed.encode(docs, backend="hash")
query = embed.encode("반품 기간", kind="query", backend="hash")

print("[1] 내적(IP) 인덱스 — 클수록 좋다")
ip = MiniFlatIndex(dim=vectors.shape[1], metric="ip")
ip.add(vectors, ids=[101, 102, 103])
scores, ids = ip.search(query, k=3)
for score, doc_id in zip(scores[0], ids[0]):
    print(f"  {score: .4f}  id={doc_id}  {docs[doc_id - 101]}")

print("\n[2] L2 인덱스 — 작을수록 좋다 (정규화 벡터에서는 IP와 순위가 비슷)")
l2 = MiniFlatIndex(dim=vectors.shape[1], metric="l2")
l2.add(vectors, ids=[101, 102, 103])
distances, ids2 = l2.search(query, k=3)
for dist, doc_id in zip(distances[0], ids2[0]):
    print(f"  {dist: .4f}  id={doc_id}  {docs[doc_id - 101]}")

print("\n[3] k가 벡터 수보다 크면 -1로 채워진다")
scores, ids3 = ip.search(query, k=5)
print("  scores:", np.round(scores[0], 3).tolist())
print("  ids:   ", ids3[0].tolist())
print("  → I >= 0 인 항목만 원문 조회에 사용해야 한다.")

print("\n[4] train()은 어디에 필요한가")
print("  Flat: 원본 벡터를 그대로 저장하므로 학습 없음")
print("  IVF : k-means 클러스터 중심을 train()으로 학습")
print("  PQ  : 서브벡터 코드북을 train()으로 학습")
