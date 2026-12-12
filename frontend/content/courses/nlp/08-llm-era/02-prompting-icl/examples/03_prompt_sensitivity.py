"""프롬프트 민감도 측정: 같은 과제, 네 가지 표현.

지시 문구·예시 순서·출력 형식이 바뀌면 응답이 달라집니다.
배포 전에 프롬프트 변형을 평가셋으로 돌려 민감도를 확인해야 합니다.
"""

from hublab import llm

text = "환불이 아직 안 됐어요. 언제 처리되나요?"
gold = "환불"

variants = [
    {
        "name": "기본",
        "prompt": f"문의를 배송/환불/결제/기타로 분류하세요.\n문의: {text}\n분류:",
        "mock": "환불",
    },
    {
        "name": "라벨 순서 변경",
        "prompt": f"문의를 기타/결제/환불/배송으로 분류하세요.\n문의: {text}\n분류:",
        "mock": "결제",
    },
    {
        "name": "예시 추가",
        "prompt": f"""문의를 배송/환불/결제/기타로 분류하세요.
예시: '카드가 두 번 결제됐어요' → 결제
예시: '택배가 안 와요' → 배송
문의: {text}
분류:""",
        "mock": "환불",
    },
    {
        "name": "JSON 형식 요구",
        "prompt": f"""문의를 분류해 JSON으로만 답하세요. 키는 category 입니다.
문의: {text}""",
        "mock": '{"category": "배송"}',
    },
]

print(f"정답: {gold}\n")
correct = 0
for variant in variants:
    r = llm.chat(variant["prompt"], mock=variant["mock"], temperature=0)
    pred = r.text.strip()
    ok = gold in pred
    correct += ok
    print(f"[{variant['name']}]")
    print("  프롬프트 길이:", len(variant["prompt"]))
    print("  응답:", pred)
    print("  정답 포함:", ok)
    print()

print(f"변형 일치: {correct}/{len(variants)}")
print()
print("실무 원칙:")
print("- 프롬프트를 코드처럼 버전 관리하고, 변형별 평가 결과를 저장합니다.")
print("- 라벨 순서·예시 선택을 무작위화해 편향을 줄입니다.")
print("- 출력 형식을 강제하면 파싱은 쉬워지지만, 모델이 형식에 끌려 내용을 틀릴 수 있습니다.")
print("- Mock 응답은 절차 검증용입니다. 실제 성능은 실제 모델과 평가셋으로 측정합니다.")
