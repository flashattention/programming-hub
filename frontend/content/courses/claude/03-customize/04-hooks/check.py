"""훅 설정과 세 스크립트를 실제 JSON 입력으로 검사한다.

1) settings.json: 이벤트·matcher·명령·timeout
2) guard_paths.py: 보호/허용/ask 경계
3) format_file.py: .py 만 포맷, 나머지는 그대로
4) notify.py: 알림을 스크립트 옆 로그에 순서대로 기록
"""

import json
import sys
from pathlib import Path

from hublab.check import fail, load_json, ok, read, run

SETTINGS = "exercise/.claude/settings.json"
HOOKS = "exercise/.claude/hooks"
GUARD = f"{HOOKS}/guard_paths.py"
FORMAT = f"{HOOKS}/format_file.py"
NOTIFY = f"{HOOKS}/notify.py"

settings = load_json(SETTINGS)
if not isinstance(settings, dict):
    fail("settings.json 의 최상위는 객체여야 합니다")
if settings.get("$schema") != "https://json.schemastore.org/claude-code-settings.json":
    fail('맨 위에 "$schema": "https://json.schemastore.org/claude-code-settings.json" 을 두세요')

hooks = settings.get("hooks")
if not isinstance(hooks, dict):
    fail("hooks 객체가 없습니다")
for key in ("PreToolUse", "PostToolUse", "Notification"):
    if key not in hooks:
        fail(f"hooks.{key} 이벤트가 없습니다")


def groups(event: str) -> list[dict]:
    value = hooks.get(event)
    if not isinstance(value, list) or not value:
        fail(f"hooks.{event} 는 비어 있지 않은 배열이어야 합니다")
    for group in value:
        if not isinstance(group, dict):
            fail(f"hooks.{event} 의 각 항목은 객체여야 합니다")
        if not isinstance(group.get("hooks"), list) or not group["hooks"]:
            fail(f"hooks.{event} 의 항목에 hooks 배열이 없습니다")
        for hook in group["hooks"]:
            if not isinstance(hook, dict) or hook.get("type") != "command":
                fail(f"hooks.{event} 에 type: command 훅이 필요합니다")
            if not isinstance(hook.get("command"), str) or not hook["command"].strip():
                fail(f"hooks.{event} 의 command 가 비어 있습니다")
    return value


def find(event: str, filename: str) -> tuple[dict, dict]:
    for group in groups(event):
        for hook in group["hooks"]:
            command = hook["command"]
            if filename in command:
                return group, hook
    fail(f"hooks.{event} 에 {filename} 를 실행하는 훅이 없습니다")


def check_matcher(event: str, group: dict, wanted: set[str]) -> None:
    matcher = group.get("matcher", "")
    if not isinstance(matcher, str):
        fail(f"hooks.{event} 의 matcher 는 문자열이어야 합니다")
    tokens = {t.strip() for t in matcher.replace("(", "").replace(")", "").split("|") if t.strip()}
    missing = wanted - tokens
    if missing:
        fail(f"hooks.{event} 의 matcher 에 {sorted(missing)} 가 빠졌습니다. 지금은 {matcher!r} 입니다")


def check_command(event: str, hook: dict) -> None:
    command = hook["command"]
    if "$CLAUDE_PROJECT_DIR" not in command:
        fail(f"hooks.{event} 의 명령이 $CLAUDE_PROJECT_DIR 를 쓰지 않습니다. 작업 디렉터리가 달라지면 깨집니다")
    if "/repo/" in command:
        fail(f"hooks.{event} 의 명령에 절대 경로 /repo/ 가 있습니다. $CLAUDE_PROJECT_DIR 로 바꾸세요")
    if "python3" not in command:
        fail(f"hooks.{event} 의 명령이 python3 로 스크립트를 실행하지 않습니다")


pre_group, pre_hook = find("PreToolUse", "guard_paths.py")
check_matcher("PreToolUse", pre_group, {"Edit", "Write", "MultiEdit"})
check_command("PreToolUse", pre_hook)

post_group, post_hook = find("PostToolUse", "format_file.py")
check_matcher("PostToolUse", post_group, {"Edit", "Write", "MultiEdit"})
check_command("PostToolUse", post_hook)
timeout = post_hook.get("timeout")
if timeout != 30:
    fail(f"PostToolUse 포맷터의 timeout 을 30 으로 두세요. 지금은 {timeout!r} 입니다")

noti_group, noti_hook = find("Notification", "notify.py")
if noti_group.get("matcher") not in ("", "*", None):
    fail(f"Notification matcher 는 빈 문자열이어야 모든 알림을 받습니다. 지금은 {noti_group.get('matcher')!r}")
check_command("Notification", noti_hook)

for path in (GUARD, FORMAT, NOTIFY):
    read(path)

# ---------------------------------------------------------------- guard


def call_hook(script: str, payload: dict | str) -> tuple[int, str, str]:
    data = payload if isinstance(payload, str) else json.dumps(payload)
    result = run([sys.executable, script], input=data)
    return result.returncode, result.stdout.strip(), result.stderr.strip()


def decision(script: str, file_path: str | None, tool: str = "Edit") -> tuple[str, str]:
    tool_input = {} if file_path is None else {"file_path": file_path}
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": tool,
        "tool_input": tool_input,
    }
    code, out, err = call_hook(script, payload)
    if code != 0:
        fail(f"guard_paths.py 가 {file_path!r} 에서 종료 코드 {code} 로 끝났습니다: {err[:300]}")
    if not out:
        return "allow", ""
    try:
        data = json.loads(out.splitlines()[-1])
        specific = data["hookSpecificOutput"]
        kind = specific["permissionDecision"]
        reason = specific.get("permissionDecisionReason", "")
    except (json.JSONDecodeError, KeyError, TypeError, IndexError):
        fail(f"guard_paths.py 의 출력이 hookSpecificOutput JSON 이 아닙니다: {out[:300]}")
    if kind not in {"allow", "deny", "ask"}:
        fail(f"permissionDecision 은 allow·deny·ask 중 하나여야 합니다: {kind!r}")
    if kind in {"deny", "ask"} and not str(reason).strip():
        fail(f"{file_path!r} 의 {kind} 판정에 permissionDecisionReason 이 없습니다")
    return kind, str(reason)


DENY = [
    "/repo/.env",
    "/repo/.env.production",
    "/repo/secrets/stripe.key",
    "/repo/services/api/secrets/db.txt",
    "/repo/infra/prod/main.tf",
    "/repo/infra/prod/secrets/db.txt",
]
ALLOW = [
    "/repo/.env.example",
    "/repo/src/orders/api.py",
    "/repo/infra/staging/main.tf",
    "/repo/secrets-old/notes.md",
]
for path in DENY:
    kind, _ = decision(GUARD, path)
    if kind != "deny":
        fail(f"guard_paths.py 가 {path} 를 deny 하지 않았습니다(현재 {kind}). 보호 경로 표를 다시 보세요")
for path in ALLOW:
    kind, _ = decision(GUARD, path)
    if kind != "allow":
        fail(f"guard_paths.py 가 {path} 를 막았습니다(현재 {kind}). 보호 대상이 아닙니다")

kind, _ = decision(GUARD, "/repo/db/migrations/0002_refund.sql")
if kind != "ask":
    fail(f"마이그레이션 파일은 ask 여야 합니다(현재 {kind})")

for payload in (
    {"hook_event_name": "PreToolUse", "tool_name": "Read", "tool_input": {"file_path": "/repo/.env"}},
    {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": "cat .env"}},
):
    code, out, err = call_hook(GUARD, payload)
    if code != 0 or out:
        fail(f"Edit/Write/MultiEdit 가 아닌 호출은 그냥 통과해야 합니다: {payload['tool_name']} / {out or err}")

kind, _ = decision(GUARD, None)
if kind != "deny":
    fail("file_path 가 없을 때는 안전을 위해 deny 로 막으세요")
code, out, _ = call_hook(GUARD, "{not json")
if code != 0 or not out:
    fail("깨진 JSON 에서도 예외로 죽지 말고 deny JSON 을 출력하세요")
try:
    broken = json.loads(out)
    if broken["hookSpecificOutput"]["permissionDecision"] != "deny":
        fail("깨진 JSON 에 대한 판정은 deny 여야 합니다")
except (json.JSONDecodeError, KeyError, TypeError):
    fail(f"깨진 JSON 처리 출력이 올바른 JSON 이 아닙니다: {out[:200]}")

# ---------------------------------------------------------------- formatter

fmt_dir = Path(".hub/fmt")
fmt_dir.mkdir(parents=True, exist_ok=True)
ugly = fmt_dir / "cart.py"
ugly.write_text(
    "def  total( items ):\n    result=0\n    for item in items:\n        result += item['price_cents']\n    return result\n",
    encoding="utf-8",
)
markdown = fmt_dir / "notes.md"
markdown.write_text("#  제목\n\n-  항목\n", encoding="utf-8")

code, out, err = call_hook(FORMAT, {"hook_event_name": "PostToolUse", "tool_name": "Edit", "tool_input": {"file_path": str(ugly)}})
if code != 0:
    fail(f"format_file.py 가 .py 파일에서 종료 코드 {code} 로 끝났습니다: {err[:400]}")
formatted = ugly.read_text(encoding="utf-8")
if formatted == "def  total( items ):\n    result=0\n    for item in items:\n        result += item['price_cents']\n    return result\n":
    fail("format_file.py 가 .py 파일을 실제로 포맷하지 않았습니다. ruff format 을 실행하세요")
if "def total(items):" not in formatted:
    fail(f"ruff format 결과가 예상과 다릅니다:\n{formatted}")
if "result = 0" not in formatted:
    fail(f"ruff format 이 대입 주변 공백을 고치지 않았습니다:\n{formatted}")

before_md = markdown.read_text(encoding="utf-8")
code, out, err = call_hook(FORMAT, {"hook_event_name": "PostToolUse", "tool_name": "Write", "tool_input": {"file_path": str(markdown)}})
if code != 0:
    fail(f"format_file.py 가 .md 파일에서 실패했습니다: {err[:300]}")
if markdown.read_text(encoding="utf-8") != before_md:
    fail("format_file.py 가 .py 가 아닌 파일을 바꿨습니다")

code, out, err = call_hook(FORMAT, {"hook_event_name": "PostToolUse", "tool_name": "Edit", "tool_input": {"file_path": str(fmt_dir / "missing.py")}})
if code != 0:
    fail(f"없는 파일에서 format_file.py 가 실패했습니다: {err[:300]}")

# ---------------------------------------------------------------- notification

log = Path(HOOKS) / "notifications.log"
if log.exists():
    log.unlink()
messages = ["권한이 필요합니다: Bash", "작업이 끝났습니다"]
for message in messages:
    code, out, err = call_hook(NOTIFY, {"hook_event_name": "Notification", "message": message})
    if code != 0:
        fail(f"notify.py 가 종료 코드 {code} 로 끝났습니다: {err[:300]}")
    if out:
        fail(f"notify.py 는 stdout 에 아무것도 쓰면 안 됩니다. 출력: {out[:200]}")
if not log.exists():
    fail("notifications.log 가 스크립트와 같은 폴더에 생기지 않았습니다")
lines = [line for line in log.read_text(encoding="utf-8").splitlines() if line.strip()]
if lines != messages:
    fail(f"notifications.log 의 내용이 다릅니다.\n기대: {messages}\n실제: {lines}")

code, out, err = call_hook(NOTIFY, {"hook_event_name": "Notification", "title": "제목만 있는 알림"})
if code != 0:
    fail(f"notify.py 가 title 만 있는 알림에서 실패했습니다: {err[:300]}")
lines = [line for line in log.read_text(encoding="utf-8").splitlines() if line.strip()]
if lines[-1] != "제목만 있는 알림":
    fail(f"message 가 없을 때 title 을 쓰세요. 로그 마지막 줄: {lines[-1]!r}")

ok()
