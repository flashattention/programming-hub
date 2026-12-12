"""RAG 요청을 스팬으로 나눠 지연·비용·가장 느린 단계를 계산한다.

실제 시간을 재지 않고 고정 값을 쓴다. 계측 스키마와 집계 방법을 보는 것이 목적이다.
"""

SPANS = [
    {"name": "query_transform", "duration_ms": 40, "tokens_in": 0, "tokens_out": 0},
    {"name": "retrieve", "duration_ms": 120, "tokens_in": 0, "tokens_out": 0, "docs": 8},
    {"name": "rerank", "duration_ms": 310, "tokens_in": 0, "tokens_out": 0, "docs": 8},
    {"name": "build_context", "duration_ms": 15, "tokens_in": 1800, "tokens_out": 0},
    {"name": "generate", "duration_ms": 1450, "tokens_in": 1800, "tokens_out": 220},
    {"name": "validate_citations", "duration_ms": 12, "tokens_in": 0, "tokens_out": 0, "errors": 1},
]

INPUT_COST_PER_1K = 0.0008
OUTPUT_COST_PER_1K = 0.0024


def cost(span):
    return (span["tokens_in"] / 1000) * INPUT_COST_PER_1K + (span["tokens_out"] / 1000) * OUTPUT_COST_PER_1K


print("[1] 스팬")
for span in SPANS:
    print(f"  {span['name']:<18} {span['duration_ms']:>5}ms  "
          f"in={span['tokens_in']:>5} out={span['tokens_out']:>4}  error={span.get('errors', 0)}")

total_ms = sum(span["duration_ms"] for span in SPANS)
print(f"\n[2] 전체 지연: {total_ms}ms")

slowest = max(SPANS, key=lambda span: span["duration_ms"])
print(f"[3] 가장 느린 단계: {slowest['name']} ({slowest['duration_ms']}ms, {slowest['duration_ms'] / total_ms:.0%})")

total_cost = sum(cost(span) for span in SPANS)
print(f"[4] 예상 비용: ${total_cost:.6f}")
for span in SPANS:
    if cost(span) > 0:
        print(f"  {span['name']}: ${cost(span):.6f}")

print("\n[5] 비중")
for span in SPANS:
    share = span["duration_ms"] / total_ms
    bar = "#" * int(share * 30)
    print(f"  {span['name']:<18} {share:>5.1%} {bar}")

print("\n[6] 읽을 것")
print("  - 전체 지연의 대부분이 generate 에 있다. 모델·프롬프트·max_tokens 를 먼저 본다.")
print("  - rerank 는 310ms 로 두 번째로 크다. 후보 수를 줄이거나 배치로 처리할 수 있다.")
print("  - 토큰 입력이 1800 으로 큰 이유를 확인한다. 컨텍스트 조립이 과한지 본다.")
print("  - validate_citations 오류 1건은 품질 신호다. 오류율을 따로 집계한다.")
