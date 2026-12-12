"""헤드리스 명령행과 json 결과를 다루는 가장 작은 예제.

실제 claude 를 실행하지 않는다. 스크립트가 어떤 인자를 만들고, 결과 객체에서
무엇을 꺼내야 하는지 형태를 눈으로 확인하는 것이 목적이다.
"""

import json
import shlex

PROMPT = "staged diff 에서 버그 가능성만 파일:줄 형식으로 보고해 줘"

# 1) 명령행은 문자열이 아니라 리스트로 만든다. 셸 인용 문제를 피할 수 있다.
cmd = [
    "claude",
    "--bare",
    "-p",
    PROMPT,
    "--output-format",
    "json",
    "--allowedTools",
    "Read",
    "--max-turns",
    "4",
]

print("실행할 명령:")
print(" ", shlex.join(cmd))
print()

# 2) 실제 실행 대신 공식 문서의 결과 형태를 흉내 낸 JSON 을 쓴다.
raw = json.dumps(
    {
        "type": "result",
        "subtype": "success",
        "is_error": False,
        "result": "src/orders/api.py:42 — cursor 가 None 일 때 비교 연산이 실패합니다.",
        "session_id": "sess_01HQ8Z",
        "total_cost_usd": 0.0123,
        "num_turns": 2,
        "usage": {"input_tokens": 1840, "output_tokens": 96},
    },
    ensure_ascii=False,
)

payload = json.loads(raw)
print("결과 필드:")
print("  text       :", payload["result"])
print("  session_id :", payload["session_id"])
print("  cost_usd   :", payload["total_cost_usd"])
print("  input_tok  :", payload["usage"]["input_tokens"])
print()

# 3) 성공 판정은 텍스트가 아니라 실행 메타데이터로 한다.
ok = payload.get("type") == "result" and not payload.get("is_error", False)
print("성공으로 판정:", ok)
print("비용은 클라이언트 추정치이므로 청구서와 다를 수 있습니다.")
