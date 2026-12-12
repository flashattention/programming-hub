"""stream-json 이벤트를 타입 기준으로 읽는 예제.

중요한 점: result 이벤트가 스트림의 마지막 줄이라는 보장이 없다.
백그라운드 작업 알림이 뒤에 붙을 수 있으므로 마지막 줄을 파싱하면 안 된다.
"""

import json

lines = [
    {"type": "system", "subtype": "init", "session_id": "sess_42", "tools": ["Read", "Bash"]},
    {
        "type": "assistant",
        "message": {
            "role": "assistant",
            "content": [
                {"type": "text", "text": "먼저 테스트를 확인하겠습니다."},
                {"type": "tool_use", "id": "toolu_1", "name": "Bash", "input": {"command": "pytest -q"}},
            ],
        },
    },
    {
        "type": "user",
        "message": {
            "role": "user",
            "content": [{"type": "tool_result", "tool_use_id": "toolu_1", "content": "1 failed"}],
        },
    },
    {
        "type": "assistant",
        "message": {
            "role": "assistant",
            "content": [
                {"type": "text", "text": "실패한 테스트를 확인하고 원인을 찾았습니다."},
                {"type": "tool_use", "id": "toolu_2", "name": "Read", "input": {"file_path": "tests/test_orders.py"}},
            ],
        },
    },
    {
        "type": "result",
        "subtype": "success",
        "is_error": False,
        "result": "정렬 키가 빠져 있었습니다. 수정했습니다.",
        "session_id": "sess_42",
        "total_cost_usd": 0.034,
    },
    # result 뒤에 붙는 백그라운드 알림. 마지막 줄을 result 로 가정하면 놓친다.
    {"type": "system", "subtype": "notification", "text": "백그라운드 명령이 종료되었습니다."},
]


def read_stream(rows: list[dict]) -> dict:
    texts: list[str] = []
    tools: list[str] = []
    result: dict | None = None

    for row in rows:
        kind = row.get("type")
        if kind == "assistant":
            for block in row.get("message", {}).get("content", []):
                if block.get("type") == "text":
                    texts.append(block["text"])
                elif block.get("type") == "tool_use":
                    tools.append(block["name"])
        elif kind == "result":
            result = row

    if result is None:
        raise ValueError("result 이벤트가 없습니다")

    return {
        "text": "\n".join(texts),
        "tools": tools,
        "final": result["result"],
        "cost_usd": result.get("total_cost_usd", 0.0),
        "session_id": result["session_id"],
    }


parsed = read_stream(lines)
print("assistant 텍스트:")
print(parsed["text"])
print()
print("호출된 도구 순서:", parsed["tools"])
print("최종 결과:", parsed["final"])
print("비용:", parsed["cost_usd"])
print()

# 잘못된 방법과 비교한다.
try:
    json.loads(json.dumps(lines[-1]))["result"]
except KeyError:
    print("마지막 줄을 결과로 가정하면 KeyError 가 납니다. type 으로 찾아야 합니다.")
