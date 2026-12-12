"""사후 필터 vs 사전 필터 — 선택도가 높을 때 결과가 비는 이유.

문서 400개를 4개 클러스터에 배치하고, tenant A 는 전체의 5%만 섞어 둔다.
질의는 클러스터 0 근처에서 온다. tenant A 문서는 드물게 클러스터 0 에 있다.
"""

import numpy as np

rng = np.random.default_rng(7)
n = 400
d = 8
centers = np.array([[0, 0, 0, 0, 0, 0, 0, 0],
                    [6, 0, 0, 0, 0, 0, 0, 0],
                    [0, 6, 0, 0, 0, 0, 0, 0],
                    [0, 0, 6, 0, 0, 0, 0, 0]], dtype=np.float32)
labels = rng.integers(0, 4, size=n)
vectors = centers[labels] + rng.normal(scale=0.7, size=(n, d)).astype(np.float32)
tenants = np.where(rng.random(n) < 0.05, "A", "B")

queries = centers[0] + rng.normal(scale=0.5, size=(20, d)).astype(np.float32)


def rank_all(q):
    dist = ((vectors - q) ** 2).sum(axis=1)
    return np.argsort(dist)


def rank_filtered(q, tenant):
    idx = np.where(tenants == tenant)[0]
    dist = ((vectors[idx] - q) ** 2).sum(axis=1)
    return idx[np.argsort(dist)]


k = 5
sizes = [10, 20, 50, 100]
stats = {size: {"found": [], "recall": []} for size in sizes}

for q in queries:
    truth = rank_filtered(q, "A")[:k]
    truth_set = set(truth.tolist()) if len(truth) else set()
    for size in sizes:
        # 사후 필터: 전체에서 top-size 를 뽑은 뒤 tenant A 만 남긴다.
        post = [i for i in rank_all(q)[:size] if tenants[i] == "A"][:k]
        stats[size]["found"].append(len(post))
        stats[size]["recall"].append(len(set(post) & truth_set) / max(len(truth_set), 1))

print(f"tenant A 비율: {(tenants == 'A').mean():.1%}, 질의 {len(queries)}개, k={k}")
print(f"{'top-N':>6} {'평균 결과 수':>14} {'recall@5':>10}")
for size in sizes:
    print(f"{size:>6} {np.mean(stats[size]['found']):>14.2f} {np.mean(stats[size]['recall']):>10.3f}")

print("\n[읽을 것]")
print(" - 사후 필터는 top-N 안에 A 가 들어와야 결과가 생긴다. A 가 5%면 top-10 에서 기대값은 0.5개다.")
print(" - N 을 늘리면 결과 수는 늘지만, 질의당 벡터 비교 횟수도 함께 늘어난다.")
print(" - 사전 필터(정확)는 A 문서만 보고 k개를 채운다. 대신 A 집합이 크면 비용이 커진다.")
print(" - 제품의 '필터 인지 탐색'은 이 둘의 중간이다. 실제 데이터에서 선택도별로 측정해야 한다.")
