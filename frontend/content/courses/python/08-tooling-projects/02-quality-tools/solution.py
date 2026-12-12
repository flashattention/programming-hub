"""정답: 작은 AST 린터와 ruff 설정 판정기."""

from __future__ import annotations

import ast
import fnmatch
import tomllib


def unused_imports(source: str) -> list[str]:
    tree = ast.parse(source)
    imported: list[tuple[str, int]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imported.append((alias.asname or alias.name.split(".")[0], node.lineno))
        elif isinstance(node, ast.ImportFrom):
            if node.module == "__future__":
                continue
            for alias in node.names:
                if alias.name != "*":
                    imported.append((alias.asname or alias.name, node.lineno))
    used = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
    return [f"F401 line {line}: unused import {name}" for name, line in imported if name not in used]


def mutable_defaults(source: str) -> list[str]:
    tree = ast.parse(source)
    found: list[str] = []
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        positional = node.args.posonlyargs + node.args.args
        pairs = list(zip(positional[len(positional) - len(node.args.defaults):], node.args.defaults))
        pairs += [(arg, default) for arg, default in zip(node.args.kwonlyargs, node.args.kw_defaults) if default is not None]
        for arg, default in pairs:
            if isinstance(default, (ast.List, ast.Dict, ast.Set)):
                found.append(f"B006 line {default.lineno}: mutable default {node.name}.{arg.arg}")
    return found


def bare_except(source: str) -> list[str]:
    tree = ast.parse(source)
    return [f"E722 line {node.lineno}: bare except" for node in ast.walk(tree) if isinstance(node, ast.ExceptHandler) and node.type is None]


def lint_source(source: str) -> list[str]:
    return sorted(unused_imports(source) + mutable_defaults(source) + bare_except(source))


def load_ruff(text: str) -> dict:
    data = tomllib.loads(text)
    ruff = data.get("tool", {}).get("ruff", {})
    lint = ruff.get("lint", {})
    return {
        "line_length": ruff.get("line-length", 88),
        "target_version": ruff.get("target-version", "py39"),
        "select": lint.get("select", []),
        "extend_select": lint.get("extend-select", []),
        "ignore": lint.get("ignore", []),
        "per_file_ignores": lint.get("per-file-ignores", {}),
    }


def ignored_by(code: str, path: str, config: dict) -> list[str]:
    reasons: list[str] = []
    if code in config.get("ignore", []):
        reasons.append("전역 ignore")
    for pattern, codes in config.get("per_file_ignores", {}).items():
        if fnmatch.fnmatch(path, pattern) and code in codes:
            reasons.append(pattern)
    return reasons


# ---- 자가 채점 (exercise.py와 solution.py가 동일해야 합니다)
if __name__ == "__main__":
    SOURCE = '''\
from __future__ import annotations

import os
import sys as system
import json
from pathlib import Path

print(Path("x"), json.dumps({}))
'''

    DEFAULTS = '''\
def f(items=[]):
    return items


def g(*, cache={}):
    return cache


def h(limit=10, tags={1}):
    return limit, tags
'''

    EXCEPT = '''\
def load():
    try:
        return 1
    except:
        return 0
'''

    CONFIG = """
[tool.ruff]
line-length = 100
target-version = "py312"

[tool.ruff.lint]
select = ["E", "F"]
extend-select = ["RUF"]
ignore = ["E501"]

[tool.ruff.lint.per-file-ignores]
"tests/*" = ["S101"]
"""

    try:
        unused = unused_imports(SOURCE)
        assert unused == [
            "F401 line 3: unused import os",
            "F401 line 4: unused import system",
        ], "미사용 import를 수집 순서대로 반환해야 합니다"

        mutables = mutable_defaults(DEFAULTS)
        assert mutables == [
            "B006 line 1: mutable default f.items",
            "B006 line 5: mutable default g.cache",
            "B006 line 9: mutable default h.tags",
        ], "list·dict·set 기본값을 모두 찾아야 합니다"

        bare = bare_except(EXCEPT)
        assert len(bare) == 1 and bare[0].startswith("E722 line 4:"), "bare except의 줄 번호를 확인하세요"
        assert any(item.startswith("E722") for item in lint_source(EXCEPT)), "lint_source가 bare except를 포함해야 합니다"
        assert lint_source(SOURCE) == sorted(lint_source(SOURCE)), "lint_source 결과는 정렬되어야 합니다"

        config = load_ruff(CONFIG)
        assert config["line_length"] == 100, "line-length를 읽어야 합니다"
        assert config["target_version"] == "py312", "target-version을 읽어야 합니다"
        assert config["select"] == ["E", "F"], "select를 읽어야 합니다"
        assert config["extend_select"] == ["RUF"], "extend-select를 읽어야 합니다"
        assert config["ignore"] == ["E501"], "ignore를 읽어야 합니다"
        assert load_ruff("[tool.ruff]\n")["line_length"] == 88, "기본 line-length는 88입니다"

        assert ignored_by("E501", "src/app.py", config) == ["전역 ignore"], "전역 ignore를 적용해야 합니다"
        assert ignored_by("S101", "tests/test_app.py", config) == ["tests/*"], "per-file 패턴을 적용해야 합니다"
        assert ignored_by("F401", "src/app.py", config) == [], "해당 없는 규칙은 빈 리스트여야 합니다"

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
