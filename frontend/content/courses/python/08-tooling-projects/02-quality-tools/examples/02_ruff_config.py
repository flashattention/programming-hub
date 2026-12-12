"""예제 2: pyproject.toml의 ruff 설정을 읽고 파일별 예외를 판정합니다."""

from __future__ import annotations

import fnmatch
import tomllib

CONFIG = """
[tool.ruff]
line-length = 100
target-version = "py312"

[tool.ruff.lint]
select = ["E", "F", "I", "B"]
extend-select = ["RUF"]
ignore = ["E501"]

[tool.ruff.lint.per-file-ignores]
"tests/*" = ["S101", "B011"]
"**/migrations/*" = ["E501", "F401"]
"""


def load_ruff(text: str) -> dict:
    data = tomllib.loads(text)
    ruff = data["tool"]["ruff"]
    lint = ruff.get("lint", {})
    return {
        "line_length": ruff.get("line-length", 88),
        "target_version": ruff.get("target-version", "py39"),
        "select": lint.get("select", []),
        "extend_select": lint.get("extend-select", []),
        "ignore": lint.get("ignore", []),
        "per_file_ignores": lint.get("per-file-ignores", {}),
    }


def ignored_codes(code: str, path: str, config: dict) -> list[str]:
    if code in config["ignore"]:
        return ["전역 ignore"]
    reasons = []
    for pattern, codes in config["per_file_ignores"].items():
        if fnmatch.fnmatch(path, pattern) and code in codes:
            reasons.append(pattern)
    return reasons


config = load_ruff(CONFIG)
print("줄 길이:", config["line_length"], "대상:", config["target_version"])
print("선택:", config["select"], "확장:", config["extend_select"])
print("전역 무시:", config["ignore"])

for code, path in [
    ("E501", "src/order_tools/pipeline.py"),
    ("S101", "tests/test_pipeline.py"),
    ("F401", "src/order_tools/migrations/0001_init.py"),
    ("B006", "src/order_tools/pipeline.py"),
]:
    reasons = ignored_codes(code, path, config)
    verdict = "무시" if reasons else "검사"
    print(f"{code:5} {path:48} -> {verdict} {reasons}")
