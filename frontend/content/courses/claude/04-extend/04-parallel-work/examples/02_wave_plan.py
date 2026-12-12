"""작업 의존 관계와 파일 충돌로 병렬 웨이브를 계산합니다.

같은 웨이브의 작업은 서로 의존하지 않고, 파일 경로도 겹치지 않습니다.
경로가 같거나 한쪽이 다른 쪽의 상위 디렉터리면 충돌로 봅니다.
"""

from __future__ import annotations

TASKS = [
    {"id": "schema", "deps": [], "files": ["db/migrations/0003_refund.sql"]},
    {"id": "repository", "deps": ["schema"], "files": ["src/orders/repository.py"]},
    {"id": "api", "deps": ["schema"], "files": ["src/orders/api.py"]},
    {"id": "docs", "deps": [], "files": ["docs/refund.md"]},
    {"id": "tests", "deps": ["repository", "api"], "files": ["tests/orders/test_refund.py"]},
]


def conflict(a: list[str], b: list[str]) -> bool:
    def norm(path: str) -> str:
        return path.strip("/")

    for left in map(norm, a):
        for right in map(norm, b):
            if left == right or left.startswith(right + "/") or right.startswith(left + "/"):
                return True
    return False


def plan(tasks: list[dict]) -> list[list[str]]:
    ids = {task["id"]: task for task in tasks}
    if len(ids) != len(tasks):
        raise ValueError("중복된 작업 ID")
    for task in tasks:
        for dep in task["deps"]:
            if dep not in ids:
                raise ValueError(f"없는 의존: {dep}")

    wave_of: dict[str, int] = {}
    waves: list[list[str]] = []

    def visit(task_id: str, trail: tuple[str, ...]) -> int:
        if task_id in wave_of:
            return wave_of[task_id]
        if task_id in trail:
            raise ValueError("순환 의존: " + " → ".join(trail + (task_id,)))
        task = ids[task_id]
        start = max((visit(dep, trail + (task_id,)) + 1 for dep in task["deps"]), default=0)
        index = start
        while True:
            if index == len(waves):
                waves.append([])
            same_wave = [ids[other] for other in waves[index]]
            if not any(conflict(task["files"], other["files"]) for other in same_wave):
                waves[index].append(task_id)
                wave_of[task_id] = index
                return index
            index += 1

    for task in tasks:
        visit(task["id"], ())
    return waves


waves = plan(TASKS)
print("웨이브")
for i, wave in enumerate(waves, 1):
    print(f"  {i}: {', '.join(wave)}")

print("\n병합 순서:", " → ".join(task for wave in waves for task in wave))
print("\n같은 웨이브의 파일이 겹치지 않는지 확인:")
for i, wave in enumerate(waves, 1):
    files = [f for task_id in wave for f in next(t for t in TASKS if t["id"] == task_id)["files"]]
    print(f"  wave {i}: {files}")
