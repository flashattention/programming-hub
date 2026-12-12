"""과제: Messages API 요청·응답 파이프라인.

네 함수의 TODO 를 채우세요.

  1. build_request        — SDK 에 넘길 요청 dict 를 만든다.
  2. parse_response       — 응답의 텍스트 블록과 usage 를 정규화한다.
  3. total_input_tokens   — 캐시 필드를 포함한 전체 입력 토큰을 계산한다.
  4. summarize            — 여러 응답의 호출 수·토큰·텍스트를 집계한다.

실행하면 무엇이 왜 틀렸는지 한국어로 알려 준다.
"""

from __future__ import annotations

from typing import Iterable


def build_request(
    model: str,
    user_text: str,
    *,
    system: str | None = None,
    max_tokens: int = 1024,
) -> dict:
    # TODO 1: model, max_tokens, messages 를 가진 dict 를 만드세요.
    #   - system 이 None 이 아니면 최상위 "system" 키로 넣습니다.
    #   - 빈 model/텍스트, 0 이하 max_tokens, 빈 system 은 ValueError.
    return {}


def parse_response(payload: dict) -> dict:
    # TODO 2: type == "message" 인지 확인하고 content 의 text 블록만 모으세요.
    #   반환 키: text, stop_reason, input_tokens, output_tokens, model
    #   - text 블록이 여러 개면 줄바꿈으로 잇습니다.
    #   - content 가 목록이 아니면 ValueError.
    return {}


def total_input_tokens(usage: dict) -> int:
    # TODO 3: input_tokens + cache_creation_input_tokens + cache_read_input_tokens.
    #   없는 필드는 0, None 은 0, 음수나 정수가 아니면 ValueError.
    return 0


def summarize(responses: Iterable[dict]) -> dict:
    # TODO 4: 각 응답을 parse_response 로 읽고 호출 수·전체 입력/출력 토큰·텍스트를 모으세요.
    #   반환 키: calls, input_tokens, output_tokens, texts
    return {}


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
