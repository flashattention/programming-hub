"""정답: 작업 목록에서 병렬 실행 계획 세우기."""

from __future__ import annotations

import re


def _norm(path: str) -> str:
    path = path.replace("\\", "/").strip()
    while path.startswith("./"):
        path = path[2:]
    return path.strip("/")


def _conflict(left: list[str], right: list[str]) -> bool:
    for a in map(_norm, left):
        for b in map(_norm, right):
            if a == b or a.startswith(b + "/") or b.startswith(a + "/"):
                return True
    return False


def plan_waves(tasks: list[dict]) -> list[list[str]]:
    by_id: dict[str, dict] = {}
    for task in tasks:
        task_id = task["id"]
        if task_id in by_id:
            raise ValueError(f"중복된 작업 ID: {task_id}")
        by_id[task_id] = task

    for task in tasks:
        for dep in task.get("deps", []):
            if dep not in by_id:
                raise ValueError(f"없는 의존: {dep}")

    waves: list[list[str]] = []
    wave_of: dict[str, int] = {}

    def visit(task_id: str, trail: tuple[str, ...]) -> int:
        if task_id in wave_of:
            return wave_of[task_id]
        if task_id in trail:
            raise ValueError("순환 의존: " + " → ".join(trail + (task_id,)))

        start = 0
        for dep in by_id[task_id].get("deps", []):
            start = max(start, visit(dep, trail + (task_id,)) + 1)

        index = start
        while True:
            if index == len(waves):
                waves.append([])
            same_wave = [by_id[other] for other in waves[index]]
            if not any(_conflict(by_id[task_id].get("files", []), other.get("files", [])) for other in same_wave):
                waves[index].append(task_id)
                wave_of[task_id] = index
                return index
            index += 1

    for task in tasks:
        visit(task["id"], ())
    return waves


def branch_name(task_id: str, prefix: str = "feat") -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", task_id.lower()).strip("-")
    slug = slug[:40].strip("-") or "task"
    prefix = re.sub(r"[^a-z0-9]+", "-", prefix.lower()).strip("-") or "feat"
    return f"{prefix}/{slug}"


def merge_order(waves: list[list[str]]) -> list[str]:
    return [task for wave in waves for task in wave]


# ---- 자가 채점 ---------------------------------------------------------------
def _expect_error(fn, label: str) -> None:
    try:
        fn()
    except ValueError:
        return
    raise AssertionError(f"{label} 에서 ValueError 가 나야 합니다")


simple = [
    {"id": "a", "deps": [], "files": ["a.py"]},
    {"id": "b", "deps": ["a"], "files": ["b.py"]},
    {"id": "c", "deps": ["a"], "files": ["c.py"]},
    {"id": "d", "deps": ["b", "c"], "files": ["d.py"]},
]
assert plan_waves(simple) == [["a"], ["b", "c"], ["d"]], (
    f"의존 관계만 있을 때 [[a], [b, c], [d]] 여야 합니다: {plan_waves(simple)}"
)

conflict = [
    {"id": "a", "deps": [], "files": ["src/x.py"]},
    {"id": "b", "deps": [], "files": ["src/x.py"]},
    {"id": "c", "deps": [], "files": ["src/y.py"]},
]
assert plan_waves(conflict) == [["a", "c"], ["b"]], (
    f"같은 파일을 쓰는 b 는 다음 웨이브로 밀려야 합니다: {plan_waves(conflict)}"
)

nested = [
    {"id": "a", "deps": [], "files": ["src/orders"]},
    {"id": "b", "deps": [], "files": ["src/orders/api.py"]},
]
assert plan_waves(nested) == [["a"], ["b"]], "상위 디렉터리와 하위 파일은 충돌입니다"

assert plan_waves([]) == [], "빈 목록은 빈 웨이브 목록이어야 합니다"

_expect_error(lambda: plan_waves([{"id": "a", "deps": [], "files": []}, {"id": "a", "deps": [], "files": []}]), "중복 ID")
_expect_error(lambda: plan_waves([{"id": "a", "deps": ["ghost"], "files": []}]), "없는 의존")
_expect_error(
    lambda: plan_waves(
        [
            {"id": "a", "deps": ["b"], "files": []},
            {"id": "b", "deps": ["a"], "files": []},
        ]
    ),
    "순환 의존",
)

assert branch_name("Feat: Refund API!") == "feat/feat-refund-api", branch_name("Feat: Refund API!")
assert branch_name("Retry___Bug", prefix="fix") == "fix/retry-bug", branch_name("Retry___Bug", "fix")
assert branch_name("!!!") == "feat/task", branch_name("!!!")
long_name = branch_name("A" * 100)
assert long_name.startswith("feat/") and len(long_name) <= 50, f"브랜치 이름이 너무 깁니다: {long_name}"
assert not long_name.endswith("-"), f"슬러그 끝에 하이픈이 남았습니다: {long_name}"

assert merge_order([["a"], ["b", "c"], ["d"]]) == ["a", "b", "c", "d"], merge_order([["a"], ["b", "c"], ["d"]])

print("✅ 모든 테스트 통과!")
