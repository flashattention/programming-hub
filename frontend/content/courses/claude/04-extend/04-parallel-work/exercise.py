"""과제: 작업 목록에서 병렬 실행 계획 세우기

여러 worktree 에서 일을 나누려면, 어떤 작업을 같은 웨이브에 둘 수 있는지 계산해야 합니다.
같은 웨이브의 작업은 서로 의존하지 않고, 건드리는 파일도 겹치지 않아야 합니다.

작업 형식:
    {"id": "schema", "deps": [], "files": ["db/migrations/0003.sql"]}

구현할 함수:
  1. plan_waves(tasks) -> list[list[str]]
     - 입력 순서를 존중하는 탐욕적 배치
     - 각 작업은 의존 작업이 모두 끝난 뒤의 가장 이른 웨이브에 들어간다
     - 같은 웨이브에 파일 충돌이 있으면 다음 웨이브로 미룬다
     - 중복 ID, 없는 의존, 순환 의존은 ValueError
  2. branch_name(task_id, prefix="feat") -> str
     - 소문자, 영숫자 외 문자는 하이픈, 연속 하이픈은 하나로
     - 앞뒤 하이픈 제거, 슬러그는 40자 이하, 비면 "task"
     - 결과는 "<prefix>/<slug>"
  3. merge_order(waves) -> list[str]
     - 웨이브 순서대로 작업 ID 를 평탄화

파일 충돌 규칙:
  - 경로가 같으면 충돌
  - 한쪽이 다른 쪽의 상위 디렉터리면 충돌 (src/orders vs src/orders/api.py)
  - 앞뒤 슬래시와 "./" 는 무시
"""

from __future__ import annotations

def _norm(path: str) -> str:
    path = path.replace("\\", "/").strip()
    while path.startswith("./"):
        path = path[2:]
    return path.strip("/")


def _conflict(left: list[str], right: list[str]) -> bool:
    # TODO: 두 파일 목록이 충돌하는지 판정하세요.
    return False


def plan_waves(tasks: list[dict]) -> list[list[str]]:
    # TODO: 의존 관계와 파일 충돌을 고려해 웨이브를 계산하세요.
    return []


def branch_name(task_id: str, prefix: str = "feat") -> str:
    # TODO: 슬러그를 만들고 "<prefix>/<slug>" 를 반환하세요.
    return "TODO"


def merge_order(waves: list[list[str]]) -> list[str]:
    # TODO: 웨이브를 순서대로 평탄화하세요.
    return []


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
