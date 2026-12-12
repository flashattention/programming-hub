"""같은 질문을 Cypher 문장과 networkx 순회로 나란히 표현한다.

문법을 외우는 것이 목적이 아니다. 질의의 '패턴'이 코드의 순회로 어떻게 바뀌는지 본다.
"""

import networkx as nx


def make_graph():
    g = nx.MultiDiGraph()
    g.add_node("c:kim", label="Customer", name="김민수")
    g.add_node("o:1042", label="Order", name="O-1042")
    g.add_node("p:charger", label="Product", name="충전기 X200")
    g.add_node("part:br7", label="Part", name="부품 BR-7")
    g.add_node("sup:daesung", label="Supplier", name="대성전자")
    g.add_edge("c:kim", "o:1042", type="PLACED")
    g.add_edge("o:1042", "p:charger", type="CONTAINS")
    g.add_edge("p:charger", "part:br7", type="USES")
    g.add_edge("part:br7", "sup:daesung", type="SUPPLIED_BY")
    return g


def out_with_type(g, node, rel):
    return sorted(
        dst
        for _, dst, data in g.out_edges(node, data=True)
        if data.get("type") == rel
    )


g = make_graph()

print("[질의 1] 김민수의 주문")
print("Cypher:")
print('  MATCH (c:Customer {name: "김민수"})-[:PLACED]->(o:Order)')
print("  RETURN o.id, o.total")
print("networkx:")
orders = out_with_type(g, "c:kim", "PLACED")
print(" ", [(o, g.nodes[o]["name"]) for o in orders])

print("\n[질의 2] 부품 BR-7이 들어간 제품 — 관계 방향을 거슬러 올라간다")
print("Cypher:")
print('  MATCH (p:Product)-[:USES]->(part:Part {id: "BR-7"})')
print("  RETURN p.name")
print("networkx:")
products = [
    src
    for src, _, data in g.in_edges("part:br7", data=True)
    if data.get("type") == "USES"
]
print(" ", [g.nodes[p]["name"] for p in products])

print("\n[질의 3] 부품에서 1~3홉 안에 닿는 대상")
print("Cypher:")
print('  MATCH path = (part:Part {id: "BR-7"})-[*1..3]-(other)')
print("  RETURN other.name, length(path)")
print("networkx:")
undirected = g.to_undirected()
lengths = nx.single_source_shortest_path_length(undirected, "part:br7", cutoff=3)
for node, hops in sorted(lengths.items(), key=lambda pair: (pair[1], pair[0])):
    if node == "part:br7":
        continue
    print(f"  {hops}홉  {g.nodes[node]['name']}")

print("\n[읽을 것]")
print("  - Cypher의 화살표는 방향을, 대괄호는 관계 유형을, 별표는 홉 범위를 나타낸다.")
print("  - 같은 질의를 코드로 옮기면 out_edges와 in_edges의 차이가 드러난다.")
print("  - 가변 길이 경로는 상한을 두지 않으면 슈퍼노드에서 폭발할 수 있다.")
