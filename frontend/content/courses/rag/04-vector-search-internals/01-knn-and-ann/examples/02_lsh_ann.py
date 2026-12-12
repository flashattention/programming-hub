"""랜덤 하이퍼플레인 LSH — 같은 버킷의 벡터만 비교하는 ANN.

비트 수를 늘리면 버킷이 잘게 나뉘어 후보가 줄고, 대신 정답을 놓칠 수 있다.
정확 검색의 top-10을 ground truth로 recall을 잰다.
"""

import numpy as np

rng = np.random.default_rng(1)


def normalize(x):
    n = np.linalg.norm(x, axis=1, keepdims=True)
    return np.divide(x, n, out=np.zeros_like(x), where=n != 0)


def lsh_codes(vectors, planes):
    bits = (vectors @ planes.T) > 0
    weights = 1 << np.arange(planes.shape[0])
    return (bits * weights).sum(axis=1).astype(np.int64)


def exact_topk(query, vectors, k=10):
    return np.argsort(-(vectors @ query), kind="stable")[:k]


n, d, nq, k = 5_000, 32, 50, 10
centers = normalize(rng.normal(size=(80, d)))          # 실제 임베딩처럼 군집 구조를 만든다
labels = rng.integers(0, 80, size=n)
vectors = normalize(centers[labels] + 0.35 * rng.normal(size=(n, d)))
qlabels = rng.integers(0, 80, size=nq)
queries = normalize(centers[qlabels] + 0.35 * rng.normal(size=(nq, d)))
truth = np.array([exact_topk(q, vectors, k) for q in queries])

print("[1] 같은 버킷만 비교할 때 (5,000개, 32차원, top-10)")
print("    bits  버킷 수  평균 후보  recall@10")
for n_bits in (4, 6, 8, 10, 12):
    planes = rng.normal(size=(n_bits, d))
    codes = lsh_codes(vectors, planes)
    buckets: dict[int, list[int]] = {}
    for i, c in enumerate(codes):
        buckets.setdefault(int(c), []).append(i)

    recalls, candidates = [], []
    for qi, q in enumerate(queries):
        key = int(lsh_codes(q[None, :], planes)[0])
        ids = buckets.get(key, [])
        candidates.append(len(ids))
        got = sorted(ids, key=lambda i: -float(vectors[i] @ q))[:k]
        recalls.append(len(set(got) & set(truth[qi])) / k)

    print(f"    {n_bits:>4}  {len(buckets):>7}  {np.mean(candidates):>9.1f}  {np.mean(recalls):>9.3f}")

print("""
[2] 읽을 것
 - 비트가 늘수록 버킷이 많아져 평균 후보가 줄고, recall도 함께 떨어진다.
 - 후보가 k보다 적으면 ANN은 k개를 채우지 못한다. 빈자리를 억지로 채우지 않는다.
 - 같은 버킷만 보는 방식은 경계 근처 정답을 놓친다. multi-probe·multi-table이 보완한다.
 - recall은 질의 표본에 따라 흔들린다. 50개는 추세를 보는 용도이고, 운영 평가는 수백 개 이상으로 한다.""")

print("\n[3] multi-table로 recall을 사는 방법 (8비트 × 3 테이블)")
planes_list = [rng.normal(size=(8, d)) for _ in range(3)]
buckets_list = []
for planes in planes_list:
    codes = lsh_codes(vectors, planes)
    b = {}
    for i, c in enumerate(codes):
        b.setdefault(int(c), []).append(i)
    buckets_list.append(b)

recalls, candidates = [], []
for qi, q in enumerate(queries):
    cand = set()
    for planes, b in zip(planes_list, buckets_list):
        key = int(lsh_codes(q[None, :], planes)[0])
        cand.update(b.get(key, []))
    candidates.append(len(cand))
    got = sorted(cand, key=lambda i: -float(vectors[i] @ q))[:k]
    recalls.append(len(set(got) & set(truth[qi])) / k)
print(f"    평균 후보 {np.mean(candidates):.1f}, recall@10 {np.mean(recalls):.3f}")
print("    테이블을 늘리면 recall은 오르지만 후보 수·메모리도 는다.")
