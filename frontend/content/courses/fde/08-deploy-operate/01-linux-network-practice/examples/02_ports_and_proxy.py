"""예제 2: 포트와 프록시 우회 규칙을 코드로 확인합니다.

- URL 에서 호스트·포트를 분리합니다(기본 포트 포함).
- 같은 로컬 포트에 두 번 바인딩해 EADDRINUSE 를 재현합니다(외부 통신 없음).
- NO_PROXY 규칙으로 직결/프록시 경유를 판정합니다.

실행: python examples/02_ports_and_proxy.py
"""

from __future__ import annotations

import errno
import ipaddress
import socket
from urllib.parse import urlparse

DEFAULT_PORTS = {"http": 80, "https": 443}


def endpoint(url: str) -> tuple[str, int]:
    """URL 을 (호스트, 포트) 로 바꿉니다. 포트가 없으면 스킴의 기본값을 씁니다."""
    parsed = urlparse(url)
    if not parsed.hostname:
        raise ValueError(f"호스트가 없는 URL: {url}")
    return parsed.hostname.lower(), parsed.port or DEFAULT_PORTS.get(parsed.scheme, 0)


def no_proxy_match(host: str, port: int, entries: str) -> bool:
    """NO_PROXY 목록과 (host, port) 가 일치하는지 판정합니다.

    지원 규칙
    - "*": 모두 우회
    - ".example.com": example.com 과 모든 하위 도메인
    - "example.com": 정확히 그 호스트만
    - "example.com:8080": 호스트와 포트가 모두 맞을 때
    - "10.0.0.0/8": IP 가 대역에 속할 때
    """
    host = host.lower().strip(".")
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        ip = None

    for raw in entries.split(","):
        rule = raw.strip().lower()
        if not rule:
            continue
        if rule == "*":
            return True

        rule_host, rule_port = rule, None
        if rule.count(":") == 1:
            rule_host, port_text = rule.split(":", 1)
            if port_text.isdigit():
                rule_port = int(port_text)

        if rule_port is not None and rule_port != port:
            continue

        if "/" in rule_host and ip is not None:
            try:
                if ip in ipaddress.ip_network(rule_host, strict=False):
                    return True
            except ValueError:
                pass
            continue

        if rule_host.startswith("."):
            base = rule_host[1:].strip(".")
            if host == base or host.endswith("." + base):
                return True
        elif host == rule_host.strip("."):
            return True
    return False


def pick_proxy(url: str, env: dict[str, str]) -> str | None:
    """환경 변수 우선순위에 따라 사용할 프록시를 고릅니다. 우회 대상이면 None."""
    host, port = endpoint(url)
    scheme = urlparse(url).scheme
    no_proxy = env.get("NO_PROXY") or env.get("no_proxy") or ""
    if no_proxy_match(host, port, no_proxy):
        return None

    if scheme == "https":
        return env.get("HTTPS_PROXY") or env.get("https_proxy") or env.get("ALL_PROXY") or env.get("all_proxy")
    return env.get("HTTP_PROXY") or env.get("http_proxy") or env.get("ALL_PROXY") or env.get("all_proxy")


print("=== 1. URL 분해 ===")
for url in [
    "https://api.partner.example/health",
    "https://api.partner.example:8443/health",
    "http://127.0.0.1:8000/metrics",
]:
    host, port = endpoint(url)
    print(f"- {url:45} -> {host}:{port}")

print("\n=== 2. 로컬 포트 바인딩 (EADDRINUSE 재현) ===")
first = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
first.bind(("127.0.0.1", 0))
first.listen(1)
port = first.getsockname()[1]
print(f"- 127.0.0.1:{port} 에 첫 번째 소켓이 listen 중")
second = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
try:
    second.bind(("127.0.0.1", port))
except OSError as exc:
    if exc.errno == errno.EADDRINUSE:
        print(f"- 두 번째 bind 실패: EADDRINUSE (포트 {port} 는 이미 사용 중)")
    else:
        print(f"- 예상 밖 오류: {exc}")
finally:
    second.close()
first.close()
check = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
check.bind(("127.0.0.1", port))
print(f"- 첫 소켓을 닫은 뒤에는 같은 포트에 다시 bind 성공")
check.close()

print("\n=== 3. NO_PROXY 판정 ===")
env = {
    "HTTPS_PROXY": "http://proxy.corp.example:8080",
    "HTTP_PROXY": "http://proxy.corp.example:8080",
    "NO_PROXY": "localhost,127.0.0.1,.corp.example,10.20.0.0/16",
}
for url in [
    "https://api.partner.example/health",
    "https://api.corp.example/health",
    "https://corp.example/health",
    "http://127.0.0.1:8000/metrics",
    "http://10.20.5.9:9000/metrics",
    "https://192.168.1.5/health",
]:
    chosen = pick_proxy(url, env)
    route = "직결" if chosen is None else f"프록시 {chosen}"
    print(f"- {url:40} -> {route}")

print("\n프록시 환경 변수가 설정돼 있어도 NO_PROXY 에 걸리면 직접 연결합니다.")
print("브라우저는 PAC 파일을 실행하지만 서버의 curl·Python 은 PAC 를 해석하지 않습니다.")
