"""속성 그래프를 networkx로 만들고 관계를 따라가 본다.

Neo4j 없이도 노드·관계·속성·방향의 사고방식을 그대로 연습할 수 있다.
"""

import networkx as nx


def build_graph() -> nx.MultiDiGraph:
    g = nx.MultiDiGraph()

    nodes = [
        ("c:kim", {"label": "Customer", "name": "김민수", "tier": "gold"}),
        ("o:1042", {"label": "Order", "name": "주문 O-1042", "total": 89000}),
        ("o:1043", {"label": "Order", "name": "주문 O-1043", "total": 24000}),
        ("p:charger", {"label": "Product", "name": "충전기 X200", "category": "전원"}),
        ("p:adapter", {"label": "Product", "name": "어댑터 A10", "category": "전원"}),
        ("part:br7", {"label": "Part", "name": "부품 BR-7", "risk": "high"}),
        ("sup:daesung", {"label": "Supplier", "name": "대성전자"}),
    ]
    for node_id, attrs in nodes:
        g.add_node(node_id, **attrs)

    edges = [
        ("c:kim", "o:1042", "PLACED", {"date": "2026-11-02"}),
        ("c:kim", "o:1043", "PLACED", {"date": "2026-11-20"}),
        ("o:1042", "p:charger", "CONTAINS", {"qty": 1}),
        ("o:1043", "p:adapter", "CONTAINS", {"qty": 2}),
        ("p:charger", "part:br7", "USES", {"qty": 1}),
        ("p:adapter", "part:br7", "USES", {"qty": 1}),
        ("part:br7", "sup:daesung", "SUPPLIED_BY", {"since": "2024-03"}),
    ]
    for src, dst, rel, attrs in edges:
        g.add_edge(src, dst, type=rel, **attrs)

    return g


def out_neighbors(graph, node, rel_type=None):
    """관계 유형을 존중하는 바깥 방향 이웃."""
    found = []
    for _, dst, data in graph.out_edges(node, data=True):
        if rel_type is None or data.get("type") == rel_type:
            found.append(dst)
    return sorted(set(found))


g = build_graph()

print("[1] 그래프 규모")
print(f"  노드 {g.number_of_nodes()}개, 관계 {g.number_of_edges()}개")

print("\n[2] 김민수 고객이 주문한 주문")
print(" ", out_neighbors(g, "c:kim", "PLACED"))

print("\n[3] 부품 BR-7을 쓰는 제품 — 들어오는 관계를 본다")
users = [src for src, _, data in g.in_edges("part:br7", data=True) if data.get("type") == "USES"]
print(" ", sorted(set(users)))
print("  (part:br7 에서 out_edges 로 USES 를 찾으면 비어 있다. 방향이 반대이기 때문이다.)")

print("\n[4] 부품에서 출발해 양방향으로 2홉")
undirected = g.to_undirected()
reached = nx.single_source_shortest_path_length(undirected, "part:br7", cutoff=2)
print(" ", {n: d for n, d in sorted(reached.items()) if n != "part:br7"})

print("\n[5] 부품과 고객 사이의 최단 경로")
path = nx.shortest_path(undirected, "part:br7", "c:kim")
print(" ", " -> ".join(f"{g.nodes[n]['name']}" for n in path))

print("\n[6] 읽을 것")
print("  - 관계 유형을 지정하지 않으면 다른 의미의 관계까지 섞인다.")
print("  - 방향을 무시한 탐색은 편리하지만, 어떤 경로가 실제 의미인지 다시 확인해야 한다.")
print("  - 그래프 질의의 핵심은 '어떤 관계를 몇 홉까지 따라갈 것인가'를 정하는 일이다.")
