"""과제: 고객망 네트워크 진단 도우미를 완성하세요.

고객사마다 프록시와 DNS 구성이 달라서, 같은 서비스가 어떤 곳에서는 되고 어떤 곳에서는
안 됩니다. 아래 두 함수를 완성하면 진단 결과를 일관된 말로 정리할 수 있습니다.

1) no_proxy_match(host, port, entries)
   - entries 는 쉼표로 구분된 NO_PROXY 목록입니다.
   - "*" 는 모두 우회합니다.
   - ".example.com" 은 example.com 과 모든 하위 도메인을 우회합니다.
   - "example.com" 은 정확히 그 호스트만 우회합니다(하위 도메인 제외).
   - "example.com:8080" 은 호스트와 포트가 모두 맞을 때만 우회합니다.
   - "10.0.0.0/8" 은 IP 가 대역에 속할 때 우회합니다.
   - 호스트 비교는 대소문자를 구분하지 않습니다.

2) classify_failure(exit_code, stderr)
   - curl 의 종료 코드와 메시지를 보고 실패 계층을 돌려줍니다.
   - 반환값: "ok", "dns", "tcp", "tls", "proxy", "http", "unknown" 중 하나
   - 0 → "ok"
   - 6 또는 "Could not resolve host" → "dns"
   - 7, 28 또는 "Connection refused"/"timed out" → "tcp"
   - 35, 60 또는 "certificate"/"SSL" → "tls"
   - 5, 56 또는 "proxy"/"CONNECT tunnel" → "proxy"
   - 22 또는 "returned error" → "http"
   - 그 밖에는 "unknown"

실행: python exercise.py
정답: solution.py
"""

from __future__ import annotations

import ipaddress


def no_proxy_match(host: str, port: int, entries: str) -> bool:
    # TODO: 규칙을 하나씩 해석하세요. 대역은 ipaddress.ip_network 를 씁니다.
    raise NotImplementedError("no_proxy_match 를 구현하세요")


def classify_failure(exit_code: int, stderr: str) -> str:
    # TODO: 종료 코드와 메시지를 보고 계층을 고르세요.
    raise NotImplementedError("classify_failure 를 구현하세요")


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
