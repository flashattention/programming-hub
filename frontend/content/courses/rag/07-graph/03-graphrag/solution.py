"""실습: GraphRAG의 그래프 구축·커뮤니티 탐지·커뮤니티 선택

1. build_graph(triples) -> nx.Graph
   triples 는 (주어, 관계, 목적어) 튜플의 리스트다.
   주어와 목적어를 노드로, 관계를 엣지 속성 relation 으로 하는 무방향 그래프를 만든다.
   같은 두 노드 사이에 여러 관계가 있으면 마지막 관계가 남아도 된다.

2. detect_communities(graph, seed=0) -> list[list[str]]
   networkx 의 louvain_communities 로 커뮤니티를 찾는다.
   각 커뮤니티의 노드를 정렬하고, 커뮤니티 리스트는
   (크기 내림차순, 첫 노드 오름차순)으로 정렬해 돌려준다.

3. select_communities(graph, communities, query, top_k=2) -> list[list[str]]
   질문을 공백·구두점으로 나눈 토큰과, 커뮤니티에 속한 노드 이름의 토큰이
   겹치는 개수로 점수를 낸다. 점수가 0보다 큰 커뮤니티만 남기고,
   (점수 내림차순, 크기 내림차순, 첫 노드 오름차순)으로 정렬해 상위 top_k 개를 돌려준다.
   겹치는 커뮤니티가 없으면 빈 리스트.

힌트: re.split(r"[^0-9A-Za-z가-힣]+", text.lower()) 로 토큰을 나눕니다.
"""

import re

import networkx as nx


def _tokens(text: str) -> set[str]:
    return {w for w in re.split(r"[^0-9A-Za-z가-힣]+", text.lower()) if w}


def build_graph(triples: list[tuple[str, str, str]]) -> nx.Graph:
    g = nx.Graph()
    for subject, relation, obj in triples:
        g.add_edge(subject, obj, relation=relation)
    return g


def detect_communities(graph: nx.Graph, seed: int = 0) -> list[list[str]]:
    communities = [sorted(c) for c in nx.community.louvain_communities(graph, seed=seed)]
    return sorted(communities, key=lambda c: (-len(c), c[0] if c else ""))


def select_communities(
    graph: nx.Graph,
    communities: list[list[str]],
    query: str,
    top_k: int = 2,
) -> list[list[str]]:
    q = _tokens(query)
    scored = []
    for community in communities:
        text_tokens = set()
        for node in community:
            text_tokens |= _tokens(node)
        score = len(q & text_tokens)
        scored.append((score, community))
    scored = [item for item in scored if item[0] > 0]
    scored.sort(key=lambda item: (-item[0], -len(item[1]), item[1][0] if item[1] else ""))
    return [community for _, community in scored[:top_k]]


if __name__ == "__main__":
    triples = [
        ("대성전자", "SUPPLIES", "BR-7"),
        ("BR-7", "USED_IN", "충전기 X200"),
        ("한빛물류", "OPERATES", "서울창고"),
        ("서울창고", "CAUSED", "배송 지연"),
    ]
    g = build_graph(triples)
    comms = detect_communities(g)
    print("커뮤니티:", comms)
    print("선택:", select_communities(g, comms, "충전기 문제"))

    # ------------------------------------------------------------------ 자가 채점
    triples = [
        ("A", "R", "B"), ("B", "R", "C"),
        ("D", "R", "E"), ("E", "R", "F"),
        ("C", "R", "D"),
    ]
    g = build_graph(triples)
    assert g.number_of_nodes() == 6, "노드는 여섯 개여야 합니다"
    assert g.number_of_edges() == 5, "엣지는 다섯 개여야 합니다"
    assert g["A"]["B"]["relation"] == "R", "관계는 relation 속성에 저장합니다"

    comms = detect_communities(g, seed=7)
    flat = [node for c in comms for node in c]
    assert sorted(flat) == ["A", "B", "C", "D", "E", "F"], f"모든 노드가 정확히 한 번 포함되어야 합니다: {comms}"
    assert len(flat) == len(set(flat)), "커뮤니티는 서로 겹치지 않아야 합니다"
    assert all(c == sorted(c) for c in comms), "각 커뮤니티의 노드는 정렬되어야 합니다"

    manual = [["A", "B", "C"], ["D", "E", "F"]]
    chosen = select_communities(g, manual, "F 관련 이슈", top_k=1)
    assert chosen == [["D", "E", "F"]], f"F 가 속한 커뮤니티가 먼저여야 합니다: {chosen}"
    chosen = select_communities(g, manual, "A F", top_k=2)
    assert len(chosen) == 2, f"두 커뮤니티 모두 점수가 있어야 합니다: {chosen}"
    assert chosen[0] == ["A", "B", "C"], f"동점이면 크기·이름 순서로 안정 정렬합니다: {chosen}"
    assert select_communities(g, manual, "없는단어", top_k=2) == [], "겹치는 토큰이 없으면 빈 리스트"
    assert select_communities(g, manual, "A", top_k=0) == [], "top_k 가 0 이면 빈 리스트"

    triples2 = [("대성전자", "SUPPLIES", "BR-7"), ("BR-7", "USED_IN", "충전기 X200")]
    g2 = build_graph(triples2)
    comms2 = detect_communities(g2)
    assert sorted(n for c in comms2 for n in c) == ["BR-7", "대성전자", "충전기 X200"], f"작은 그래프도 모든 노드를 덮습니다: {comms2}"

    print("✅ 모든 테스트 통과!")
