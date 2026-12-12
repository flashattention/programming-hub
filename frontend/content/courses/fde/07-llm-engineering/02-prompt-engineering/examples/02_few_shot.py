"""few-shot 예시를 골라 넣고, 출력 라벨을 파싱해 채점합니다.

1. 고객 문의와 어휘가 겹치는 예시를 골라 넣습니다(고정 예시보다 토큰을 아끼고 관련성을 높임).
2. 모델 응답은 Mock 으로 지정해 흐름을 결정적으로 보여 줍니다.
3. 응답 텍스트에서 라벨을 파싱하고, 기대 라벨과 비교해 정확도를 계산합니다.
   실제 모델은 같은 프롬프트에 더 유연하게 답하지만, 파싱·채점 코드는 그대로 씁니다.
"""

from __future__ import annotations

import json
import re

from hublab import llm

LABELS = ["배송", "반품", "결제", "기타"]

SYSTEM = (
    "당신은 한빛물류 고객센터의 문의 분류기입니다. "
    "문의를 배송·반품·결제·기타 중 하나로 분류해 JSON 으로만 답합니다."
)

EXAMPLES = [
    {"input": "주문한 지 3일 됐는데 아직 출고가 안 됐어요", "label": "배송", "reason": "출고 지연"},
    {"input": "송장번호를 조회했는데 배송 조회가 안 됩니다", "label": "배송", "reason": "송장 조회 불가"},
    {"input": "받은 상품이 깨져서 왔어요. 환불하고 싶습니다", "label": "반품", "reason": "파손 환불"},
    {"input": "색상이 마음에 안 들어서 교환할 수 있나요?", "label": "반품", "reason": "단순 변심 교환"},
    {"input": "카드 결제가 두 번 됐어요. 취소해 주세요", "label": "결제", "reason": "중복 결제"},
    {"input": "세금계산서 발행은 어떻게 하나요?", "label": "결제", "reason": "증빙 발행"},
    {"input": "사무실 이전으로 배송지를 바꾸고 싶어요", "label": "배송", "reason": "주소 변경"},
    {"input": "앱 로그인이 안 되는데 비밀번호를 잊어버렸어요", "label": "기타", "reason": "계정 문의"},
]


def bigrams(text: str) -> set[str]:
    words = re.findall(r"[0-9A-Za-z가-힣]+", text.lower())
    grams: set[str] = set()
    for word in words:
        grams.add(word)
        grams |= {word[i : i + 2] for i in range(len(word) - 1)}
    return grams


def select_examples(query: str, k: int = 2) -> list[dict]:
    """어휘 겹침이 큰 예시를 고릅니다. 동점이면 먼저 나온 예시를 씁니다."""
    target = bigrams(query)
    scored = []
    for index, example in enumerate(EXAMPLES):
        overlap = len(target & bigrams(example["input"]))
        scored.append((overlap, -index, example))
    scored.sort(reverse=True)
    return [example for _, _, example in scored[:k]]


def build_messages(query: str, k: int = 2) -> list[dict]:
    messages: list[dict] = []
    for example in select_examples(query, k):
        messages.append({"role": "user", "content": f"<inquiry>\n{example['input']}\n</inquiry>"})
        messages.append({"role": "assistant", "content": json.dumps({"label": example["label"], "reason": example["reason"]}, ensure_ascii=False)})
    messages.append({"role": "user", "content": f"<inquiry>\n{query}\n</inquiry>"})
    return messages


def parse_label(text: str) -> str | None:
    """응답에 정확히 하나의 라벨만 있으면 그 라벨을, 없거나 여러 개면 None 을 돌려줍니다."""
    found = {label for label in LABELS if label in text}
    return found.pop() if len(found) == 1 else None


cases = [
    ("배송이 너무 늦어요. 송장 조회도 안 됩니다", '{"label": "배송", "reason": "배송 지연"}', "배송"),
    ("결제가 두 번 됐는데 환불해 주세요", "결제", "결제"),
    ("상품이 파손되어 도착했어요. 교환 가능한가요?", '{"label": "반품", "reason": "파손 교환"}', "반품"),
    ("비밀번호 재설정은 어디서 하나요?", "라벨: 기타", "기타"),
    ("배송도 반품도 문의드립니다", "배송 또는 반품", None),
    ("세금계산서를 잘못 발행했어요", '{"label": "결제", "reason": "증빙 수정"}', "결제"),
]

correct = 0
print("질문별 선택 예시")
for query, mock_text, expected in cases:
    chosen = select_examples(query)
    print(f"\nQ. {query}")
    print("  선택:", [(e['label'], e['input'][:18]) for e in chosen])
    response = llm.chat(build_messages(query), system=SYSTEM, mock=mock_text)
    label = parse_label(response.text)
    passed = label == expected
    correct += passed
    print(f"  응답: {response.text}")
    print(f"  파싱: {label!r} | 기대: {expected!r} | {'통과' if passed else '실패'}")

print(f"\n정확도: {correct}/{len(cases)} (파싱 실패는 오답으로 계산)")
print("\n정리")
print("- 예시는 질문과 가까운 것을 골라 넣는 것이 고정 예시보다 유리할 때가 많습니다.")
print("- 출력 형식이 흔들리면 파싱이 실패합니다. 스키마와 허용 값을 고정하세요.")
print("- 같은 질문에 여러 라벨이 보이면 자동 처리하지 말고 사람이 확인하는 편이 안전합니다.")
