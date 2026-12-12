"""해상도(resolution)를 바꿔 커뮤니티 크기와 개수가 어떻게 달라지는지 본다.

해상도가 높을수록 커뮤니티가 작고 많아진다. 전역 요약의 단위를 정할 때 쓴다.
"""

import networkx as nx


def build_graph() -> nx.Graph:
    g = nx.Graph()
    edges = [
        ("대성전자", "BR-7"), ("BR-7", "충전기 X200"), ("충전기 X200", "전원"),
        ("대성전자", "대성물산"), ("대성물산", "부품창고"),
        ("한빛물류", "서울창고"), ("서울창고", "배송 지연"), ("한빛물류", "배송 지연"),
        ("서울창고", "충전기 X200"), ("부품창고", "서울창고"),
        ("고객지원", "배송 지연"), ("고객지원", "반품 정책"),
    ]
    g.add_edges_from(edges)
    return g


g = build_graph()

print(f"노드 {g.number_of_nodes()}개, 간선 {g.number_of_edges()}개")
print("\n[1] 해상도별 커뮤니티")
for resolution in (0.3, 0.6, 1.0, 1.5):
    communities = nx.community.louvain_communities(g, seed=42, resolution=resolution)
    sizes = sorted((len(c) for c in communities), reverse=True)
    print(f"  resolution={resolution:<4} 커뮤니티 {len(communities)}개, 크기 {sizes}")
    for c in sorted(communities, key=lambda x: (-len(x), sorted(x)[0])):
        print(f"      {sorted(c)}")

print("\n[2] 읽을 것")
print("  - 해상도가 높아지면 작은 커뮤니티가 많아지고, 요약이 세분화된다.")
print("  - 너무 작으면 맥락이 사라지고, 너무 크면 전역 질문에 필요한 세부가 뭉개진다.")
print("  - 계층적 커뮤니티를 만들면 여러 해상도의 요약을 함께 보관할 수 있다.")
print("  - 최종 해상도는 질문 세트로 평가해 고른다. 정답은 데이터마다 다르다.")
