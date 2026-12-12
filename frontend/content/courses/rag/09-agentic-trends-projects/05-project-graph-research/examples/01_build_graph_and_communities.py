"""트리플로 지식 그래프를 만들고 커뮤니티 요약 인덱스를 구성한다."""

import networkx as nx
from hublab import llm

TRIPLES = [
    ("대성전자", "SUPPLIES", "BR-7"),
    ("BR-7", "USED_IN", "충전기 X200"),
    ("충전기 X200", "IN_CATEGORY", "전원"),
    ("대성전자", "AFFILIATED", "대성물산"),
    ("한빛물류", "OPERATES", "서울창고"),
    ("서울창고", "CAUSED", "배송 지연"),
    ("한빛물류", "RELATED", "배송 지연"),
    ("서울창고", "STORES", "충전기 X200"),
]

g = nx.Graph()
for subject, relation, obj in TRIPLES:
    g.add_edge(subject, obj, relation=relation, source="doc:1")

communities = nx.community.louvain_communities(g, seed=42)
communities = sorted(communities, key=lambda c: (-len(c), sorted(c)[0]))

print("[1] 그래프")
print(f"  노드 {g.number_of_nodes()}개, 엣지 {g.number_of_edges()}개")
print(f"  모듈성 {nx.community.modularity(g, communities):.3f}")

print("\n[2] 커뮤니티와 요약")
for i, nodes in enumerate(communities, start=1):
    facts = [
        f"{a} -[{data['relation']}]-> {b}"
        for a, b, data in g.edges(data=True)
        if a in nodes and b in nodes
    ]
    summary = llm.chat(
        f"다음 관계를 2문장으로 요약해라.\n" + "\n".join(facts),
        system="관계에 근거해서만 요약한다.",
        mock=f"커뮤니티 {i}는 {sorted(nodes)[0]} 주변의 공급·운영 관계를 묶는다. 핵심 관계는 {len(facts)}개다.",
    ).text
    print(f"  C{i} {sorted(nodes)}")
    print(f"    요약: {summary}")
    for fact in facts:
        print(f"    - {fact}")

print("\n[3] 읽을 것")
print("  - 커뮤니티는 전역 질문의 요약 단위다. 정답이 아니라 배경이다.")
print("  - 요약에는 근거 관계와 문서 ID를 함께 저장해야 한다.")
print("  - 그래프가 바뀌면 커뮤니티와 요약을 다시 만들어야 한다.")
print("  - 엔티티 해석이 틀리면 커뮤니티도 쪼개진다.")
