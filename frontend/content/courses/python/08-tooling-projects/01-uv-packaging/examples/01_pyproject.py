"""예제 1: pyproject.toml을 읽고 프로젝트 메타데이터를 해석합니다."""

from __future__ import annotations

import tomllib
from importlib import metadata

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

PYPROJECT = """
[build-system]
requires = ["hatchling>=1.27"]
build-backend = "hatchling.build"

[project]
name = "Order_Tools"
version = "0.3.1"
requires-python = ">=3.12"
dependencies = [
  "pydantic>=2.8,<3",
  "polars~=1.20",
  "openpyxl>=3.1; sys_platform == 'win32'",
  "uvicorn[standard]>=0.30",
]

[project.optional-dependencies]
dev = ["pytest>=8", "ruff>=0.6"]
excel = ["openpyxl>=3.1"]

[project.scripts]
order-tools = "order_tools.cli:main"
"""

data = tomllib.loads(PYPROJECT)
project = data["project"]
print("build backend:", data["build-system"]["build-backend"])
print("name:", project["name"], "->", canonicalize_name(project["name"]))
print("version:", project["version"])
print("requires-python:", project["requires-python"])

print("\n직접 의존성:")
for raw in project["dependencies"]:
    req = Requirement(raw)
    marker = f" marker={req.marker}" if req.marker else ""
    extras = f" extras={sorted(req.extras)}" if req.extras else ""
    print(f"  {req.name:10} {req.specifier!s:12}{extras}{marker}")

print("\n선택 의존성:")
for group, items in project["optional-dependencies"].items():
    print(f"  {group}: {', '.join(items)}")

print("\n콘솔 스크립트:")
for name, target in project["scripts"].items():
    module, _, func = target.partition(":")
    print(f"  {name} -> {module}.{func}")

print("\n설치된 패키지 확인:")
for dist in ("pydantic", "polars"):
    try:
        print(f"  {dist}=={metadata.version(dist)}")
    except metadata.PackageNotFoundError:
        print(f"  {dist}: 설치되지 않음")
