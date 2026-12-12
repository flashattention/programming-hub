"""실습: 벡터 진입 + 그래프 확장, RRF 융합, Cypher 안전 검증

1. expand_context(graph, seeds, hops=2, allowed_relations=None) -> list[str]
   seeds 에서 시작해 최대 hops 홉 안에 닿는 노드를 정렬해 돌려준다.
   seeds 자신도 결과에 포함한다. 그래프에 없는 seed 는 무시한다.
   allowed_relations 가 주어지면 그 관계 유형의 엣지만 따른다.
   hops 가 0 이면 존재하는 seed 만 돌려준다.

2. rrf_fuse(rankings, k=60) -> list[tuple[str, float]]
   각 순위 목록의 1위부터 rank=1 로 두고, 문서마다 1/(k+rank) 를 더한다.
   점수 내림차순, 동점이면 문서 ID 오름차순으로 정렬한다.
   점수는 소수점 여섯 자리에서 반올림한다.

3. validate_cypher(cypher, allowed_labels, allowed_relations, max_limit=100)
      -> tuple[bool, str]
   - CREATE·MERGE·DELETE·DETACH·SET·REMOVE·DROP·LOAD·CALL 이 있으면 거부
   - MATCH 와 RETURN 이 모두 없으면 거부
   - :Label 형태의 레이블·관계가 allowlist 에 없으면 거부
   - LIMIT 이 없거나 max_limit 을 넘으면 거부
   통과하면 (True, "ok"), 아니면 (False, 이유) 를 돌려준다.

힌트: 정규식 r":([A-Za-z_]\\w*)" 로 레이블·관계 토큰을 찾고,
      r"\\bLIMIT\\s+(\\d+)" 로 행 수 제한을 읽습니다.
"""

import re

import networkx as nx

FORBIDDEN = ("CREATE", "MERGE", "DELETE", "DETACH", "SET", "REMOVE", "DROP", "LOAD", "CALL")


def expand_context(
    graph: nx.Graph,
    seeds: set[str] | list[str],
    hops: int = 2,
    allowed_relations: set[str] | None = None,
) -> list[str]:
    start = {s for s in seeds if s in graph}
    seen = set(start)
    frontier = set(start)
    for _ in range(hops):
        nxt = set()
        for node in frontier:
            for neighbor in graph.neighbors(node):
                rel = graph[node][neighbor].get("relation")
                if allowed_relations is not None and rel not in allowed_relations:
                    continue
                if neighbor not in seen:
                    seen.add(neighbor)
                    nxt.add(neighbor)
        frontier = nxt
    return sorted(seen)


def rrf_fuse(rankings: list[list[str]], k: int = 60) -> list[tuple[str, float]]:
    scores: dict[str, float] = {}
    for ranking in rankings:
        for rank, doc in enumerate(ranking, start=1):
            scores[doc] = scores.get(doc, 0.0) + 1.0 / (k + rank)
    result = [(doc, round(score, 6)) for doc, score in scores.items()]
    result.sort(key=lambda pair: (-pair[1], pair[0]))
    return result


def validate_cypher(
    cypher: str,
    allowed_labels: set[str],
    allowed_relations: set[str],
    max_limit: int = 100,
) -> tuple[bool, str]:
    upper = cypher.upper()
    for word in FORBIDDEN:
        if re.search(rf"\b{word}\b", upper):
            return False, f"금지된 키워드: {word}"
    if "MATCH" not in upper or "RETURN" not in upper:
        return False, "MATCH와 RETURN이 필요합니다"
    tokens = set(re.findall(r":([A-Za-z_]\w*)", cypher))
    unknown = tokens - allowed_labels - allowed_relations
    if unknown:
        return False, f"허용되지 않은 레이블·관계: {sorted(unknown)}"
    m = re.search(r"\bLIMIT\s+(\d+)", upper)
    if not m:
        return False, "LIMIT이 필요합니다"
    if int(m.group(1)) > max_limit:
        return False, f"LIMIT이 최대값 {max_limit}을 넘습니다"
    return True, "ok"


if __name__ == "__main__":
    g = nx.Graph()
    for a, b, rel in [("a", "b", "R"), ("b", "c", "R"), ("c", "d", "OTHER")]:
        g.add_edge(a, b, relation=rel)
    print(expand_context(g, {"a"}, hops=2, allowed_relations={"R"}))
    print(rrf_fuse([["a", "b"], ["b", "c"]]))
    print(validate_cypher("MATCH (c:Customer) RETURN c LIMIT 5", {"Customer"}, set()))

    # ------------------------------------------------------------------ 자가 채점
    g = nx.Graph()
    for a, b, rel in [("a", "b", "NEXT"), ("b", "c", "NEXT"), ("c", "d", "OTHER")]:
        g.add_edge(a, b, relation=rel)

    assert expand_context(g, {"a"}, hops=0) == ["a"], "0홉은 seed 자신만"
    assert expand_context(g, {"a"}, hops=1, allowed_relations={"NEXT"}) == ["a", "b"], "1홉 NEXT"
    assert expand_context(g, {"a"}, hops=2, allowed_relations={"NEXT"}) == ["a", "b", "c"], "2홉 NEXT"
    assert expand_context(g, {"a"}, hops=3, allowed_relations={"NEXT"}) == ["a", "b", "c"], "OTHER 는 허용하지 않음"
    assert expand_context(g, {"a"}, hops=3) == ["a", "b", "c", "d"], "관계 제한이 없으면 OTHER 도 따른다"
    assert expand_context(g, {"없는노드"}, hops=2) == [], "없는 seed 는 무시"
    assert expand_context(g, {"c", "a"}, hops=1, allowed_relations={"NEXT"}) == ["a", "b", "c"], "여러 seed"

    assert rrf_fuse([["a", "b"], ["b", "c"]]) == [
        ("b", round(1 / 62 + 1 / 61, 6)),
        ("a", round(1 / 61, 6)),
        ("c", round(1 / 62, 6)),
    ], "RRF 순위와 점수"
    assert rrf_fuse([["a", "b"], ["b", "a"]], k=0) == [("a", 1.5), ("b", 1.5)], "동점이면 ID 오름차순"
    assert rrf_fuse([["x"], ["x"]], k=0) == [("x", 2.0)], "같은 문서는 점수를 더한다"
    assert rrf_fuse([]) == [], "빈 입력은 빈 결과"

    labels, rels = {"Customer", "Order"}, {"PLACED"}
    ok, reason = validate_cypher("MATCH (c:Customer)-[:PLACED]->(o:Order) RETURN o.id LIMIT 10", labels, rels)
    assert ok and reason == "ok", f"정상 질의는 통과해야 합니다: {reason}"
    assert validate_cypher("MATCH (c:Customer) DETACH DELETE c", labels, rels)[0] is False, "쓰기 동작 거부"
    assert validate_cypher("MATCH (c:Customer) SET c.name = 'x' RETURN c LIMIT 5", labels, rels)[0] is False, "SET 거부"
    assert validate_cypher("MATCH (s:Secret) RETURN s LIMIT 5", labels, rels)[0] is False, "허용되지 않은 레이블 거부"
    assert validate_cypher("MATCH (c:Customer) RETURN c", labels, rels)[0] is False, "LIMIT 없으면 거부"
    assert validate_cypher("MATCH (c:Customer) RETURN c LIMIT 101", labels, rels, max_limit=100)[0] is False, "최대 LIMIT 초과 거부"
    ok, reason = validate_cypher("MATCH (c:Customer) RETURN c LIMIT 100", labels, rels)
    assert ok, f"경계값 100은 통과: {reason}"
    assert validate_cypher("MATCH (c:Customer) RETURN c LIMIT 5", labels, rels)[0] is True, "허용 레이블 통과"
    assert validate_cypher("MATCH (c:Customer) RETURN c LIMIT 5", {"Customer"}, {"PLACED"})[0] is True, "관계 allowlist 와 무관한 질의도 통과"

    print("✅ 모든 테스트 통과!")
