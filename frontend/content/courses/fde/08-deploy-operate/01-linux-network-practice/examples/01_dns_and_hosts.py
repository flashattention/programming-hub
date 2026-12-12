"""예제 1: 이름이 IP가 되는 과정을 관찰합니다.

- 실제 시스템 해석기(getaddrinfo)로 localhost 를 조회합니다.
- 저장해 둔 dig 출력에서 A/CNAME/TTL 을 파싱합니다.
- /etc/hosts 와 /etc/resolv.conf 의 search domain 이 해석에 어떻게 끼어드는지 봅니다.

실행: python examples/01_dns_and_hosts.py
"""

from __future__ import annotations

import socket
from pathlib import Path

DIG_OUTPUT = """
; <<>> DiG 9.18 <<>> api.hanbit-logistics.example A
;; QUESTION SECTION:
;api.hanbit-logistics.example.	IN	A

;; ANSWER SECTION:
api.hanbit-logistics.example.	300	IN	CNAME	edge.hanbit-cdn.example.
edge.hanbit-cdn.example.	60	IN	A	203.0.113.10
edge.hanbit-cdn.example.	60	IN	A	203.0.113.11

;; Query time: 18 msec
;; SERVER: 10.20.0.2#53(10.20.0.2)
"""


def parse_dig(text: str) -> list[tuple[str, int, str, str]]:
    """dig 출력의 ANSWER SECTION 을 (이름, TTL, 타입, 값) 으로 바꿉니다."""
    records: list[tuple[str, int, str, str]] = []
    in_answer = False
    for line in text.splitlines():
        if line.startswith(";; ANSWER SECTION"):
            in_answer = True
            continue
        if in_answer and (not line.strip() or line.startswith(";;")):
            if records:
                break
            continue
        if not in_answer:
            continue
        parts = line.split()
        if len(parts) >= 5 and parts[2] == "IN":
            records.append((parts[0].rstrip("."), int(parts[1]), parts[3], parts[4].rstrip(".")))
    return records


print("=== 1. 시스템 해석기로 localhost 조회 ===")
seen = set()
for family, _, _, _, sockaddr in socket.getaddrinfo("localhost", 443, type=socket.SOCK_STREAM):
    key = (family.name, sockaddr[0])
    if key not in seen:
        seen.add(key)
        print(f"- {family.name:6} {sockaddr[0]}")

print("\n=== 2. dig 출력 파싱 (외부 DNS 응답을 저장한 것) ===")
records = parse_dig(DIG_OUTPUT)
for name, ttl, rtype, value in records:
    print(f"- {name:32} {rtype:5} {value:15} TTL {ttl}s")

print("\n=== 3. CNAME 사슬과 TTL 해석 ===")
by_name: dict[str, list[tuple[int, str, str]]] = {}
for name, ttl, rtype, value in records:
    by_name.setdefault(name, []).append((ttl, rtype, value))

name = "api.hanbit-logistics.example"
while name in by_name:
    ttl, rtype, value = by_name[name][0]
    print(f"- {name} --{rtype}--> {value} (TTL {ttl}s)")
    if rtype == "CNAME":
        name = value
        continue
    addresses = [v for _, t, v in by_name[name] if t == "A"]
    if len(addresses) > 1:
        print(f"  같은 이름의 A 레코드 {len(addresses)}개: {', '.join(addresses)}")
    shortest = min(t for t, _, _ in by_name[name])
    print(f"  가장 짧은 TTL {shortest}s → 그 시점에 다시 질의합니다.")
    break
print("여러 A 레코드는 클라이언트가 순서를 골라 사용합니다. 일부만 방화벽에 허용하면 간헐적 실패가 납니다.")

print("\n=== 4. 로컬 설정 파일 ===")
hosts = Path("/etc/hosts")
if hosts.exists():
    lines = [ln.strip() for ln in hosts.read_text(errors="replace").splitlines()]
    local = [ln for ln in lines if ln and not ln.startswith("#") and "localhost" in ln]
    print("/etc/hosts 의 localhost 항목:")
    for ln in local[:3]:
        print(f"  {ln}")

resolv = Path("/etc/resolv.conf")
if resolv.exists():
    for ln in resolv.read_text(errors="replace").splitlines():
        if ln.startswith(("nameserver", "search", "options")):
            print(f"/etc/resolv.conf: {ln}")

print("\n=== 5. search domain 이 붙는 방식 ===")
short = "hanbit-api"
for suffix in ["corp.example", "hanbit.co.kr"]:
    print(f"- {short} + {suffix} -> {short}.{suffix} (FQDN 이 아니면 접미사가 붙을 수 있음)")
print("장애 분석에서는 짧은 이름과 FQDN 을 구분해 질의합니다.")
