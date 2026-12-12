"""API vs 로컬 비용·지연 — 가정을 명시한 작은 계산 모델.

아래 가격·처리량·지연은 설명을 위한 가정이다. 실제 값은 제공자·하드웨어·환율에 따라 다르다.
"""

DOCS = 200_000          # 청크 수
DIM = 384
TOKENS_PER_CHUNK = 300
QUERIES_PER_DAY = 50_000
TOKENS_PER_QUERY = 30
DAYS = 30

API_PRICE_PER_M = 0.13   # USD / 1M tokens (가정)
LOCAL_MONTHLY = 600.0    # USD / month (서버·운영 가정)
API_P95_MS = 120
LOCAL_P95_MS = 25

doc_tokens = DOCS * TOKENS_PER_CHUNK
query_tokens_month = QUERIES_PER_DAY * TOKENS_PER_QUERY * DAYS

print("[1] 규모 가정")
print(f"    문서 청크 {DOCS:,}개 × {TOKENS_PER_CHUNK}토큰 = {doc_tokens / 1e6:.1f}M 토큰 (일회성)")
print(f"    질의 {QUERIES_PER_DAY:,}건/일 × {TOKENS_PER_QUERY}토큰 × {DAYS}일 = {query_tokens_month / 1e6:.1f}M 토큰/월")

api_doc_cost = doc_tokens / 1e6 * API_PRICE_PER_M
api_query_cost = query_tokens_month / 1e6 * API_PRICE_PER_M
print("\n[2] API 비용")
print(f"    문서 임베딩(일회성): ${api_doc_cost:,.2f}")
print(f"    질의 임베딩(월)    : ${api_query_cost:,.2f}")
print(f"    첫 달 합계         : ${api_doc_cost + api_query_cost:,.2f}")

print("\n[3] 로컬 비용")
print(f"    월 고정비          : ${LOCAL_MONTHLY:,.2f}")
print(f"    문서 임베딩은 로컬 GPU/CPU 시간으로 처리(별도 인건비·감가상각 제외)")

break_even_queries = LOCAL_MONTHLY / (API_PRICE_PER_M * TOKENS_PER_QUERY / 1e6)
print("\n[4] 손익분기")
print(f"    API 질의 비용이 로컬 고정비와 같아지는 월 질의 수: {break_even_queries:,.0f}건")
print(f"    하루로 환산하면 약 {break_even_queries / DAYS:,.0f}건/일")
print(f"    현재 가정({QUERIES_PER_DAY:,}건/일)에서는 API가 훨씬 싸다.")

print("\n[5] 저장량 (벡터만, 메타데이터·원문 제외)")
for label, bpv in [("float32", 4), ("int8", 1), ("binary(패킹)", 1 / 8)]:
    gb = DOCS * DIM * bpv / 1e9
    print(f"    {label:<14} {gb:.3f} GB")

print("\n[6] 지연 가정")
print(f"    API p95  {API_P95_MS}ms (네트워크·큐 포함 가정)")
print(f"    로컬 p95 {LOCAL_P95_MS}ms (웜 캐시 가정)")
print("    p95는 평균이 아니다. 재시도·큐 적체가 있으면 API p95가 크게 튄다.")

print("""
[7] 읽을 것
 - 임베딩 API는 토큰당 과금이라 소규모에서는 로컬보다 압도적으로 싸다.
 - 질의량이 수백만 건/일로 커지면 로컬 고정비가 유리해질 수 있다.
 - 숫자보다 계산 구조가 중요하다. 자기 규모·단가·캐시 적중률을 넣어 다시 계산한다.
 - 지연·보안·규제·운영 인력은 비용표에 안 보이지만 선택을 바꾼다.
 - 모델을 바꾸면 전체 재색인 비용이 다시 발생한다.""")
