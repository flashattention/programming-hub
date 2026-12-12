"""HNSW 직접 구현 — 계층 그래프, 삽입, efSearch 스윕.

작은 HNSW를 numpy로 만들고, efSearch를 늘리며 recall@10과 거리 계산 횟수를 잰다.
같은 데이터에서 단층 그래프(NSW)와 비교해 계층의 효과를 본다.
"""

import heapq
import math

import numpy as np


class HNSW:
    def __init__(self, X, M=8, ef_construction=60, seed=0, flat=False):
        self.X = np.asarray(X, dtype=float)
        self.M = M
        self.M0 = 2 * M
        self.ef_construction = ef_construction
        self.rng = np.random.default_rng(seed)
        self.mL = 1.0 / math.log(M)
        self.flat = flat
        self.layers = [{}]
        self.levels = []
        self.entry = None
        self.max_level = -1
        self.distance_calls = 0

    def _d(self, qvec, index):
        self.distance_calls += 1
        return float(((self.X[index] - qvec) ** 2).sum())

    def _greedy(self, qvec, layer, entry):
        current = entry
        current_d = self._d(qvec, current)
        while True:
            best, best_d = current, current_d
            for nb in self.layers[layer].get(current, []):
                dn = self._d(qvec, nb)
                if dn < best_d:
                    best, best_d = nb, dn
            if best == current:
                return current
            current, current_d = best, best_d

    def _search_layer(self, qvec, layer, entries, ef):
        visited = set(entries)
        cand = [(self._d(qvec, e), e) for e in entries]
        best = [(-d, e) for d, e in cand]
        heapq.heapify(cand)
        heapq.heapify(best)
        while cand:
            dcur, cur = heapq.heappop(cand)
            if len(best) >= ef and dcur > -best[0][0]:
                break
            for nb in self.layers[layer].get(cur, []):
                if nb in visited:
                    continue
                visited.add(nb)
                dn = self._d(qvec, nb)
                if len(best) < ef or dn < -best[0][0]:
                    heapq.heappush(cand, (dn, nb))
                    heapq.heappush(best, (-dn, nb))
                    if len(best) > ef:
                        heapq.heappop(best)
        return [e for _, e in sorted((-d, e) for d, e in best)]

    def _prune(self, node, layer):
        limit = self.M0 if layer == 0 else self.M
        neighbors = self.layers[layer].get(node, [])
        if len(neighbors) <= limit:
            return
        neighbors.sort(key=lambda nb: self._d(self.X[node], nb))
        keep = neighbors[:limit]
        dropped = neighbors[limit:]
        self.layers[layer][node] = keep
        for nb in dropped:
            if nb in self.layers[layer]:
                self.layers[layer][nb] = [x for x in self.layers[layer][nb] if x != node]

    def insert(self, node):
        level = 0 if self.flat else int(-math.log(self.rng.random() + 1e-12) * self.mL)
        while len(self.layers) <= level:
            self.layers.append({})
        for lc in range(level + 1):
            self.layers[lc].setdefault(node, [])
        self.levels.append(level)

        if self.entry is None:
            self.entry, self.max_level = node, level
            return

        ep = self.entry
        for lc in range(self.max_level, level, -1):
            ep = self._greedy(self.X[node], lc, ep)

        for lc in range(min(level, self.max_level), -1, -1):
            cand = self._search_layer(self.X[node], lc, [ep], self.ef_construction)
            neighbors = [c for c in cand if c != node][: self.M]
            self.layers[lc][node] = neighbors
            for nb in neighbors:
                self.layers[lc].setdefault(nb, []).append(node)
                self._prune(nb, lc)
            if cand:
                ep = cand[0]

        if level > self.max_level:
            self.entry, self.max_level = node, level

    def build(self):
        for node in range(len(self.X)):
            self.insert(node)
        return self

    def search(self, query, k=10, ef=50):
        self.distance_calls = 0
        ep = self.entry
        for lc in range(self.max_level, 0, -1):
            ep = self._greedy(query, lc, ep)
        cand = self._search_layer(query, 0, [ep], max(ef, k))
        return cand[:k]


if __name__ == "__main__":
    rng = np.random.default_rng(7)
    n, d = 1200, 8
    centers = rng.normal(size=(25, d))
    centers /= np.linalg.norm(centers, axis=1, keepdims=True)
    X = centers[rng.integers(0, 25, size=n)] + 0.35 * rng.normal(size=(n, d))
    queries = centers[rng.integers(0, 25, size=80)] + 0.35 * rng.normal(size=(80, d))
    truth = [set(np.argsort(((X - q) ** 2).sum(axis=1))[:10]) for q in queries]

    print("[1] 구축")
    h = HNSW(X, M=8, ef_construction=60, seed=1).build()
    print("    레벨 분포:", {lv: h.levels.count(lv) for lv in sorted(set(h.levels))})
    print("    최상위 층:", h.max_level, "진입점:", h.entry)
    print("    0층 링크 수:", sum(len(v) for v in h.layers[0].values()))

    print("\n[2] efSearch에 따른 recall@10과 거리 계산 횟수")
    print("    efSearch  recall@10  거리계산(평균)")
    for ef in (10, 20, 50, 100, 200):
        recalls, calls = [], []
        for q, t in zip(queries, truth):
            got = h.search(q, k=10, ef=ef)
            recalls.append(len(set(got) & t) / 10)
            calls.append(h.distance_calls)
        print(f"    {ef:>8}  {np.mean(recalls):>9.3f}  {np.mean(calls):>12.1f}")

    print("\n[3] 단층 그래프(NSW)와 비교 (ef=100)")
    flat = HNSW(X, M=8, ef_construction=60, seed=1, flat=True).build()
    r_flat, c_flat = [], []
    for q, t in zip(queries, truth):
        got = flat.search(q, k=10, ef=100)
        r_flat.append(len(set(got) & t) / 10)
        c_flat.append(flat.distance_calls)
    print(f"    HNSW : recall {np.mean([len(set(h.search(q, 10, 100)) & t) / 10 for q, t in zip(queries, truth)]):.3f}")
    print(f"    NSW  : recall {np.mean(r_flat):.3f}, 거리계산 {np.mean(c_flat):.1f}")

    print("""
    [4] 읽을 것
     - efSearch를 늘리면 recall이 오르고 거리 계산이 늘어난다. 어느 지점부터 포화되는지 본다.
     - 이 작은 데이터에서는 HNSW와 NSW가 ef=100에서 모두 포화되어 차이가 작다.
   계층의 이점은 데이터가 커지고 차원이 높아질수록 커진다.
     - 거리 계산 횟수는 데이터·M·ef에 따라 달라진다. 절대값보다 추세를 본다.
     - 이 구현은 교육용이다. 실제 라이브러리는 이웃 선택 휴리스틱, 삭제, 동시성, SIMD를 더한다.""")
