---
title: "DNS: 이름이 주소가 되기까지"
summary: "모든 통신의 첫 단계인 이름 해석을 배웁니다. DNS가 왜 계층형 분산 데이터베이스로 설계됐는지, 재귀 리졸버와 권한 서버가 어떻게 협력하는지, 레코드 종류와 TTL 캐싱이 장애와 배포에 어떤 영향을 주는지를 실제 dig 출력과 대형 장애 사례로 이해합니다."
duration: 50
level: 중급
tags: [network, dns, resolver, ttl, cname, doh, dig]
requiresKey: false
objectives:
  - 루트·TLD·권한 서버로 이어지는 DNS 계층과 재귀/반복 질의의 흐름을 추적할 수 있다
  - A·AAAA·CNAME·MX·TXT·NS 레코드의 용도와 CNAME의 제약을 설명할 수 있다
  - TTL과 부정 캐싱이 배포·장애 조치 속도에 주는 영향을 계산하고 TTL 전략을 세울 수 있다
  - dig 출력을 읽고 응답 코드(NOERROR·NXDOMAIN·SERVFAIL)로 문제 위치를 좁힐 수 있다
  - DNS가 단일 장애 지점이 되는 구조를 대형 장애 사례로 설명할 수 있다
---

## 왜 필요한가요?

2025년 10월 20일 새벽(미국 태평양 시간), AWS의 버지니아 북부 리전(us-east-1)에서 DynamoDB를 쓰는 서비스들이 일제히 실패하기 시작했습니다. DynamoDB 서버는 살아 있었습니다. 문제는 `dynamodb.us-east-1.amazonaws.com`이라는 **이름**이었습니다. AWS가 공개한 사후 보고서에 따르면, DynamoDB는 수백 대의 로드 밸런서 주소를 DNS 레코드로 관리하는 자동화 시스템을 쓰는데, 여기에 잠재해 있던 경쟁 조건(race condition) 때문에 오래된 계획이 새 계획을 덮어쓰고, 이어서 정리 작업이 그 계획을 지우면서 이 이름의 DNS 레코드가 **비어 버렸습니다.** 이름을 주소로 바꿀 수 없으니 클라이언트는 서버에 연결할 방법이 없었고, DynamoDB에 의존하는 EC2 인스턴스 시작과 네트워크 로드 밸런서까지 연쇄적으로 흔들려 전체 영향은 약 14시간 반 동안 이어졌습니다. 빈 레코드는 사람이 직접 고쳐야 했습니다.

[라우팅과 BGP](/courses/cs-network/01-foundations/05-routing-bgp)에서 본 2021년 페이스북 장애도 결국 "DNS 서버에 도달할 수 없다"는 형태로 나타났습니다. 개발자는 DNS를 "도메인 사면 설정해 주는 것" 정도로 생각하기 쉽지만, 현업에서 DNS는 배포(트래픽 전환), 장애 조치(failover), 서비스 디스커버리, 인증서 발급, 메일 위조 방지의 기반입니다. 그리고 문제가 생기면 "It's always DNS"라는 농담이 나올 만큼 자주 원인으로 지목됩니다. 이 강의에서는 DNS가 어떻게 동작하는지, 왜 그렇게 설계됐는지, 그리고 어디서 틀리는지를 봅니다.

## 핵심 개념 1: 왜 계층형 분산 데이터베이스인가

인터넷 초기(ARPANET)에는 모든 호스트 이름과 주소를 `HOSTS.TXT`라는 파일 하나에 적어 두고, 각 컴퓨터가 이 파일을 주기적으로 내려받았습니다. 호스트가 수백 대일 때는 괜찮았지만, 늘어날수록 세 가지가 무너졌습니다. 파일을 관리하는 한 곳에 모든 변경 요청이 몰렸고, 이름 충돌을 막을 수 없었고, 모든 컴퓨터가 전체 파일을 계속 내려받는 트래픽이 커졌습니다.

1987년 RFC 1034·1035로 표준화된 **DNS(Domain Name System)** 는 이 문제를 세 가지 설계로 풀었습니다.

| 설계 | 해결한 문제 |
|---|---|
| **계층형 이름 공간** — `www.example.com.`은 오른쪽부터 루트(`.`) → `com` → `example` → `www` | 이름 충돌. 각 단계의 관리자가 자기 아래만 책임집니다. |
| **위임(delegation)** — 상위 영역은 하위 영역을 맡은 서버의 목록(NS 레코드)만 갖고 있음 | 중앙 병목. `example.com`의 변경은 `com` 관리자를 거치지 않습니다. |
| **캐싱과 TTL** — 응답마다 "이만큼 기억해도 된다"는 유효 기간이 붙음 | 트래픽. 같은 질의가 매번 루트까지 가지 않습니다. |

이렇게 관리 권한이 나뉜 단위를 **영역(zone)** 이라고 하고, 영역의 원본 데이터를 가진 서버를 **권한 네임서버(authoritative nameserver)** 라고 합니다. 계층의 맨 위에는 **루트 서버**가 있습니다. 루트 서버는 A부터 M까지 13개의 이름(identity)으로 운영되지만, 서버가 13대인 것은 아닙니다. 각 이름은 [Anycast](/courses/cs-network/01-foundations/05-routing-bgp)로 전 세계 여러 곳에서 같은 주소를 광고하며, root-servers.org 기준 2026년 12월 현재 운영 중인 인스턴스는 2천 개가 넘습니다.

## 핵심 개념 2: 리졸버와 질의의 흐름

이름 해석에는 역할이 다른 세 주체가 있습니다.

- **스텁 리졸버(stub resolver)**: 애플리케이션 안(정확히는 OS 라이브러리)에서 "이 이름의 주소를 알려 줘"라고 묻기만 하는 쪽입니다. `getaddrinfo()`가 이 역할을 합니다.
- **재귀 리졸버(recursive resolver)**: 스텁의 질문을 받아 답을 끝까지 찾아다 주는 서버입니다. 통신사, 사내 DNS, `8.8.8.8`(Google), `1.1.1.1`(Cloudflare), 클라우드 VPC의 내장 리졸버가 여기에 해당합니다. 캐시를 가집니다.
- **권한 네임서버**: 자기 영역에 대해서만 확정된 답을 줍니다. 모르는 것은 "그건 저쪽에 물어보라"고 안내(referral)합니다.

스텁 → 재귀 리졸버 구간은 **재귀 질의**("답을 가져와 달라"), 재귀 리졸버 → 권한 서버 구간은 **반복 질의**("아는 만큼만 알려 달라")입니다. 캐시가 비어 있을 때의 흐름은 다음과 같습니다.

```mermaid
sequenceDiagram
    participant App as 앱의 스텁 리졸버
    participant R as 재귀 리졸버
    participant Root as 루트 서버
    participant TLD as com TLD 서버
    participant Auth as example.com 권한 서버
    App->>R: www.example.com 의 A 레코드는? (재귀)
    R->>Root: www.example.com A?
    Root-->>R: 모름. com 은 a.gtld-servers.net 등에 물어볼 것
    R->>TLD: www.example.com A?
    TLD-->>R: 모름. example.com 은 ns1.example.com 등에 물어볼 것
    R->>Auth: www.example.com A?
    Auth-->>R: 203.0.113.25, TTL 300
    R-->>App: 203.0.113.25 이며 캐시에 300초 보관
```

왜 역할을 이렇게 나눴을까요? 모든 단말이 직접 루트부터 반복 질의를 하면 캐시 효과가 단말 하나에 갇힙니다. 재귀 리졸버 하나를 수많은 사용자가 공유하면, 한 사람이 찾은 `com`의 NS 정보와 인기 사이트의 주소를 모두가 재사용합니다. 실제로 루트 서버까지 가는 질의는 드물고, 대부분은 재귀 리졸버의 캐시에서 끝납니다.

DNS 질의는 기본적으로 **UDP 53번 포트**를 씁니다. 질의와 응답이 각각 패킷 하나에 들어가는 짧은 교환이라, [TCP의 핸드셰이크](/courses/cs-network/02-transport/01-udp-tcp-basics) 왕복을 아끼는 편이 낫기 때문입니다. 응답이 너무 커서 잘리면(TC 비트) TCP로 다시 묻고, 영역 전체를 복제하는 전송(AXFR)은 처음부터 TCP를 씁니다. 그래서 방화벽에서 DNS용으로 UDP 53만 열면 큰 응답(DNSSEC 서명 등)에서 간헐적으로 실패합니다.

## 핵심 개념 3: 레코드 종류

권한 서버가 갖고 있는 데이터의 단위는 **리소스 레코드(resource record)** 입니다. 자주 만나는 것은 다음과 같습니다.

| 종류 | 담는 것 | 현업에서 쓰는 장면 |
|---|---|---|
| A / AAAA | IPv4 / IPv6 주소 | 서버·로드 밸런서의 주소 |
| CNAME | 다른 이름(별칭) | `www.shop.com` → `shop.cdn-provider.net` 처럼 CDN·SaaS에 연결 |
| NS | 이 영역을 맡은 권한 서버 | 도메인 등록 기관에서 DNS 사업자를 지정할 때 |
| MX | 메일을 받을 서버와 우선순위 | 메일 수신 |
| TXT | 임의 문자열 | 도메인 소유 증명, SPF·DKIM·DMARC(메일 위조 방지), 인증서 발급 검증 |
| SOA | 영역의 메타데이터(일련번호, 부정 캐싱 시간 등) | 부정 캐시의 TTL 결정 |
| SRV / HTTPS(SVCB) | 서비스의 호스트·포트, 지원 프로토콜 | 서비스 디스커버리, HTTP/3 지원 광고 |
| CAA | 이 도메인의 인증서를 발급할 수 있는 CA | 인증서 오발급 방지 |

### CNAME의 제약

CNAME은 "이 이름은 저 이름과 같다"는 뜻이라, CNAME이 있는 이름에는 **다른 레코드를 함께 둘 수 없습니다.** 그런데 영역의 꼭대기(apex), 즉 `shop.com` 자체에는 NS와 SOA가 반드시 있어야 합니다. 그래서 `shop.com`을 CNAME으로 CDN에 연결할 수 없습니다. DNS 사업자들은 이를 피하려고 ALIAS·ANAME·"CNAME 평탄화" 같은 비표준 기능을 제공합니다. 권한 서버가 대신 CNAME을 따라가 최종 A 레코드를 돌려주는 방식입니다. AWS Route 53의 별칭(alias) 레코드가 대표적입니다.

## 핵심 개념 4: 캐싱과 TTL

DNS가 확장된 비결인 캐싱은, 동시에 DNS 변경이 "느리게" 반영되는 원인입니다. 레코드의 **TTL(Time To Live)** 은 초 단위로, 리졸버가 이 답을 다시 묻지 않고 재사용할 수 있는 최대 시간입니다.

`dig`로 실제 응답을 보면 TTL이 줄어드는 모습을 볼 수 있습니다(읽기용 출력, 주소는 예시).

```text
$ dig www.example.com A

;; ->>HEADER<<- opcode: QUERY, status: NOERROR, id: 41872
;; flags: qr rd ra; QUERY: 1, ANSWER: 2, AUTHORITY: 0, ADDITIONAL: 1

;; ANSWER SECTION:
www.example.com.     212   IN  CNAME  www.example.com.cdn.example.net.
www.example.com.cdn.example.net. 17 IN A 203.0.113.25

;; Query time: 3 msec
;; SERVER: 10.0.0.2#53(10.0.0.2) (UDP)
```

- `status: NOERROR` — 정상 응답입니다.
- `flags`의 `rd`(재귀 요청)와 `ra`(재귀 가능)는 재귀 리졸버와 대화했다는 뜻이고, `aa`(권한 있는 응답)가 없으므로 이 답은 **캐시에서** 나왔습니다.
- `212`, `17`은 남은 TTL입니다. 원래 300초, 60초였던 값이 캐시에 머무는 동안 줄어든 것입니다.
- `Query time: 3 msec` — 캐시 적중이라 빠릅니다. 처음 질의라면 수십~수백 ms가 걸립니다.

권한 서버에 직접 물으면(`dig @ns1.example.com www.example.com`) `aa` 플래그와 원래 TTL이 보입니다. "리졸버의 답"과 "원본의 답"을 비교하는 것이 DNS 디버깅의 첫걸음입니다.

### TTL은 배포 속도의 상한이다

로드 밸런서를 새 것으로 바꾸려고 A 레코드를 수정했다고 합시다. TTL이 86,400초(하루)라면, 직전에 질의한 리졸버는 최대 하루 동안 옛 주소를 사용자에게 줍니다. 옛 로드 밸런서를 바로 끄면 그 사용자들은 장애를 겪습니다. 그래서 계획된 전환은 이렇게 합니다.

1. 전환 하루 전(기존 TTL 이상 전)에 TTL을 60초로 낮춘다.
2. 기존 TTL이 다 지나 모든 캐시가 짧은 TTL을 갖게 된 뒤 레코드를 바꾼다.
3. 옛 서버는 트래픽이 사라질 때까지 남겨 두고, 안정되면 TTL을 다시 올린다.

반대로 TTL을 항상 짧게 두면 리졸버의 캐시 효과가 줄어 질의 지연과 권한 서버 부하가 늘고, 권한 서버가 장애일 때 캐시가 버텨 주는 시간도 짧아집니다. 2016년 10월 21일 DNS 사업자 Dyn이 Mirai 봇넷의 대규모 DDoS 공격을 받았을 때, Dyn에 DNS를 맡긴 트위터·깃허브 같은 대형 서비스가 여러 지역에서 접속 불가가 됐습니다. 캐시에 남아 있던 기록이 만료되는 순서대로 사용자가 떨어져 나갔습니다.

| TTL | 장점 | 단점 | 어울리는 곳 |
|---|---|---|---|
| 짧게(30~60초) | 빠른 전환·장애 조치 | 질의 증가, 권한 서버 장애에 취약 | 헬스 체크 기반 failover, 전환 작업 중 |
| 중간(300~3,600초) | 균형 | 전환에 수 분~1시간 | 일반적인 서비스 레코드 |
| 길게(수 시간~하루) | 캐시 효과 최대, 장애 내성 | 변경 반영이 느림 | NS, MX 등 거의 안 바뀌는 레코드 |

> [!WARNING]
> TTL은 **상한**이지 보장이 아닙니다. 일부 리졸버와 클라이언트는 TTL을 무시하고 더 오래 캐시합니다. 예전 JVM은 보안 관리자가 켜져 있으면 DNS 결과를 영구 캐시했고, 커넥션 풀은 이미 맺어 둔 연결을 DNS와 무관하게 계속 씁니다. DNS 전환 뒤에도 옛 서버로 트래픽이 남아 있다면 [커넥션 풀의 최대 수명](/courses/cs-network/02-transport/03-sockets-io-models) 설정을 확인합니다.

### 부정 캐싱

"그런 이름은 없다"(NXDOMAIN)는 답도 캐시됩니다(RFC 2308). 기간은 영역 SOA 레코드의 마지막 값과 SOA의 TTL 중 작은 값입니다. 흔한 사고는 이렇습니다. 새 서비스의 레코드를 만들기 **전에** 누군가(또는 배포 스크립트, 헬스 체크)가 그 이름을 조회하면 NXDOMAIN이 캐시됩니다. 그 뒤에 레코드를 만들어도 부정 캐시가 만료될 때까지 "레코드를 만들었는데 안 보인다"는 상황이 됩니다. 레코드를 먼저 만들고 그 다음에 조회하는 순서를 지키는 것이 해법입니다.

## 핵심 개념 5: 응답 코드로 문제 위치 좁히기

DNS 문제는 응답 코드만 봐도 절반은 위치가 정해집니다.

| 결과 | 의미 | 의심할 곳 |
|---|---|---|
| `NOERROR` + 답 있음 | 정상 | 주소가 기대와 다르면 캐시·TTL, 분할 DNS |
| `NOERROR` + 답 없음(NODATA) | 이름은 있지만 그 종류의 레코드는 없음 | AAAA만 없거나 A만 없음, 레코드 종류 착오 |
| `NXDOMAIN` | 이름 자체가 없음 | 오타, 레코드 미생성, 부정 캐시, 검색 도메인 |
| `SERVFAIL` | 리졸버가 답을 얻지 못함 | 권한 서버 장애·도달 불가, DNSSEC 검증 실패, 위임 오류 |
| `REFUSED` | 서버가 답을 거부 | 그 서버가 재귀를 허용하지 않음, 접근 제어 |
| 타임아웃 | 응답 없음 | 방화벽(UDP/TCP 53), 리졸버 과부하 |

`dig +trace www.example.com`은 재귀 리졸버의 캐시를 쓰지 않고 루트부터 위임을 직접 따라가므로, 어느 단계에서 끊기는지 보여 줍니다.

### 쿠버네티스의 ndots 함정

쿠버네티스 파드의 `/etc/resolv.conf`에는 보통 `search default.svc.cluster.local svc.cluster.local cluster.local`과 `options ndots:5`가 들어 있습니다. 점이 5개 미만인 이름은 "짧은 이름"으로 보고 검색 도메인을 먼저 붙여 본다는 뜻입니다. 그래서 파드에서 `api.payments.com`(점 2개)을 조회하면 `api.payments.com.default.svc.cluster.local` 등 검색 도메인 조합을 차례로 묻고(각각 A와 AAAA로) 모두 NXDOMAIN을 받은 뒤에야 원래 이름을 묻습니다. 외부 API를 많이 부르는 서비스에서 DNS 질의가 수 배로 늘고 지연이 생기는 원인입니다. 이름 끝에 점을 붙여 완전한 이름(`api.payments.com.`)으로 쓰거나 `ndots` 값을 낮춰 해결합니다.

## 핵심 개념 6: DNS의 보안과 프라이버시

원래 DNS는 평문 UDP이고 응답에 서명이 없습니다. 그래서 두 가지 문제가 있습니다.

- **위조(스푸핑)**: 공격자가 진짜 응답보다 먼저 가짜 응답을 리졸버에 넣으면 캐시가 오염됩니다(캐시 포이즈닝). 질의 ID와 출발 포트를 무작위화해 어렵게 만들었고, 근본 대책은 **DNSSEC**입니다. DNSSEC은 레코드에 전자 서명을 붙이고 루트부터 신뢰 사슬을 이어 리졸버가 응답의 진위를 검증하게 합니다. 다만 설정 실수(서명 만료, 키 교체 실패)가 곧바로 SERVFAIL 장애가 되는 운영 부담 때문에 보급이 더딥니다.
- **도청**: 질의 내용이 평문이라 경로상의 누구나 사용자가 어떤 사이트에 가는지 볼 수 있습니다. **DoT(DNS over TLS, RFC 7858)** 와 **DoH(DNS over HTTPS, RFC 8484)** 가 리졸버까지의 구간을 암호화합니다. 브라우저가 DoH로 OS 설정과 다른 리졸버를 쓰면 사내 분할 DNS(내부 전용 이름)가 해석되지 않는 문제가 생기기도 합니다.

DNSSEC은 "답이 진짜인가"(무결성), DoT·DoH는 "누가 엿보는가"(기밀성)를 다룹니다. 서로 대체 관계가 아닙니다. 암호화와 서명의 원리는 [TLS와 PKI](/courses/cs-network/03-application/04-tls-pki)에서 자세히 봅니다.

## 실무에서는

**DNS를 단일 장애 지점으로 만들지 않습니다.** 권한 DNS를 한 사업자에만 맡기면 그 사업자의 장애가 곧 내 장애입니다. Dyn 사건 이후 대형 서비스들은 NS 레코드에 서로 다른 두 사업자의 서버를 함께 올리는 멀티 프로바이더 구성을 쓰기도 합니다. 대신 두 곳의 레코드를 동기화하는 자동화가 필요합니다.

**DNS 자동화는 가장 위험한 자동화 중 하나입니다.** 도입부의 AWS 장애처럼 레코드를 프로그램이 관리하면, 버그 하나가 이름 전체를 지울 수 있습니다. 변경 전 검증(빈 레코드 집합 금지 같은 불변식), 단계적 적용, 수동 복구 절차를 준비합니다.

**애플리케이션의 DNS 캐시를 알고 씁니다.** 언어 런타임과 HTTP 클라이언트마다 DNS 캐시 정책이 다릅니다. 장시간 실행되는 프로세스가 시작할 때 한 번 해석한 주소를 영원히 쓰면, 로드 밸런서 주소가 바뀌었을 때 혼자 옛 주소로 계속 연결합니다.

**자주 쓰는 명령.**

| 목적 | 명령 |
|---|---|
| 기본 조회 | `dig example.com A`, `dig example.com AAAA +short` |
| 특정 리졸버·권한 서버에 직접 질의 | `dig @1.1.1.1 example.com`, `dig @ns1.example.com example.com` |
| 위임 경로 추적 | `dig +trace example.com` |
| 역방향 조회 | `dig -x 203.0.113.25` |
| 영역의 NS·SOA 확인 | `dig example.com NS`, `dig example.com SOA` |

## 정리

- DNS는 `HOSTS.TXT`의 중앙 집중 문제를 계층형 이름 공간, 위임, 캐싱으로 해결한 분산 데이터베이스입니다.
- 스텁 리졸버는 재귀 리졸버에 재귀 질의를 하고, 재귀 리졸버는 루트 → TLD → 권한 서버로 반복 질의하며 결과를 캐시합니다.
- CNAME은 다른 레코드와 공존할 수 없어 영역 꼭대기에 쓸 수 없고, 사업자별 별칭 기능으로 우회합니다.
- TTL은 캐시 효과와 변경 반영 속도의 교환입니다. 전환 전에 TTL을 미리 낮추고, NXDOMAIN도 캐시된다는 점을 기억합니다.
- 응답 코드(NXDOMAIN·SERVFAIL·NODATA)와 `aa` 플래그로 문제가 캐시인지, 원본인지, 경로인지 좁힙니다.

## 다음 강의 예고

이름을 주소로 바꿨으니 이제 연결을 맺고 요청을 보낼 차례입니다. 다음 강의 [HTTP/1.1](/courses/cs-network/03-application/02-http1)에서는 웹의 거의 모든 통신이 따르는 메시지 구조와 메서드·상태 코드, 캐싱과 쿠키를 다룹니다.

## 더 읽을거리

- [RFC 1034 — Domain Names: Concepts and Facilities](https://www.rfc-editor.org/rfc/rfc1034), [RFC 1035 — Implementation and Specification](https://www.rfc-editor.org/rfc/rfc1035)
- [RFC 2308 — Negative Caching of DNS Queries](https://www.rfc-editor.org/rfc/rfc2308)
- [RFC 7858 — DNS over TLS](https://www.rfc-editor.org/rfc/rfc7858), [RFC 8484 — DNS over HTTPS](https://www.rfc-editor.org/rfc/rfc8484)
- [Root Server Technical Operations — 루트 서버 인스턴스 현황](https://root-servers.org/)
- [AWS — Summary of the Amazon DynamoDB Service Disruption in the Northern Virginia (US-EAST-1) Region (2025년 10월)](https://aws.amazon.com/message/101925/)
- [Dyn DDoS 공격 관련 보도 (2016년 10월)](https://www.channelfutures.com/security/dyn-ddos-attack-involved-10s-of-millions-of-ip-addresses)
