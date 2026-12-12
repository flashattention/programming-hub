"""'전부 넣기' 와 '골라 넣기' 의 비용 — 문서가 커질수록 벌어지는 차이를 숫자로 본다.

긴 컨텍스트 방식은 질문마다 문서 전체를 입력으로 보낸다. RAG 는 관련 청크 몇 개만 보낸다.
LLM API 는 입력 토큰 수만큼 돈을 받으므로, 질문 한 번의 값이 문서 크기에 비례한다.

단가는 실제 특정 모델의 가격이 아니라 계산을 위한 '가정'이다. 여러분이 쓰는 모델의 가격표로 바꿔 보라.
"""

import tiktoken

# ------------------------------------------------------------ 1. 한국어 글은 몇 토큰인가
enc = tiktoken.get_encoding("cl100k_base")  # OpenAI 계열 토크나이저. 모델마다 다르지만 규모 감각은 같다.
sample = (
    "상품을 받은 날부터 7일 이내에 반품을 신청할 수 있습니다. 단순 변심으로 반품하면 왕복 배송비 6,000원을 "
    "고객이 부담합니다. 환불 금액은 반품 상품이 물류센터에 도착해 검수를 마친 뒤 영업일 기준 3일 안에 "
    "결제 수단으로 돌려드립니다."
)
n_tok = len(enc.encode(sample))
print(f"[1] 한국어 {len(sample)}자 = {n_tok} 토큰  (글자당 약 {n_tok / len(sample):.2f} 토큰)")
TOKENS_PER_PAGE = 1_000  # A4 한 쪽(한국어 1,200~1,500자)을 넉넉히 1,000 토큰으로 잡는다
print(f"    이 예제에서는 문서 1쪽 = {TOKENS_PER_PAGE:,} 토큰으로 계산한다.\n")

# ------------------------------------------------------------ 2. 가정
PRICE_IN = 3.0 / 1_000_000  # 입력 1토큰당 달러 (가정: 100만 토큰에 3달러)
CACHE_DISCOUNT = 0.9  # 캐시에서 읽은 입력은 90% 할인 (가정)
WINDOW = 1_000_000  # 컨텍스트 창 (가정: 100만 토큰)
QUESTION = 50  # 질문 자체의 토큰 수
TOP_K, CHUNK = 5, 400  # RAG: 400 토큰짜리 청크 5개
QUERIES_PER_MONTH = 30_000  # 하루 1,000건


def long_context_cost(corpus_tokens: int, cached: bool) -> float | None:
    """질문 한 번의 입력 비용. 창에 안 들어가면 None."""
    if corpus_tokens + QUESTION > WINDOW:
        return None
    doc_price = PRICE_IN * (1 - CACHE_DISCOUNT) if cached else PRICE_IN
    return corpus_tokens * doc_price + QUESTION * PRICE_IN


def rag_cost() -> float:
    """질문 한 번의 입력 비용. 문서 크기와 무관하다."""
    return (TOP_K * CHUNK + QUESTION) * PRICE_IN


def money(x: float | None) -> str:
    return "     창 초과" if x is None else f"${x * QUERIES_PER_MONTH:>11,.0f}"


print(f"[2] 월 {QUERIES_PER_MONTH:,}건 질문의 입력 토큰 비용 (출력 토큰 비용은 세 방식이 같으므로 뺐다)")
print("  문서 분량 /        토큰 |    전부 넣기 / 전부 넣기+캐시 /          RAG | 질문당 입력 토큰 (전부 ÷ RAG)")
for pages in [10, 100, 500, 2_000, 20_000]:
    corpus = pages * TOKENS_PER_PAGE
    ratio = (corpus + QUESTION) / (TOP_K * CHUNK + QUESTION)
    print(
        f"{pages:>8,}쪽 / {corpus:>11,} | {money(long_context_cost(corpus, False))} / {money(long_context_cost(corpus, True))}   / "
        f"{money(rag_cost())} | {ratio:>8,.0f}배"
    )

# ------------------------------------------------------------ 3. 읽는 법
print("""
[3] 표에서 읽을 것
 - 10쪽: 전부 넣어도 싸다. 캐시를 쓰면 RAG 보다도 싸다. 검색 시스템을 만들 이유가 없다.
 - 100~500쪽: 창에는 들어간다. 하지만 질문 한 번에 RAG 의 수십~수백 배를 읽힌다.
   하루 수십 건이면 무시할 만한 돈이고, 하루 수천 건이면 매달 수천 달러 차이가 된다.
 - 2,000쪽 이상: 창에 들어가지 않는다. 골라 넣을 수밖에 없다.
 - RAG 의 비용은 문서가 아무리 커져도 그대로다. 질문당 읽는 양이 top-k 로 고정되기 때문이다.
 - 돈만의 문제가 아니다. 입력이 길수록 응답이 느려지고, 긴 글 가운데에 있는 사실을 놓치는 일도 늘어난다.
 - 캐시 할인은 '완전히 같은 앞부분'을 다시 보낼 때만 적용된다. 문서가 바뀌면 캐시를 새로 써야 한다.""")
