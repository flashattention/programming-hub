"""정답: 도구 정의 검증과 tool_use/tool_result 루프."""

from __future__ import annotations

import json
import re
from typing import Any, Callable

NAME_RX = re.compile(r"^[A-Za-z0-9_-]{1,128}$")


def validate_tools(tools: list[dict]) -> None:
    if not isinstance(tools, list) or not tools:
        raise ValueError("tools 는 하나 이상의 도구 정의 목록이어야 합니다")

    seen: set[str] = set()
    for index, tool in enumerate(tools):
        if not isinstance(tool, dict):
            raise ValueError(f"tools[{index}] 는 dict 여야 합니다")
        name = tool.get("name")
        if not isinstance(name, str) or not NAME_RX.fullmatch(name):
            raise ValueError(f"tools[{index}].name 은 영문·숫자·_·- 1~128자여야 합니다")
        if name in seen:
            raise ValueError(f"도구 이름이 중복됩니다: {name}")
        seen.add(name)
        description = tool.get("description")
        if not isinstance(description, str) or not description.strip():
            raise ValueError(f"{name}: description 이 비어 있습니다")
        schema = tool.get("input_schema")
        if not isinstance(schema, dict) or schema.get("type") != "object":
            raise ValueError(f"{name}: input_schema 는 type=object 인 JSON Schema 여야 합니다")


def _stringify(value: Any) -> str:
    if isinstance(value, str):
        return value
    return json.dumps(value, ensure_ascii=False, default=str)


def run_tool_loop(
    call_model: Callable[[list[dict]], dict],
    tool_fns: dict[str, Callable[..., Any]],
    prompt: str,
    *,
    max_turns: int = 5,
) -> dict:
    messages: list[dict] = [{"role": "user", "content": prompt}]
    calls: list[str] = []

    for turn in range(max_turns):
        reply = call_model(messages)
        if not isinstance(reply, dict) or not isinstance(reply.get("content"), list):
            raise ValueError("모델 응답은 content 목록을 가진 dict 여야 합니다")
        messages.append({"role": "assistant", "content": reply["content"]})

        tool_uses = [block for block in reply["content"] if block.get("type") == "tool_use"]
        if not tool_uses:
            final_text = "\n".join(
                block.get("text", "") for block in reply["content"] if block.get("type") == "text"
            ).strip()
            return {
                "messages": messages,
                "final_text": final_text,
                "calls": calls,
                "turns": turn + 1,
            }

        results: list[dict] = []
        for call in tool_uses:
            name = str(call.get("name", ""))
            tool_input = call.get("input") or {}
            calls.append(name)
            fn = tool_fns.get(name)
            if fn is None:
                results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": call.get("id"),
                        "content": f"알 수 없는 도구입니다: {name}",
                        "is_error": True,
                    }
                )
                continue
            if not isinstance(tool_input, dict):
                results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": call.get("id"),
                        "content": "도구 입력은 객체여야 합니다",
                        "is_error": True,
                    }
                )
                continue
            try:
                output = fn(**tool_input)
                is_error = False
            except Exception as exc:  # noqa: BLE001
                output = f"도구 실행 실패: {type(exc).__name__}: {exc}"
                is_error = True
            results.append(
                {
                    "type": "tool_result",
                    "tool_use_id": call.get("id"),
                    "content": _stringify(output),
                    "is_error": is_error,
                }
            )
        messages.append({"role": "user", "content": results})

    raise RuntimeError(f"max_turns({max_turns}) 안에 작업이 끝나지 않았습니다")


# ---- 자가 채점 ---------------------------------------------------------------
GOOD = [
    {
        "name": "lookup_order",
        "description": "주문 ID로 상태를 조회한다",
        "input_schema": {"type": "object", "properties": {"order_id": {"type": "string"}}},
    },
    {
        "name": "lookup_customer",
        "description": "고객 ID로 등급을 조회한다",
        "input_schema": {"type": "object", "properties": {"customer_id": {"type": "string"}}},
    },
]
validate_tools(GOOD)

bad_tools = [
    [{"name": "has space", "description": "x", "input_schema": {"type": "object"}}],
    [{"name": "dup", "description": "x", "input_schema": {"type": "object"}},
     {"name": "dup", "description": "y", "input_schema": {"type": "object"}}],
    [{"name": "no_desc", "description": "  ", "input_schema": {"type": "object"}}],
    [{"name": "bad_schema", "description": "x", "input_schema": {"type": "array"}}],
    [],
]
for bad in bad_tools:
    try:
        validate_tools(bad)
    except ValueError:
        pass
    else:
        raise AssertionError(f"잘못된 도구 정의는 ValueError 여야 합니다: {bad}")

turns = [
    {
        "type": "message",
        "role": "assistant",
        "content": [
            {"type": "text", "text": "주문과 고객을 함께 확인하겠습니다."},
            {"type": "tool_use", "id": "t1", "name": "lookup_order", "input": {"order_id": "1024"}},
            {"type": "tool_use", "id": "t2", "name": "missing_tool", "input": {}},
        ],
        "stop_reason": "tool_use",
    },
    {
        "type": "message",
        "role": "assistant",
        "content": [{"type": "text", "text": "주문은 배송 중입니다."}],
        "stop_reason": "end_turn",
    },
]


def call_model(messages: list[dict]) -> dict:
    return turns.pop(0)


def lookup_order(order_id: str) -> str:
    assert order_id == "1024", "도구 입력이 그대로 전달되어야 합니다"
    return "배송 중"


out = run_tool_loop(call_model, {"lookup_order": lookup_order}, "주문 1024 상태를 알려 줘")
assert out.get("turns") == 2, "도구 호출 턴과 최종 텍스트 턴을 합쳐 2턴입니다"
assert out.get("final_text") == "주문은 배송 중입니다.", "tool_use 가 없는 턴의 텍스트를 final_text 로 모으세요"
assert out.get("calls") == ["lookup_order", "missing_tool"], "호출된 도구 이름을 순서대로 기록하세요"
assert out.get("messages")[1]["role"] == "assistant", "assistant 메시지를 그대로 기록해야 합니다"
assert out["messages"][1]["content"][0]["text"] == "주문과 고객을 함께 확인하겠습니다.", "assistant content 의 텍스트 블록을 보존하세요"
tool_results = out["messages"][2]["content"]
assert len(tool_results) == 2, "병렬 호출의 결과를 한 user 메시지에 모으세요"
assert tool_results[0]["tool_use_id"] == "t1" and tool_results[1]["tool_use_id"] == "t2", "tool_use_id 를 정확히 짝지으세요"
assert tool_results[0]["content"] == "배송 중", "도구 반환값을 tool_result content 에 넣으세요"
assert tool_results[1]["is_error"] is True, "없는 도구는 is_error 결과로 알리세요"

# 도구 예외는 is_error 로 바뀌고 루프가 계속된다
turns = [
    {"type": "message", "content": [{"type": "tool_use", "id": "e1", "name": "boom", "input": {}}], "stop_reason": "tool_use"},
    {"type": "message", "content": [{"type": "text", "text": "실패를 확인했습니다."}], "stop_reason": "end_turn"},
]


def boom():
    raise ValueError("재고 없음")


err = run_tool_loop(call_model, {"boom": boom}, "재고를 확인해 줘", max_turns=3)
assert err["messages"][2]["content"][0]["is_error"] is True, "도구 예외는 is_error 결과로 돌려주세요"
assert "재고 없음" in err["messages"][2]["content"][0]["content"], "오류 이유를 결과에 담으세요"
assert err.get("turns") == 2, "도구 예외 뒤에도 다음 턴으로 이어져야 합니다"

# 턴 상한
turns = [
    {"type": "message", "content": [{"type": "tool_use", "id": f"x{i}", "name": "lookup_order", "input": {"order_id": "1024"}}], "stop_reason": "tool_use"}
    for i in range(2)
]
try:
    run_tool_loop(call_model, {"lookup_order": lookup_order}, "계속해 줘", max_turns=2)
except RuntimeError:
    pass
else:
    raise AssertionError("max_turns 안에 끝나지 않으면 RuntimeError 여야 합니다")

print("✅ 모든 테스트 통과!")
