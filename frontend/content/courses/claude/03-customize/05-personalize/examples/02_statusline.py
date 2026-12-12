"""statusLine 스크립트가 받는 JSON 과 출력 형식을 재현합니다.

임시 git 저장소를 만들어 브랜치를 확인하고, 필드가 빠진 JSON 에서도
한 줄이 깨지지 않는 fallback 을 보여 줍니다.
"""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path


def git(*args: str, cwd: str) -> str:
    try:
        result = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, timeout=2)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return result.stdout.strip() if result.returncode == 0 else ""


def statusline(data: dict) -> str:
    model = (data.get("model") or {}).get("display_name") or "Claude"
    cwd = (data.get("workspace") or {}).get("current_dir") or "."
    name = Path(cwd).name or "repo"
    branch = git("branch", "--show-current", cwd=cwd) or "-"
    used = round(float((data.get("context_window") or {}).get("used_percentage") or 0))
    cost = float((data.get("cost") or {}).get("total_cost_usd") or 0)
    return f"{model} · {name} · {branch} · ctx {used}% · ${cost:.2f}"


with tempfile.TemporaryDirectory() as tmp:
    repo = Path(tmp) / "orders-api"
    repo.mkdir()
    git("init", "-q", cwd=str(repo))
    git("checkout", "-q", "-b", "feat/status", cwd=str(repo))

    full = {
        "model": {"display_name": "Claude Sonnet 4.5"},
        "workspace": {"current_dir": str(repo), "project_dir": str(repo)},
        "context_window": {"used_percentage": 41.6},
        "cost": {"total_cost_usd": 0.1234},
        "output_style": {"name": "concise"},
        "version": "2.1.346",
    }
    print("전체 필드:", statusline(full))

    sparse = {"workspace": {"current_dir": str(Path(tmp) / "empty")}}
    (Path(tmp) / "empty").mkdir()
    print("필드 누락:", statusline(sparse))

    print("빈 객체  :", statusline({}))

print("\n설계 메모:")
print("- 각 필드는 .get() 으로 읽고 기본값을 둡니다.")
print("- git 호출에는 timeout 을 둡니다. 느린 저장소에서 상태줄이 멈추지 않게 합니다.")
print("- 출력은 한 줄입니다. 둘째 줄부터는 화면에 그려지지 않습니다.")
