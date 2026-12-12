"""가짜 HTTP 응답으로 Messages API 요청·응답을 연습한다.

네트워크를 타지 않는다. anthropic SDK 의 직렬화·파싱 경로를 그대로 쓰므로
실제 코드와 거의 같은 방식으로 검증할 수 있다.
"""

import json

import anthropic
import httpx2

seen: list[dict] = []


def handler(request: httpx2.Request) -> httpx2.Response:
    body = json.loads(request.content)
    seen.append(body)
    return httpx2.Response(
        200,
        json={
            "id": "msg_demo_1",
            "type": "message",
            "role": "assistant",
            "model": body["model"],
            "content": [
                {"type": "text", "text": "주문 1024는 배송 중입니다."},
                {"type": "text", "text": "예상 도착일은 내일입니다."},
            ],
            "stop_reason": "end_turn",
            "stop_sequence": None,
            "usage": {"input_tokens": 42, "output_tokens": 18},
        },
    )


client = anthropic.Anthropic(
    api_key="test",
    base_url="http://mock.local",
    http_client=httpx2.Client(transport=httpx2.MockTransport(handler)),
    max_retries=0,
)

response = client.messages.create(
    model="claude-sonnet-5-5",
    max_tokens=256,
    system="간결한 한국어로 답한다.",
    messages=[{"role": "user", "content": "주문 1024 상태를 알려 줘"}],
)

print("서버가 받은 요청 본문:")
print(json.dumps({k: v for k, v in seen[0].items() if k != "messages"}, ensure_ascii=False, indent=2))
print("messages:", seen[0]["messages"])
print()
print("응답 블록:")
for block in response.content:
    print(" ", block.type, "-", block.text)
print()
print("stop_reason:", response.stop_reason)
print("usage:", response.usage.input_tokens, "in /", response.usage.output_tokens, "out")
print()
print("content[0].text 에 의존하지 말고 type == 'text' 인 블록을 모읍니다.")
