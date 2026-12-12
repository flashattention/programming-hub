"""정답: Messages API 요청·응답 파이프라인."""

from __future__ import annotations

from typing import Iterable


def build_request(
    model: str,
    user_text: str,
    *,
    system: str | None = None,
    max_tokens: int = 1024,
) -> dict:
    if not isinstance(model, str) or not model.strip():
        raise ValueError("model 이 비어 있습니다")
    if not isinstance(user_text, str) or not user_text.strip():
        raise ValueError("사용자 메시지가 비어 있습니다")
    if not isinstance(max_tokens, int) or isinstance(max_tokens, bool) or max_tokens < 1:
        raise ValueError("max_tokens 는 1 이상의 정수여야 합니다")

    request = {
        "model": model,
        "max_tokens": max_tokens,
        "messages": [{"role": "user", "content": user_text}],
    }
    if system is not None:
        if not isinstance(system, str) or not system.strip():
            raise ValueError("system 은 비어 있지 않은 문자열이어야 합니다")
        request["system"] = system
    return request


def parse_response(payload: dict) -> dict:
    if not isinstance(payload, dict) or payload.get("type") != "message":
        raise ValueError("type 이 'message' 인 응답이 아닙니다")
    content = payload.get("content")
    if not isinstance(content, list):
        raise ValueError("content 블록 목록이 없습니다")

    texts = [
        block.get("text", "")
        for block in content
        if isinstance(block, dict) and block.get("type") == "text"
    ]
    usage = payload.get("usage") or {}
    return {
        "text": "\n".join(texts),
        "stop_reason": payload.get("stop_reason"),
        "input_tokens": int(usage.get("input_tokens", 0)),
        "output_tokens": int(usage.get("output_tokens", 0)),
        "model": payload.get("model", ""),
    }


def total_input_tokens(usage: dict) -> int:
    if not isinstance(usage, dict):
        raise ValueError("usage 는 dict 여야 합니다")
    fields = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")
    total = 0
    for field in fields:
        value = usage.get(field, 0)
        if value is None:
            continue
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            raise ValueError(f"usage.{field} 는 0 이상의 정수여야 합니다")
        total += value
    return total


def summarize(responses: Iterable[dict]) -> dict:
    calls = 0
    input_tokens = 0
    output_tokens = 0
    texts: list[str] = []

    for payload in responses:
        parsed = parse_response(payload)
        calls += 1
        input_tokens += total_input_tokens(payload.get("usage") or {})
        output_tokens += parsed["output_tokens"]
        texts.append(parsed["text"])

    return {
        "calls": calls,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "texts": texts,
    }


# ---- 자가 채점 ---------------------------------------------------------------
request = build_request("claude-sonnet-5-5", "주문 상태를 알려 줘", system="간결하게 답한다", max_tokens=256)
assert request.get("model") == "claude-sonnet-5-5", "model 을 그대로 넣으세요"
assert request.get("max_tokens") == 256, "max_tokens 를 그대로 넣으세요"
assert request.get("system") == "간결하게 답한다", "system 은 최상위 필드입니다"
assert request.get("messages") == [{"role": "user", "content": "주문 상태를 알려 줘"}], "messages 는 user 역할의 목록입니다"

no_system = build_request("claude-haiku-5-5", "안녕")
assert "system" not in no_system, "system 이 None 이면 필드를 넣지 마세요"

for bad in (
    lambda: build_request("", "x"),
    lambda: build_request("m", "   "),
    lambda: build_request("m", "x", max_tokens=0),
    lambda: build_request("m", "x", system="  "),
):
    try:
        bad()
    except ValueError:
        pass
    else:
        raise AssertionError("잘못된 요청 입력은 ValueError 로 거부해야 합니다")

PAYLOAD = {
    "id": "msg_1",
    "type": "message",
    "role": "assistant",
    "model": "claude-sonnet-5-5",
    "content": [
        {"type": "thinking", "thinking": "재고를 확인해야 한다.", "signature": "sig"},
        {"type": "text", "text": "주문 1024는 배송 중입니다."},
        {"type": "text", "text": "예상 도착일은 내일입니다."},
    ],
    "stop_reason": "max_tokens",
    "usage": {"input_tokens": 120, "output_tokens": 40},
}
parsed = parse_response(PAYLOAD)
assert parsed.get("text") == "주문 1024는 배송 중입니다.\n예상 도착일은 내일입니다.", "text 블록만 모아 줄바꿈으로 잇세요"
assert parsed.get("stop_reason") == "max_tokens", "stop_reason 을 보존하세요"
assert parsed.get("input_tokens") == 120, "usage.input_tokens 를 읽으세요"
assert parsed.get("output_tokens") == 40, "usage.output_tokens 를 읽으세요"
assert parsed.get("model") == "claude-sonnet-5-5", "응답의 model 을 보존하세요"

TOOL_ONLY = {
    "type": "message",
    "model": "claude-sonnet-5-5",
    "content": [{"type": "tool_use", "id": "t1", "name": "lookup", "input": {}}],
    "stop_reason": "tool_use",
    "usage": {"input_tokens": 10, "output_tokens": 5},
}
assert parse_response(TOOL_ONLY).get("text") == "", "텍스트 블록이 없으면 빈 문자열입니다"

for bad_payload in ({}, {"type": "assistant"}, {"type": "message", "content": "text"}):
    try:
        parse_response(bad_payload)
    except ValueError:
        pass
    else:
        raise AssertionError("message 가 아닌 응답은 ValueError 여야 합니다")

assert total_input_tokens({"input_tokens": 100}) == 100, "캐시 필드가 없으면 input_tokens 만 더합니다"
assert (
    total_input_tokens(
        {"input_tokens": 100, "cache_creation_input_tokens": 2000, "cache_read_input_tokens": 5000}
    )
    == 7100
), "전체 입력은 input + cache_creation + cache_read 입니다"
assert total_input_tokens({"input_tokens": 1, "cache_read_input_tokens": None}) == 1, "None 은 0 으로 취급하세요"

second = {
    "type": "message",
    "model": "claude-haiku-5-5",
    "content": [{"type": "text", "text": "네."}],
    "stop_reason": "end_turn",
    "usage": {"input_tokens": 30, "cache_read_input_tokens": 70, "output_tokens": 2},
}
summary = summarize([PAYLOAD, second])
assert summary.get("calls") == 2, "호출 수를 세세요"
assert summary.get("input_tokens") == 120 + 100, "두 응답의 전체 입력 토큰을 합산하세요"
assert summary.get("output_tokens") == 42, "출력 토큰을 합산하세요"
assert summary.get("texts") == ["주문 1024는 배송 중입니다.\n예상 도착일은 내일입니다.", "네."], "응답 텍스트를 순서대로 모으세요"

print("✅ 모든 테스트 통과!")
