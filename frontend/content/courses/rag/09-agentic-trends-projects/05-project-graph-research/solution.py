"""GraphRAG 리서치 어시스턴트의 기본 부품: 지식 그래프·지역 사실·질문 라우팅

1. build_kg(triples) -> nx.Graph
   triples 는 (주어, 관계, 목적어) 튜플 리스트다.
   주어와 목적어를 노드로, 관계를 엣지 속성 relation 으로 하는 무방향 그래프를 만든다.

2. local_facts(graph, entity, hops=1) -> list[str]
   entity 에서 무방향으로 최대 hops 홉 안에 닿는 노드 집합을 구하고,
   그 집합 안의 양 끝점을 가진 엣지를 "s -[relation]-> o" 문자열로 만들어
   중복 없이 정렬해 돌려준다. entity 가 그래프에 없으면 빈 리스트.
   hops 가 0 이면 빈 리스트.

3. route_question(question, entities) -> str
   entities 중 하나라도 question 에 부분 문자열로 등장하면 "local".
   그렇지 않고 question 에 "전체","공통","요약","트렌드","원인" 중 하나가 있으면 "global".
   둘 다 아니면 "vector".

힌트: collections.deque 로 BFS 를 하고, graph.edges(data=True) 로 관계를 읽습니다.
"""

from collections import deque

import networkx as nx

GLOBAL_WORDS = ("전체", "공통", "요약", "트렌드", "원인")


def build_kg(triples: list[tuple[str, str, str]]) -> nx.Graph:
    g = nx.Graph()
    for subject, relation, obj in triples:
        g.add_edge(subject, obj, relation=relation)
    return g


def local_facts(graph: nx.Graph, entity: str, hops: int = 1) -> list[str]:
    if hops <= 0 or entity not in graph:
        return []
    seen = {entity}
    queue = deque([(entity, 0)])
    while queue:
        node, depth = queue.popleft()
        if depth == hops:
            continue
        for neighbor in graph.neighbors(node):
            if neighbor not in seen:
                seen.add(neighbor)
                queue.append((neighbor, depth + 1))
    facts = set()
    for a, b, data in graph.edges(data=True):
        if a in seen and b in seen:
            facts.add(f"{a} -[{data.get('relation')}]-> {b}")
    return sorted(facts)


def route_question(question: str, entities: set[str]) -> str:
    if any(entity in question for entity in entities):
        return "local"
    if any(word in question for word in GLOBAL_WORDS):
        return "global"
    return "vector"


if __name__ == "__main__":
    triples = [
        ("대성전자", "SUPPLIES", "BR-7"),
        ("BR-7", "USED_IN", "충전기 X200"),
        ("한빛물류", "OPERATES", "서울창고"),
    ]
    g = build_kg(triples)
    print(local_facts(g, "BR-7", hops=1))
    print(route_question("BR-7 공급사는?", {"BR-7", "대성전자"}))
    print(route_question("전체 공급망 리스크 요약", {"BR-7"}))

    # ------------------------------------------------------------------ 자가 채점
    triples = [
        ("A", "SUPPLIES", "B"),
        ("B", "USED_IN", "C"),
        ("D", "SUPPLIES", "E"),
        ("C", "CAUSED", "F"),
    ]
    g = build_kg(triples)
    assert g.number_of_nodes() == 6, "노드 여섯 개"
    assert g.number_of_edges() == 4, "엣지 네 개"
    assert g["A"]["B"]["relation"] == "SUPPLIES", "관계 속성"

    assert local_facts(g, "A", hops=1) == ["A -[SUPPLIES]-> B"], "1홉"
    assert local_facts(g, "B", hops=1) == ["A -[SUPPLIES]-> B", "B -[USED_IN]-> C"], "B 주변 두 관계"
    assert local_facts(g, "A", hops=2) == [
        "A -[SUPPLIES]-> B",
        "B -[USED_IN]-> C",
    ], "2홉은 C까지지만 C의 다른 관계는 포함하지 않는다"
    assert local_facts(g, "C", hops=2) == [
        "A -[SUPPLIES]-> B",
        "B -[USED_IN]-> C",
        "C -[CAUSED]-> F",
    ], "C에서 2홉은 B, F, A"
    assert local_facts(g, "없는노드") == [], "없는 엔티티"
    assert local_facts(g, "A", hops=0) == [], "0홉"
    assert local_facts(g, "A", hops=10) == [
        "A -[SUPPLIES]-> B",
        "B -[USED_IN]-> C",
        "C -[CAUSED]-> F",
    ], "닿는 컴포넌트의 모든 관계"

    entities = {"BR-7", "대성전자"}
    assert route_question("BR-7 공급사는?", entities) == "local", "엔티티가 있으면 local"
    assert route_question("대성전자와 한빛물류의 관계", entities) == "local", "엔티티 우선"
    assert route_question("전체 공급망 리스크 요약", entities) == "global", "전역 단어"
    assert route_question("올해 주요 원인은?", {"BR-7"}) == "global", "원인"
    assert route_question("반품 기간은?", entities) == "vector", "기본은 vector"
    assert route_question("BR-7 전체 요약", entities) == "local", "엔티티가 전역 단어보다 우선"

    print("✅ 모든 테스트 통과!")
