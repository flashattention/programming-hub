"""후보 예산과 recall — 같은 예산이라도 후보를 고르는 방식이 중요하다.

12비트 LSH에서 프로브 반경(해밍 거리)을 0·1·2로 늘리며
평균 후보 수와 recall@10을 잰다. 무작위 후보 선택과도 비교한다.
"""

import numpy as np

rng = np.random.default_rng(2)


def normalize(x):
    n = np.linalg.norm(x, axis=1, keepdims=True)
    return np.divide(x, n, out=np.zeros_like(x), where=n != 0)


def codes_of(vectors, planes):
    bits = (vectors @ planes.T) > 0
    return (bits * (1 << np.arange(planes.shape[0]))).sum(axis=1).astype(np.int64)


n, d, nq, k = 5_000, 32, 30, 10
centers = normalize(rng.normal(size=(80, d)))          # 실제 임베딩처럼 군집 구조를 만든다
labels = rng.integers(0, 80, size=n)
vectors = normalize(centers[labels] + 0.35 * rng.normal(size=(n, d)))
qlabels = rng.integers(0, 80, size=nq)
queries = normalize(centers[qlabels] + 0.35 * rng.normal(size=(nq, d)))
truth = np.array([np.argsort(-(vectors @ q), kind="stable")[:k] for q in queries])

planes = rng.normal(size=(12, d))
codes = codes_of(vectors, planes)
buckets: dict[int, list[int]] = {}
for i, c in enumerate(codes):
    buckets.setdefault(int(c), []).append(i)
keys = np.array(list(buckets), dtype=np.int64)


def hamming(a, b):
    return int(a ^ b).bit_count()


def evaluate(probe_radius):
    recalls, counts = [], []
    for qi, q in enumerate(queries):
        key = int(codes_of(q[None, :], planes)[0])
        cand = []
        if probe_radius == 0:
            cand = buckets.get(key, [])
        else:
            for other in keys:
                if hamming(key, int(other)) <= probe_radius:
                    cand.extend(buckets[int(other)])
        cand = list(dict.fromkeys(cand))
        counts.append(len(cand))
        got = sorted(cand, key=lambda i: -float(vectors[i] @ q))[:k]
        recalls.append(len(set(got) & set(truth[qi])) / k)
    return float(np.mean(recalls)), float(np.mean(counts))


print("[1] LSH 프로브 반경별 후보 수와 recall@10")
print("    반경  평균 후보  recall@10")
for radius in (0, 1, 2):
    r, c = evaluate(radius)
    print(f"    {radius:>3}  {c:>9.1f}  {r:>9.3f}")

print("\n[2] 무작위 후보 선택과 비교 (같은 후보 예산)")
print("    예산   recall@10")
for budget in (10, 30, 100, 300):
    recalls = []
    for qi, q in enumerate(queries):
        cand = rng.choice(n, size=min(budget, n), replace=False)
        got = sorted(cand, key=lambda i: -float(vectors[i] @ q))[:k]
        recalls.append(len(set(got) & set(truth[qi])) / k)
    print(f"    {budget:>4}  {np.mean(recalls):>9.3f}")
print("    → 무작위 후보는 예산을 늘려도 LSH보다 비효율적이다. 후보의 '품질'이 중요하다.")

print("""
[3] 읽을 것
 - 프로브 반경을 늘리면 후보와 recall이 함께 늘어난다. 어느 지점부터 recall이 포화되는지 본다.
 - 같은 후보 수라도 해시로 모은 후보가 무작위 후보보다 정답을 많이 포함한다.
 - IVF의 nprobe, HNSW의 efSearch도 같은 원리다. '얼마나 볼까'와 '어떻게 고를까'를 함께 튜닝한다.
 - 후보 예산을 정한 뒤에는 p95 지연과 메모리를 함께 측정한다.""")
