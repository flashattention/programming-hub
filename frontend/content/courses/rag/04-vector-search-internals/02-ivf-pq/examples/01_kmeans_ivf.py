"""k-means와 IVF — 클러스터로 후보를 줄이고 nprobe를 튜닝한다.

8차원 군집 데이터 3,000개를 32개 클러스터로 나누고,
nprobe를 늘리며 recall@10과 평균 후보 수를 잰다.
"""

import numpy as np

rng = np.random.default_rng(0)


def normalize(x):
    n = np.linalg.norm(x, axis=1, keepdims=True)
    return np.divide(x, n, out=np.zeros_like(x), where=n != 0)


def kmeans(X, k, iters=30, seed=0):
    rng = np.random.default_rng(seed)
    # k-means++ 초기화
    centers = [X[rng.integers(len(X))]]
    for _ in range(1, k):
        d2 = np.min(((X[:, None, :] - np.array(centers)[None, :, :]) ** 2).sum(axis=2), axis=1)
        probs = d2 / d2.sum() if d2.sum() else np.ones(len(X)) / len(X)
        centers.append(X[rng.choice(len(X), p=probs)])
    C = np.array(centers, dtype=float)
    for _ in range(iters):
        labels = assign(X, C)
        new = C.copy()
        for j in range(k):
            members = X[labels == j]
            if len(members):
                new[j] = members.mean(axis=0)
            else:  # 빈 클러스터는 가장 먼 점으로 교체
                far = np.argmax(((X - C[labels]) ** 2).sum(axis=1))
                new[j] = X[far]
        if np.allclose(new, C):
            break
        C = new
    return C


def assign(X, C):
    return ((X[:, None, :] - C[None, :, :]) ** 2).sum(axis=2).argmin(axis=1)


# 32개 군집, 각 100개 안팎
centers_true = normalize(rng.normal(size=(32, 8)))
labels_true = rng.integers(0, 32, size=3000)
X = normalize(centers_true[labels_true] + 0.25 * rng.normal(size=(3000, 8)))

nlist = 32
C = kmeans(X, nlist, seed=1)
labels = assign(X, C)
lists = [[] for _ in range(nlist)]
for i, c in enumerate(labels):
    lists[c].append(i)
print("[1] IVF 구축")
print("    벡터 3,000, nlist", nlist, "→ 리스트 크기 min/max:", min(map(len, lists)), max(map(len, lists)))

queries = normalize(centers_true[rng.integers(0, 32, size=100)] + 0.25 * rng.normal(size=(100, 8)))
truth = [set(np.argsort(-(X @ q))[:10]) for q in queries]

print("\n[2] nprobe에 따른 recall@10")
print("    nprobe  평균 후보  recall@10")
for nprobe in (1, 2, 4, 8, 16, 32):
    recalls, counts = [], []
    for qi, q in enumerate(queries):
        near = np.argsort(np.linalg.norm(C - q, axis=1))[:nprobe]
        cand = [i for c in near for i in lists[c]]
        counts.append(len(cand))
        got = {cand[i] for i in np.argsort(-(X[cand] @ q), kind="stable")[:10]} if cand else set()
        recalls.append(len(got & truth[qi]) / 10)
    print(f"    {nprobe:>6}  {np.mean(counts):>9.1f}  {np.mean(recalls):>9.3f}")

print("""
[3] 읽을 것
 - nprobe가 커지면 후보와 recall이 함께 늘고, nlist에 도달하면 브루트포스와 같아진다.
 - nprobe=1에서도 꽤 높은 recall이 나오는 것은 데이터가 군집을 잘 이루기 때문이다.
   실제 임베딩은 경계가 흐려 nprobe를 더 늘려야 할 수 있다.
 - IVF는 학습이 필요하다. 새 문서가 늘면 가장 가까운 중심에 넣되, 분포가 크게 바뀌면 재학습한다.""")
