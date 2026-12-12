"""스킬 본문의 !`명령` 동적 컨텍스트 주입을 흉내 냅니다 (skills#inject-dynamic-context).

- 줄 맨 앞이나 공백 뒤의 !`명령` 만 인식하고, Claude 가 보기 전에 출력으로 바꾼다
- 명령이 0 이 아닌 코드로 끝나면 스킬 호출 전체가 중단된다 (Claude 는 내용을 못 봄)
- 단, grep 같은 검색·비교 명령의 종료 코드 1 은 정상 결과로 취급한다
- 문제를 찾으면 1 로 끝나는 검사 스크립트에는 `|| true` 를 붙인다
(권한 검사, 타임아웃, 출력 크기 제한은 생략했습니다.)
"""

import re
import subprocess
import sys

# tools-reference 의 목록: 종료 코드 1 을 정상으로 보는 명령 (cmp, pgrep, jq -e 는 포함되지 않음)
SEARCH_COMMANDS = {"grep", "rg", "egrep", "fgrep", "find", "diff", "test", "["}


class SkillAborted(Exception):
    pass


def inject(body: str) -> str:
    def run(m: re.Match) -> str:
        cmd = m.group(2)
        proc = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        out = (proc.stdout + proc.stderr).rstrip()  # bash 셸에서는 stderr 도 합쳐진다
        first = cmd.split()[0]
        if proc.returncode == 0 or (proc.returncode == 1 and first in SEARCH_COMMANDS):
            return m.group(1) + out
        shown = cmd.replace(sys.executable, "python")
        raise SkillAborted(f'Shell command failed for pattern "!`{shown}`" (exit {proc.returncode}): {out}')

    return re.sub(r"(^|\s)!`([^`]+)`", run, body, flags=re.M)


py = sys.executable
skills = {
    "정상": f"## 환경\n- 파이썬: !`{py} -c \"import sys; print(sys.version.split()[0])\"`\n- 오늘 할 일: !`echo 릴리스 노트 정리`",
    "grep 0건 (종료 코드 1)": "## TODO 목록\n!`grep -rn TODO /dev/null`\n(없으면 비어 있음)",
    "검사 스크립트 실패": f"## 린트 결과\n!`{py} -c \"import sys; print('E501 line too long'); sys.exit(1)\"`",
    "|| true 로 보호": f"## 린트 결과\n!`{py} -c \"import sys; print('E501 line too long'); sys.exit(1)\" || true`",
    "앞 글자에 붙은 !": "KEY=!`echo 실행되지 않음`",
}
for name, body in skills.items():
    print(f"=== {name} ===")
    try:
        print(inject(body))
    except SkillAborted as e:
        print(f"[스킬 호출 중단] {e}")
    print()
