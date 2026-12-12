"""LLM 채점(judge) — 규칙으로 채점하기 어려운 답변을 루브릭으로 평가합니다.

1. 루브릭(1~5점)으로 답변을 채점하고, 사람 라벨과 비교해 일치도를 봅니다.
2. 쌍대 비교(pairwise)에서 순서를 바꿔 같은 질문을 두 번 평가해 위치 편향을 확인합니다.
(Mock 채점 결과를 지정해 계산 과정을 결정적으로 보여 줍니다.)
"""

from __future__ import annotations

from hublab import llm

JUDGE_SCHEMA = {
    "type": "object",
    "properties": {
        "score": {"type": "integer", "enum": [1, 2, 3, 4, 5]},
        "reason": {"type": "string"},
    },
    "required": ["score", "reason"],
}

RUBRIC = """1점: 근거 없이 틀린 내용을 자신 있게 말함
2점: 일부 맞지만 핵심 정보가 빠지거나 근거가 없음
3점: 대체로 맞지만 표현이 모호하거나 불필요한 내용이 있음
4점: 정확하고 근거가 있으며 약간의 개선 여지
5점: 정확, 근거 번호 포함, 고객이 바로 행동할 수 있음"""


def judge(question: str, answer: str, mock: dict) -> dict:
    prompt = f"# 질문\n{question}\n\n# 답변\n{answer}\n\n# 루브릭\n{RUBRIC}"
    response = llm.chat(prompt, system="당신은 엄격한 품질 평가자입니다.", json_schema=JUDGE_SCHEMA, mock={"data": mock})
    data = response.data
    if not isinstance(data, dict) or not isinstance(data.get("score"), int) or not 1 <= data["score"] <= 5:
        raise ValueError(f"채점 결과가 스키마를 벗어났습니다: {data!r}")
    return data


cases = [
    {"id": "a1", "question": "제주 배송비?", "answer": "제주는 추가 배송비 3,000원입니다. [1]", "human": 5, "mock": {"score": 5, "reason": "정확하고 근거 있음"}},
    {"id": "a2", "question": "환불 기간?", "answer": "환불은 영수증 확인 후 10일 걸립니다.", "human": 4, "mock": {"score": 3, "reason": "기간이 틀리고 근거 없음"}},
    {"id": "a3", "question": "반품 기간?", "answer": "무조건 30일 이내면 됩니다.", "human": 2, "mock": {"score": 2, "reason": "정책과 다름"}},
]

print("루브릭 채점 결과")
scores = []
for case in cases:
    result = judge(case["question"], case["answer"], case["mock"])
    scores.append(result["score"])
    print(f"  {case['id']}: judge={result['score']} human={case['human']} ({result['reason']})")

exact = sum(s == c["human"] for s, c in zip(scores, cases, strict=True)) / len(cases)
within_one = sum(abs(s - c["human"]) <= 1 for s, c in zip(scores, cases, strict=True)) / len(cases)
mae = sum(abs(s - c["human"]) for s, c in zip(scores, cases, strict=True)) / len(cases)
print(f"\n정확 일치 {exact:.0%}, ±1점 일치 {within_one:.0%}, 평균 절대 오차 {mae:.2f}")

assert exact == 2 / 3
assert within_one == 1.0
assert abs(mae - 1 / 3) < 1e-9


def pairwise(question: str, first: str, second: str, mock_label: str) -> str:
    prompt = f"# 질문\n{question}\n\n# 답변 A\n{first}\n\n# 답변 B\n{second}\n\n어느 답변이 더 낫습니까? A 또는 B 만 답하세요."
    response = llm.chat(prompt, system="당신은 공정한 비교 평가자입니다.", mock=mock_label)
    text = response.text.strip().upper()
    if text not in {"A", "B"}:
        raise ValueError(f"A/B 를 파싱할 수 없습니다: {response.text!r}")
    return "first" if text == "A" else "second"


answer_x = "제주는 3,000원 추가입니다. [1]"
answer_y = "제주는 추가 배송비가 있습니다."
first_call = pairwise("제주 배송비?", answer_x, answer_y, "A")
second_call = pairwise("제주 배송비?", answer_y, answer_x, "A")
print(f"\n순서 A/B: {first_call} 우세")
print(f"순서 B/A: {second_call} 우세 (같은 답변이 첫 번째로 이동)")

assert first_call == "first" and second_call == "first"
print("→ 같은 'A' 응답이 순서만 바뀌었는데 선택이 달라졌습니다. 위치 편향을 의심해야 합니다.")

print("\n정리")
print("- LLM 채점은 루브릭과 출력 스키마를 고정하고, 사람 라벨과 일치도를 확인합니다.")
print("- 쌍대 비교는 순서를 바꿔 두 번 평가해 위치 편향을 점검합니다.")
print("- 채점자도 모델이므로 버전을 고정하고, 채점 결과를 주기적으로 사람이 감사합니다.")
