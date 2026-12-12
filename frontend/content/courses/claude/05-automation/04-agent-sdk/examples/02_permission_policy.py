"""권한 정책을 표로 확인하는 예제.

정책은 모델의 판단이 아니라 코드의 결정이어야 한다.
여기서는 SDK 콜백에 넣을 판정 함수를 작게 재현한다.
"""

READ = {"Read", "Glob", "Grep"}
WRITE = {"Write", "Edit", "NotebookEdit"}
DANGER = ("rm -rf", "sudo", "curl", "wget", "git push")
SAFE = ("pytest", "ruff", "ls", "cat", "git status", "git diff", "python -m pytest")


def decide(tool: str, payload: dict, allow_write: bool = False) -> str:
    if tool in READ:
        return "allow"
    if tool in WRITE:
        return "allow" if allow_write else "deny: 쓰기 권한 없음"
    if tool == "Bash":
        cmd = str(payload.get("command", "")).strip()
        if any(bad in cmd for bad in DANGER):
            return "deny: 금지 명령"
        if cmd in {"pytest", "ruff", "ls", "cat", "git status", "git diff"} or cmd.startswith(
            tuple(prefix + " " for prefix in SAFE)
        ):
            return "allow"
        return "deny: 허용 목록에 없음"
    if tool == "mcp__docs__search":
        return "allow"
    return "deny: 정책에 없음"


cases = [
    ("Read", {"file_path": "src/app.py"}, False),
    ("Write", {"file_path": "src/app.py"}, False),
    ("Write", {"file_path": "src/app.py"}, True),
    ("Bash", {"command": "pytest -q"}, False),
    ("Bash", {"command": "git push origin main"}, False),
    ("Bash", {"command": "python deploy.py"}, False),
    ("mcp__docs__search", {"query": "cursor pagination"}, False),
    ("mcp__billing__refund", {"order_id": "1001"}, False),
]

print(f"{'도구':<20} | {'입력':<34} | 판정")
print("-" * 78)
for tool, payload, allow_write in cases:
    shown = str(payload)[:32]
    print(f"{tool:<20} | {shown:<34} | {decide(tool, payload, allow_write)}")

print()
print("문자열 검사는 흔한 실수를 줄일 뿐 보안 경계가 아닙니다.")
print("정말 막아야 하는 것은 샌드박스·컨테이너·네트워크 정책으로 막습니다.")
