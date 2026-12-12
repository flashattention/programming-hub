"""예제 3: TLS 인증서의 만료·발급자·호스트명을 확인합니다.

외부 네트워크에 접속하지 않고, 강의에 포함된 데모 인증서(PEM)를 읽어 검사합니다.
실무에서는 같은 검사를 `openssl s_client` 로 서버에 연결해 수행합니다.

실행: python examples/03_tls_certificate.py
"""

from __future__ import annotations

import ssl
import tempfile
from datetime import datetime, timezone
from pathlib import Path

DEMO_CERT = """-----BEGIN CERTIFICATE-----
MIIDojCCAoqgAwIBAgIUZv7aMJUCd+2O5wgtmsWOGy7qHIMwDQYJKoZIhvcNAQEL
BQAwPTElMCMGA1UEAwwcYXBpLmhhbmJpdC1sb2dpc3RpY3MuZXhhbXBsZTEUMBIG
A1UECgwLSGFuYml0IERlbW8wHhcNMjYxMjEyMTQzMTMzWhcNMzYxMjA5MTQzMTMz
WjA9MSUwIwYDVQQDDBxhcGkuaGFuYml0LWxvZ2lzdGljcy5leGFtcGxlMRQwEgYD
VQQKDAtIYW5iaXQgRGVtbzCCASIwDQYJKoZIhvcNAQEBBQADggEPADCCAQoCggEB
ANqGjIq784o/mQJmNSml/dDkKq9mZ/pZcYsZp/frNVAqp0SdNtcVJNJuTv3L/UBu
fxsZS4PBl0zx/9y+JB2XCBcLsNHuvNGpg0ByuG+OvHPmgX+OEjD7VHbkV7Gm61N1
RVInx7BtMbVo4/6bXqgIby/DesUnxpCiTa+wOqZNxR0XnP3x4P8YFHGB2eRNDFZj
9pkTUb3K5hPoO7zNQEgnvw2nwaavRinY2ivw5fq3U8R4546Ot5DEialbHKWqJPBn
NpBjHA1LzevbmYRQJWQh39CvwqjOo2gKLoEHTHV2JIsANhpbHPFZLNynLNs7/33R
Cv4zB2MFHKb0ptpgOdqB7/0CAwEAAaOBmTCBljAdBgNVHQ4EFgQUOrvvQSx77U/v
rjDBzLw7Fz+23FkwHwYDVR0jBBgwFoAUOrvvQSx77U/vrjDBzLw7Fz+23FkwDwYD
VR0TAQH/BAUwAwEB/zBDBgNVHREEPDA6ghxhcGkuaGFuYml0LWxvZ2lzdGljcy5l
eGFtcGxlghoqLmhhbmJpdC1sb2dpc3RpY3MuZXhhbXBsZTANBgkqhkiG9w0BAQsF
AAOCAQEAzO2hnOmHoP19TZJ5WkZwBVJ3UXyc9m6PPapsVPOPMjeo/zYXiGb3cCIH
zRhqWcUUpWqBhpz/8sE50vrHiWhY2PDOM/uHqLARCjy7NWO9TW3K2cJlHGFOrGsn
7gMRW+EPf5NHWw24ZA6LM/LkS4NWzea7BbrX7HzFg0S/YQgUMQN5Kq0RR74qzex9
pCmPeSdGbEGbcBIMyQPUFurv8Mvh7e9WytaTi6bMDBWZeVid5vO6Fvcjb71Yuvs5
mnina2zPjAi1bP2tQfjM3Mew7Yf9+BlYDdSh4oQuR83N4r2WBDxNPoIQJB2Ip3RN
Yds9mhbwuDM8/7zzbVMzgriOHRaIHQ==
-----END CERTIFICATE-----
"""


def format_name(rdns) -> str:
    parts = []
    for rdn in rdns:
        parts.extend(f"{key}={value}" for key, value in rdn)
    return ", ".join(parts)


def hostname_matches(host: str, san: tuple[tuple[str, str], ...]) -> bool:
    """SAN 의 DNS 항목과 호스트명을 비교합니다. 와일드카드는 한 단계만 대체합니다."""
    host = host.lower().rstrip(".")
    for kind, value in san:
        if kind != "DNS":
            continue
        pattern = value.lower().rstrip(".")
        if pattern.startswith("*."):
            suffix = pattern[2:]
            head, dot, rest = host.partition(".")
            if dot and rest == suffix and head:
                return True
        elif host == pattern:
            return True
    return False


with tempfile.TemporaryDirectory() as tmp:
    pem_path = Path(tmp) / "server.pem"
    pem_path.write_text(DEMO_CERT, encoding="utf-8")

    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.load_verify_locations(cafile=str(pem_path))
    cert = ctx.get_ca_certs()[0]

print("=== 1. 인증서 기본 정보 ===")
print(f"- Subject  : {format_name(cert['subject'])}")
print(f"- Issuer   : {format_name(cert['issuer'])}")
print(f"- notBefore: {cert['notBefore']}")
print(f"- notAfter : {cert['notAfter']}")

san = tuple(cert.get("subjectAltName", ()))
print(f"- SAN      : {', '.join(f'{k}:{v}' for k, v in san) or '(없음)'}")
print("- SAN 이 없으면 CN 을 보지만, 현대 클라이언트는 SAN 을 신뢰합니다.")

print("\n=== 2. 만료까지 남은 기간 ===")
expires = ssl.cert_time_to_seconds(cert["notAfter"])
now = datetime.now(timezone.utc).timestamp()
days = (expires - now) / 86400
print(f"- 남은 일수: {days:.1f}일")
if days < 0:
    print("- 상태: 만료됨. 즉시 교체해야 합니다.")
elif days < 30:
    print("- 상태: 위험. 30일 안에 만료됩니다.")
elif days < 90:
    print("- 상태: 주의. 갱신 계획을 세웁니다.")
else:
    print("- 상태: 여유 있음. 만료 알림은 계속 유지합니다.")

print("\n=== 3. 호스트명 검증 ===")
for host in [
    "api.hanbit-logistics.example",
    "admin.hanbit-logistics.example",
    "deep.admin.hanbit-logistics.example",
    "hanbit-logistics.example",
]:
    ok = hostname_matches(host, san)
    print(f"- {host:42} {'일치' if ok else '불일치'}")
print("와일드카드 *.hanbit-logistics.example 은 한 단계 하위만 대체합니다.")

print("\n=== 4. 실제 서버 검사 명령(읽기용) ===")
print("openssl s_client -connect api.example.com:443 -servername api.example.com </dev/null \\")
print("  | openssl x509 -noout -subject -issuer -dates -ext subjectAltName")
print("사내 TLS 가로채기가 있으면 Issuer 가 사내 CA 로 바뀝니다. 검증을 끄지 말고 CA 를 신뢰합니다.")
