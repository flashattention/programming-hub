"""에이전트 루프를 아주 작게 흉내 냅니다.

실제 Claude Code 에서는 모델이 다음 행동을 고르지만, 여기서는 정해진 '대본'이 모델 역할을 합니다.
눈여겨볼 점: 도구 결과가 다시 입력으로 돌아가고, 검증이 실패하면 루프가 한 바퀴 더 돕니다.
"""

# 가짜 프로젝트: 배송비 계산에 버그가 있다 (무료 배송 기준이 '이상'이 아니라 '초과'로 구현됨)
files = {
    "shipping.py": "def fee(total):\n    return 0 if total > 50000 else 3000\n",
}


def tool_read(path: str) -> str:
    return files[path]


def tool_edit(path: str, old: str, new: str) -> str:
    assert old in files[path], "바꿀 문자열을 찾지 못했습니다"
    files[path] = files[path].replace(old, new)
    return f"{path} 수정 완료"


def tool_bash(command: str) -> str:
    """`pytest` 만 흉내 낸다: 5만 원 정확히 주문했을 때 배송비가 0 이어야 통과."""
    scope: dict = {}
    exec(files["shipping.py"], scope)
    ok = scope["fee"](50000) == 0
    return "1 passed" if ok else "FAILED test_free_shipping_at_threshold: assert 3000 == 0"


TOOLS = {"Read": tool_read, "Edit": tool_edit, "Bash": tool_bash}

# 모델이 낼 법한 행동 순서. (단계, 도구, 인자)
script = [
    ("검증", "Bash", {"command": "pytest"}),  # 먼저 무엇이 실패하는지 본다
    ("맥락 수집", "Read", {"path": "shipping.py"}),
    ("행동", "Edit", {"path": "shipping.py", "old": "total > 50000", "new": "total >= 50000"}),
    ("검증", "Bash", {"command": "pytest"}),  # 고친 뒤 다시 확인
]

print("프롬프트: 5만 원 주문에 배송비가 붙는 버그를 고쳐 줘\n")
for turn, (phase, tool, args) in enumerate(script, 1):
    result = TOOLS[tool](**args)
    shown = result.strip().replace("\n", " ⏎ ")
    print(f"{turn}. [{phase}] {tool}({', '.join(f'{k}={v!r}' for k, v in args.items())})")
    print(f"   → {shown}")

assert tool_bash("pytest") == "1 passed"
print("\n루프 종료: 검증이 통과했으므로 Claude 는 결과를 요약하고 멈춥니다.")
