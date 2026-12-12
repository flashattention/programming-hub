"""이미지 블록을 구성해 멀티모달 요청을 보내는 예제.

아주 작은 1x1 PNG 를 base64 로 만든다. 실제 서비스에서는 파일을 읽어
media_type 과 data 를 채우고, 크기·해상도 제한을 먼저 검사한다.
"""

import base64
import json

import anthropic
import httpx2

PNG_B64 = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAusB9Y9Zl1sAAAAASUVORK5CYII="
assert base64.b64decode(PNG_B64).startswith(b"\x89PNG"), "PNG 시그니처가 아닙니다"

seen: list[dict] = []


def handler(request: httpx2.Request) -> httpx2.Response:
    body = json.loads(request.content)
    seen.append(body)
    blocks = body["messages"][0]["content"]
    image = next(block for block in blocks if block["type"] == "image")
    assert image["source"]["media_type"] == "image/png"
    return httpx2.Response(
        200,
        json={
            "id": "msg_demo_2",
            "type": "message",
            "role": "assistant",
            "model": body["model"],
            "content": [{"type": "text", "text": "이미지를 받았습니다. 1x1 픽셀입니다."}],
            "stop_reason": "end_turn",
            "stop_sequence": None,
            "usage": {"input_tokens": 80, "output_tokens": 12},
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
    max_tokens=128,
    messages=[
        {
            "role": "user",
            "content": [
                {"type": "text", "text": "이 이미지의 크기를 설명해 줘."},
                {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": PNG_B64}},
            ],
        }
    ],
)

print("보낸 블록 타입:", [block["type"] for block in seen[0]["messages"][0]["content"]])
print("이미지 source:", seen[0]["messages"][0]["content"][1]["source"]["media_type"], "(base64)")
print("응답:", response.content[0].text)
print()
print("지원 미디어 타입: image/jpeg, image/png, image/gif, image/webp")
print("PDF 는 document 블록으로 보냅니다. 큰 문서는 토큰을 많이 씁니다.")
