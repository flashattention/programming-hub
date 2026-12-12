"""같은 워크로드를 모델·캐시·배치 조합으로 비교한다."""

MODELS = {
    "claude-haiku-5-5": {"input": 0.1, "output": 0.5, "cache_read": 0.01},
    "claude-sonnet-5-5": {"input": 2.0, "output": 10.0, "cache_read": 0.1},
    "claude-opus-5-5": {"input": 4.0, "output": 20.0, "cache_read": 0.2},
}

# 월 100,000건, 요청당 입력 20,000토큰, 출력 500토큰
REQUESTS = 100_000
INPUT = 20_000
CACHED = 15_000
OUTPUT = 500


def monthly(model: str, *, batch: bool = False, use_cache: bool = True) -> float:
    p = MODELS[model]
    cached = CACHED if use_cache else 0
    per_request = (
        (INPUT - cached) * p["input"] + cached * p["cache_read"] + OUTPUT * p["output"]
    ) / 1_000_000
    if batch:
        per_request *= 0.5
    return per_request * REQUESTS


print(f"워크로드: 월 {REQUESTS:,}건, 입력 {INPUT:,}(캐시 {CACHED:,}), 출력 {OUTPUT}")
print()
print(f"{'모델':<20} | {'캐시 없음':>10} | {'캐시':>10} | {'캐시+배치':>10}")
print("-" * 62)
for model in MODELS:
    no_cache = monthly(model, use_cache=False)
    with_cache = monthly(model)
    batched = monthly(model, batch=True)
    print(f"{model:<20} | ${no_cache:>8,.0f} | ${with_cache:>8,.0f} | ${batched:>8,.0f}")

print()
print("Haiku가 품질 기준을 통과한다면 Sonnet 대비 비용 차이가 매우 큽니다.")
print("캐시는 긴 고정 접두사가 있을 때만 이득입니다. 짧은 프롬프트는 최소 토큰에 못 미칠 수 있습니다.")
print("먼저 평가셋으로 품질을 확인하고, 통과하는 가장 싼 모델을 고릅니다.")
