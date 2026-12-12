"""엔티티 그래프에서 Louvain 커뮤니티를 찾고 모듈성을 확인한다."""

import networkx as nx


def build_graph() -> nx.Graph:
    g = nx.Graph()
    edges = [
        ("대성전자", "BR-7", "SUPPLIES"),
        ("BR-7", "충전기 X200", "USED_IN"),
        ("충전기 X200", "전원", "IN_CATEGORY"),
        ("대성전자", "대성물산", "AFFILIATED"),
        ("한빛물류", "서울창고", "OPERATES"),
        ("서울창고", "배송 지연", "CAUSED"),
        ("한빛물류", "배송 지연", "RELATED"),
        ("서울창고", "충전기 X200", "STORES"),
    ]
    for a, b, rel in edges:
        g.add_edge(a, b, relation=rel, weight=1.0)
    return g


g = build_graph()
communities = nx.community.louvain_communities(g, seed=42, weight="weight")
communities = sorted(communities, key=lambda c: (-len(c), sorted(c)[0]))

print("[1] 커뮤니티")
for i, nodes in enumerate(communities, 1):
    print(f"  C{i}: {len(nodes)}개 — {sorted(nodes)}")

print("\n[2] 모듈성")
mod = nx.community.modularity(g, communities)
print(f"  modularity = {mod:.3f}")
print("  0에 가까우면 군집 구조가 약하고, 1에 가까울수록 뚜렷하다.")

print("\n[3] 커뮤니티 내부 관계")
for i, nodes in enumerate(communities, 1):
    internal = [(a, b, d["relation"]) for a, b, d in g.edges(data=True) if a in nodes and b in nodes]
    print(f"  C{i}:")
    for a, b, rel in internal:
        print(f"    {a} -[{rel}]-> {b}")

print("\n[4] 읽을 것")
print("  - 커뮤니티는 '내부 연결이 더 촘촘한 묶음'이다. 정답이 아니라 요약 단위다.")
print("  - seed 를 고정해도 그래프가 바뀌면 결과가 달라질 수 있다.")
print("  - 작은 커뮤니티는 요약 가치가 낮을 수 있으므로 최소 크기를 두는 것이 좋다.")
