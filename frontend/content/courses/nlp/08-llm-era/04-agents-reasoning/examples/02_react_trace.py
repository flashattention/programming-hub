"""ReAct 형식 추적: 생각(Thought) → 행동(Action) → 관찰(Observation).

텍스트 기반 ReAct는 도구 호출을 자연어로 표현합니다.
구조화 도구 호출과 달리 파싱이 필요하므로, 형식을 엄격히 하고 실패를 처리합니다.
"""

import re

from hublab import llm

PROMPT = """다음 형식으로만 답하세요.
Thought: 지금 무엇을 해야 하는지 한 문장
Action: 도구 이름 (get_order, calc)
Action Input: 도구 입력

도구 결과는 Observation 으로 주어집니다. 충분하면 Final Answer: 로 답하세요.

질문: 주문 ORD-2026-00123의 금액에 10% 할인을 적용하면 얼마인가요?
"""

responses = [
    "Thought: 먼저 주문 금액을 조회해야 합니다.\nAction: get_order\nAction Input: ORD-2026-00123",
    "Thought: 금액 12000원에 10% 할인을 계산합니다.\nAction: calc\nAction Input: 12000 * 0.9",
    "Thought: 계산 결과가 나왔습니다.\nFinal Answer: 10800원입니다.",
]

OBS = {
    "get_order": "금액=12000, 상태=배송 중",
    "calc": "10800",
}


def parse(text):
    action = re.search(r"Action:\s*(\w+)", text)
    action_input = re.search(r"Action Input:\s*(.+)", text)
    final = re.search(r"Final Answer:\s*(.+)", text)
    return {
        "thought": (re.search(r"Thought:\s*(.+)", text) or [None, None])[1],
        "action": action.group(1) if action else None,
        "input": action_input.group(1).strip() if action_input else None,
        "final": final.group(1).strip() if final else None,
    }


def execute(action, value):
    if action == "get_order":
        return OBS["get_order"]
    if action == "calc":
        return str(eval(value, {"__builtins__": {}}, {}))
    raise ValueError(f"허용되지 않은 도구: {action}")


transcript = []
for step, text in enumerate(responses, 1):
    parsed = parse(text)
    print(f"[{step}] Thought: {parsed['thought']}")
    if parsed["final"]:
        print("    Final:", parsed["final"])
        transcript.append(("final", parsed["final"]))
        break
    if not parsed["action"]:
        print("    파싱 실패")
        break
    observation = execute(parsed["action"], parsed["input"])
    print(f"    Action: {parsed['action']}({parsed['input']})")
    print(f"    Observation: {observation}")
    transcript.append((parsed["action"], observation))

print()
print("도구 호출 수:", sum(1 for kind, _ in transcript if kind != "final"))
print("최종 답:", transcript[-1][1] if transcript else None)
print()
print("주의:")
print("- eval 은 예제용입니다. 실제 코드는 안전한 계산 파서를 쓰세요.")
print("- 텍스트 ReAct는 형식이 깨지기 쉬워 재시도·파싱 실패 처리가 필요합니다.")
print("- 가능하면 구조화 도구 호출(JSON Schema)을 우선 사용합니다.")
