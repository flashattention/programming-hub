"""usage 회계: 캐시 필드를 포함한 전체 입력 토큰과 호출별 비용.

가격은 설명을 위한 예시 값이다. 실제 단가는 모델·플랫폼·캐시 TTL 에 따라 다르다.
"""

# 예시 단가 (달러 / 100만 토큰)
PRICE_INPUT = 2.0
PRICE_OUTPUT = 10.0

responses = [
    {
        "label": "첫 호출 (캐시 생성)",
        "usage": {
            "input_tokens": 120,
            "cache_creation_input_tokens": 8_000,
            "cache_read_input_tokens": 0,
            "output_tokens": 180,
        },
    },
    {
        "label": "두 번째 호출 (캐시 적중)",
        "usage": {
            "input_tokens": 90,
            "cache_creation_input_tokens": 0,
            "cache_read_input_tokens": 8_000,
            "output_tokens": 140,
        },
    },
]


def total_input(usage: dict) -> int:
    return (
        usage.get("input_tokens", 0)
        + usage.get("cache_creation_input_tokens", 0)
        + usage.get("cache_read_input_tokens", 0)
    )


print(f"{'호출':<24} | {'전체 입력':>9} | {'출력':>5} | {'단순 계산':>9}")
print("-" * 62)
for row in responses:
    usage = row["usage"]
    naive = usage["input_tokens"] / 1_000_000 * PRICE_INPUT + usage["output_tokens"] / 1_000_000 * PRICE_OUTPUT
    print(f"{row['label']:<24} | {total_input(usage):>9,} | {usage['output_tokens']:>5,} | ${naive:.5f}")

print()
print("input_tokens 만 보면 캐시로 처리된 8,000 토큰을 놓칩니다.")
print("전체 입력 = input + cache_creation + cache_read 입니다.")
print("캐시 읽기 단가는 모델에 따라 기본 입력가의 5~10% 수준이므로, 정확한 비용은 캐시 단가를 따로 적용해야 합니다.")
