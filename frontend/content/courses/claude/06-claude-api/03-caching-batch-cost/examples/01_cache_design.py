"""캐시 설계에 따라 비용이 어떻게 달라지는지 계산한다.

가격은 설명을 위한 예시다. 실제 단가는 모델·TTL·플랫폼에 따라 다르다.
"""

PRICE = {"input": 2.0, "output": 10.0, "cache_write": 2.5, "cache_read": 0.1}


def cost(usage: dict) -> float:
    return (
        usage.get("input_tokens", 0) * PRICE["input"]
        + usage.get("output_tokens", 0) * PRICE["output"]
        + usage.get("cache_creation_input_tokens", 0) * PRICE["cache_write"]
        + usage.get("cache_read_input_tokens", 0) * PRICE["cache_read"]
    ) / 1_000_000


no_cache = {"input_tokens": 50_000, "output_tokens": 1_000}
cache_hit = {
    "input_tokens": 30_000,
    "cache_read_input_tokens": 20_000,
    "output_tokens": 1_000,
}
cache_miss = {
    "input_tokens": 0,
    "cache_creation_input_tokens": 50_000,
    "output_tokens": 1_000,
}

print(f"{'시나리오':<28} | 비용")
print("-" * 48)
print(f"{'캐시 없음':<28} | ${cost(no_cache):.4f}")
print(f"{'캐시 적중 (20k 읽기)':<28} | ${cost(cache_hit):.4f}")
print(f"{'캐시 미스 (50k 쓰기)':<28} | ${cost(cache_miss):.4f}")
print()

daily = 1_000
print(f"하루 {daily:,}회 기준")
print(f"  캐시 없음:     ${cost(no_cache) * daily:,.2f}")
print(f"  캐시 적중:     ${cost(cache_hit) * daily:,.2f}")
print(f"  매번 미스:     ${cost(cache_miss) * daily:,.2f}")
print()

print("교훈:")
print("1. 캐시 읽기는 싸지만, 매번 쓰기만 하면 오히려 비쌀 수 있습니다.")
print("2. 타임스탬프처럼 매 요청에 바뀌는 값을 캐시 접두사 앞에 두면 항상 미스입니다.")
print("3. 브레이크포인트는 요청 간 동일한 마지막 블록에 둡니다.")
