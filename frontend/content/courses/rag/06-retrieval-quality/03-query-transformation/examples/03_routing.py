"""질의 라우팅 — 질의를 알맞은 인덱스로 보내고, 불확실하면 폴백한다."""

import re

ROUTES = {
    "orders": {
        "description": "주문·배송·결제 상태",
        "patterns": [r"주문\s*번호", r"HB-\d{4}-\d{2}", r"배송\s*조회", r"결제\s*내역"],
    },
    "policies": {
        "description": "반품·환불·교환 정책",
        "patterns": [r"반품", r"환불", r"교환", r"정책", r"기간"],
    },
    "products": {
        "description": "제품 사양·재고",
        "patterns": [r"사양", r"재고", r"RTX-\d+", r"가격"],
    },
}

QUERIES = [
    "주문 번호 HB-2026-01 배송 조회해줘",
    "반품 환불은 며칠 걸려?",
    "RTX-5090 재고 있어?",
    "계약 갱신 조건 알려줘",
    "그거 언제 돼?",
]


def route(query, min_hits=1):
    """키워드 매칭 점수로 라우트를 고른다. 확신이 없으면 None(폴백)."""
    scored = []
    for name, spec in ROUTES.items():
        hits = sum(1 for pattern in spec["patterns"] if re.search(pattern, query, re.IGNORECASE))
        if hits:
            scored.append((hits, name))
    if not scored:
        return None, []
    scored.sort(key=lambda row: (-row[0], row[1]))
    best_hits, best = scored[0]
    if best_hits < min_hits or (len(scored) > 1 and scored[1][0] == best_hits):
        return None, scored
    return best, scored


for query in QUERIES:
    route_name, scored = route(query)
    target = route_name or "hybrid_fallback(전체 인덱스)"
    print(f"질의: {query}")
    print(f"  점수: {scored}")
    print(f"  라우트: {target}")

print("""
[읽을 것]
 - 라우팅은 비용과 지연을 줄이지만, 오분류하면 정답 인덱스를 아예 보지 못한다.
 - 점수가 동점이거나 매칭이 없으면 전체 검색으로 폴백한다.
 - '계약 갱신 조건'처럼 사전에 없는 주제는 폴백으로 보낸다. 새 라우트를 추가할지 검토한다.
 - 키워드 규칙은 빠르고 설명 가능하지만 표현 다양성에 약하다. 로그로 오분류를 모아 개선한다.
 - 주문 번호가 포함된 질의는 정규식으로 먼저 잡아 정책 인덱스로 새는 것을 막는다.""")
