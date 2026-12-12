"""예제 3: pre-commit 설정을 검증하고 훅 명령을 구성합니다.

실제로 훅을 설치·실행하지 않고, 설정의 위험한 부분(고정되지 않은 rev,
빈 hooks, 중복 id)을 찾아냅니다.
"""

from __future__ import annotations

import re

import yaml

CONFIG = """
repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.9.0
    hooks:
      - id: ruff
        args: [--fix]
      - id: ruff-format
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: main
    hooks:
      - id: check-yaml
      - id: end-of-file-fixer
  - repo: local
    hooks:
      - id: pytest-fast
        name: 빠른 테스트
        entry: python -m pytest -q tests/unit
        language: system
        pass_filenames: false
"""

PINNED = re.compile(r"^(v?\d+\.\d+\.\d+|[0-9a-f]{40})$")


def validate(data: dict) -> list[str]:
    problems: list[str] = []
    seen: set[str] = set()
    for index, repo in enumerate(data.get("repos", []), start=1):
        name = repo.get("repo", f"#{index}")
        rev = repo.get("rev")
        if name != "local" and (not rev or not PINNED.match(str(rev))):
            problems.append(f"{name}: rev가 고정되지 않았습니다 ({rev!r})")
        hooks = repo.get("hooks") or []
        if not hooks:
            problems.append(f"{name}: hooks가 비어 있습니다")
        for hook in hooks:
            hook_id = hook.get("id")
            if hook_id in seen:
                problems.append(f"{name}: 중복 hook id {hook_id}")
            seen.add(hook_id)
    return problems


def commands(data: dict, stage: str = "pre-commit") -> list[list[str]]:
    result: list[list[str]] = []
    for repo in data.get("repos", []):
        for hook in repo.get("hooks", []):
            stages = hook.get("stages", ["pre-commit"])
            if stage not in stages:
                continue
            if repo.get("repo") == "local":
                command = str(hook.get("entry", "")).split()
            else:
                command = [str(hook["id"]), *[str(arg) for arg in hook.get("args", [])]]
            result.append(command)
    return result


data = yaml.safe_load(CONFIG)
problems = validate(data)
print("검증 문제:", len(problems))
for problem in problems:
    print(" -", problem)

print("\npre-commit 단계 명령:")
for command in commands(data, "pre-commit"):
    print("  $", " ".join(command))

print("\npre-push 단계 명령:")
for command in commands(data, "pre-push"):
    print("  $", " ".join(command))
