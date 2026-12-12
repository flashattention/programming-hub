"""정답: 헤드리스 러너의 계약을 구현한다.

네 함수의 요구 사항을 구현했습니다.

  1. build_command  — 프롬프트와 옵션으로 claude 명령행 리스트를 만든다.
  2. parse_result   — --output-format json 결과를 정규화한다.
  3. parse_structured — 구조화 출력이 없으면 ValueError 로 실패한다.
  4. parse_stream   — stream-json 이벤트에서 텍스트·도구·최종 결과를 모은다.

채점은 여러 입력으로 확인한다.
"""

from __future__ import annotations

import json
from typing import Iterable

VALID_FORMATS = {"text", "json", "stream-json"}


def build_command(
    prompt: str,
    *,
    allowed_tools: tuple[str, ...] = ("Read",),
    max_turns: int = 6,
    output_format: str = "json",
    bare: bool = True,
) -> list[str]:
    # 요구 사항 1: 아래 조건을 지키는 명령행 리스트를 만든다.
    #   - 첫 원소는 "claude"
    #   - bare 가 참이면 "--bare" 포함
    #   - "-p" 다음에 prompt
    #   - "--output-format", "--allowedTools", "--max-turns" 와 값
    #   - output_format 이 "stream-json" 이면 "--verbose" 추가
    #   - 빈 프롬프트, 잘못된 형식, 1 미만 max_turns, 빈 도구 목록,
    #     통째로 허용하는 "Bash" 또는 "*" 는 ValueError
    if not prompt.strip():
        raise ValueError("프롬프트가 비어 있습니다")
    if output_format not in VALID_FORMATS:
        raise ValueError(f"지원하지 않는 출력 형식입니다: {output_format}")
    if not isinstance(max_turns, int) or max_turns < 1:
        raise ValueError("max_turns 는 1 이상의 정수여야 합니다")
    tools = [tool.strip() for tool in allowed_tools if tool.strip()]
    if not tools:
        raise ValueError("allowed_tools 가 비어 있습니다")
    if any(tool in {"Bash", "*"} for tool in tools):
        raise ValueError("Bash 전체 허용은 위험합니다. Bash(pytest *) 처럼 좁히세요")

    cmd = ["claude"]
    if bare:
        cmd.append("--bare")
    cmd += [
        "-p",
        prompt,
        "--output-format",
        output_format,
        "--allowedTools",
        ",".join(tools),
        "--max-turns",
        str(max_turns),
    ]
    if output_format == "stream-json":
        cmd.append("--verbose")
    return cmd


def parse_result(raw: str) -> dict:
    # 요구 사항 2: JSON 을 파싱해 다음 키를 가진 dict 를 돌려준다.
    #   text, session_id, cost_usd, ok, structured
    #   - type 이 "result" 가 아니면 ValueError
    #   - session_id 가 없으면 ValueError
    #   - result 와 structured_output 이 모두 없으면 ValueError
    #   - cost_usd 는 float, 없으면 0.0
    #   - ok 는 is_error 가 아닐 때 True
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError("결과가 올바른 JSON 이 아닙니다") from exc
    if not isinstance(payload, dict) or payload.get("type") != "result":
        raise ValueError("type 이 'result' 인 객체가 아닙니다")
    if "session_id" not in payload:
        raise ValueError("session_id 가 없습니다")
    if "result" not in payload and "structured_output" not in payload:
        raise ValueError("result 와 structured_output 이 모두 없습니다")
    return {
        "text": payload.get("result", ""),
        "session_id": payload["session_id"],
        "cost_usd": float(payload.get("total_cost_usd", 0.0)),
        "ok": not payload.get("is_error", False),
        "structured": payload.get("structured_output"),
    }


def parse_structured(raw: str) -> object:
    parsed = parse_result(raw)
    # 요구 사항 3: parsed["structured"] 가 None 이면 ValueError, 아니면 그 값을 돌려준다.
    if parsed["structured"] is None:
        raise ValueError("structured_output 이 없습니다")
    return parsed["structured"]


def parse_stream(lines: Iterable[str | dict]) -> dict:
    # 요구 사항 4: 이벤트를 순서대로 읽어 다음을 모은다.
    #   - assistant 메시지의 text 블록은 순서대로 이어 붙인다 (줄바꿈)
    #   - assistant 메시지의 tool_use 블록 이름은 호출 순서대로 모은다
    #   - type == "result" 인 이벤트를 찾아 final, session_id, cost_usd, ok 를 채운다
    #   - 마지막 줄이 result 라고 가정하지 않는다
    #   - result 가 없으면 ValueError
    texts: list[str] = []
    tools: list[str] = []
    result: dict | None = None

    for line in lines:
        row = json.loads(line) if isinstance(line, str) else line
        if not isinstance(row, dict):
            continue
        if row.get("type") == "assistant":
            for block in row.get("message", {}).get("content", []):
                if block.get("type") == "text":
                    texts.append(block["text"])
                elif block.get("type") == "tool_use":
                    tools.append(block["name"])
        elif row.get("type") == "result":
            result = row

    if result is None:
        raise ValueError("result 이벤트가 없습니다")

    return {
        "text": "\n".join(texts),
        "tools": tools,
        "final": result.get("result", ""),
        "session_id": result["session_id"],
        "cost_usd": float(result.get("total_cost_usd", 0.0)),
        "ok": not result.get("is_error", False),
    }


# ---- 자가 채점 ---------------------------------------------------------------
def _value(cmd: list[str], flag: str) -> str | None:
    return cmd[cmd.index(flag) + 1] if flag in cmd else None


cmd = build_command("staged diff 를 리뷰해 줘", allowed_tools=("Read", "Bash(pytest *)"), max_turns=4)
assert isinstance(cmd, list) and cmd and cmd[0] == "claude", "명령행은 'claude' 로 시작하는 리스트여야 합니다"
assert "-p" in cmd, "비대화형 실행에는 -p 가 필요합니다"
assert cmd[cmd.index("-p") + 1] == "staged diff 를 리뷰해 줘", "-p 바로 뒤에 프롬프트가 와야 합니다"
assert _value(cmd, "--output-format") == "json", "--output-format json 을 지정하세요"
assert _value(cmd, "--allowedTools") == "Read,Bash(pytest *)", "--allowedTools 는 쉼표로 도구를 이어 붙입니다"
assert _value(cmd, "--max-turns") == "4", "--max-turns 값을 문자열로 넣으세요"
assert "--bare" in cmd, "bare=True 이면 --bare 가 들어가야 합니다"

no_bare = build_command("x", bare=False)
assert "--bare" not in no_bare, "bare=False 이면 --bare 를 넣지 마세요"

stream_cmd = build_command("x", output_format="stream-json")
assert "--verbose" in stream_cmd, "stream-json 출력에는 --verbose 가 필요합니다"

for bad_call in (
    lambda: build_command("   "),
    lambda: build_command("x", output_format="yaml"),
    lambda: build_command("x", max_turns=0),
    lambda: build_command("x", allowed_tools=()),
    lambda: build_command("x", allowed_tools=("Bash",)),
    lambda: build_command("x", allowed_tools=("*",)),
):
    try:
        bad_call()
    except ValueError:
        pass
    else:
        raise AssertionError("잘못된 입력은 ValueError 로 거부해야 합니다 (빈 프롬프트, 형식, 턴 수, 도구 목록)")

OK = json.dumps(
    {
        "type": "result",
        "subtype": "success",
        "is_error": False,
        "result": "리뷰를 마쳤습니다.",
        "session_id": "sess_1",
        "total_cost_usd": 0.0123,
    },
    ensure_ascii=False,
)
parsed = parse_result(OK)
assert parsed.get("text") == "리뷰를 마쳤습니다.", "text 는 result 필드에서 꺼내세요"
assert parsed.get("session_id") == "sess_1", "session_id 를 보존해야 이어서 실행할 수 있습니다"
assert abs(parsed.get("cost_usd", -1) - 0.0123) < 1e-9, "cost_usd 는 total_cost_usd 를 float 로 바꾼 값입니다"
assert parsed.get("ok") is True, "is_error 가 없으면 성공입니다"
assert parsed.get("structured") is None, "structured_output 이 없으면 structured 는 None 입니다"

ERR = json.dumps(
    {"type": "result", "subtype": "error_max_turns", "is_error": True, "result": "턴 초과", "session_id": "sess_2"}
)
assert parse_result(ERR).get("ok") is False, "is_error 가 참이면 ok 는 False 입니다"

for bad in ("not json", "{}", json.dumps({"type": "assistant"}), json.dumps({"type": "result", "session_id": "s"})):
    try:
        parse_result(bad)
    except ValueError:
        pass
    else:
        raise AssertionError(f"결과 객체가 아닌 입력은 ValueError 여야 합니다: {bad[:30]}")

STRUCT = json.dumps(
    {
        "type": "result",
        "subtype": "success",
        "is_error": False,
        "result": "",
        "session_id": "sess_3",
        "structured_output": {"functions": ["main", "load"]},
    }
)
assert parse_structured(STRUCT) == {"functions": ["main", "load"]}, "structured_output 을 그대로 돌려주세요"
try:
    parse_structured(OK)
except ValueError:
    pass
else:
    raise AssertionError("structured_output 이 없으면 parse_structured 는 ValueError 여야 합니다")

STREAM = [
    json.dumps({"type": "system", "subtype": "init", "session_id": "sess_4"}),
    json.dumps(
        {
            "type": "assistant",
            "message": {
                "content": [
                    {"type": "text", "text": "테스트를 실행합니다."},
                    {"type": "tool_use", "id": "t1", "name": "Bash", "input": {"command": "pytest -q"}},
                ]
            },
        }
    ),
    json.dumps(
        {
            "type": "assistant",
            "message": {
                "content": [
                    {"type": "text", "text": "원인을 찾았습니다."},
                    {"type": "tool_use", "id": "t2", "name": "Read", "input": {"file_path": "x.py"}},
                ]
            },
        }
    ),
    json.dumps(
        {
            "type": "result",
            "subtype": "success",
            "is_error": False,
            "result": "수정했습니다.",
            "session_id": "sess_4",
            "total_cost_usd": 0.03,
        }
    ),
    json.dumps({"type": "system", "subtype": "notification", "text": "끝"}),
]
stream = parse_stream(STREAM)
assert stream.get("text") == "테스트를 실행합니다.\n원인을 찾았습니다.", "assistant 텍스트를 순서대로 이어 붙이세요"
assert stream.get("tools") == ["Bash", "Read"], "tool_use 이름을 호출 순서대로 모으세요"
assert stream.get("final") == "수정했습니다.", "final 은 result 이벤트의 result 필드입니다"
assert abs(stream.get("cost_usd", -1) - 0.03) < 1e-9, "cost_usd 를 result 이벤트에서 꺼내세요"
assert stream.get("session_id") == "sess_4", "session_id 를 result 이벤트에서 꺼내세요"
assert stream.get("ok") is True, "ok 는 result 이벤트의 is_error 로 판정합니다"

try:
    parse_stream(STREAM[:2])
except ValueError:
    pass
else:
    raise AssertionError("result 이벤트가 없으면 ValueError 여야 합니다")

print("✅ 모든 테스트 통과!")
