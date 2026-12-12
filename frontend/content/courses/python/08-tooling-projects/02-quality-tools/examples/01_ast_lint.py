"""예제 1: AST로 미사용 import·가변 기본값·bare except를 찾습니다.

ruff의 모든 규칙을 흉내 내는 것이 아니라, 린트 규칙이 어떤 정보를 보는지
확인하는 최소 구현입니다.
"""

from __future__ import annotations

import ast

SAMPLE = '''\
import os
import sys
import json
from pathlib import Path


def load(path, cache={}):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except:
        return cache


def save(path, items=[]):
    items.append(path)
    return items


print(os.getcwd())
'''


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


violations = unused_imports(SAMPLE) + mutable_defaults(SAMPLE) + bare_except(SAMPLE)
print("검사 대상 줄 수:", len(SAMPLE.splitlines()))
for item in sorted(violations, key=lambda text: (text.split()[1], text)):
    print(" ", item)
print("총 위반:", len(violations))
