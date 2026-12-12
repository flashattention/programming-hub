#!/usr/bin/env python3
"""PreToolUse 훅: git push 전에 검토를 요구한다."""

import json
import sys


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0

    command = str((payload.get("tool_input") or {}).get("command", "")).strip()
    if command.startswith("git push") and "--dry-run" not in command:
        print(
            json.dumps(
                {
                    "hookSpecificOutput": {
                        "hookEventName": "PreToolUse",
                        "permissionDecision": "deny",
                        "permissionDecisionReason": "push 전에 변경과 테스트를 검토하세요. 미리 보려면 git push --dry-run 을 쓰세요.",
                    }
                }
            )
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
