"""과제: 작은 AST 린터와 ruff 설정 판정기를 완성하세요.

구현할 함수
1) unused_imports(source) -> list[str]
   - `import x`, `import x as y`, `from m import n as k`를 수집
   - 실제로 사용된 이름은 ast.Name으로 판정
   - `from __future__ import ...`와 `*`는 제외
   - 반환 형식: ["F401 line 3: unused import os", ...] (수집 순서)
2) mutable_defaults(source) -> list[str]
   - 함수 인자의 기본값이 list/dict/set 리터럴이면 위반
   - 위치 인자와 키워드 전용 인자를 모두 검사
   - 반환 형식: ["B006 line 5: mutable default f.items", ...]
3) bare_except(source) -> list[str]
   - `except:` (타입 없는 except)를 찾아 ["E722 line 9: bare except", ...]
4) lint_source(source) -> list[str]
   - 위 세 결과를 합쳐 사전순으로 정렬해 반환
5) load_ruff(text) -> dict
   - [tool.ruff]의 line-length, target-version
   - [tool.ruff.lint]의 select, extend-select, ignore, per-file-ignores
   - 없는 값은 각각 88, "py39", [], [], [], {}
6) ignored_by(code, path, config) -> list[str]
   - 전역 ignore에 있으면 ["전역 ignore"]
   - fnmatch로 맞는 per-file-ignores 패턴을 모두 반환
   - 해당 없으면 []

실행: python exercise.py
정답: solution.py
"""

from __future__ import annotations

import ast
import fnmatch
import tomllib


def unused_imports(source: str) -> list[str]:
    # TODO: ast.walk로 Import/ImportFrom과 Name을 수집하세요.
    return []


def mutable_defaults(source: str) -> list[str]:
    # TODO: FunctionDef/AsyncFunctionDef의 기본값을 검사하세요.
    return []


def bare_except(source: str) -> list[str]:
    # TODO: ExceptHandler.type이 None인 경우를 찾으세요.
    return []


def lint_source(source: str) -> list[str]:
    # TODO: 세 검사 결과를 합쳐 정렬하세요.
    return []


def load_ruff(text: str) -> dict:
    # TODO: tomllib으로 설정을 읽고 기본값을 채우세요.
    return {}


def ignored_by(code: str, path: str, config: dict) -> list[str]:
    # TODO: 전역 ignore와 per-file-ignores를 판정하세요.
    return []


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
