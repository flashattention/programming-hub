"""예제 2: PEP 723 인라인 스크립트 메타데이터를 읽고 파이썬 버전을 검사합니다."""

from __future__ import annotations

import platform
import tomllib

from packaging.specifiers import SpecifierSet
from packaging.version import Version

SCRIPT = '''# /// script
# requires-python = ">=3.12"
# dependencies = [
#   "httpx>=0.27",
#   "rich>=13",
# ]
# ///

import httpx

print(httpx.get("https://example.com").status_code)
'''


def parse_inline_metadata(source: str) -> dict:
    """`# /// script` 블록 안의 TOML을 딕셔너리로 돌려줍니다."""
    inside = False
    lines: list[str] = []
    for line in source.splitlines():
        stripped = line.strip()
        if stripped == "# /// script":
            inside = True
            continue
        if inside and stripped == "# ///":
            break
        if inside:
            if stripped.startswith("# "):
                lines.append(stripped[2:])
            elif stripped == "#":
                lines.append("")
    if not inside:
        raise ValueError("PEP 723 블록이 없습니다")
    return tomllib.loads("\n".join(lines))


meta = parse_inline_metadata(SCRIPT)
current = Version(platform.python_version())
requires = SpecifierSet(meta["requires-python"])

print("메타데이터:", meta)
print("현재 파이썬:", current)
print("요구 범위:", requires)
print("현재 버전이 범위를 만족:", current in requires)

for dep in meta["dependencies"]:
    print("필요 패키지:", dep)
