"""스킬 본문의 인자 자리 표시가 어떻게 치환되는지 공식 문서(skills#available-string-substitutions)대로 흉내 냅니다.

- $ARGUMENTS        : 입력한 인자 문자열 전체
- $ARGUMENTS[N], $N : 0부터 시작하는 N번째 인자 (셸처럼 따옴표 존중)
- $name             : 프런트매터 arguments 에 선언한 이름 (순서대로 위치에 대응)
- 인자가 모자라면 인덱스 자리는 글자 그대로, 이름 자리는 빈 문자열
- 자리 표시가 하나도 없으면 끝에 'ARGUMENTS: <입력>' 을 덧붙임
- \\$1 처럼 백슬래시로 이스케이프
"""

import re
import shlex


def render(body: str, raw_args: str, arg_names: list[str]) -> str:
    args = shlex.split(raw_args)
    used = False

    def sub(m: re.Match) -> str:
        nonlocal used
        if m.group("esc"):
            return m.group(0)[1:]  # 이스케이프된 토큰은 백슬래시만 떼고 그대로
        used = True
        if m.group("all") and m.group("idx") is None:
            return raw_args
        idx = m.group("idx") or m.group("short")
        if idx is not None:
            i = int(idx)
            return args[i] if i < len(args) else m.group(0)  # 모자라면 글자 그대로
        name = m.group("name")
        pos = arg_names.index(name)
        return args[pos] if pos < len(args) else ""  # 이름 자리는 빈 문자열

    names = "|".join(map(re.escape, arg_names)) or "(?!)"
    pattern = re.compile(
        r"(?P<esc>\\)?\$(?:(?P<all>ARGUMENTS)(?:\[(?P<idx>\d+)\])?|(?P<short>\d+)|(?P<name>" + names + r")\b)"
    )
    out = pattern.sub(sub, body)
    if raw_args and not used:
        out += f"\n\nARGUMENTS: {raw_args}"
    return out


cases = [
    ("Fix GitHub issue $ARGUMENTS following our coding standards.", "123", []),
    ("Migrate the $0 component from $1 to $2.", "SearchBar JavaScript TypeScript", []),
    ("Migrate the $0 component from $1 to $2.", "SearchBar JavaScript", []),
    ("Greet $0, then $1.", '"hello world" second', []),
    ("Release $version from branch $branch.", "1.4.0", ["version", "branch"]),
    ("Summarize the open PRs.", "only backend", []),
    ("Price is \\$1.00 for $0.", "coffee", []),
]
for body, raw, names in cases:
    print(f"본문: {body}\n인자: {raw!r}  arguments={names}")
    print("결과: " + render(body, raw, names).replace("\n", "\n      ") + "\n")
