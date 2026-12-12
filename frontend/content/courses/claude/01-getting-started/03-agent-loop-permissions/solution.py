"""과제: 권한 판정기 만들기

Claude Code 가 도구 호출 하나를 "그냥 실행 / 사용자에게 묻기 / 거부 / 분류기에 맡기기" 중
무엇으로 처리하는지를 단순화한 모델로 구현합니다.

decide(mode, action, rules) 는 다음 넷 중 하나를 돌려줍니다.
  "allow"       묻지 않고 실행
  "ask"         사용자에게 승인 프롬프트
  "deny"        실행하지 않음
  "classifier"  auto 모드의 분류기가 검토

입력
  mode   : "default" | "acceptEdits" | "plan" | "auto" | "dontAsk" | "bypassPermissions"
  action : {"kind": "read" | "edit" | "fs_command" | "command", "call": "Bash(npm test)"}
           - read       : 파일 읽기, ls·cat·git status 같은 읽기 전용 명령
           - edit       : 작업 디렉터리 안의 파일 수정
           - fs_command : mkdir·mv·cp 같은 흔한 파일 시스템 명령
           - command    : 그 밖의 셸 명령
  rules  : {"deny": [...], "ask": [...], "allow": [...]}  패턴은 fnmatchcase 로 action["call"] 과 비교

판정 순서 (본문 "핵심 개념 4"·"핵심 개념 2" 참고. 이 과제의 단순화 모델입니다)
  1. deny 규칙에 맞으면 → "deny"                     (어떤 모드에서도)
  2. ask 규칙에 맞으면  → "ask", 단 dontAsk 모드에서는 "deny"
  3. bypassPermissions 모드면 → "allow"
  4. plan 모드에서 kind 가 "edit" 이면 → "deny"       (계획 승인 전에는 수정 불가)
  5. allow 규칙에 맞으면 → "allow"
  6. kind 가 "read" 면 → "allow"                      (모든 모드)
  7. 남은 것은 모드의 기본 동작
       default     → "ask"
       acceptEdits → edit·fs_command 는 "allow", command 는 "ask"
       plan        → "ask"
       auto        → "classifier"
       dontAsk     → "deny"
"""

from fnmatch import fnmatchcase


def matches(patterns: list[str], call: str) -> bool:
    """patterns 중 하나라도 call 과 맞으면 True."""
    return any(fnmatchcase(call, p) for p in patterns)


def decide(mode: str, action: dict, rules: dict | None = None) -> str:
    rules = rules or {}
    kind, call = action["kind"], action["call"]

    if matches(rules.get("deny", []), call):
        return "deny"
    if matches(rules.get("ask", []), call):
        return "deny" if mode == "dontAsk" else "ask"
    if mode == "bypassPermissions":
        return "allow"
    if mode == "plan" and kind == "edit":
        return "deny"
    if matches(rules.get("allow", []), call):
        return "allow"
    if kind == "read":
        return "allow"
    if mode == "acceptEdits":
        return "allow" if kind in ("edit", "fs_command") else "ask"
    if mode == "auto":
        return "classifier"
    if mode == "dontAsk":
        return "deny"
    return "ask"  # default, plan


# ---- 자가 채점 ---------------------------------------------------------------
READ = {"kind": "read", "call": "Read(src/orders/api.py)"}
EDIT = {"kind": "edit", "call": "Edit(src/orders/api.py)"}
MKDIR = {"kind": "fs_command", "call": "Bash(mkdir -p build)"}
TEST = {"kind": "command", "call": "Bash(npm test)"}
PUSH = {"kind": "command", "call": "Bash(git push origin main)"}
ENV = {"kind": "read", "call": "Read(./.env)"}
AWS_LS = {"kind": "command", "call": "Bash(aws s3 ls)"}

RULES = {
    "deny": ["Read(./.env)", "Bash(aws *)"],
    "ask": ["Bash(git push *)"],
    "allow": ["Bash(npm test)", "Bash(aws s3 ls)", "Bash(git *)"],
}
ALL_MODES = ["default", "acceptEdits", "plan", "auto", "dontAsk", "bypassPermissions"]

cases = [
    # (mode, action, rules, 기대값, 틀렸을 때 힌트)
    ("default", READ, None, "allow", "읽기는 모든 모드에서 묻지 않고 실행됩니다"),
    ("default", EDIT, None, "ask", "수동(default) 모드는 파일 수정 전에 묻습니다"),
    ("default", TEST, None, "ask", "수동(default) 모드는 셸 명령 전에 묻습니다"),
    ("acceptEdits", EDIT, None, "allow", "acceptEdits 는 파일 수정을 자동 승인합니다"),
    ("acceptEdits", MKDIR, None, "allow", "acceptEdits 는 mkdir 같은 파일 시스템 명령도 자동 승인합니다"),
    ("acceptEdits", TEST, None, "ask", "acceptEdits 라도 그 밖의 셸 명령은 묻습니다"),
    ("plan", READ, None, "allow", "plan 모드에서도 읽기는 됩니다"),
    ("plan", EDIT, None, "deny", "plan 모드에서는 계획을 승인하기 전까지 수정이 막힙니다"),
    ("plan", EDIT, {"allow": ["Edit(*)"]}, "deny", "이 모델에서는 plan 모드의 수정 차단이 allow 규칙보다 먼저입니다(4번이 5번보다 앞)"),
    ("plan", TEST, None, "ask", "이 모델의 plan 모드는 읽기 전용이 아닌 명령을 묻습니다"),
    ("auto", READ, None, "allow", "auto 모드에서도 읽기는 그냥 실행됩니다"),
    ("auto", EDIT, None, "classifier", "auto 모드는 사용자 대신 분류기가 검토합니다"),
    ("auto", TEST, None, "classifier", "auto 모드에서 규칙에 없는 명령은 분류기로 갑니다"),
    ("auto", TEST, RULES, "allow", "allow 규칙에 맞으면 분류기까지 가지 않고 바로 실행됩니다"),
    ("auto", PUSH, RULES, "ask", "ask 규칙은 auto 모드에서도 프롬프트를 띄웁니다"),
    ("dontAsk", READ, None, "allow", "dontAsk 에서도 읽기는 됩니다"),
    ("dontAsk", TEST, None, "deny", "dontAsk 는 물어야 할 호출을 전부 거부합니다"),
    ("dontAsk", TEST, RULES, "allow", "dontAsk 는 allow 규칙으로 미리 승인한 호출만 실행합니다"),
    ("dontAsk", PUSH, RULES, "deny", "dontAsk 에서 ask 규칙에 걸린 호출은 물을 수 없으므로 거부됩니다"),
    ("bypassPermissions", TEST, None, "allow", "bypassPermissions 는 규칙에 없는 것을 전부 실행합니다"),
    ("bypassPermissions", EDIT, None, "allow", "bypassPermissions 는 수정도 묻지 않습니다"),
    ("bypassPermissions", PUSH, RULES, "ask", "명시적인 ask 규칙은 bypassPermissions 에서도 묻습니다(2번이 3번보다 앞)"),
    ("default", AWS_LS, RULES, "deny", "넓은 deny(Bash(aws *))는 좁은 allow(Bash(aws s3 ls))를 이깁니다"),
    ("default", PUSH, RULES, "ask", "ask 규칙은 더 넓은 allow(Bash(git *))보다 먼저 평가됩니다"),
    ("default", {"kind": "command", "call": "Bash(git commit -m wip)"}, RULES, "allow", "allow 규칙 Bash(git *) 에 맞습니다"),
]

failed = 0
for mode, action, rules, want, hint in cases:
    got = decide(mode, action, rules)
    if got != want:
        failed += 1
        print(f"❌ decide({mode!r}, {action['call']!r}) → {got!r}, 기대값 {want!r}\n   힌트: {hint}")

# deny 규칙은 모든 모드에서, 읽기 요청에도 이겨야 한다
for mode in ALL_MODES:
    got = decide(mode, ENV, RULES)
    if got != "deny":
        failed += 1
        print(f"❌ {mode} 모드에서 Read(./.env) → {got!r}. deny 규칙은 bypassPermissions 를 포함한 모든 모드에서 막아야 합니다")

assert failed == 0, f"{failed}개 사례가 틀렸습니다. 위 힌트와 파일 맨 위의 판정 순서를 다시 확인하세요"
print("✅ 모든 테스트 통과!")
