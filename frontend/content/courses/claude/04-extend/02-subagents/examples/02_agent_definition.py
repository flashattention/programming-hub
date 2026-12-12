"""서브에이전트 정의 파일을 파싱해 필수 필드와 도구 제한을 검사합니다.

실제 Claude Code 의 검증기를 그대로 옮긴 것은 아니고, 이 강의의 기준을 작은 린터로 표현한 것입니다.
"""

from __future__ import annotations

import yaml

KNOWN = {
    "name",
    "description",
    "tools",
    "model",
    "color",
    "permissionMode",
    "maxTurns",
    "skills",
    "mcpServers",
    "hooks",
    "isolation",
}

GOOD = """---
name: code-reviewer
description: 변경된 코드를 읽기 전용으로 리뷰한다. PR 전 리뷰나 코드 검토를 요청할 때 사용.
tools: Read, Grep, Glob
model: sonnet
---

코드를 수정하지 않습니다. 발견 사항은 파일:줄, 심각도, 근거, 제안으로 보고합니다.
"""

BAD = """---
name: reviewer
description: 도우미
tools: Read, Edit, Write, Bash
model: opus
unknown_field: true
---

열심히 리뷰합니다.
"""


def parse(text: str) -> tuple[dict, str]:
    if not text.startswith("---"):
        raise ValueError("프런트매터가 없습니다")
    _, front, body = text.split("---", 2)
    return yaml.safe_load(front) or {}, body.strip()


def tools_of(meta: dict) -> set[str]:
    value = meta.get("tools")
    if value is None:
        return set()          # 생략 = 모든 도구 상속
    if isinstance(value, str):
        return {part.strip() for part in value.split(",") if part.strip()}
    return set(value)


def lint(text: str, expected_name: str) -> list[str]:
    problems: list[str] = []
    try:
        meta, body = parse(text)
    except ValueError as e:
        return [str(e)]

    if meta.get("name") != expected_name:
        problems.append(f"name 은 {expected_name} 이어야 합니다")
    desc = meta.get("description")
    if not isinstance(desc, str) or len(desc) < 40:
        problems.append("description 이 40자 미만입니다. 무엇을 언제 하는지 쓰세요")
    unknown = set(meta) - KNOWN
    if unknown:
        problems.append(f"알 수 없는 필드: {sorted(unknown)}")
    if not body:
        problems.append("시스템 프롬프트 본문이 비어 있습니다")

    tools = tools_of(meta)
    if "tools" not in meta:
        problems.append("tools 를 생략하면 모든 도구를 상속합니다. 읽기 전용이 아닙니다")
    if tools & {"Edit", "Write", "MultiEdit", "Bash"}:
        problems.append(f"읽기 전용 리뷰어에 쓰기 도구가 있습니다: {sorted(tools & {'Edit', 'Write', 'MultiEdit', 'Bash'})}")
    if "Read" not in tools:
        problems.append("Read 도구가 없습니다")
    return problems


for label, text, name in (("좋은 예", GOOD, "code-reviewer"), ("나쁜 예", BAD, "code-reviewer")):
    print(f"== {label} ==")
    problems = lint(text, name)
    if problems:
        for problem in problems:
            print("  ❌", problem)
    else:
        print("  ✅ 통과")
    print()
