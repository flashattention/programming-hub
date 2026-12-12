"""설정 파일 다섯 층을 합쳐 최종 설정을 계산합니다.

공식 문서(settings#settings-precedence)의 규칙
- 같은 키는 높은 층의 값이 이긴다: 관리형 > --settings > 로컬 > 프로젝트 > 사용자
- permissions.allow 같은 목록은 덮어쓰지 않고 합친다
(관리형 우선의 예외 키, 모델 목록 키의 특수 규칙 등은 생략했습니다.)
"""

import json

LAYERS = [  # 낮은 층 → 높은 층
    ("user      ~/.claude/settings.json", {
        "spinnerTipsEnabled": False,
        "model": "sonnet",
        "permissions": {"allow": ["Bash(npm run lint)"], "deny": ["Read(~/.aws/**)"]},
    }),
    ("project   .claude/settings.json", {
        "spinnerTipsEnabled": True,
        "env": {"TZ": "UTC"},
        "permissions": {"allow": ["Bash(pnpm test *)"], "ask": ["Bash(git push *)"], "deny": ["Read(.env)"]},
    }),
    ("local     .claude/settings.local.json", {
        "spinnerTipsEnabled": False,
        "permissions": {"allow": ["Bash(git push *)"]},  # "Yes, and don't ask again" 으로 저장된 규칙
    }),
    ("cli       --settings", {}),
    ("managed   managed-settings.json", {
        "permissions": {"deny": ["Bash(curl *)"]},
    }),
]


def merge(low: dict, high: dict) -> dict:
    out = dict(low)
    for key, value in high.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = merge(out[key], value)
        elif isinstance(value, list) and isinstance(out.get(key), list):
            out[key] = out[key] + [v for v in value if v not in out[key]]  # 목록은 합친다
        else:
            out[key] = value  # 스칼라는 높은 층이 이긴다
    return out


effective: dict = {}
for name, layer in LAYERS:
    effective = merge(effective, layer)
    print(f"+ {name:<40} → spinnerTipsEnabled = {effective.get('spinnerTipsEnabled')}")

print("\n== 최종 설정 ==")
print(json.dumps(effective, ensure_ascii=False, indent=2))


def decide(command: str) -> str:
    """합쳐진 규칙으로 판정. 층이 아니라 deny → ask → allow 순서가 결과를 정한다."""
    perms = effective["permissions"]
    for kind in ("deny", "ask", "allow"):
        for rule in perms.get(kind, []):
            body = rule.removeprefix("Bash(").removesuffix(")")
            if rule.startswith("Bash(") and (command == body.removesuffix(" *") or (body.endswith(" *") and command.startswith(body[:-1]))):
                return f"{kind:5} ← {rule}"
    return "기본 (권한 모드가 결정)"


print("\n== 판정 ==")
for cmd in ("git push origin main", "pnpm test src/orders", "curl https://example.com", "npm run lint"):
    print(f"{cmd:<26} {decide(cmd)}")

print("\n관찰 포인트")
print("- spinnerTipsEnabled 는 로컬 층의 false 가 프로젝트의 true 를 이겼습니다.")
print("- 로컬에 저장된 git push allow 는 프로젝트의 ask 를 이기지 못합니다 (ask 가 먼저 평가).")
print("- 관리형 deny 는 다른 층이 아무리 allow 해도 풀 수 없습니다.")
