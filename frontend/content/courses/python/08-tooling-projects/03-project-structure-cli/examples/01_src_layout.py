"""예제 1: src 레이아웃과 플랫 레이아웃의 import 차이를 확인합니다."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

root = Path(tempfile.mkdtemp(prefix="layout-"))

flat = root / "flat"
flat_pkg = flat / "order_tools"
flat_pkg.mkdir(parents=True)
(flat_pkg / "__init__.py").write_text('__version__ = "0.1.0"\n', encoding="utf-8")

src_project = root / "srcproj"
src_pkg = src_project / "src" / "order_tools"
src_pkg.mkdir(parents=True)
(src_pkg / "__init__.py").write_text('__version__ = "0.1.0"\n', encoding="utf-8")
(src_project / "pyproject.toml").write_text(
    textwrap.dedent(
        """
        [project]
        name = "order-tools"
        version = "0.1.0"

        [project.scripts]
        order-tools = "order_tools.cli:main"
        """
    ),
    encoding="utf-8",
)


def try_import(cwd: Path) -> tuple[int, str]:
    result = subprocess.run(
        [sys.executable, "-c", "import order_tools; print(order_tools.__file__)"],
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=10,
    )
    return result.returncode, (result.stdout or result.stderr).strip().splitlines()[-1]


print("플랫 레이아웃에서 프로젝트 루트로 실행:")
code, message = try_import(flat)
print(f"  exit={code} {message}")

print("src 레이아웃에서 프로젝트 루트로 실행:")
code, message = try_import(src_project)
print(f"  exit={code} {message}")

print("\nsrc 레이아웃의 pyproject.toml:")
print((src_project / "pyproject.toml").read_text(encoding="utf-8").strip())

print("\n해석:")
print("  플랫 레이아웃은 현재 디렉터리의 패키지가 바로 import됩니다.")
print("  src 레이아웃은 설치하거나 src를 경로에 추가하기 전까지 import되지 않습니다.")
print("  그래서 패키징 누락을 개발 단계에서 발견할 수 있습니다.")
