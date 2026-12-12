"""Read·Edit 경로 규칙의 기준점과 깊이를 공식 문서(permissions#read-and-edit)의 표대로 재현합니다.

- //path : 파일 시스템 절대 경로      ~/path : 홈 기준
- /path  : 설정 파일 기준 (프로젝트 설정이면 주 작업 디렉터리, 사용자 설정이면 ~/.claude)
- path   : 현재 디렉터리 기준. 슬래시 없는 이름은 모든 깊이 (gitignore 방식)
- 디렉터리 한 단계 패턴(src/**)은 allow 에서는 고정 위치, deny/ask 에서는 모든 깊이
"""

import re

HOME = "/home/dev"
CWD = "/home/dev/shop"


def glob_rx(pattern: str) -> str:
    rx, i = "", 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            rx, i = rx + "(?:.*/)?", i + 3
        elif pattern.startswith("**", i):
            rx, i = rx + ".*", i + 2
        elif pattern[i] == "*":
            rx, i = rx + "[^/]*", i + 1
        else:
            rx, i = rx + re.escape(pattern[i]), i + 1
    return rx


def matches(pattern: str, path: str, kind: str, source: str) -> bool:
    if pattern.startswith("//"):
        base, pat = "", pattern[1:]
    elif pattern.startswith("~/"):
        base, pat = HOME, pattern[1:]
    elif pattern.startswith("/"):
        base, pat = (CWD if source == "project" else HOME + "/.claude"), pattern
    else:
        pat = pattern.removeprefix("./")
        segs = pat.split("/")
        any_depth = len(segs) == 1 or (len(segs) == 2 and segs[1] == "**" and kind in ("deny", "ask"))
        base, pat = CWD, ("/**/" if any_depth else "/") + pat
    return re.fullmatch(re.escape(base) + glob_rx(pat), path) is not None


files = [f"{CWD}/src/app.ts", f"{CWD}/vendor/pkg/src/lib.js", f"{CWD}/.env", f"{CWD}/config/.env"]
cases = [
    ("Edit(src/**)", "allow", "project"),
    ("Edit(src/**)", "deny", "project"),
    ("Edit(/src/**)", "deny", "project"),
    ("Edit(**/src/**)", "allow", "project"),
    ("Read(.env)", "deny", "project"),
    ("Read(/secrets/**)", "deny", "user"),
]
for rule, kind, source in cases:
    pattern = rule[rule.index("(") + 1 : -1]
    hits = [f.removeprefix(CWD + "/") for f in files if matches(pattern, f, kind, source)]
    print(f"{rule:<18} {kind:<5} ({source:<7}) → {hits or '일치 없음'}")

print("\n사용자 설정의 Read(/secrets/**) 가 실제로 막는 곳:")
print("  ", matches("/secrets/**", HOME + "/.claude/secrets/key", "deny", "user"), "~/.claude/secrets/key")
print("  ", matches("/secrets/**", CWD + "/secrets/key", "deny", "user"), "shop/secrets/key  ← 프로젝트 폴더는 막지 못함")
