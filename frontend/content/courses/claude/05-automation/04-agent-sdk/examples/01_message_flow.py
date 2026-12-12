"""Agent SDK 메시지 흐름을 흉내 내어 읽는 예제.

샌드박스에는 Claude Code 바이너리가 없으므로 실제 query() 를 호출하지 않는다.
대신 SDK 가 돌려주는 메시지와 같은 모양의 이벤트를 순서대로 처리한다.
"""

import json

# 실제 코드는 다음과 같은 모양이다 (설치·인증이 있는 환경에서 실행).
SDK_SNIPPET = '''
from claude_agent_sdk import ClaudeAgentOptions, query

options = ClaudeAgentOptions(
    system_prompt="너는 주문 API 팀의 코드 리뷰어다.",
    allowed_tools=["Read", "Grep", "Glob"],
    cwd="/srv/orders-api",
    max_turns=6,
)
async for message in query(prompt="트랜잭션 경계를 검토해 줘", options=options):
    ...
'''

messages = [
    {"type": "system", "subtype": "init", "session_id": "sess_9", "tools": ["Read", "Grep", "Glob"], "model": "claude-sonnet-5-5"},
    {
        "type": "assistant",
        "content": [
            {"type": "text", "text": "주문 저장소를 먼저 읽겠습니다."},
            {"type": "tool_use", "id": "t1", "name": "Read", "input": {"file_path": "src/orders/repository.py"}},
        ],
    },
    {
        "type": "user",
        "content": [{"type": "tool_result", "tool_use_id": "t1", "content": "def save(order): ...", "is_error": False}],
    },
    {
        "type": "assistant",
        "content": [
            {"type": "text", "text": "트랜잭션 경계가 두 곳에 있습니다. 하나로 합치는 편이 좋습니다."}
        ],
    },
    {
        "type": "result",
        "subtype": "success",
        "is_error": False,
        "result": "repository.py 의 save 와 service.py 의 commit 이 중복 경계입니다.",
        "session_id": "sess_9",
        "total_cost_usd": 0.021,
        "usage": {"input_tokens": 3200, "output_tokens": 180},
    },
]


def summarize(rows: list[dict]) -> dict:
    texts, tools, results, final = [], [], [], None
    for row in rows:
        kind = row.get("type")
        if kind == "assistant":
            for block in row.get("content", []):
                if block.get("type") == "text":
                    texts.append(block["text"])
                elif block.get("type") == "tool_use":
                    tools.append(block["name"])
        elif kind == "user":
            results.extend(row.get("content", []))
        elif kind == "result":
            final = row
    if final is None:
        raise ValueError("결과 메시지가 없습니다")
    return {
        "text": "\n".join(texts),
        "tools": tools,
        "tool_results": len(results),
        "final": final["result"],
        "cost_usd": final.get("total_cost_usd", 0.0),
        "ok": not final.get("is_error", False),
    }


print("실제 SDK 코드의 형태:")
print(SDK_SNIPPET)
summary = summarize(messages)
print("메시지 요약:")
print(json.dumps(summary, ensure_ascii=False, indent=2))
print()
print("ResultMessage 하나로 성공 여부와 비용을 판정합니다. 텍스트만 보고 판정하지 않습니다.")
