"""check.py(자동 채점 스크립트)용 도우미.

러너는 과제 엔트리를 먼저 실행한 뒤(실행 가능한 파일일 때) 같은 작업 디렉터리에서 `python check.py` 를 돌린다.
check.py 가 종료 코드 0 으로 끝나면 통과다. 실패는 AssertionError 나 `fail()` 로 알린다.

    from hublab.check import stdout, sql_results, read, load_json, load_yaml, load_toml, run, ok, fail

    assert "42" in stdout(), "42 를 출력해야 합니다"
    cfg = load_json(".claude/settings.json")
    ok()   # "✅ 모든 테스트 통과!" 출력
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any, NoReturn

HUB = Path(".hub")


def stdout() -> str:
    """과제 엔트리가 표준 출력에 쓴 내용."""
    p = HUB / "stdout.txt"
    return p.read_text(encoding="utf-8") if p.exists() else ""


def sql_results() -> list[dict]:
    """.sql 과제의 문장별 결과: [{"sql": str, "columns": [..], "rows": [[..], ..]}, ...] (SELECT 류만)."""
    p = HUB / "sql_results.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []


def read(path: str) -> str:
    p = Path(path)
    if not p.exists():
        fail(f"{path} 파일이 없습니다")
    return p.read_text(encoding="utf-8")


def load_json(path: str) -> Any:
    try:
        return json.loads(read(path))
    except json.JSONDecodeError as e:
        fail(f"{path} 이(가) 올바른 JSON 이 아닙니다: {e}")


def load_yaml(path: str) -> Any:
    import yaml

    try:
        return yaml.safe_load(read(path))
    except yaml.YAMLError as e:
        fail(f"{path} 이(가) 올바른 YAML 이 아닙니다: {e}")


def load_toml(path: str) -> Any:
    import tomllib

    try:
        return tomllib.loads(read(path))
    except tomllib.TOMLDecodeError as e:
        fail(f"{path} 이(가) 올바른 TOML 이 아닙니다: {e}")


def frontmatter(path: str) -> tuple[dict, str]:
    """`---` 로 감싼 YAML 프런트매터와 본문을 나눠 돌려준다 (SKILL.md, 서브에이전트 정의 등)."""
    import yaml

    text = read(path)
    if not text.startswith("---"):
        fail(f"{path} 은(는) '---' 프런트매터로 시작해야 합니다")
    parts = text.split("---", 2)
    if len(parts) < 3:
        fail(f"{path} 의 프런트매터가 닫히지 않았습니다")
    try:
        meta = yaml.safe_load(parts[1]) or {}
    except yaml.YAMLError as e:
        fail(f"{path} 프런트매터가 올바른 YAML 이 아닙니다: {e}")
    return meta, parts[2].lstrip("\n")


def run(cmd: list[str] | str, *, input: str | None = None, timeout: int = 20, env: dict | None = None) -> subprocess.CompletedProcess:
    """명령을 실행하고 결과(returncode, stdout, stderr)를 돌려준다. 훅 스크립트에 JSON 을 넣어 볼 때 쓴다."""
    import os

    return subprocess.run(cmd, shell=isinstance(cmd, str), input=input, capture_output=True, text=True, timeout=timeout, env={**os.environ, **(env or {})})


def fail(message: str) -> NoReturn:
    print(f"❌ {message}", file=sys.stderr)
    sys.exit(1)


def ok(message: str = "모든 테스트 통과!") -> None:
    print(f"✅ {message}")
