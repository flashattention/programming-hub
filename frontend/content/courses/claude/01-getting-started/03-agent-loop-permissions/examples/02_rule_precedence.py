"""권한 규칙의 평가 순서: deny → ask → allow.

규칙이 얼마나 구체적인지는 순서를 바꾸지 않습니다. 넓은 deny 는 좁은 allow 를 이깁니다.
(패턴 매칭은 fnmatch 로 단순화했습니다. 실제 규칙 문법은 더 정교합니다.)
"""

from fnmatch import fnmatchcase

rules = {
    "deny": ["Read(./.env)", "Bash(aws *)"],
    "ask": ["Bash(git push *)"],
    "allow": ["Bash(npm test)", "Bash(aws s3 ls)", "Bash(git *)"],
}


def match(call: str) -> str:
    for kind in ("deny", "ask", "allow"):  # 이 순서가 핵심
        for pattern in rules[kind]:
            if fnmatchcase(call, pattern):
                return f"{kind:5} ← {pattern}"
    return "규칙 없음 → 권한 모드가 결정"


calls = [
    "Bash(npm test)",
    "Bash(aws s3 ls)",  # allow 에도 있지만 더 넓은 deny 가 이긴다
    "Bash(git status)",
    "Bash(git push origin main)",  # allow 의 git * 에도 맞지만 ask 가 먼저
    "Read(./.env)",
    "Bash(rm -rf build)",
]

for call in calls:
    print(f"{call:32} {match(call)}")
