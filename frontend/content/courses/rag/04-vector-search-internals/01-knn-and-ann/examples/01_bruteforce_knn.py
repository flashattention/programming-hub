"""브루트포스 kNN — 모든 벡터와 비교하는 정확 검색의 비용.

행렬 곱 한 번으로 점수를 내고, argpartition 으로 상위 k개만 고른다.
문서 수를 늘리며 비교 횟수와 시간의 증가를 본다.
"""

import time

import numpy as np

rng = np.random.default_rng(0)


def bruteforce_topk(query, vectors, k=10):
    scores = vectors @ query
    if k < len(scores):
        idx = np.argpartition(-scores, k)[:k]
        return idx[np.argsort(-scores[idx], kind="stable")]
    return np.argsort(-scores, kind="stable")


n, d = 20_000, 64
vectors = rng.normal(size=(n, d)).astype(np.float32)
vectors /= np.linalg.norm(vectors, axis=1, keepdims=True)
query = rng.normal(size=d).astype(np.float32)
query /= np.linalg.norm(query)

print("[1] 20,000 × 64 벡터에서 top-10")
t0 = time.perf_counter()
idx = bruteforce_topk(query, vectors, 10)
dt = (time.perf_counter() - t0) * 1000
print("    top-10 인덱스:", list(idx))
print(f"    점수: {np.round(vectors[idx] @ query, 4)}")
print(f"    한 번 검색: {dt:.2f}ms, 비교 횟수 {n:,}")

print("\n[2] numpy 벡터화 vs 파이썬 반복문 (같은 결과인지 확인)")
scores_loop = np.array([float(v @ query) for v in vectors[:2000]])
scores_np = vectors[:2000] @ query
print("    최대 차이:", float(np.max(np.abs(scores_loop - scores_np))))

print("\n[3] 문서 수에 따른 비교 횟수와 시간")
print("    n        비교 횟수     시간(ms)")
for size in (1_000, 5_000, 20_000, 50_000):
    v = vectors[:size] if size <= n else rng.normal(size=(size, d)).astype(np.float32)
    t0 = time.perf_counter()
    for _ in range(5):
        bruteforce_topk(query, v, 10)
    dt = (time.perf_counter() - t0) / 5 * 1000
    print(f"    {size:>7,}  {size * d:>12,}  {dt:>8.2f}")

print("""
[4] 읽을 것
 - 시간은 하드웨어·캐시·numpy 빌드에 따라 달라진다. 절대값보다 증가 추세를 본다.
 - 비교 횟수는 n×d에 비례한다. 100만×384면 3.84억 번의 곱셈이다.
 - argpartition 은 전체 정렬 없이 상위 k개만 고른다. k가 n보다 훨씬 작을 때 유리하다.
 - 이 정확 검색이 ANN 평가의 ground truth가 된다.""")
