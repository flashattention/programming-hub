"""예제 1: 런북이 실제로 쓸 수 있는 상태인지 검사합니다.

- 필수 섹션이 있는지
- 채워지지 않은 자리표시자(<...>, TODO, TBD)가 있는지
- 내용이 비어 있는 섹션이 있는지

실행: python examples/01_runbook_lint.py
"""

from __future__ import annotations

import re
from pathlib import Path

RUNBOOK = Path("data/runbook.md")
REQUIRED = [
    "트리거",
    "영향 범위",
    "진단",
    "완화",
    "롤백",
    "에스컬레이션",
    "검증",
    "고객 커뮤니케이션",
]
PLACEHOLDER = re.compile(r"<[^<>\n]{2,}>|\b(TODO|TBD|FIXME)\b")


def sections(text: str) -> dict[str, tuple[int, str]]:
    """## 제목 -> (줄 번호, 본문) 으로 바꿉니다."""
    result: dict[str, tuple[int, str]] = {}
    current = None
    start = 0
    body: list[str] = []
    for number, line in enumerate(text.splitlines(), 1):
        if line.startswith("## "):
            if current is not None:
                result[current] = (start, "\n".join(body).strip())
            current = line[3:].strip()
            start = number
            body = []
        elif current is not None:
            body.append(line)
    if current is not None:
        result[current] = (start, "\n".join(body).strip())
    return result


def lint(text: str) -> list[tuple[int, str]]:
    issues: list[tuple[int, str]] = []
    found = sections(text)

    for name in REQUIRED:
        if name not in found:
            issues.append((0, f"필수 섹션 누락: '{name}'"))
        elif not found[name][1]:
            issues.append((found[name][0], f"섹션 '{name}' 의 내용이 비어 있습니다"))

    for number, line in enumerate(text.splitlines(), 1):
        for match in PLACEHOLDER.finditer(line):
            issues.append((number, f"자리표시자 '{match.group(0)}' 를 실제 값으로 바꿉니다"))
    return issues


text = RUNBOOK.read_text(encoding="utf-8")
issues = lint(text)

print(f"런북: {RUNBOOK} (예제용으로 일부 자리표시자를 남긴 파일)")
print(f"섹션 {len(sections(text))}개, 필수 섹션 {len(REQUIRED)}개")
print("\n=== 발견된 문제 ===")
if not issues:
    print("- 없음")
for line, message in issues:
    where = f"{line}행" if line else "문서"
    print(f"- {where}: {message}")

print("\n=== 통과 조건 ===")
print("- 필수 섹션이 모두 있고 비어 있지 않다.")
print("- TODO·TBD·<...> 같은 자리표시자가 없다.")
print("- 롤백 섹션에는 실제 명령과 이전 버전을 찾는 방법이 있다.")
print("\n런북은 작성 시점이 아니라 장애 시점에 읽힙니다. 자리표시자는 장애를 키웁니다.")
