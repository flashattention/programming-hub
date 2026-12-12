"""DiskANN 시뮬레이션 — 메모리 PQ로 탐색하고 SSD 원본으로 리스코어.

그래프와 PQ 코드는 메모리에, 원본 벡터는 '디스크'에 있다고 가정한다.
beam search는 PQ 근사 거리로 하고, 최종 후보만 디스크에서 읽어 정확히 재정렬한다.
ef에 따라 recall과 디스크 읽기 횟수가 어떻게 변하는지 본다.
"""

import heapq

import numpy as np

rng = np.random.default_rng(8)


def normalize(x):
    n = np.linalg.norm(x, axis=1, keepdims=True)
    return np.divide(x, n, out=np.zeros_like(x), where=n != 0)


def kmeans(X, k, iters=15, seed=0):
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


def adc_tables(q, books):
    m = len(books)
    sub = len(q) // m
    return [((cb - q[j * sub:(j + 1) * sub]) ** 2).sum(axis=1) for j, cb in enumerate(books)]


n, d, K, m = 1200, 16, 12, 4
centers = normalize(rng.normal(size=(30, d)))
X = normalize(centers[rng.integers(0, 30, size=n)] + 0.35 * rng.normal(size=(n, d)))
queries = normalize(centers[rng.integers(0, 30, size=60)] + 0.35 * rng.normal(size=(60, d)))
truth = [set(np.argsort(-(X @ q))[:10]) for q in queries]

# 메모리: 그래프 + PQ 코드
D = ((X[:, None, :] - X[None, :, :]) ** 2).sum(axis=2)
np.fill_diagonal(D, np.inf)
graph = {i: list(np.argsort(D[i])[:K]) for i in range(n)}
medoid = int(np.argmin(((X - X.mean(axis=0)) ** 2).sum(axis=1)))
books = train_pq(X, m, ksub=16, seed=1)
codes = encode_pq(X, books)

# 디스크: 원본 벡터. 접근할 때마다 읽기 횟수를 센다.
DISK = {i: X[i] for i in range(n)}
disk_reads = 0


def read_disk(i):
    global disk_reads
    disk_reads += 1
    return DISK[i]


def beam_search(q, ef):
    tables = adc_tables(q, books)

    def approx(i):
        return float(sum(tables[j][codes[i, j]] for j in range(m)))

    entry = medoid
    visited = {entry}
    cand = [(approx(entry), entry)]
    best = [(-approx(entry), entry)]
    while cand:
        dcur, cur = heapq.heappop(cand)
        if len(best) >= ef and dcur > -best[0][0]:
            break
        for nb in graph[cur]:
            if nb in visited:
                continue
            visited.add(nb)
            dn = approx(nb)
            if len(best) < ef or dn < -best[0][0]:
                heapq.heappush(cand, (dn, nb))
                heapq.heappush(best, (-dn, nb))
                if len(best) > ef:
                    heapq.heappop(best)
    return [i for _, i in sorted((-d, i) for d, i in best)]


print("[1] ef별 recall@10과 디스크 읽기")
print("    ef   후보   리스코어X recall  리스코어O recall  읽기")
for ef in (10, 30, 60, 100):
    r_no, r_yes, reads, cands = [], [], [], []
    for qi, q in enumerate(queries):
        cand = beam_search(q, ef)
        cands.append(len(cand))
        r_no.append(len(set(cand[:10]) & truth[qi]) / 10)

        disk_reads = 0
        rerank = cand[:50]
        for i in rerank:
            read_disk(i)
        got = sorted(rerank, key=lambda i: -float(DISK[i] @ q))[:10]
        r_yes.append(len(set(got) & truth[qi]) / 10)
        reads.append(disk_reads)
    print(f"    {ef:>3}  {np.mean(cands):>5.0f}  {np.mean(r_no):>14.3f}  {np.mean(r_yes):>15.3f}  {np.mean(reads):>5.0f}")

print("""
[2] 읽을 것
 - ef를 늘리면 후보와 recall이 오르고, 리스코어링을 위한 디스크 읽기도 늘어난다.
 - PQ 근사 순위만 쓰면 recall이 낮다. 상위 후보를 원본으로 다시 정렬하면 크게 회복된다.
 - 디스크 읽기 횟수는 지연에 직결된다. 후보 수 × 벡터 크기 × IOPS로 예산을 계산한다.
 - 실제 DiskANN은 배치 읽기·캐시·Vamana 그래프로 읽기와 탐색을 더 효율화한다.
 - 이 시뮬레이션은 원본을 파이썬 dict에 두었지만, 개념은 SSD와 같다.""")
