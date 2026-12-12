"""모델 라우팅과 폴백 — 싼 모델로 시작하고, 필요할 때만 올립니다.

1. 질문 난이도에 따라 small/large 모델을 고릅니다.
2. primary 가 실패하면 fallback 으로 넘어갑니다.
3. 구조화 출력의 confidence 가 낮으면 상위 모델로 에스컬레이션합니다.
(Mock 응답으로 실패·저신뢰 상황을 결정적으로 재현합니다.)
"""

from __future__ import annotations

from hublab import llm

CONF_SCHEMA = {
    "type": "object",
    "properties": {"answer": {"type": "string"}, "confidence": {"type": "number"}},
    "required": ["answer", "confidence"],
}


def route(question: str) -> str:
    """간단한 규칙 라우터. 실제로는 분류 모델이나 평가 결과로 임계값을 정합니다."""
    hard = ["환불", "예외", "비교", "계약", "법", "보상"]
    if any(keyword in question for keyword in hard):
        return "large"
    return "small"


def call(model: str, question: str, mock) -> str:
    response = llm.chat(question, system=f"당신은 {model} 모델입니다.", mock=mock)
    return response.text


def call_with_fallback(question: str, chain: list[str], mocks: dict[str, str]) -> tuple[str | None, list[str]]:
    attempts: list[str] = []
    for model in chain:
        attempts.append(model)
        try:
            text = call(model, question, mocks.get(model, ""))
        except Exception:
            continue
        if text.strip() == "FAIL":
            continue
        return text, attempts
    return None, attempts


questions = [
    ("HB-8001 배송 조회해 줘", "small", "HB-8001은 배송 중입니다."),
    ("환불과 교환 중 어떤 게 유리한가요?", "large", "파손이면 환불, 단순 변심이면 교환을 권합니다."),
    ("계약서상 보상 조항을 설명해 줘", "large", "계약 조항은 담당자 확인이 필요합니다."),
]

print("라우팅 결과")
for question, expected, mock in questions:
    model = route(question)
    print(f"  {question[:30]:32s} -> {model}")
    assert model == expected

print("\n폴백: primary 실패 -> fallback")
answer, attempts = call_with_fallback(
    "HB-8001 배송 조회해 줘",
    chain=["small", "large"],
    mocks={"small": "FAIL", "large": "HB-8001은 배송 중입니다."},
)
print(f"  시도: {attempts}")
print(f"  답변: {answer}")
assert attempts == ["small", "large"] and answer and "배송 중" in answer

print("\n양쪽 모두 실패 -> 사람에게")
answer, attempts = call_with_fallback("조회", ["small", "large"], {"small": "FAIL", "large": "FAIL"})
print(f"  시도: {attempts}, 답변: {answer}")
assert answer is None and attempts == ["small", "large"]

print("\n저신뢰 에스컬레이션")


def structured(model: str, question: str, mock: dict) -> dict:
    response = llm.chat(question, system=f"{model} 모델", json_schema=CONF_SCHEMA, mock={"data": mock})
    return response.data


small_result = structured("small", "환불 규정 알려 줘", {"answer": "아마 환불될 겁니다", "confidence": 0.42})
print(f"  small: score={small_result['confidence']} answer={small_result['answer']}")
assert small_result["confidence"] < 0.7

large_result = structured("large", "환불 규정 알려 줘", {"answer": "상품 확인 후 영업일 5일 안에 환불됩니다. [1]", "confidence": 0.91})
print(f"  large: score={large_result['confidence']} answer={large_result['answer']}")
assert large_result["confidence"] >= 0.7

print("\n정리")
print("- 라우팅은 평균 비용을 크게 낮추지만, 어려운 질문을 싼 모델로 보내면 품질이 떨어집니다.")
print("- 폴백은 장애·한도 초과에 대비합니다. 폴백 모델도 같은 평가셋으로 품질을 확인해야 합니다.")
print("- confidence 임계값은 평가 데이터로 정하고, 낮으면 상위 모델이나 사람에게 넘깁니다.")
