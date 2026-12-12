"""git worktree 로 작업 디렉터리와 브랜치를 분리하는 모습을 확인합니다.

임시 저장소를 만들고 worktree 두 개를 붙인 뒤, 각 worktree 에서 파일을 고쳐
서로의 작업 디렉터리가 영향을 받지 않는지 보여 줍니다.
"""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

GIT = ["git", "-c", "user.name=Hub Example", "-c", "user.email=hub@example.invalid"]


def git(*args: str, cwd: Path) -> str:
    result = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, timeout=10)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip())
    return result.stdout.strip()


with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
    base = Path(tmp)
    repo = base / "orders"
    repo.mkdir()
    git("init", "-q", "-b", "main", cwd=repo)
    (repo / "README.md").write_text("# orders\n", encoding="utf-8")
    git("add", "README.md", cwd=repo)
    git("commit", "-q", "-m", "init", cwd=repo)

    for name, branch in (("orders-refund", "feat/refund"), ("orders-retry", "fix/retry")):
        git("worktree", "add", "-q", str(base / name), "-b", branch, cwd=repo)

    print("worktree 목록")
    print(git("worktree", "list", cwd=repo))
    print()

    refund = base / "orders-refund"
    retry = base / "orders-retry"
    (refund / "refund.py").write_text("def refund():\n    return 'feat'\n", encoding="utf-8")
    (retry / "retry.py").write_text("def retry():\n    return 'fix'\n", encoding="utf-8")
    git("add", "refund.py", cwd=refund)
    git("commit", "-q", "-m", "feat: refund", cwd=refund)
    git("add", "retry.py", cwd=retry)
    git("commit", "-q", "-m", "fix: retry", cwd=retry)

    print("각 worktree 의 브랜치와 파일")
    print("refund:", git("branch", "--show-current", cwd=refund), sorted(p.name for p in refund.iterdir()))
    print("retry :", git("branch", "--show-current", cwd=retry), sorted(p.name for p in retry.iterdir()))
    print()
    print("refund worktree 에 refund.py 가 있어도 retry worktree 에는 없습니다.")
    print("main 저장소의 작업 디렉터리에도 없습니다:", sorted(p.name for p in repo.iterdir()))
    print()

    # 작업이 끝난 worktree 는 제거한다. 커밋하지 않은 변경이 있으면 거부된다.
    git("worktree", "remove", str(refund), cwd=repo)
    git("worktree", "remove", str(retry), cwd=repo)
    print("정리 후")
    print(git("worktree", "list", cwd=repo))
    print("\n브랜치는 저장소에 남아 있습니다. 필요하면 git branch -d 로 정리합니다.")
