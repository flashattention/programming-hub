"""정답: 패키징 메타데이터를 읽고 의존성을 해석합니다."""

from __future__ import annotations

import tomllib

from packaging.specifiers import SpecifierSet
from packaging.utils import canonicalize_name
from packaging.version import Version


def parse_project(text: str) -> dict:
    data = tomllib.loads(text)
    project = data.get("project", {})
    return {
        "name": canonicalize_name(project.get("name", "")),
        "version": project.get("version", ""),
        "requires_python": project.get("requires-python", ""),
        "dependencies": list(project.get("dependencies", [])),
        "scripts": dict(project.get("scripts", {})),
    }


def parse_inline_metadata(source: str) -> dict:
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


def supports_python(requires_python: str, version: str) -> bool:
    return Version(version) in SpecifierSet(requires_python)


def pick_version(name: str, constraints: list[str], index: dict[str, list[str]]) -> str:
    allowed = SpecifierSet(",".join(constraints))
    for candidate in sorted((Version(v) for v in index[name]), reverse=True):
        if candidate in allowed:
            return str(candidate)
    raise ValueError(f"{name}: {allowed} 를 만족하는 버전이 없습니다")


# ---- 자가 채점 (exercise.py와 solution.py가 동일해야 합니다)
if __name__ == "__main__":
    PYPROJECT = """
[project]
name = "Order_Tools"
version = "0.3.1"
requires-python = ">=3.12,<3.15"
dependencies = ["pydantic>=2.8,<3", "openpyxl>=3.1; sys_platform == 'win32'"]

[project.optional-dependencies]
dev = ["pytest>=8"]

[project.scripts]
order-tools = "order_tools.cli:main"
"""

    SCRIPT = """# /// script
# requires-python = ">=3.12"
# dependencies = ["httpx>=0.27"]
# ///

print("hello")
"""

    INDEX = {"pydantic": ["2.7.4", "2.8.2", "2.9.1", "3.0.0"]}

    try:
        project = parse_project(PYPROJECT)
        assert project["name"] == "order-tools", "배포 이름은 canonicalize_name으로 정규화해야 합니다"
        assert project["version"] == "0.3.1", "version을 [project]에서 읽어야 합니다"
        assert project["requires_python"] == ">=3.12,<3.15", "requires-python을 그대로 반환해야 합니다"
        assert project["dependencies"][0] == "pydantic>=2.8,<3", "dependencies 문자열을 보존해야 합니다"
        assert project["scripts"] == {"order-tools": "order_tools.cli:main"}, "scripts 표를 dict로 반환해야 합니다"
        assert parse_project('[project]\nname="x"\nversion="1.0"')["scripts"] == {}, "scripts가 없으면 빈 dict여야 합니다"

        meta = parse_inline_metadata(SCRIPT)
        assert meta["requires-python"] == ">=3.12", "PEP 723 requires-python을 읽어야 합니다"
        assert meta["dependencies"] == ["httpx>=0.27"], "PEP 723 dependencies를 읽어야 합니다"
        try:
            parse_inline_metadata("print('no metadata')")
        except ValueError:
            pass
        else:
            raise AssertionError("블록이 없으면 ValueError여야 합니다")

        assert supports_python(">=3.12,<3.15", "3.14.8") is True, "3.14.8은 범위 안입니다"
        assert supports_python(">=3.12", "3.11.9") is False, "3.11.9는 범위 밖입니다"
        assert supports_python("~=3.12.0", "3.12.7") is True, "~=3.12.0은 3.12.x를 허용합니다"
        assert supports_python("~=3.12.0", "3.13.0") is False, "~=3.12.0은 3.13을 허용하지 않습니다"

        assert pick_version("pydantic", [">=2.8,<3"], INDEX) == "2.9.1", "범위 안의 가장 높은 버전이어야 합니다"
        assert pick_version("pydantic", [">=2.8", "<2.9"], INDEX) == "2.8.2", "여러 제약을 모두 적용해야 합니다"
        try:
            pick_version("pydantic", [">=4"], INDEX)
        except ValueError:
            pass
        else:
            raise AssertionError("후보가 없으면 ValueError여야 합니다")

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
