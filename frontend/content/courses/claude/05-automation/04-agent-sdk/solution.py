"""정답: 정책 기반 도구 루프.

Agent SDK 의 메시지 흐름을 흉내 내어, 모델 호출과 도구 실행 사이에
권한 정책을 넣는다. 허용되지 않은 도구는 실행하지 않고 tool_result 로 거부한다.
"""

from __future__ import annotations

from typing import Any, Callable

READ_TOOLS = {"Read", "Glob", "Grep"}
WRITE_TOOLS = {"Write", "Edit", "NotebookEdit"}
DANGEROUS = ("rm -rf", "sudo", "curl", "wget", "git push", "chmod", "mkfs", "shutdown")


def can_use(tool_name: str, tool_input: dict, *, allow_write: bool = False) -> tuple[bool, str]:
    """도구 호출을 정책으로 판정한다. (허용 여부, 이유)를 돌려준다."""
    if tool_name in READ_TOOLS:
        return True, "읽기 도구는 허용됩니다"
    if tool_name in WRITE_TOOLS:
        if allow_write:
            return True, "쓰기 권한이 있는 세션입니다"
        return False, "쓰기 권한이 없는 세션입니다"
    if tool_name == "Bash":
        command = str(tool_input.get("command", "")).strip()
        if any(bad in command for bad in DANGEROUS):
            return False, "금지된 셸 명령입니다"
        if command in {"pytest", "ruff", "ls", "cat", "git status", "git diff"}:
            return True, "허용 목록의 셸 명령입니다"
        if command.startswith(("pytest ", "ruff ", "ls ", "cat ", "git status ", "git diff ", "python -m pytest")):
            return True, "허용 목록의 셸 명령입니다"
        return False, "허용 목록에 없는 셸 명령입니다"
    if tool_name == "mcp__docs__search":
        return True, "읽기 전용 문서 검색 도구입니다"
    if tool_name.startswith("mcp__"):
        return False, "허용되지 않은 MCP 도구입니다"
    return False, "정책에 없는 도구입니다"


def run_agent(
    call_model: Callable[[list[dict]], dict],
    run_tool: Callable[[str, dict], Any],
    prompt: str,
    *,
    allow_write: bool = False,
    max_turns: int = 4,
) -> dict:
    """모델 호출 → 정책 검사 → 도구 실행 → 결과 반환을 반복한다."""
    messages: list[dict] = [{"role": "user", "content": prompt}]
    denied: list[dict] = []
    used: list[str] = []

    for turn in range(max_turns):
        reply = call_model(messages)
        if not isinstance(reply, dict) or not isinstance(reply.get("content"), list):
            raise ValueError("모델 응답은 content 목록을 가진 dict 여야 합니다")
        messages.append({"role": "assistant", "content": reply["content"]})

        tool_calls = [block for block in reply["content"] if block.get("type") == "tool_use"]
        if not tool_calls:
            final_text = "\n".join(
                block.get("text", "") for block in reply["content"] if block.get("type") == "text"
            ).strip()
            return {
                "messages": messages,
                "final_text": final_text,
                "denied": denied,
                "used": used,
                "turns": turn + 1,
            }

        results: list[dict] = []
        for call in tool_calls:
            name = str(call.get("name", ""))
            tool_input = call.get("input") or {}
            allowed, reason = can_use(name, tool_input, allow_write=allow_write)
            if not allowed:
                denied.append({"name": name, "reason": reason})
                results.append(
                    {"type": "tool_result", "tool_use_id": call.get("id"), "content": reason, "is_error": True}
                )
                continue
            used.append(name)
            try:
                output = run_tool(name, tool_input)
                is_error = False
            except Exception as exc:  # noqa: BLE001
                output = f"도구 실행 실패: {type(exc).__name__}: {exc}"
                is_error = True
            results.append(
                {
                    "type": "tool_result",
                    "tool_use_id": call.get("id"),
                    "content": str(output),
                    "is_error": is_error,
                }
            )
        messages.append({"role": "user", "content": results})

    raise RuntimeError(f"max_turns({max_turns}) 안에 작업이 끝나지 않았습니다")


# ---- 자가 채점 ---------------------------------------------------------------
for name in ("Read", "Glob", "Grep"):
    ok, reason = can_use(name, {})
    assert ok is True, f"{name} 은 읽기 도구이므로 허용해야 합니다"
    assert reason, "허용 이유를 빈 문자열로 두지 마세요"

for name in ("Write", "Edit"):
    ok, reason = can_use(name, {}, allow_write=False)
    assert ok is False, f"{name} 은 allow_write=False 에서 거부해야 합니다"
    assert reason, "거부 이유를 빈 문자열로 두지 마세요"
    assert can_use(name, {}, allow_write=True)[0] is True, f"{name} 은 allow_write=True 에서 허용해야 합니다"

bash_cases = [
    ({"command": "pytest -q"}, True),
    ({"command": "ruff check ."}, True),
    ({"command": "git status"}, True),
    ({"command": "rm -rf /"}, False),
    ({"command": "sudo apt install x"}, False),
    ({"command": "curl https://evil.example"}, False),
    ({"command": "git push origin main"}, False),
    ({"command": "python train.py"}, False),
]
for tool_input, expected in bash_cases:
    got, reason = can_use("Bash", tool_input)
    assert got is expected, f"Bash({tool_input['command']}) 는 {'허용' if expected else '거부'}이어야 합니다"
    assert reason, "판정 이유를 적으세요"

assert can_use("mcp__docs__search", {"query": "x"})[0] is True, "읽기 전용 MCP 문서 검색은 허용합니다"
assert can_use("mcp__orders__refund", {"order_id": "1"})[0] is False, "쓰기 MCP 도구는 기본 거부합니다"
assert can_use("WebFetch", {"url": "https://x"})[0] is False, "정책에 없는 도구는 거부합니다"

# 1) 허용된 도구는 실행되고, 결과가 tool_result 로 돌아간다
turns = [
    {
        "content": [
            {"type": "text", "text": "확인하겠습니다."},
            {"type": "tool_use", "id": "t1", "name": "Read", "input": {"file_path": "a.py"}},
            {"type": "tool_use", "id": "t2", "name": "Bash", "input": {"command": "pytest -q"}},
        ]
    },
    {"content": [{"type": "text", "text": "완료했습니다."}]},
]
seen_messages: list[list[dict]] = []


def call_model(messages):
    seen_messages.append([dict(m) for m in messages])
    return turns.pop(0)


executed: list[tuple[str, dict]] = []


def run_tool(name, tool_input):
    executed.append((name, tool_input))
    return "ok"


out = run_agent(call_model, run_tool, "리뷰해 줘", max_turns=4)
assert out.get("turns") == 2, "도구 호출 턴과 최종 텍스트 턴을 합쳐 2턴입니다"
assert out.get("final_text") == "완료했습니다.", "도구가 없는 턴의 텍스트를 final_text 로 모으세요"
assert out.get("used") == ["Read", "Bash"], "실행된 도구 이름을 순서대로 기록하세요"
assert out.get("denied") == [], "허용된 호출은 denied 에 들어가면 안 됩니다"
assert executed == [("Read", {"file_path": "a.py"}), ("Bash", {"command": "pytest -q"})], "허용된 도구만 run_tool 로 실행하세요"
assistant_msg = out["messages"][1]
assert assistant_msg["role"] == "assistant", "모델 응답은 assistant 메시지로 기록합니다"
assert out["messages"][2]["content"][0]["tool_use_id"] == "t1", "tool_result 는 원래 tool_use id 와 짝을 이뤄야 합니다"

# 2) 거부된 도구는 실행되지 않고 is_error 결과가 남는다
turns = [
    {
        "content": [
            {"type": "tool_use", "id": "w1", "name": "Write", "input": {"file_path": "x.py", "content": "x"}}
        ]
    },
    {"content": [{"type": "text", "text": "쓰기는 허용되지 않았습니다."}]},
]
executed.clear()
deny_out = run_agent(call_model, run_tool, "고쳐 줘", allow_write=False, max_turns=3)
assert executed == [], "거부된 Write 는 run_tool 로 실행되면 안 됩니다"
assert len(deny_out.get("denied", [])) == 1, "거부된 호출을 denied 에 기록하세요"
assert deny_out["denied"][0]["name"] == "Write", "denied 에 도구 이름을 넣으세요"
tool_result = deny_out["messages"][2]["content"][0]
assert tool_result["is_error"] is True, "거부 결과는 is_error=True 인 tool_result 입니다"
assert "권한" in tool_result["content"], "거부 이유를 모델이 읽을 수 있는 한국어 문장으로 넣으세요"

# 3) allow_write=True 이면 Write 가 실행된다
turns = [
    {"content": [{"type": "tool_use", "id": "w2", "name": "Write", "input": {"file_path": "x.py"}}]},
    {"content": [{"type": "text", "text": "저장했습니다."}]},
]
executed.clear()
write_out = run_agent(call_model, run_tool, "저장해 줘", allow_write=True, max_turns=3)
assert [name for name, _ in executed] == ["Write"], "allow_write=True 에서는 Write 를 실행해야 합니다"
assert write_out["denied"] == [], "허용된 Write 는 denied 에 들어가지 않습니다"

# 4) 도구 예외는 is_error 결과로 바뀌고 루프는 계속된다
turns = [
    {"content": [{"type": "tool_use", "id": "b1", "name": "Bash", "input": {"command": "pytest -q"}}]},
    {"content": [{"type": "text", "text": "실패를 확인했습니다."}]},
]


def boom(name, tool_input):
    raise RuntimeError("테스트 실패")


err_out = run_agent(call_model, boom, "테스트해 줘", max_turns=3)
assert err_out.get("turns") == 2, "도구 예외가 나도 다음 턴으로 이어져야 합니다"
assert err_out["messages"][2]["content"][0]["is_error"] is True, "도구 예외는 is_error 결과로 돌려주세요"

# 5) 턴 상한을 넘으면 RuntimeError
turns = [
    {"content": [{"type": "tool_use", "id": f"t{i}", "name": "Read", "input": {}}]} for i in range(2)
]
try:
    run_agent(call_model, run_tool, "계속해 줘", max_turns=2)
except RuntimeError:
    pass
else:
    raise AssertionError("max_turns 안에 끝나지 않으면 RuntimeError 여야 합니다")

print("✅ 모든 테스트 통과!")
