"""실패 분류: 재시도할 것인가, 멈출 것인가, 사람을 부를 것인가.

종료 코드만으로는 부족하다. 결과 객체의 subtype 과 오류 메시지를 함께 본다.
"""

import json


def triage(exit_code: int, raw: str) -> str:
    try:
        payload = json.loads(raw) if raw.strip() else {}
    except json.JSONDecodeError:
        return "fix_input"

    subtype = payload.get("subtype", "")
    message = str(payload.get("result", "")) + " " + str(payload.get("error", ""))

    if exit_code == 0 and not payload.get("is_error", False):
        return "success"
    if subtype in {"error_max_turns", "error_budget"} or "budget" in message.lower():
        return "ask_human"
    if "rate_limit" in subtype or "overloaded" in subtype or "timeout" in message.lower():
        return "retry"
    if "permission" in subtype or "permission" in message.lower():
        return "ask_human"
    return "fix_input"


cases = [
    (0, json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": "ok"})),
    (1, json.dumps({"type": "result", "subtype": "error_max_turns", "is_error": True, "result": "턴 초과"})),
    (1, json.dumps({"type": "result", "subtype": "error_rate_limit", "is_error": True, "result": "429"})),
    (1, json.dumps({"type": "result", "subtype": "error", "is_error": True, "result": "permission denied"})),
    (2, ""),
]

print("exit | subtype                 | 판단")
print("-----+-------------------------+----------")
for code, raw in cases:
    payload = json.loads(raw) if raw else {}
    print(f"{code:>4} | {payload.get('subtype', '-'):<23} | {triage(code, raw)}")

print()
print("규칙: retry 는 일시적 오류에만, fix_input 은 재시도해도 결과가 같다, ask_human 은 정책 판단이 필요하다.")
