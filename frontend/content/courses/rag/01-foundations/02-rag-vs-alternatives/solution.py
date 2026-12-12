"""실습: 방식 선택 계산기 — 긴 컨텍스트 / RAG / 파인튜닝 중 무엇으로 시작할지 숫자로 판단하기

본문의 비용 식과 판단 순서를 코드로 옮깁니다. 단가는 계산용 가정입니다.

1. long_context_monthly_cost(corpus_tokens, queries_per_month, price_per_token, cache_discount=0.0)
   - 질문 한 번에 문서 전체(corpus_tokens)와 질문(QUESTION_TOKENS)을 입력으로 보냅니다
   - 문서 부분에만 캐시 할인이 적용됩니다: 문서 값 = corpus_tokens × 단가 × (1 - cache_discount)
   - 질문 부분은 할인 없이 QUESTION_TOKENS × 단가
   - 한 달 비용(질문 한 번 값 × 질문 수)을 반환
2. rag_monthly_cost(queries_per_month, price_per_token, top_k=5, chunk_tokens=400)
   - 질문 한 번에 청크 top_k 개와 질문을 보냅니다. 문서 크기와 무관합니다
3. fits_in_window(corpus_tokens, window_tokens, reserve=0.5)
   - 문서 + 질문이 '창 크기 × reserve' 이하일 때만 True
     (창을 꽉 채우면 답을 쓸 자리가 없고 정확도도 떨어지므로 절반만 쓴다고 가정합니다)
4. recommend(profile) → "fine_tuning" | "rag" | "long_context" | "rag+fine_tuning"
   판단 순서 (본문의 흐름도와 같습니다)
   a. profile["need"] 가 "behavior" 이면 → "fine_tuning"        (지식이 아니라 말투·형식·판단 방식의 문제)
   b. 지식이 필요한 경우("knowledge" 또는 "both")의 지식 전달 방식:
        - profile["per_user_access"] 가 True 이면 → RAG          (사용자마다 볼 수 있는 문서가 다르다)
        - 창에 안 들어가면(fits_in_window 가 False) → RAG
        - 긴 컨텍스트 월 비용(profile["cache_discount"] 적용)이 profile["monthly_budget"] 를 넘으면 → RAG
        - 그 밖에는 → 긴 컨텍스트
   c. need 가 "both" 이면 b 의 결과와 상관없이 지식은 RAG 로 주고 → "rag+fine_tuning"
      need 가 "knowledge" 이면 b 의 결과("rag" 또는 "long_context")를 반환
"""

QUESTION_TOKENS = 50


# 1. 긴 컨텍스트 비용
def long_context_monthly_cost(corpus_tokens: int, queries_per_month: int, price_per_token: float, cache_discount: float = 0.0) -> float:
    per_query = corpus_tokens * price_per_token * (1 - cache_discount) + QUESTION_TOKENS * price_per_token
    return per_query * queries_per_month


# 2. RAG 비용
def rag_monthly_cost(queries_per_month: int, price_per_token: float, top_k: int = 5, chunk_tokens: int = 400) -> float:
    return (top_k * chunk_tokens + QUESTION_TOKENS) * price_per_token * queries_per_month


# 3. 창에 들어가는가
def fits_in_window(corpus_tokens: int, window_tokens: int, reserve: float = 0.5) -> bool:
    return corpus_tokens + QUESTION_TOKENS <= window_tokens * reserve


# 4. 추천
def recommend(profile: dict) -> str:
    if profile["need"] == "behavior":
        return "fine_tuning"
    if profile["need"] == "both":
        return "rag+fine_tuning"
    if profile["per_user_access"]:
        return "rag"
    if not fits_in_window(profile["corpus_tokens"], profile["window_tokens"]):
        return "rag"
    cost = long_context_monthly_cost(
        profile["corpus_tokens"], profile["queries_per_month"], profile["price_per_token"], profile["cache_discount"]
    )
    return "rag" if cost > profile["monthly_budget"] else "long_context"


BASE = {
    "need": "knowledge",  # "knowledge" | "behavior" | "both"
    "corpus_tokens": 20_000,
    "window_tokens": 1_000_000,
    "queries_per_month": 3_000,
    "price_per_token": 3.0 / 1_000_000,
    "cache_discount": 0.9,
    "monthly_budget": 500.0,
    "per_user_access": False,
}

if __name__ == "__main__":
    scenarios = {
        "20쪽 사내 FAQ 봇": BASE,
        "2만 쪽 기술 문서 검색": {**BASE, "corpus_tokens": 20_000_000},
        "300쪽 매뉴얼, 하루 2만 건": {**BASE, "corpus_tokens": 300_000, "queries_per_month": 600_000},
        "부서별 열람 권한이 다른 인사 규정": {**BASE, "per_user_access": True},
        "상담 답변을 회사 말투로 통일": {**BASE, "need": "behavior"},
        "의료 용어 문체 + 최신 진료 지침": {**BASE, "need": "both"},
    }
    for name, prof in scenarios.items():
        print(f"{name:<24} → {recommend(prof)}")

    # ------------------------------------------------------------------ 자가 채점
    def close(a, b):
        return a is not None and abs(a - b) < 1e-6 * max(1.0, abs(b))

    P = 3.0 / 1_000_000
    assert close(long_context_monthly_cost(100_000, 1_000, P), 300.15), "문서 전체 + 질문 토큰을 질문 수만큼 곱하세요 (할인 없음: $300.15)"
    assert close(long_context_monthly_cost(100_000, 1_000, P, 0.9), 30.15), (
        "캐시 할인은 문서 부분에만 적용합니다. 질문 50 토큰은 제값입니다 ($30.15)"
    )
    assert close(long_context_monthly_cost(0, 10, 1.0), 500.0), "문서가 0 토큰이어도 질문 토큰 값은 듭니다"
    assert close(rag_monthly_cost(1_000, P), 6.15), "RAG 는 질문당 (top_k × chunk_tokens + 질문 50) 토큰을 보냅니다 ($6.15)"
    assert close(rag_monthly_cost(1_000, P, top_k=10, chunk_tokens=200), 6.15), "top_k 와 chunk_tokens 인자를 사용하세요"
    assert close(rag_monthly_cost(2_000, P, top_k=3, chunk_tokens=500), 9.3), "top_k=3, chunk_tokens=500, 2,000건이면 $9.30 입니다"

    assert fits_in_window(499_950, 1_000_000) is True, "문서 + 질문이 창의 절반과 같으면 들어가는 것으로 봅니다"
    assert fits_in_window(499_951, 1_000_000) is False, "문서 + 질문이 창의 절반을 넘으면 False 입니다"
    assert fits_in_window(150_000, 200_000, reserve=0.9) is True, "reserve 인자를 사용하세요"
    assert fits_in_window(150_000, 200_000) is False, "reserve 기본값은 0.5 입니다"

    assert recommend(BASE) == "long_context", "작은 문서 + 적은 질문 + 권한 구분 없음 → 긴 컨텍스트로 충분합니다"
    assert recommend({**BASE, "corpus_tokens": 20_000_000}) == "rag", "창에 들어가지 않으면 RAG 입니다"
    assert recommend({**BASE, "corpus_tokens": 600_000}) == "rag", "창의 절반(reserve)을 넘으면 RAG 입니다"
    assert recommend({**BASE, "per_user_access": True}) == "rag", "사용자별 열람 권한이 다르면 문서가 작아도 RAG 입니다"
    busy = {**BASE, "corpus_tokens": 300_000, "queries_per_month": 600_000}
    assert recommend(busy) == "rag", "긴 컨텍스트 월 비용이 예산을 넘으면 RAG 입니다"
    assert recommend({**busy, "monthly_budget": 100_000.0}) == "long_context", "예산 안이면 긴 컨텍스트입니다 (monthly_budget 을 읽으세요)"
    edge = {**BASE, "corpus_tokens": 100_000, "queries_per_month": 10_000, "monthly_budget": 1_000.0}
    assert recommend(edge) == "long_context", "캐시 할인을 적용한 비용($301.5)으로 예산과 비교하세요"
    assert recommend({**edge, "cache_discount": 0.0}) == "rag", "캐시 할인이 없으면 $3,001.5 로 예산을 넘습니다"
    assert recommend({**BASE, "need": "behavior"}) == "fine_tuning", "말투·형식 문제는 지식 전달 방식으로 풀리지 않습니다"
    assert recommend({**BASE, "need": "behavior", "corpus_tokens": 20_000_000}) == "fine_tuning", "need 가 behavior 면 문서 크기와 무관합니다"
    assert recommend({**BASE, "need": "both"}) == "rag+fine_tuning", "지식과 동작이 모두 필요하면 조합합니다"

    print("✅ 모든 테스트 통과!")
