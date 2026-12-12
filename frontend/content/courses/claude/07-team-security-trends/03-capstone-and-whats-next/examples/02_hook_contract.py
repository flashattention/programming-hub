"""PreToolUse 훅의 계약을 흉내 내어 종료 코드를 확인한다.

실제 훅은 stdin 으로 JSON 을 받고 0(허용) 또는 2(차단)로 끝난다.
여기서는 같은 정책을 함수로 재현한다.
"""

import json


def decide(raw: str) -> tuple[int, str]:
    path = raw.replace("\\", "/")
    parts = [part for part in path.split("/") if part not in ("", ".")]
    if any(part == ".env" or (part.startswith(".env.") and part != ".env.example") for part in parts):
        return 2, f"보호된 비밀 파일입니다: {raw}"
    if "secrets" in parts:
        return 2, f"secrets 디렉터리는 수정할 수 없습니다: {raw}"
    if any(parts[i] == "src" and parts[i + 1] == "gen" for i in range(len(parts) - 1)):
        return 2, f"생성 코드는 직접 수정하지 않습니다: {raw}"
    return 0, ""


cases = [
    "src/orders/api.py",
    ".env",
    ".env.production",
    ".env.example",
    "secrets/prod.pem",
    "src/gen/models.ts",
    "/repo/src/gen/deep/x.ts",
    "src/generated/report.ts",
]

print(f"{'경로':<32} | 코드 | 이유")
print("-" * 78)
for path in cases:
    code, reason = decide(path)
    print(f"{path:<32} | {code:>4} | {reason or '허용'}")

print()
print(json.dumps({"tool_name": "Edit", "tool_input": {"file_path": ".env"}}, ensure_ascii=False))
print("위 JSON 을 훅 stdin 에 넣으면 종료 코드 2와 stderr 이유가 나와야 한다.")
print("src/generated/ 는 src/gen/ 과 다른 경로이므로 막지 않는다.")
