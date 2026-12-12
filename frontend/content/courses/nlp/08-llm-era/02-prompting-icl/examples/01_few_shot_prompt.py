"""few-shot 프롬프트 구성과 호출 (Mock 모드).

같은 분류 과제를 zero-shot과 few-shot으로 비교합니다.
Mock 응답은 고정이므로 '프롬프트 구조'가 어떻게 달라지는지에 집중합니다.
"""

from hublab import llm

LABELS = ["긍정", "부정", "중립"]

train = [
    ("배송이 하루 만에 와서 만족합니다", "긍정"),
    ("포장이 찢어져 있었어요", "부정"),
    ("배송은 보통이었고 가격은 적당해요", "중립"),
]

tests = [
    ("환불 처리도 빠르고 친절했어요", "긍정"),
    ("다시는 주문하고 싶지 않습니다", "부정"),
    ("무난하게 쓸 만합니다", "중립"),
]


def zero_shot(text):
    return f"""다음 리뷰의 감성을 {', '.join(LABELS)} 중 하나로 분류하세요.
리뷰: {text}
감성:"""


def few_shot(text, examples):
    blocks = []
    for review, label in examples:
        blocks.append(f"리뷰: {review}\n감성: {label}")
    return (
        "다음 예시처럼 리뷰의 감성을 분류하세요.\n\n"
        + "\n\n".join(blocks)
        + f"\n\n리뷰: {text}\n감성:"
    )


print("=== zero-shot 프롬프트 ===")
print(zero_shot(tests[0][0]))
print()
print("=== few-shot 프롬프트 ===")
print(few_shot(tests[0][0], train))
print()

r0 = llm.chat(zero_shot(tests[0][0]), system="감성 분류기", mock="긍정", temperature=0)
r1 = llm.chat(few_shot(tests[0][0], train), system="감성 분류기", mock="긍정", temperature=0)
print("zero-shot 응답:", r0.text, "| mock:", r0.mock)
print("few-shot 응답:", r1.text, "| mock:", r1.mock)

print()
print("설계 메모:")
print("- 라벨 집합을 프롬프트에 명시해 출력 공간을 좁힙니다.")
print("- 예시는 입력-출력 형식을 보여 주는 역할을 합니다. 형식을 일관되게 유지하세요.")
print("- 실제 모델에서는 예시 순서·표현에 따라 답이 달라질 수 있으므로 평가가 필요합니다.")
print("- Mock 모드에서는 모델 품질이 아니라 프롬프트 구성과 파싱 로직을 검증합니다.")
