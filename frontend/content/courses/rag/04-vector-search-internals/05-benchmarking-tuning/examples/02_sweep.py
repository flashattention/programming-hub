"""후보 예산 스윕과 파레토 프런티어 — recall과 비용의 균형점 찾기.

근사 점수에 잡음을 더해 후보를 뽑고, 후보만 정확히 재정렬한다.
예산이 커질수록 recall은 오르고 비교 횟수(비용)도 늘어난다.
지연은 비교 횟수에 비례한다고 가정한 모델값이다(실측 아님).
"""

import numpy as np

rng = np.random.default_rng(9)
n, d = 3000, 16
centers = rng.normal(size=(40, d))
centers /= np.linalg.norm(centers, axis=1, keepdims=True)
X = centers[rng.integers(0, 40, size=n)] + 0.35 * rng.normal(size=(n, d))
queries = centers[rng.integers(0, 40, size=80)] + 0.35 * rng.normal(size=(80, d))
truth = [set(np.argsort(-(X @ q))[:10]) for q in queries]


def run(budget, noise=0.25):
    recalls = []
    for qi, q in enumerate(queries):
        approx = X @ q + noise * rng.normal(size=n)
        cand = np.argsort(-approx)[:budget]
        got = cand[np.argsort(-(X[cand] @ q))[:10]]
        recalls.append(len(set(got) & truth[qi]) / 10)
    return float(np.mean(recalls))


print("[1] 후보 예산별 recall@10 (노이즈 0.25)")
print("    예산   비교횟수  recall@10  지연모델(ms)")
rows = []
for budget in (10, 20, 50, 100, 200, 500, 1000):
    r = run(budget)
    latency = 2.0 + budget * 0.02          # 가정: 비교 1회당 0.02ms
    rows.append((latency, r, budget))
    print(f"    {budget:>5}  {budget:>8}  {r:>9.3f}  {latency:>12.1f}")

print("\n[2] 파레토 프런티어 (지연 최소, recall 최대)")
rows_sorted = sorted(rows)
best = -1.0
front = []
for latency, recall, budget in rows_sorted:
    if recall > best:
        front.append((latency, recall, budget))
        best = recall
for latency, recall, budget in front:
    print(f"    예산 {budget:>4}: 지연 {latency:>5.1f}ms, recall {recall:.3f}")

print("\n[3] 목표 recall 0.95를 만족하는 최소 예산")
for latency, recall, budget in front:
    if recall >= 0.95:
        print(f"    예산 {budget}, 지연 {latency:.1f}ms, recall {recall:.3f}")
        break
else:
    print("    목표를 만족하는 설정이 없습니다. 인덱스·노이즈·리랭커를 다시 검토하세요.")

print("""
[4] 읽을 것
 - 예산을 늘리면 recall이 오르지만 비교 횟수와 지연이 늘어난다. 어느 지점부터 포화된다.
 - 파레토 프런티어는 '다른 설정이 더 좋지 않은' 후보만 남긴다. 목표 recall을 만족하는 최소 지연을 고른다.
 - 이 예제의 지연은 가정값이다. 실제로는 p95를 측정하고, 동시성·캐시·I/O를 포함한다.
 - 예산만 늘리는 것으로 목표에 도달하지 못하면 인덱스·임베딩·리랭커를 바꿔야 한다.""")
