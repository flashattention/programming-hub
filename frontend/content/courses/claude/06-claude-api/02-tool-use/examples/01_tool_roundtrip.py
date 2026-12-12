"""도구 호출 왕복을 SDK 경로로 연습한다. 네트워크는 쓰지 않는다."""

import json

import anthropic
import httpx2

calls = {"count": 0}
received: list[dict] = []

TOOL = {
    "name": "lookup_order",
    "description": "주문 ID로 배송 상태를 조회한다. 주문 ID는 숫자 8자리다.",
    "input_schema": {
        "type": "object",
        "properties": {"order_id": {"type": "string", "description": "숫자 8자리 주문 ID"}},
        "required": ["order_id"],
        "additionalProperties": False,
    },
}


def handler(request: httpx2.Request) -> httpx2.Response:
    body = json.loads(request.content)
    received.append(body)
    calls["count"] += 1

    if calls["count"] == 1:
        content = [
            {"type": "text", "text": "주문을 조회하겠습니다."},
            {"type": "tool_use", "id": "toolu_1", "name": "lookup_order", "input": {"order_id": "1024"}},
        ]
        stop = "tool_use"
    else:
        content = [{"type": "text", "text": "주문 1024는 배송 중입니다."}]
        stop = "end_turn"

    return httpx2.Response(
        200,
        json={
            "id": f"msg_{calls['count']}",
            "type": "message",
            "role": "assistant",
            "model": body["model"],
            "content": content,
            "stop_reason": stop,
            "stop_sequence": None,
            "usage": {"input_tokens": 50, "output_tokens": 20},
        },
    )


client = anthropic.Anthropic(
    api_key="test",
    base_url="http://mock.local",
    http_client=httpx2.Client(transport=httpx2.MockTransport(handler)),
    max_retries=0,
)

messages = [{"role": "user", "content": "주문 1024 상태를 알려 줘"}]
response = client.messages.create(model="claude-sonnet-5-5", max_tokens=256, tools=[TOOL], messages=messages)

print("1차 stop_reason:", response.stop_reason)
tool_use = next(block for block in response.content if block.type == "tool_use")
print("도구 호출:", tool_use.name, tool_use.input, tool_use.id)

# 실제 실행 대신 고정 결과를 쓴다.
result = "배송 중 / 2026-12-12 14:03 갱신"
messages.append({"role": "assistant", "content": response.content})
messages.append(
    {
        "role": "user",
        "content": [{"type": "tool_result", "tool_use_id": tool_use.id, "content": result, "is_error": False}],
    }
)

final = client.messages.create(model="claude-sonnet-5-5", max_tokens=256, tools=[TOOL], messages=messages)
print("2차 stop_reason:", final.stop_reason)
print("최종 답:", final.content[0].text)
print()
print("2차 요청에 assistant tool_use 와 user tool_result 가 함께 들어갔는지:")
second = received[1]["messages"]
print("  역할 순서:", [m["role"] for m in second])
print("  tool_result id:", second[-1]["content"][0]["tool_use_id"])
