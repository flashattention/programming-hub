#!/usr/bin/env python3
"""PreToolUse 훅: git push 전에 검토를 요구한다.

stdin 으로 들어오는 tool_input.command 가 git push 이고 --dry-run 이 없으면 deny.
"""

import json
import sys


def main() -> int:
    # TODO: stdin JSON 을 읽고 command 를 검사하세요.
    #   - "git push" 로 시작하고 "--dry-run" 이 없으면 deny JSON 출력
    #   - 나머지는 출력 없이 0
    #   - 깨진 JSON 은 통과
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
