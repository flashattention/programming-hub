"""벡터 검색으로 진입하고 그래프로 관계를 확장한다.

해시 임베딩은 글자 겹침만 잡는다. 실제 시스템에서는 의미 임베딩을 쓰지만,
흐름(검색 → 엔티티 연결 → 확장 → 컨텍스트)은 동일하다.
"""

import networkx as nx
from hublab import embed

DOCS = {
    "d1": "대성전자는 부품 BR-7을 공급한다.",
    "d2": "BR-7은 충전기 X200에 사용된다.",
    "d3": "서울창고에서 배송 지연이 발생했다.",
    "d4": "충전기 X200의 반품이 늘었다.",
}

DOC_ENTITIES = {
    "d1": {"대성전자", "BR-7"},
    "d2": {"BR-7", "충전기 X200"},
    "d3": {"서울창고"},
    "d4": {"충전기 X200"},
}


def build_graph() -> nx.Graph:
    g = nx.Graph()
    edges = [
        ("대성전자", "BR-7", "SUPPLIES"),
        ("BR-7", "충전기 X200", "USED_IN"),
        ("충전기 X200", "전원", "IN_CATEGORY"),
        ("충전기 X200", "서울창고", "STORED_AT"),
    ]
    for a, b, rel in edges:
        g.add_edge(a, b, relation=rel)
    return g


def vector_search(query: str, k: int = 2):
    ids = list(DOCS)
    doc_vecs = embed.encode([DOCS[i] for i in ids], backend="hash")
    q = embed.encode(query, kind="query", backend="hash")[0]
    scores = doc_vecs @ q
    ranked = sorted(zip(ids, scores), key=lambda pair: (-pair[1], pair[0]))
    return ranked[:k]


def expand(graph: nx.Graph, seeds: set[str], hops: int = 2, allowed: set[str] | None = None):
    seen = set(seeds)
    frontier = set(seeds)
    for _ in range(hops):
        nxt = set()
        for node in frontier:
            for neighbor in graph.neighbors(node):
                rel = graph[node][neighbor].get("relation")
                if allowed and rel not in allowed:
                    continue
                if neighbor not in seen:
                    seen.add(neighbor)
                    nxt.add(neighbor)
        frontier = nxt
    return seen


query = "BR-7 충전기 이상"
hits = vector_search(query, k=2)

print("[1] 벡터 검색 상위 문서")
for doc_id, score in hits:
    print(f"  {doc_id} score={score:.3f}  {DOCS[doc_id]}")

seeds = set()
for doc_id, _ in hits:
    seeds |= DOC_ENTITIES[doc_id]
print("\n[2] 연결된 엔티티", sorted(seeds))

g = build_graph()
context_nodes = expand(g, seeds, hops=2, allowed={"SUPPLIES", "USED_IN", "STORED_AT"})
print("\n[3] 그래프 확장 결과", sorted(context_nodes))

print("\n[4] 컨텍스트 조립")
for doc_id, score in hits:
    print(f"  [문서 {doc_id}] {DOCS[doc_id]}")
for a, b, data in g.edges(data=True):
    if a in context_nodes and b in context_nodes:
        print(f"  [관계] {a} -[{data['relation']}]-> {b}")

print("\n[5] 읽을 것")
print("  - 벡터 검색은 진입점을 찾고, 그래프는 그 주변의 관계를 확장한다.")
print("  - 확장에 관계 유형을 제한하지 않으면 관련 없는 노드가 컨텍스트에 섞인다.")
print("  - 문서와 관계에 출처 ID를 붙여야 답변에서 인용할 수 있다.")
