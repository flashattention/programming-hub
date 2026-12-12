"""IVF + PQ + 리스코어링 — 클러스터로 줄이고, 잔차를 코드로 압축한다.

IVF만 쓴 정확 검색, 잔차 PQ의 ADC 검색, ADC 후보를 원본 float으로
리스코어링한 검색을 같은 데이터에서 비교한다.
"""

import numpy as np

rng = np.random.default_rng(5)


def normalize(x):
    n = np.linalg.norm(x, axis=1, keepdims=True)
    return np.divide(x, n, out=np.zeros_like(x), where=n != 0)


def kmeans(X, k, iters=25, seed=0):
    rng = np.random.default_rng(seed)
    C = X[rng.choice(len(X), size=k, replace=False)].astype(float)
    for _ in range(iters):
        labels = ((X[:, None, :] - C[None, :, :]) ** 2).sum(axis=2).argmin(axis=1)
        for j in range(k):
            members = X[labels == j]
            if len(members):
                C[j] = members.mean(axis=0)
    return C


def train_pq(X, m, ksub=16, seed=0):
    sub = X.shape[1] // m
    return [kmeans(X[:, j * sub:(j + 1) * sub], ksub, seed=seed + j) for j in range(m)]


def encode_pq(X, books):
    m = len(books)
    sub = X.shape[1] // m
    codes = np.zeros((len(X), m), dtype=np.uint8)
    for j, cb in enumerate(books):
        part = X[:, j * sub:(j + 1) * sub]
        codes[:, j] = ((part[:, None, :] - cb[None, :, :]) ** 2).sum(axis=2).argmin(axis=1)
    return codes


def adc_tables(query, books):
    m = len(books)
    sub = len(query) // m
    return [((cb - query[j * sub:(j + 1) * sub]) ** 2).sum(axis=1) for j, cb in enumerate(books)]


# 데이터: 16차원, 40개 군집
n, d, nlist, m = 4000, 16, 32, 4
centers_true = normalize(rng.normal(size=(40, d)))
X = normalize(centers_true[rng.integers(0, 40, size=n)] + 0.3 * rng.normal(size=(n, d)))
queries = normalize(centers_true[rng.integers(0, 40, size=80)] + 0.3 * rng.normal(size=(80, d)))
truth = [set(np.argsort(((X - q) ** 2).sum(axis=1))[:10]) for q in queries]

print("[1] IVF 학습")
C = kmeans(X, nlist, seed=1)
labels = ((X[:, None, :] - C[None, :, :]) ** 2).sum(axis=2).argmin(axis=1)
lists = [[] for _ in range(nlist)]
for i, c in enumerate(labels):
    lists[c].append(i)

print("[2] 잔차 PQ 학습")
residual = X - C[labels]
books = train_pq(residual, m, ksub=16, seed=2)
codes = encode_pq(residual, books)
print("    원본 float32:", X.nbytes, "bytes")
print("    PQ 코드     :", codes.nbytes, "bytes (", X.nbytes / codes.nbytes, "배 압축 )")

print("\n[3] nprobe별 recall@10")
print("    nprobe  후보   IVF정확  IVF+PQ  PQ+리스코어")
for nprobe in (1, 2, 4, 8):
    r_exact, r_pq, r_re = [], [], []
    cand_counts = []
    for qi, q in enumerate(queries):
        near = np.argsort(((C - q) ** 2).sum(axis=1))[:nprobe]
        cand_ids, approx_dist = [], []
        for c in near:
            ids = lists[c]
            if not ids:
                continue
            qres = q - C[c]
            tables = adc_tables(qres, books)
            dist = sum(tables[j][codes[ids, j]] for j in range(m)) + float(((q - C[c]) ** 2).sum())
            cand_ids.extend(ids)
            approx_dist.extend(dist.tolist())
        cand_ids = np.array(cand_ids)
        approx_dist = np.array(approx_dist)
        cand_counts.append(len(cand_ids))
        if len(cand_ids) == 0:
            r_exact.append(0.0); r_pq.append(0.0); r_re.append(0.0)
            continue
        ex_order = cand_ids[np.argsort(((X[cand_ids] - q) ** 2).sum(axis=1))[:10]]
        pq_order = cand_ids[np.argsort(approx_dist)[:10]]
        top50 = cand_ids[np.argsort(approx_dist)[:50]]
        re_order = top50[np.argsort(((X[top50] - q) ** 2).sum(axis=1))[:10]]
        r_exact.append(len(set(ex_order) & truth[qi]) / 10)
        r_pq.append(len(set(pq_order) & truth[qi]) / 10)
        r_re.append(len(set(re_order) & truth[qi]) / 10)
    print(f"    {nprobe:>6}  {np.mean(cand_counts):>5.0f}  {np.mean(r_exact):>7.3f}  {np.mean(r_pq):>6.3f}  {np.mean(r_re):>11.3f}")

print("""
[4] 읽을 것
 - IVF만 쓰면 후보 안에서는 정확하지만, nprobe 밖의 정답은 놓친다.
 - IVF+PQ는 거리 계산이 빠르지만 PQ 오차로 순위가 흐려진다.
 - 상위 50개를 원본 float으로 리스코어링하면 recall이 크게 회복된다.
 - 후보 수를 늘리면 recall은 오르지만 ADC·리스코어링 비용도 늘어난다.
 - 실제 시스템은 코드와 원본 벡터를 분리 저장하고, 후보만 원본을 읽는다.""")
