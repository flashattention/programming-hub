"""실습: 질의 확장·분해·라우팅·RRF

1. expand_queries(query, synonyms) -> list[str]
   - 원 질의를 첫 번째로 둔다.
   - synonyms: {단어: [대체 표현, ...]}
   - 질의에 단어가 있으면 각 대체 표현으로 바꾼 변형을 만든다.
   - 순서를 유지하고 중복을 제거한다.

2. decompose(query) -> list[str]
   - " 그리고 ", " 및 ", " 또한 " 으로 나눈다.
   - 각 조각의 앞뒤 공백과 끝의 "?"를 제거한다.
   - 빈 조각은 버린다. 나눌 수 없으면 [query] 를 돌려준다.

3. route_query(query, routes) -> str | None
   - routes: {이름: [정규식, ...]}
   - 매칭된 패턴 수가 가장 많은 라우트를 반환한다.
   - 매칭이 없거나, 1위가 동점이면 None(폴백).

4. rrf(rankings, k=60) -> list[str]
   - 각 순위(1부터)에 1/(k+rank)를 더한다.
   - 내림차순, 동점이면 ID 오름차순.

힌트: re.search, dict.get, sorted(key=...) 를 사용합니다.
"""

import re


def expand_queries(query: str, synonyms: dict[str, list[str]]) -> list[str]:
    # TODO
    return [query]


def decompose(query: str) -> list[str]:
    # TODO
    return [query]


def route_query(query: str, routes: dict[str, list[str]]) -> str | None:
    # TODO
    return None


def rrf(rankings: list[list[str]], k: int = 60) -> list[str]:
    # TODO
    return []


if __name__ == "__main__":
    print(expand_queries("환불 기간", {"환불": ["반품 환불", "결제 취소"]}))
    print(decompose("계약 갱신 조건 그리고 위약금 알려줘"))
    print(route_query("HB-2026-01 배송 조회", {"orders": [r"HB-\\d{4}-\\d{2}", r"배송"], "policies": [r"반품"]}))
    print(rrf([["a", "b"], ["b", "c"]]))

    # ------------------------------------------------------------------ 자가 채점
    synonyms = {"환불": ["반품 환불", "결제 취소"], "택배": ["배송"]}
    expanded = expand_queries("환불 기간", synonyms)
    assert expanded == ["환불 기간", "반품 환불 기간", "결제 취소 기간"], f"원 질의와 대체 표현 변형을 순서대로 포함해야 합니다: {expanded}"
    assert expand_queries("교환 기간", synonyms) == ["교환 기간"], "해당 단어가 없으면 원 질의만"
    dup = expand_queries("환불 환불", {"환불": ["환불"]})
    assert dup == ["환불 환불"], f"중복 제거: {dup}"

    parts = decompose("계약 갱신 조건 그리고 위약금 알려줘")
    assert parts == ["계약 갱신 조건", "위약금 알려줘"], parts
    assert decompose("반품 및 교환 규정") == ["반품", "교환 규정"], decompose("반품 및 교환 규정")
    assert decompose("환불 기간?") == ["환불 기간"], "끝 물음표 제거"
    assert decompose("한 가지 질문") == ["한 가지 질문"], "나눌 수 없으면 그대로"

    routes = {
        "orders": [r"HB-\\d{4}-\\d{2}", r"배송\\s*조회"],
        "policies": [r"반품", r"환불"],
        "products": [r"재고", r"RTX-\\d+"],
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
