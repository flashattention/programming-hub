"""실습: 질의 확장·분해·라우팅·RRF — 정답"""

import re


def expand_queries(query: str, synonyms: dict[str, list[str]]) -> list[str]:
    out = [query]
    for word, alternatives in synonyms.items():
        if word not in query:
            continue
        for alt in alternatives:
            variant = query.replace(word, alt)
            if variant not in out:
                out.append(variant)
    return out


def decompose(query: str) -> list[str]:
    parts = re.split(r"\s+(?:그리고|및|또한)\s+", query)
    cleaned = [part.strip().rstrip("?").strip() for part in parts]
    cleaned = [part for part in cleaned if part]
    return cleaned or [query]


def route_query(query: str, routes: dict[str, list[str]]) -> str | None:
    scored = []
    for name, patterns in routes.items():
        hits = sum(1 for pattern in patterns if re.search(pattern, query, re.IGNORECASE))
        if hits:
            scored.append((hits, name))
    if not scored:
        return None
    scored.sort(key=lambda row: (-row[0], row[1]))
    if len(scored) > 1 and scored[0][0] == scored[1][0]:
        return None
    return scored[0][1]


def rrf(rankings: list[list[str]], k: int = 60) -> list[str]:
    scores: dict[str, float] = {}
    for ranking in rankings:
        for rank, doc_id in enumerate(ranking, start=1):
            scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + rank)
    return sorted(scores, key=lambda doc_id: (-scores[doc_id], doc_id))


if __name__ == "__main__":
    print(expand_queries("환불 기간", {"환불": ["반품 환불", "결제 취소"]}))
    print(decompose("계약 갱신 조건 그리고 위약금 알려줘"))
    print(route_query("HB-2026-01 배송 조회", {"orders": [r"HB-\d{4}-\d{2}", r"배송"], "policies": [r"반품"]}))
    print(rrf([["a", "b"], ["b", "c"]]))

    # ------------------------------------------------------------------ 자가 채점
    synonyms = {"환불": ["반품 환불", "결제 취소"], "택배": ["배송"]}
    expanded = expand_queries("환불 기간", synonyms)
    assert expanded == ["환불 기간", "반품 환불 기간", "결제 취소 기간"], expanded
    assert expand_queries("교환 기간", synonyms) == ["교환 기간"], "해당 단어가 없으면 원 질의만"
    dup = expand_queries("환불 환불", {"환불": ["환불"]})
    assert dup == ["환불 환불"], f"중복 제거: {dup}"

    parts = decompose("계약 갱신 조건 그리고 위약금 알려줘")
    assert parts == ["계약 갱신 조건", "위약금 알려줘"], parts
    assert decompose("반품 및 교환 규정") == ["반품", "교환 규정"], decompose("반품 및 교환 규정")
    assert decompose("환불 기간?") == ["환불 기간"], "끝 물음표 제거"
    assert decompose("한 가지 질문") == ["한 가지 질문"], "나눌 수 없으면 그대로"

    routes = {
        "orders": [r"HB-\d{4}-\d{2}", r"배송\s*조회"],
        "policies": [r"반품", r"환불"],
        "products": [r"재고", r"RTX-\d+"],
    }
    assert route_query("HB-2026-01 배송 조회", routes) == "orders", "주문 라우트"
    assert route_query("반품 환불 기간", routes) == "policies", "정책 라우트"
    assert route_query("계약 갱신", routes) is None, "매칭 없으면 폴백"
    tie_routes = {"a": [r"반품"], "b": [r"반품"]}
    assert route_query("반품", tie_routes) is None, "동점이면 폴백"

    fused = rrf([["a", "b", "c"], ["c", "a"]])
    assert fused == ["a", "c", "b"], fused
    assert rrf([]) == [], "빈 입력"
    assert rrf([["x"], ["y"]]) == ["x", "y"], "동점이면 ID 오름차순"

    print("✅ 모든 테스트 통과!")
