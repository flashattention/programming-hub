"""실습: HNSW의 층 탐색, 탐욕 탐색, 이웃 연결·가지치기

1. search_layer(query, vectors, graph, entries, ef)
   한 층의 그래프를 빔 탐색합니다.
   - graph: {노드: [이웃 노드들]}
   - entries: 시작 노드 리스트
   - 후보 최소 힙과 상위 ef 최대 힙을 사용합니다.
   - 방문한 노드는 다시 방문하지 않습니다.
   - 반환: 거리(L2 제곱) 오름차순 노드 ID 리스트, 최대 ef개.

2. greedy_search(query, vectors, graph, entry)
   entry 에서 시작해, 이웃 중 질의에 더 가까운 노드가 있으면 이동합니다.
   더 가까운 이웃이 없으면 현재 노드를 돌려줍니다.

3. insert_node(vectors, graph, node, M=5, ef_construction=10, seed=0)
   그래프에 새 노드를 추가합니다.
   - graph 가 비어 있으면 graph[node] = [] 로 두고 반환합니다.
   - 진입점은 그래프의 첫 번째 키를 씁니다.
   - search_layer 로 ef_construction 개 후보를 찾고, 가장 가까운 M개를 새 노드의 이웃으로 둡니다.
   - 각 이웃에도 새 노드를 양방향으로 추가하고, 이웃의 연결이 M을 넘으면
     그 이웃 기준으로 먼 것부터 제거합니다.
   - 반환: 갱신된 graph.
"""

import heapq

import numpy as np
from hublab import embed


def _dist(query, vectors, node):
    return float(((vectors[node] - query) ** 2).sum())


def search_layer(query, vectors, graph: dict, entries: list[int], ef: int) -> list[int]:
    if not entries or ef <= 0:
        return []
    visited = set(entries)
    cand = [(_dist(query, vectors, e), e) for e in entries]
    best = [(-d, e) for d, e in cand]
    heapq.heapify(cand)
    heapq.heapify(best)
    while cand:
        dcur, cur = heapq.heappop(cand)
        if len(best) >= ef and dcur > -best[0][0]:
            break
        for nb in graph.get(cur, []):
            if nb in visited:
                continue
            visited.add(nb)
            dn = _dist(query, vectors, nb)
            if len(best) < ef or dn < -best[0][0]:
                heapq.heappush(cand, (dn, nb))
                heapq.heappush(best, (-dn, nb))
                if len(best) > ef:
                    heapq.heappop(best)
    return [e for _, e in sorted((-d, e) for d, e in best)]


def greedy_search(query, vectors, graph: dict, entry: int) -> int:
    current = entry
    current_d = _dist(query, vectors, current)
    while True:
        best, best_d = current, current_d
        for nb in graph.get(current, []):
            dn = _dist(query, vectors, nb)
            if dn < best_d:
                best, best_d = nb, dn
        if best == current:
            return current
        current, current_d = best, best_d


def insert_node(vectors, graph: dict, node: int, M: int = 5, ef_construction: int = 10, seed: int = 0) -> dict:
    graph.setdefault(node, [])
    if len(graph) == 1:
        return graph
    entry = next(iter(graph))
    cand = search_layer(vectors[node], vectors, graph, [entry], ef_construction)
    neighbors = [c for c in cand if c != node][:M]
    graph[node] = neighbors
    for nb in neighbors:
        graph.setdefault(nb, []).append(node)
        if len(graph[nb]) > M:
            graph[nb].sort(key=lambda x: _dist(vectors[nb], vectors, x))
            graph[nb] = graph[nb][:M]
    return graph


if __name__ == "__main__":
    X = np.array([[0.0], [1.0], [2.0], [3.0]])
    g = {0: [1], 1: [0, 2], 2: [1, 3], 3: [2]}
    print("beam:", search_layer(np.array([2.2]), X, g, [0], 4))
    print("greedy:", greedy_search(np.array([2.8]), X, g, 0))

    # ------------------------------------------------------------------ 자가 채점
    # 1) search_layer
    X = np.array([[0.0], [1.0], [2.0], [3.0], [10.0]])
    graph = {0: [1], 1: [0, 2], 2: [1, 3], 3: [2, 4], 4: [3]}
    got = search_layer(np.array([2.2]), X, graph, [0], ef=5)
    assert got and got[0] == 2, f"2.2 에 가장 가까운 노드는 2: {got}"
    ds = [_dist(np.array([2.2]), X, i) for i in got]
    assert all(ds[i] <= ds[i + 1] for i in range(len(ds) - 1)), f"거리 오름차순이어야 합니다: {ds}"
    assert len(got) <= 5 and len(set(got)) == len(got), "ef 이하, 중복 없음"
    small = search_layer(np.array([2.2]), X, graph, [0], ef=2)
    assert len(small) <= 2, f"ef 를 지켜야 합니다: {small}"
    assert search_layer(np.array([2.2]), X, graph, [4], ef=5)[0] == 2, "먼 시작점에서도 빔 탐색이 가까운 노드를 찾습니다"
    assert search_layer(np.array([0.0]), X, {}, [], 5) == [], "빈 그래프는 빈 리스트"

    # 2) greedy_search
    assert greedy_search(np.array([2.8]), X, graph, 0) == 3, "0→1→2→3 으로 이동"
    assert greedy_search(np.array([10.0]), X, graph, 0) == 4, "체인 끝까지 이동"
    assert greedy_search(np.array([0.1]), X, graph, 2) in (1, 0), "왼쪽으로 이동"
    assert greedy_search(np.array([2.2]), X, {}, 0) == 0, "이웃이 없으면 시작점"

    # 3) insert_node
    X = np.array([[0.0], [1.0], [2.0], [3.0], [2.1]])
    graph = {0: [1], 1: [0, 2], 2: [1, 3], 3: [2]}
    insert_node(X, graph, 4, M=3, ef_construction=4)
    assert 4 in graph and graph[4], "새 노드에 이웃이 있어야 합니다"
    assert all(4 in graph[nb] for nb in graph[4]), "양방향 연결"
    assert all(len(v) <= 3 for v in graph.values()), f"연결 수는 M 이하: {graph}"
    # 새 노드와 가장 가까운 기존 노드가 연결되는지
    X2 = np.array([[0.0], [1.0], [2.0], [10.0], [2.1]])
    g2 = {0: [1], 1: [0, 2], 2: [1], 3: [2]}
    insert_node(X2, g2, 4, M=2, ef_construction=4)
    assert 4 in g2[2], f"2 근처 새 노드는 2와 연결되어야 합니다: {g2}"
    empty = {}
    insert_node(X2, empty, 0)
    assert empty == {0: []}, "빈 그래프에는 노드만 추가"

    # 실제 임베딩에서도 그래프가 만들어지는지
    vecs = embed.encode(["반품은 7일 이내입니다.", "배송비는 6,000원입니다.", "환불은 3일 이내입니다."], backend="hash")
    g3 = {}
    for i in range(len(vecs)):
        insert_node(vecs, g3, i, M=2, ef_construction=2)
    assert len(g3) == 3 and any(g3.values()), g3

    print("✅ 모든 테스트 통과!")
