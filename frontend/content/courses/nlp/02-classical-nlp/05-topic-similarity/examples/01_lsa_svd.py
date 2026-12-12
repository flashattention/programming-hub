"""LSA: TF-IDF 행렬을 SVD로 분해해 잠재 의미 공간을 만든다.

문서 12건(배송·환불·결제 문의)을 2차원으로 줄이고,
1) 각 축이 어떤 단어를 담당하는지, 2) 잠재 공간에서 가까운 문서가 무엇인지,
3) LSA 벡터에 k-means를 적용하면 어떤 군집이 나오는지 확인한다.
"""

from pathlib import Path

import numpy as np

DOCS = [line.split() for line in (Path(__file__).parent.parent / "documents.txt").read_text(encoding="utf-8").strip().split("\n")]
VOCAB = sorted({w for d in DOCS for w in d})
W2I = {w: i for i, w in enumerate(VOCAB)}


def tfidf_matrix(docs):
    X = np.zeros((len(docs), len(VOCAB)))
    for i, doc in enumerate(docs):
        for w in doc:
            X[i, W2I[w]] += 1
    X = np.where(X > 0, 1 + np.log(np.clip(X, 1, None)), 0)          # 1 + log(tf)
    df = (X > 0).sum(axis=0)
    idf = np.log((1 + len(docs)) / (1 + df)) + 1                      # smooth idf
    X = X * idf
    return X / np.clip(np.linalg.norm(X, axis=1, keepdims=True), 1e-12, None)


def lsa(X, k):
    U, S, Vt = np.linalg.svd(X, full_matrices=False)
    return U[:, :k] * S[:k], Vt[:k].T, S


def cosine_topk(query_vec, doc_vecs, k=3):
    sims = doc_vecs @ query_vec / np.clip(np.linalg.norm(doc_vecs, axis=1) * np.linalg.norm(query_vec), 1e-12, None)
    return np.argsort(-sims)[:k], sims


def kmeans(points, k, seed=42, iters=100):
    rng = np.random.default_rng(seed)
    centers = points[rng.choice(len(points), k, replace=False)].copy()
    for _ in range(iters):
        labels = ((points[:, None, :] - centers[None, :, :]) ** 2).sum(axis=2).argmin(axis=1)
        new = np.array([points[labels == c].mean(axis=0) if (labels == c).any() else centers[c] for c in range(k)])
        if np.allclose(new, centers):
            break
        centers = new
    return labels


X = tfidf_matrix(DOCS)
docs3, terms3, S = lsa(X, k=3)

print("=== 특이값과 설명된 분산 ===")
for i, s in enumerate(S):
    print(f"축 {i + 1}: 특이값 {s:6.3f}  분산 비율 {s**2 / (S**2).sum():.3f}")

print("\n=== 축별 상위 단어 (부호는 임의) ===")
for axis in range(3):
    order = np.argsort(-np.abs(terms3[:, axis]))[:6]
    print(f"축 {axis + 1}: " + ", ".join(f"{VOCAB[j]}({terms3[j, axis]:+.2f})" for j in order))

print("\n=== 문서의 잠재 좌표 ===")
for i, vec in enumerate(docs3):
    print(f"문서 {i + 1:2d}: ({vec[0]:+.2f}, {vec[1]:+.2f}, {vec[2]:+.2f})  {' '.join(DOCS[i])[:32]}")

query = "택배 배송 지연 도착"
q_raw = np.zeros(len(VOCAB))
for w in query.split():
    q_raw[W2I[w]] += 1
q_latent = q_raw @ terms3  # 새 문서를 단어 축(V_k)에 사영

print(f"\n=== 질의 '{query}' 검색 ===")
raw_idx, raw_sims = cosine_topk(q_raw, X, 3)
lat_idx, lat_sims = cosine_topk(q_latent, docs3, 3)
print("TF-IDF 코사인:", [(int(i + 1), round(float(raw_sims[i]), 3)) for i in raw_idx])
print("LSA 코사인   :", [(int(i + 1), round(float(lat_sims[i]), 3)) for i in lat_idx])

print("\n=== LSA 벡터에 k-means (k=3) ===")
labels = kmeans(docs3, 3)
for c in range(3):
    members = [i + 1 for i in range(len(DOCS)) if labels[i] == c]
    print(f"군집 {c}: 문서 {members}")

print("\n읽는 법: LSA는 직접 단어가 겹치지 않아도 비슷한 문맥의 문서를 가깝게 놓습니다.")
print("작은 말뭉치에서는 같은 주제 문서가 거의 같은 방향에 놓여 코사인이 1.0으로 동률이 되기도 합니다.")
print("부호와 축 번호는 실행마다 달라질 수 있으므로 거리와 순위만 해석합니다.")
