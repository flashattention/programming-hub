"""MCP 서버 설정이 스코프별로 합쳐지는 방식과 환경 변수 확장을 재현합니다.

같은 이름의 서버가 여러 스코프에 있으면 가까운 스코프(local → project → user)가 이깁니다.
.mcp.json 의 ${VAR} 와 ${VAR:-기본값} 도 같은 규칙으로 펼칩니다.
"""

from __future__ import annotations

import re

USER = {
    "orders": {
        "type": "stdio",
        "command": "python3",
        "args": ["~/mcp/orders/server.py"],
        "env": {"ORDERS_FILE": "${ORDERS_FILE:-~/orders.json}"},
    }
}
PROJECT = {
    "orders": {
        "type": "stdio",
        "command": "python3",
        "args": ["mcp/server.py"],
        "env": {"ORDERS_FILE": "${ORDERS_FILE:-data/orders.json}"},
    },
    "issues": {
        "type": "http",
        "url": "https://mcp.example.com/issues",
        "headers": {"Authorization": "Bearer ${ISSUES_TOKEN}"},
    },
}
LOCAL = {
    "orders": {
        "type": "stdio",
        "command": "python3",
        "args": ["mcp/server.py"],
        "env": {"ORDERS_FILE": ".hub/my-orders.json"},
    }
}

ENV = {"ISSUES_TOKEN": "test-token-not-real"}

VAR = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(?::-([^}]*))?\}")


def expand(value: str, env: dict[str, str]) -> str:
    def repl(match: re.Match[str]) -> str:
        name, default = match.group(1), match.group(2)
        if name in env:
            return env[name]
        if default is not None:
            return default
        return "${" + name + "}"

    return VAR.sub(repl, value)


def expand_server(server: dict, env: dict[str, str]) -> dict:
    out = dict(server)
    if "args" in out:
        out["args"] = [expand(arg, env) for arg in out["args"]]
    if "env" in out:
        out["env"] = {key: expand(value, env) for key, value in out["env"].items()}
    if "headers" in out:
        out["headers"] = {key: expand(value, env) for key, value in out["headers"].items()}
    return out


def merge(*layers: dict[str, dict]) -> dict[str, dict]:
    result: dict[str, dict] = {}
    for layer in layers:          # 낮은 우선순위 → 높은 우선순위
        for name, server in layer.items():
            result[name] = {**result.get(name, {}), **server}
    return result


print("스코프 우선순위: local > project > user")
print("=" * 56)
merged = merge(USER, PROJECT, LOCAL)
for name, server in sorted(merged.items()):
    print(f"\n[{name}]")
    print("  합친 설정:", server)
    print("  펼친 설정:", expand_server(server, ENV))

print("\n없는 변수는?")
print("  ${MISSING_TOKEN} →", expand("Bearer ${MISSING_TOKEN}", ENV))
print("  ${MISSING:-기본값} →", expand("${MISSING:-기본값}", ENV))
print("\n.env 에 실제 토큰을 두고, .mcp.json 에는 ${ISSUES_TOKEN} 만 커밋합니다.")
