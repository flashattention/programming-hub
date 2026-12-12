"""루브릭 기반 LLM 판정자를 만들고 인간 라벨과의 일치도를 확인한다.

판정 점수를 그대로 믿지 않고, 표본에서 인간 판단과 비교해 보정하는 흐름을 본다.
"""

from hublab import llm

RUBRIC = """충실도를 1~5점으로 평가한다.
5: 모든 주장이 컨텍스트에 의해 지지된다.
4: 핵심 주장은 지지되고, 사소한 표현 차이만 있다.
3: 일부 주장이 근거 없이 추가되었다.
2: 중요한 주장이 컨텍스트와 모순된다.
1: 대부분의 내용이 컨텍스트에 없다."""

SCHEMA = {
    "type": "object",
    "properties": {
        "faithfulness": {"type": "integer", "minimum": 1, "maximum": 5},
        "reason": {"type": "string"},
        "unsupported_claims": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["faithfulness", "reason"],
}

ITEMS = [
    {
        "q": "대성전자는 무엇을 공급하나요?",
        "answer": "대성전자는 BR-7을 공급합니다.",
        "context": "대성전자는 한빛마켓에 부품 BR-7을 공급한다.",
        "human_pass": True,
        "mock": {"data": {"faithfulness": 5, "reason": "근거 문장과 일치", "unsupported_claims": []}},
    },
    {
        "q": "BR-7은 어디에 쓰나요?",
        "answer": "BR-7은 충전기 X200에 사용됩니다.",
        "context": "부품 BR-7은 충전기 X200에 사용된다.",
        "human_pass": True,
        "mock": {"data": {"faithfulness": 5, "reason": "직접 근거 있음", "unsupported_claims": []}},
    },
    {
        "q": "배송은 얼마나 걸리나요?",
        "answer": "충전기 X200은 3일 안에 배송됩니다.",
        "context": "충전기 X200은 전원 카테고리에 속한다.",
        "human_pass": False,
        "mock": {"data": {"faithfulness": 1, "reason": "배송 기간 근거 없음", "unsupported_claims": ["3일 안에 배송"]}},
    },
    {
        "q": "반품 기간은?",
        "answer": "반품은 30일 이내입니다.",
        "context": "반품은 7일 이내입니다.",
        "human_pass": False,
        "mock": {"data": {"faithfulness": 2, "reason": "컨텍스트와 모순", "unsupported_claims": ["30일"]}},
    },
    {
        "q": "충전기 X200의 카테고리는?",
        "answer": "전원 카테고리입니다.",
        "context": "충전기 X200은 전원 카테고리에 속한다.",
        "human_pass": True,
        "mock": {"data": {"faithfulness": 5, "reason": "직접 근거", "unsupported_claims": []}},
    },
]

print("[1] LLM 판정 결과")
rows = []
for i, item in enumerate(ITEMS, 1):
    r = llm.chat(
        f"질문: {item['q']}\n답변: {item['answer']}\n컨텍스트: {item['context']}",
        system=RUBRIC,
        json_schema=SCHEMA,
        mock=item["mock"],
    )
    judgment = r.data
    predicted_pass = judgment["faithfulness"] >= 4
    rows.append((item, judgment, predicted_pass))
    print(f"  {i}. score={judgment['faithfulness']} 판정={'통과' if predicted_pass else '실패'} "
          f"인간={'통과' if item['human_pass'] else '실패'}")
    print(f"     이유: {judgment['reason']}")

agree = sum(pred == item["human_pass"] for item, _, pred in rows) / len(rows)
print(f"\n[2] 인간 라벨과의 일치도: {agree:.2f}")

print("\n[3] 불일치 사례")
for item, judgment, pred in rows:
    if pred != item["human_pass"]:
        print(f"  - {item['q']} (judge={judgment['faithfulness']}, human={item['human_pass']})")

print("\n[4] 읽을 것")
print("  - 판정 점수만 저장하지 말고 이유와 근거 없는 주장을 함께 저장한다.")
print("  - 일치도를 표본으로 측정하고, 낮으면 루브릭이나 판정 모델을 고친다.")
print("  - 판정 모델이 바뀌면 judge_version 을 올려 이전 점수와 비교하지 않는다.")
print("  - 위치·길이 편향을 확인하려면 같은 답변의 순서를 바꿔 다시 평가한다.")
