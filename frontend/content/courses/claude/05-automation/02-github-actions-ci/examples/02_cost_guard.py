"""턴 수 상한이 비용을 어떻게 제한하는지 감을 잡는 계산기.

가격과 토큰 수는 설명을 위한 가정이다. 실제 청구액은 모델·프롬프트·캐시 적중에
따라 달라지므로, 이 코드는 정확한 견적이 아니라 위험도를 비교하는 용도다.
"""

# 예시 단가 (달러 / 100만 토큰) — 작성 시점 공개 가격을 가정한 값
PRICE_INPUT = 2.0
PRICE_OUTPUT = 10.0

# 한 턴마다 대화 기록이 조금씩 늘어난다고 가정한다.
BASE_INPUT = 12_000
GROWTH_PER_TURN = 1_500
OUTPUT_PER_TURN = 700


def upper_bound(turns: int) -> float:
    input_tokens = 0
    output_tokens = 0
    for turn in range(turns):
        input_tokens += BASE_INPUT + GROWTH_PER_TURN * turn
        output_tokens += OUTPUT_PER_TURN
    return input_tokens / 1_000_000 * PRICE_INPUT + output_tokens / 1_000_000 * PRICE_OUTPUT


print("max-turns | 입력 토큰(누적) | 출력 토큰(누적) | 대략 상한")
print("-" * 66)
for turns in (2, 4, 6, 10, 20):
    inputs = sum(BASE_INPUT + GROWTH_PER_TURN * t for t in range(turns))
    outputs = OUTPUT_PER_TURN * turns
    print(f"{turns:>9} | {inputs:>15,} | {outputs:>15,} | ${upper_bound(turns):.4f}")

print()
print("턴 수를 6에서 20으로 늘리면 상한이 약", round(upper_bound(20) / upper_bound(6), 1), "배가 됩니다.")
print("리뷰에는 --max-turns 6, 수정 작업에는 더 큰 값과 timeout-minutes 를 함께 둡니다.")
print("프롬프트 캐시가 적중하면 입력 비용은 크게 줄지만, 상한 계산은 보수적으로 합니다.")
