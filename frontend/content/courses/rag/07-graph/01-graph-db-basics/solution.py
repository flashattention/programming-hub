"""실습: 관계 유형과 방향을 존중하는 그래프 탐색

1. out_neighbors(graph, node, rel_type=None) -> list[str]
   node 에서 바깥 방향으로 나가는 이웃을 중복 없이 정렬해 돌려준다.
   rel_type 이 주어지면 그 유형의 관계만 따른다.
   없는 노드이거나 이웃이 없으면 빈 리스트.

2. reachable_within(graph, start, max_hops, rel_type=None) -> list[str]
   start 에서 바깥 방향으로 1홉에서 max_hops 홉 안에 닿는 노드를
   중복 없이 정렬해 돌려준다. start 자신은 포함하지 않는다.
   max_hops 가 0 이면 빈 리스트.

3. shortest_path_len(graph, src, dst) -> int
   바깥 방향 관계를 따라가는 최단 경로의 간선 수.
   경로가 없으면 -1, src == dst 이면 0.

힌트: collections.deque 로 너비 우선 탐색을 하고, networkx 의 out_edges 와
      get_edge_data 를 사용합니다. 관계 유형은 data["type"] 에 들어 있습니다.
"""

from collections import deque

import networkx as nx


def out_neighbors(graph: nx.MultiDiGraph, node: str, rel_type: str | None = None) -> list[str]:
    found = []
    for _, dst, data in graph.out_edges(node, data=True):
        if rel_type is None or data.get("type") == rel_type:
            found.append(dst)
    return sorted(set(found))


def reachable_within(
    graph: nx.MultiDiGraph,
    start: str,
    max_hops: int,
    rel_type: str | None = None,
) -> list[str]:
    if max_hops <= 0 or start not in graph:
        return []
    seen = {start}
    queue = deque([(start, 0)])
    out = []
    while queue:
        node, depth = queue.popleft()
        if depth == max_hops:
            continue
        for nxt in out_neighbors(graph, node, rel_type):
            if nxt not in seen:
                seen.add(nxt)
                out.append(nxt)
                queue.append((nxt, depth + 1))
    return sorted(out)


def shortest_path_len(graph: nx.MultiDiGraph, src: str, dst: str) -> int:
    if src not in graph or dst not in graph:
        return -1
    if src == dst:
        return 0
    seen = {src}
    queue = deque([(src, 0)])
    while queue:
        node, depth = queue.popleft()
        for nxt in out_neighbors(graph, node):
            if nxt == dst:
                return depth + 1
            if nxt not in seen:
                seen.add(nxt)
                queue.append((nxt, depth + 1))
    return -1


def make_graph() -> nx.MultiDiGraph:
    g = nx.MultiDiGraph()
    edges = [
        ("c1", "o1", "PLACED"),
        ("c1", "o2", "PLACED"),
        ("o1", "p1", "CONTAINS"),
        ("o1", "p2", "CONTAINS"),
        ("o2", "p3", "CONTAINS"),
        ("p1", "part1", "USES"),
        ("p1", "part3", "USES"),
        ("p2", "part2", "USES"),
        ("p3", "part2", "USES"),
        ("part1", "s1", "SUPPLIED_BY"),
        ("part2", "s1", "SUPPLIED_BY"),
        ("part3", "s2", "SUPPLIED_BY"),
    ]
    for src, dst, rel in edges:
        g.add_edge(src, dst, type=rel)
    return g


if __name__ == "__main__":
    g = make_graph()
    print("c1 의 주문:", out_neighbors(g, "c1", "PLACED"))
    print("part1 에서 2홉:", reachable_within(g, "part1", 2, "SUPPLIED_BY"))

    # ------------------------------------------------------------------ 자가 채점
    g = make_graph()
    assert out_neighbors(g, "c1", "PLACED") == ["o1", "o2"], "c1 의 PLACED 이웃은 o1, o2 입니다"
    assert out_neighbors(g, "c1") == ["o1", "o2"], "관계 유형을 생략하면 모든 바깥 방향 이웃입니다"
    assert out_neighbors(g, "o1", "CONTAINS") == ["p1", "p2"], "o1 이 포함한 제품 두 개"
    assert out_neighbors(g, "p1", "USES") == ["part1", "part3"], "p1 이 사용하는 부품 두 개"
    assert out_neighbors(g, "part1", "USES") == [], "방향이 반대이면 out_edges 에 없다"
    assert out_neighbors(g, "없는노드") == [], "없는 노드는 빈 리스트"

    chain = nx.MultiDiGraph()
    for a, b in [("a", "b"), ("b", "c"), ("c", "d")]:
        chain.add_edge(a, b, type="NEXT")
    assert reachable_within(chain, "a", 1, "NEXT") == ["b"], "1홉은 b 만"
    assert reachable_within(chain, "a", 2, "NEXT") == ["b", "c"], "2홉은 b, c"
    assert reachable_within(chain, "a", 3, "NEXT") == ["b", "c", "d"], "3홉은 끝까지"
    assert reachable_within(chain, "a", 0, "NEXT") == [], "0홉은 빈 리스트"
    assert reachable_within(chain, "c", 3, "NEXT") == ["d"], "방향을 거스르지 않는다"
    assert reachable_within(chain, "a", 3, "OTHER") == [], "없는 관계 유형은 빈 리스트"
    assert reachable_within(chain, "없는노드", 3) == [], "없는 시작점은 빈 리스트"

    assert shortest_path_len(chain, "a", "d") == 3, "a→b→c→d 는 3간선"
    assert shortest_path_len(chain, "a", "a") == 0, "같은 노드는 0"
    assert shortest_path_len(chain, "d", "a") == -1, "방향을 거스르는 경로는 없다"
    assert shortest_path_len(chain, "a", "없는노드") == -1, "없는 노드는 -1"

    g2 = make_graph()
    assert shortest_path_len(g2, "c1", "s2") == 4, "c1→o2→p3→part2→s2 는 4간선"
    assert shortest_path_len(g2, "c1", "part3") == 3, "c1→o1→p1→part3 는 3간선"

    print("✅ 모든 테스트 통과!")
