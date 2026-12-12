"""NSW — 이웃 그래프를 따라가는 탐욕 탐색과 지역 최솟값.

2차원 점 800개로 kNN 그래프를 만들고, 고정 진입점에서 탐욕 탐색과
빔 탐색(ef=10)을 수행한다. 정확 검색과 비교해 얼마나 놓치는지 본다.
"""

import heapq

import numpy as np

rng = np.random.default_rng(0)
n, d, K = 800, 2, 10
X = rng.normal(size=(n, d))
queries = rng.normal(size=(100, d))


def dist(a, b):
    return float(np.sum((a - b) ** 2))


# 정확 검색
truth = [set(np.argsort(((X - q) ** 2).sum(axis=1))[:10]) for q in queries]

# kNN 그래프 (자기 자신 제외)
D = ((X[:, None, :] - X[None, :, :]) ** 2).sum(axis=2)
np.fill_diagonal(D, np.inf)
graph = {i: list(np.argsort(D[i])[:K]) for i in range(n)}


def greedy(q, entry):
    current, current_d = entry, dist(q, X[entry])
    while True:
        best, best_d = current, current_d
        for nb in graph[current]:
            dn = dist(q, X[nb])
            if dn < best_d:
                best, best_d = nb, dn
        if best == current:
            return current
        current, current_d = best, best_d


def beam(q, entry, ef=10):
    visited = {entry}
    cand = [(dist(q, X[entry]), entry)]
    best = [(-dist(q, X[entry]), entry)]
    while cand:
        dcur, cur = heapq.heappop(cand)
        if len(best) >= ef and dcur > -best[0][0]:
            break
        for nb in graph[cur]:
            if nb in visited:
                continue
            visited.add(nb)
            dn = dist(q, X[nb])
            if len(best) < ef or dn < -best[0][0]:
                heapq.heappush(cand, (dn, nb))
                heapq.heappush(best, (-dn, nb))
                if len(best) > ef:
                    heapq.heappop(best)
    return [e for _, e in sorted((-d, e) for d, e in best)]


entry = 0
greedy_hits = sum(1 for q, t in zip(queries, truth) if greedy(q, entry) in t)
greedy_top1 = sum(1 for q, t in zip(queries, truth) if greedy(q, entry) == min(t, key=lambda i: dist(q, X[i])))
beam_recall = np.mean([len(set(beam(q, entry)[:10]) & t) / 10 for q, t in zip(queries, truth)])

print("[1] 단일 NSW 그래프 (n=800, K=10, 진입점=0)")
print(f"    탐욕 탐색 top-10 안에 정답 포함: {greedy_hits}/100")
print(f"    탐욕 탐색이 정확 1위를 맞힌 비율: {greedy_top1}/100")
print(f"    빔 탐색(ef=10) recall@10: {beam_recall:.3f}")

print("\n[2] 진입점을 바꾸면 결과가 달라진다")
for e in (0, 100, 400):
    hits = sum(1 for q, t in zip(queries, truth) if greedy(q, e) in t)
    print(f"    진입점 {e:>3}: top-10 포함 {hits}/100")

print("""
[3] 읽을 것
 - 탐욕 탐색은 지역 최솟값에 갇혀 정답을 놓친다. 진입점에 따라 결과도 달라진다.
 - 빔 탐색은 후보 큐를 두어 더 넓게 보므로 recall이 오르지만, 단층 그래프만으로는 한계가 있다.
 - HNSW는 계층으로 진입점 문제를 완화하고, 0층에서 빔 탐색을 한다.
 - 이 예제의 2차원 데이터는 실제 임베딩보다 그래프가 쉽게 연결된다. 고차원에서는 더 어렵다.""")
