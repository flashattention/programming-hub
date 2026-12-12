"""과제 정답: 고객망 네트워크 진단 도우미.

1) no_proxy_match(host, port, entries)
2) classify_failure(exit_code, stderr)

실행: python solution.py
"""

from __future__ import annotations

import ipaddress


def no_proxy_match(host: str, port: int, entries: str) -> bool:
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
            maybe_host, maybe_port = rule.split(":", 1)
            if maybe_port.isdigit():
                rule_host, rule_port = maybe_host, int(maybe_port)
        if rule_port is not None and rule_port != port:
            continue

        if "/" in rule_host:
            if ip is None:
                continue
            try:
                if ip in ipaddress.ip_network(rule_host, strict=False):
                    return True
            except ValueError:
                continue
            continue

        if rule_host.startswith("."):
            base = rule_host[1:].strip(".")
            if host == base or host.endswith("." + base):
                return True
        elif host == rule_host.strip("."):
            return True
    return False


def classify_failure(exit_code: int, stderr: str) -> str:
    message = stderr.lower()
    if exit_code == 0:
        return "ok"
    if exit_code == 6 or "could not resolve host" in message:
        return "dns"
    if exit_code in (7, 28) or "connection refused" in message or "timed out" in message:
        return "tcp"
    if exit_code in (35, 60) or "certificate" in message or "ssl" in message:
        return "tls"
    if exit_code in (5, 56) or "proxy" in message or "connect tunnel" in message:
        return "proxy"
    if exit_code == 22 or "returned error" in message:
        return "http"
    return "unknown"


if __name__ == "__main__":
    try:
        # ---- 자가 채점: NO_PROXY
        assert no_proxy_match("api.corp.example", 443, "localhost,.corp.example") is True, \
            ".corp.example 은 하위 도메인을 우회해야 합니다"
        assert no_proxy_match("corp.example", 443, ".corp.example") is True, \
            "앞에 점이 붙은 규칙은 apex 도메인도 우회합니다"
        assert no_proxy_match("API.CORP.EXAMPLE", 443, ".corp.example") is True, \
            "호스트 비교는 대소문자를 구분하지 않습니다"
        assert no_proxy_match("api.partner.example", 443, "localhost,.corp.example") is False, \
            "목록에 없는 호스트는 프록시를 경유해야 합니다"
        assert no_proxy_match("api.corp.example", 443, "api.corp.example:8443") is False, \
            "포트가 다른 규칙은 적용되면 안 됩니다"
        assert no_proxy_match("api.corp.example", 8443, "api.corp.example:8443") is True, \
            "호스트와 포트가 모두 맞으면 우회합니다"
        assert no_proxy_match("api.corp.example", 443, "corp.example") is False, \
            "점 없는 규칙은 정확히 그 호스트만 우회합니다"
        assert no_proxy_match("10.20.5.9", 443, "10.20.0.0/16") is True, \
            "CIDR 대역에 속하는 IP 는 우회합니다"
        assert no_proxy_match("192.168.1.5", 443, "10.20.0.0/16") is False, \
            "대역 밖의 IP 는 우회하면 안 됩니다"
        assert no_proxy_match("anything.example", 80, "*") is True, \
            "* 는 모든 호스트를 우회합니다"

        # ---- 자가 채점: 실패 계층 분류
        cases = [
            (0, "", "ok"),
            (6, "curl: (6) Could not resolve host: api.hanbit.co.kr", "dns"),
            (7, "curl: (7) Failed to connect: Connection refused", "tcp"),
            (28, "curl: (28) Connection timed out after 10001 ms", "tcp"),
            (35, "curl: (35) error:0A000410:SSL routines::ssl/tls alert handshake failure", "tls"),
            (60, "curl: (60) SSL certificate problem: certificate has expired", "tls"),
            (56, "curl: (56) CONNECT tunnel failed, response 403", "proxy"),
            (5, "curl: (5) Could not resolve proxy: proxy.corp.example", "proxy"),
            (22, "curl: (22) The requested URL returned error: 500", "http"),
        ]
        for code, message, expected in cases:
            got = classify_failure(code, message)
            assert got == expected, f"종료 코드 {code} 는 '{expected}' 여야 하는데 '{got}' 입니다"

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
