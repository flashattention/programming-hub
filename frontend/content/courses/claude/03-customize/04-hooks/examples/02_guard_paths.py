"""PreToolUse 훅의 경로 판정을 작은 함수로 옮겨 여러 사례를 확인합니다.

보호 대상: .env(.example 제외), secrets/, infra/prod/
확인 대상: migrations/
그 밖의 경로: 통과
"""

from __future__ import annotations


def decide(path: str) -> tuple[str, str] | None:
    p = path.replace("\\", "/")
    name = p.rsplit("/", 1)[-1]
    parts = [part for part in p.split("/") if part]

    if name == ".env" or (name.startswith(".env.") and name != ".env.example"):
        return "deny", "환경 변수 파일은 직접 수정하지 않습니다"
    if "secrets" in parts:
        return "deny", "secrets/ 아래 파일은 수정할 수 없습니다"
    if "infra" in parts and "prod" in parts[parts.index("infra") :]:
        return "deny", "운영 인프라 파일은 수정할 수 없습니다"
    if "migrations" in parts:
        return "ask", "마이그레이션 파일입니다. 내용을 확인하세요"
    return None


CASES = [
    "/repo/.env",
    "/repo/.env.production",
    "/repo/.env.example",
    "/repo/src/orders/api.py",
    "/repo/secrets/stripe.key",
    "/repo/services/api/secrets/db.txt",
    "/repo/infra/prod/main.tf",
    "/repo/infra/staging/main.tf",
    "/repo/db/migrations/0002_add_refunds.sql",
    "C:\\repo\\secrets\\token.txt",
]

print(f"{'경로':<46} {'판정':<6} 이유")
print("-" * 86)
for path in CASES:
    result = decide(path)
    if result is None:
        print(f"{path:<46} {'allow':<6} 보호 대상이 아님")
    else:
        kind, reason = result
        print(f"{path:<46} {kind:<6} {reason}")

print("\n핵심: '/repo/secrets-old/key' 는 secrets/ 가 아니고,")
print("      '/repo/services/api/secrets/db.txt' 는 secrets/ 입니다.")
print("      문자열 접두사가 아니라 경로 조각으로 비교해야 하는 이유입니다.")
