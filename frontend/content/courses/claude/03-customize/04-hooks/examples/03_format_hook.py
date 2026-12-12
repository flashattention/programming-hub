"""PostToolUse 포맷터 훅이 하는 일을 재현합니다.

임시 디렉터리에 지저분한 파이썬 파일을 만들고, 훅과 같은 명령으로 포맷한 뒤
전후 내용과 종료 코드를 보여 줍니다. 실패하면 exit 2 로 stderr 를 넘기는 이유도 확인합니다.
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

SOURCE = """def  total( items ):
    result=0
    for item in items:
        result += item['price_cents']
    return result
"""

with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "cart.py"
    path.write_text(SOURCE, encoding="utf-8")

    print("포맷 전")
    print("-" * 40)
    print(path.read_text(encoding="utf-8"))

    result = subprocess.run(
        [sys.executable, "-m", "ruff", "format", "--quiet", "--no-cache", str(path)],
        capture_output=True,
        text=True,
    )
    print(f"ruff 종료 코드: {result.returncode}")

    if result.returncode != 0:
        print("포맷터 실패 → 훅은 exit 2 로 stderr 를 Claude 에게 넘깁니다", file=sys.stderr)
        print(result.stderr.strip(), file=sys.stderr)
        raise SystemExit(2)

    formatted = path.read_text(encoding="utf-8")
    print("\n포맷 후")
    print("-" * 40)
    print(formatted)

    changed = formatted != SOURCE
    print(f"파일이 바뀌었나: {changed}")
    print("\n훅으로 옮길 때의 규칙:")
    print("- tool_input.file_path 로 바뀐 파일만 처리합니다.")
    print("- .py 가 아니면 아무것도 하지 않고 exit 0 으로 끝냅니다.")
    print("- 포맷터가 실패하면 exit 2 로 stderr 를 넘겨 Claude 가 고치게 합니다.")
