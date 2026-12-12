"""비용 모델 — 요청당 비용과 '성공한 작업'당 비용을 계산합니다.

단가는 예시(가정)입니다. 실제 가격은 모델·시점·캐시 정책마다 다르므로
도입 시점의 공식 가격표로 바꿔 계산하세요.
"""

from __future__ import annotations

# (입력 $/100만 토큰, 출력 $/100만 토큰) — 가정값
PRICES = {
    "small": (0.20, 0.80),
    "large": (3.00, 15.00),
}
CACHE_INPUT_RATIO = 0.1   # 캐시된 입력 토큰은 정가의 10% 로 가정


def cost_usd(model: str, input_tokens: int, output_tokens: int, cached_input: int = 0) -> float:
    in_price, out_price = PRICES[model]
    uncached = max(0, input_tokens - cached_input)
    return (uncached * in_price + cached_input * in_price * CACHE_INPUT_RATIO + output_tokens * out_price) / 1_000_000


REQUESTS = 100_000
INPUT_TOKENS = 1_500
OUTPUT_TOKENS = 300
SUCCESS_RATE = 0.97

designs = {
    "전부 large": lambda: REQUESTS * cost_usd("large", INPUT_TOKENS, OUTPUT_TOKENS),
    "80% small 라우팅": lambda: REQUESTS * (0.8 * cost_usd("small", INPUT_TOKENS, OUTPUT_TOKENS) + 0.2 * cost_usd("large", INPUT_TOKENS, OUTPUT_TOKENS)),
    "라우팅 + 캐시 1,000토큰": lambda: REQUESTS
    * (
        0.8 * cost_usd("small", INPUT_TOKENS, OUTPUT_TOKENS, cached_input=1_000)
        + 0.2 * cost_usd("large", INPUT_TOKENS, OUTPUT_TOKENS, cached_input=1_000)
    ),
}

print(f"월 {REQUESTS:,}건, 입력 {INPUT_TOKENS}토큰, 출력 {OUTPUT_TOKENS}토큰")
for name, fn in designs.items():
    monthly = fn()
    print(f"  {name:24s} ${monthly:,.2f}/월  (요청당 ${monthly / REQUESTS:.6f})")

routed = designs["80% small 라우팅"]()
cached = designs["라우팅 + 캐시 1,000토큰"]()
all_large = designs["전부 large"]()

print("\n성공한 작업당 비용")
for name, total in [("전부 large", all_large), ("라우팅+캐시", cached)]:
    per_success = total / (REQUESTS * SUCCESS_RATE)
    print(f"  {name:14s} ${per_success:.6f} (성공률 {SUCCESS_RATE:.0%})")

# 재시도가 2% 발생하면 비용도 2% 늘어납니다.
retry_overhead = cached * 0.02
print(f"\n재시도 2% 오버헤드: ${retry_overhead:,.2f}/월")

assert all_large > routed > cached, "라우팅과 캐시가 비용을 줄여야 합니다"
assert cached / all_large < 0.35, "이 가정에서는 라우팅+캐시가 큰 절감을 만들어야 합니다"
assert abs(cost_usd("small", 1_000_000, 0) - 0.20) < 1e-12, "입력 100만 토큰 단가 계산을 확인하세요"

print("\n정리")
print("- 비용은 입력·출력·캐시·재시도를 모두 포함해 계산합니다.")
print("- 요청당 비용보다 '성공한 작업당 비용'이 의사결정에 유용합니다.")
print("- 라우팅과 캐시는 토큰을 줄이는 가장 큰 지렛대입니다. 단, 품질 평가가 전제입니다.")
