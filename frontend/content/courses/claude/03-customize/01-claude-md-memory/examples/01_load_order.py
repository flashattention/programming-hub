"""CLAUDE.md 가 어떤 순서로 컨텍스트에 들어가는지 흉내 냅니다.

공식 문서(code.claude.com/docs/en/memory)의 규칙을 단순화해 옮겼습니다.
- 작업 디렉터리와 그 위 디렉터리의 CLAUDE.md, .claude/CLAUDE.md, CLAUDE.local.md 는 시작 때 로드
- 파일 시스템 루트에서 작업 디렉터리 쪽으로 내려오는 순서, 같은 디렉터리에서는 CLAUDE.local.md 가 뒤
- 하위 디렉터리의 CLAUDE.md 는 Claude 가 그 폴더의 파일을 읽을 때 로드
- @path import 는 import 하는 파일 기준 상대 경로, 최대 4단계
- 블록 HTML 주석은 제거
(관리형·사용자 범위, AGENTS.md, claudeMdExcludes 등은 생략했습니다.)
"""

import re
import tempfile
from pathlib import Path

MAX_IMPORT_HOPS = 4


def make_repo(root: Path) -> Path:
    """가짜 모노레포를 만든다. 반환값은 Claude 를 실행한 작업 디렉터리."""
    files = {
        "monorepo/CLAUDE.md": "# 모노레포 공통\n- 패키지 관리자는 pnpm\n<!-- 2025-03 정리함: 사람용 메모 -->\n",
        "monorepo/services/orders/CLAUDE.md": "# orders 서비스\n- 테스트: pnpm vitest run <파일>\n- git 규칙은 @docs/git.md 참고\n",
        "monorepo/services/orders/docs/git.md": "- 커밋 메시지는 Conventional Commits\n- 세부 사항: @deep/1.md\n",
        "monorepo/services/orders/docs/deep/1.md": "- 2번째 hop\n@2.md\n",
        "monorepo/services/orders/docs/deep/2.md": "- 3번째 hop\n@3.md\n",
        "monorepo/services/orders/docs/deep/3.md": "- 4번째 hop (여기까지 로드)\n@4.md\n",
        "monorepo/services/orders/docs/deep/4.md": "- 이 줄은 5번째 hop 이라 로드되지 않습니다\n",
        "monorepo/services/orders/CLAUDE.local.md": "# 내 메모\n- 내 로컬 DB 포트는 5433\n",
        "monorepo/services/orders/src/payments/CLAUDE.md": "# payments\n- 금액은 정수 센트(amount_cents)로만 다룬다\n",
        "monorepo/services/orders/src/payments/refund.ts": "export const refund = () => 0\n",
    }
    for rel, text in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    return root / "monorepo/services/orders"


def strip_html_comments(text: str) -> str:
    # 블록 수준 주석만 제거한다고 가정 (코드 블록 안의 주석은 문서상 보존되지만 여기선 생략)
    return re.sub(r"^\s*<!--.*?-->\s*\n", "", text, flags=re.M | re.S)


def expand_imports(path: Path, hops: int = 0) -> list[str]:
    """파일 내용을 읽고 @import 를 펼친다. 백틱 안의 @경로는 import 하지 않는다."""
    lines = []
    for line in strip_html_comments(path.read_text(encoding="utf-8")).splitlines():
        lines.append(line)
        no_code = re.sub(r"`[^`]*`", "", line)
        for target in re.findall(r"(?:^|\s)@([\w./-]+\.md)", no_code):
            child = (path.parent / target).resolve()  # import 하는 파일 기준
            if hops >= MAX_IMPORT_HOPS:
                lines.append(f"    (import 생략: {target} — 최대 {MAX_IMPORT_HOPS}단계)")
            elif child.exists():
                lines += ["    " + x for x in expand_imports(child, hops + 1)]
    return lines


def launch_files(cwd: Path, stop: Path) -> list[Path]:
    """루트 → 작업 디렉터리 순서로 시작 때 로드할 파일들."""
    chain = [d for d in [cwd, *cwd.parents] if d == stop or stop in d.parents]
    out = []
    for d in reversed(chain):  # 위에서 아래로
        for name in ("CLAUDE.md", ".claude/CLAUDE.md", "CLAUDE.local.md"):
            if (d / name).exists():
                out.append(d / name)
    return out


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    cwd = make_repo(root)
    print(f"작업 디렉터리: {cwd.relative_to(root)}\n")

    print("== 세션 시작 때 로드되는 파일 (이 순서로 이어 붙음) ==")
    for i, f in enumerate(launch_files(cwd, root / "monorepo"), 1):
        print(f"[{i}] {f.relative_to(root)}")
        for line in expand_imports(f):
            print("     │ " + line)

    print("\n== Claude 가 src/payments/refund.ts 를 Read 하는 순간 ==")
    target = cwd / "src/payments/refund.ts"
    for d in [target.parent, *target.parent.parents]:
        if d == cwd:
            break
        if (d / "CLAUDE.md").exists():
            print(f"[추가 로드] {(d / 'CLAUDE.md').relative_to(root)}")
            for line in expand_imports(d / "CLAUDE.md"):
                print("     │ " + line)

    print("\n관찰 포인트")
    print("- 상위 파일이 먼저, 작업 디렉터리에 가까운 파일이 나중에 읽힙니다.")
    print("- CLAUDE.local.md 는 같은 디렉터리의 CLAUDE.md 뒤에 붙습니다.")
    print("- HTML 주석은 사라졌고, import 는 4단계에서 멈췄습니다.")
    print("- payments 폴더의 CLAUDE.md 는 그 폴더 파일을 다룰 때 비로소 들어왔습니다.")
