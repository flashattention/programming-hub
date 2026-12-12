---
title: "서버와 네트워크 실전: DNS·TLS·포트·프록시"
summary: "우리 랩에서는 잘 되던 서비스가 고객망에 들어가면 연결되지 않는 이유를 계층별로 추적합니다. DNS 해석, TCP 포트와 방화벽, TLS 인증서와 SNI, 프록시와 NO_PROXY 규칙을 코드와 명령으로 확인하고, '고객망에서 안 돼요'를 증거로 좁히는 진단 순서를 익힙니다."
duration: 60
level: 중급
tags: [linux, network, dns, tls, proxy, troubleshooting]
requiresKey: false
objectives:
  - 네트워크 실패를 DNS·TCP·TLS·HTTP·프록시 계층으로 구분하고 각 계층의 확인 명령을 고를 수 있다
  - DNS 레코드와 해석 순서(/etc/hosts, search domain, split-horizon)를 읽고 장애 원인을 판단할 수 있다
  - 포트가 닫힌 경우와 방화벽에 막힌 경우를 구분하고 방화벽 요청서에 필요한 정보를 정리할 수 있다
  - TLS 인증서 체인·호스트명(SAN)·만료를 확인하고 사내 프록시 CA 문제를 진단할 수 있다
  - 프록시 환경 변수와 NO_PROXY 규칙을 코드로 구현해 프록시 우회 실패를 재현·수정할 수 있다
---

## 왜 필요한가요?

한빛물류의 배송 조회 서비스를 고객사 내부망에 설치했습니다. 우리 사무실에서는 모든 테스트가 통과했습니다. 그런데 설치 다음 날 고객 담당자에게서 연락이 왔습니다.

> "브라우저에서 `https://hanbit-api.hanbit.co.kr` 을 열면 계속 기다리다가 실패합니다. 서버는 살아 있는데요."

우리는 브라우저가 아니라 서버에서 `curl` 을 실행해 달라고 했고, 이런 결과를 받았습니다.

```text
$ curl -v https://hanbit-api.hanbit.co.kr/health
* Uses proxy env variable HTTPS_PROXY == 'http://proxy.hanbit.co.kr:8080'
* CONNECT hanbit-api.hanbit.co.kr:443
* Received HTTP code 403 from proxy after CONNECT
* Closing connection 0
curl: (56) CONNECT tunnel failed, response 403
```

원인은 코드가 아니었습니다. 고객망은 외부로 나가는 트래픽을 모두 프록시로 보내는데, 그 프록시가 우리 도메인을 허용 목록에 넣지 않았던 것입니다. 다른 고객사에서는 DNS 접미사가 자동으로 붙어 `hanbit-api` 가 `hanbit-api.corp.example` 로 해석되기도 하고, 어떤 곳에서는 TLS를 가로채는 장비 때문에 인증서 오류가 납니다.

이런 문제는 애플리케이션 로그에 남지 않습니다. **네트워크 계층을 하나씩 확인하지 않으면 원인을 찾을 수 없습니다.** 이 강의는 "고객망에서 안 돼요"를 받았을 때 30분 안에 원인 후보를 좁히는 방법을 다룹니다.

## 핵심 개념 1: 요청 하나에 다섯 계층이 있다

`https://` 요청 하나에는 최소 다섯 단계가 있습니다. 어느 단계에서 멈췄는지 알면 확인할 곳이 줄어듭니다.

```mermaid
flowchart TD
    A[URL 입력] --> B{DNS 해석 성공?}
    B -- 아니오 --> B1[DNS 계층<br/>이름 오타·검색 도메인·사내 DNS]
    B -- 예 --> C{TCP 연결 성공?}
    C -- 아니오 --> C1[TCP 계층<br/>포트·방화벽·프록시·라우팅]
    C -- 예 --> D{TLS 핸드셰이크 성공?}
    D -- 아니오 --> D1[TLS 계층<br/>인증서·SNI·CA 신뢰·시간]
    D -- 예 --> E{HTTP 응답 정상?}
    E -- 4xx/5xx --> E1[HTTP·앱 계층<br/>인증·라우팅·서버 오류]
    E -- 예 --> F[정상]
```

`curl` 의 종료 코드는 어느 계층에서 멈췄는지 알려 줍니다.

| 종료 코드 | 의미 | 먼저 볼 곳 |
|---|---|---|
| 6 | 호스트 이름을 해석하지 못함 | DNS, `/etc/hosts`, search domain |
| 7 | 연결 거부 | 서버가 그 포트에서 듣는지, 잘못된 포트 |
| 28 | 시간 초과 | 방화벽, 라우팅, 프록시, 상대 서버 과부하 |
| 35 | TLS 핸드셰이크 실패 | 프로토콜 버전, SNI, 인증서 |
| 60 | 인증서 검증 실패 | CA 신뢰 저장소, 만료, 호스트명 |
| 5 | 프록시 이름 해석 실패 | 프록시 설정 |
| 56 | 응답 수신 실패(프록시 CONNECT 거부 포함) | 프록시 허용 목록, 중간 장비 |
| 22 | HTTP 4xx/5xx (`--fail` 사용 시) | 애플리케이션·인증 |

진단의 원칙은 두 가지입니다. 첫째, **낮은 계층부터 확인합니다.** DNS가 틀렸는데 TLS를 들여다보면 시간만 버립니다. 둘째, **한 번에 하나만 바꿉니다.** 프록시 설정과 DNS를 동시에 바꾸면 무엇이 효과가 있었는지 알 수 없습니다.

> [!TIP]
> 장애를 재현할 때는 `curl -v --max-time 10` 처럼 시간 상한을 둡니다. 상한이 없으면 방화벽이 패킷을 조용히 버릴 때 명령이 수십 초씩 멈춰 조사가 느려집니다.

## 핵심 개념 2: DNS — 이름이 주소가 되는 과정

DNS는 이름을 IP 주소로 바꾸는 분산 데이터베이스입니다. 실무에서 자주 보는 레코드는 다음과 같습니다.

| 레코드 | 뜻 | 예 |
|---|---|---|
| `A` | 이름 → IPv4 주소 | `api.example.com → 203.0.113.10` |
| `AAAA` | 이름 → IPv6 주소 | `api.example.com → 2001:db8::10` |
| `CNAME` | 다른 이름의 별칭 | `api.example.com → lb-123.elb.amazonaws.com` |
| `MX` | 메일 서버 | `example.com → mail.example.com` |
| `TXT` | 임의 텍스트(도메인 소유 검증 등) | `v=spf1 ...` |

리눅스에서 이름을 해석할 때는 `/etc/nsswitch.conf` 의 `hosts:` 순서를 따릅니다. 대개 `files dns` 이므로 **`/etc/hosts` 가 DNS보다 먼저**입니다. "DNS를 고쳤는데도 예전 IP로 간다"면 `/etc/hosts` 나 로컬 캐시를 확인해야 합니다.

```bash
getent hosts api.hanbit-logistics.example   # 실제 응용 프로그램과 같은 경로로 해석
dig +short api.hanbit-logistics.example A   # DNS에 직접 질의
dig api.hanbit-logistics.example CNAME
cat /etc/resolv.conf                        # nameserver, search, options
```

`/etc/resolv.conf` 의 `search` 는 짧은 이름에 자동으로 붙는 접미사입니다. `search corp.example` 이 있으면 `curl http://hanbit-api` 는 `hanbit-api.corp.example` 을 먼저 시도합니다. 고객망에서 "짧은 이름은 되고 FQDN은 안 된다"거나 그 반대인 현상은 대개 이 설정과 내부 DNS 존 구성 때문입니다.

또 하나 중요한 개념이 **split-horizon DNS** 입니다. 같은 도메인 이름을 사내에서는 내부 IP로, 외부에서는 공인 IP로 응답하는 구성입니다. 우리 서비스가 사내에서 내부 주소로 해석되면, 방화벽은 외부 IP만 허용하고 있을 때 연결이 실패합니다. 어느 DNS를 쓰는 클라이언트인지가 결과를 바꿉니다.

> [!WARNING]
> DNS 전파를 기다린다고 무작정 TTL 시간을 기다리지 않습니다. TTL이 길면 미리 값을 낮춰 두고(예: 300초) 변경한 뒤 다시 올리는 방식으로 운영합니다. 긴급 변경이라면 권한 있는 DNS 서버의 존 파일과 캐시를 함께 확인합니다.

▶ 오른쪽 IDE의 `examples/01_dns_and_hosts.py` 를 실행해 보세요. `localhost` 를 실제로 해석하고, 저장해 둔 `dig` 출력에서 A·CNAME·TTL을 파싱하며, search domain이 붙는 과정을 코드로 확인할 수 있습니다.

## 핵심 개념 3: 포트와 방화벽 — 거부와 차단은 다르다

TCP 연결은 3-way handshake로 시작합니다. 서버가 그 포트에서 `listen` 하고 있지 않으면 커널이 즉시 `RST` 를 보내고, 클라이언트는 **connection refused(연결 거부)** 를 받습니다. 반면 방화벽이 패킷을 버리면 아무 응답이 없어 **timeout(시간 초과)** 이 됩니다. 이 차이가 원인을 크게 좁혀 줍니다.

| 증상 | 가능한 원인 | 확인 |
|---|---|---|
| 즉시 `Connection refused` | 프로세스가 안 떠 있음, 다른 포트, `127.0.0.1` 에만 바인딩 | `ss -lntp`, 앱 로그 |
| 응답 없이 시간 초과 | 방화벽 drop, 라우팅, 보안 그룹, 프록시 | 같은 망의 다른 노드에서 테스트, 방화벽 정책 |
| 프록시에서 403/407 | 프록시 허용 목록, 인증 정보 | 프록시 로그, `curl -v` |
| 가끔 성공·가끔 실패 | 여러 인스턴스 중 일부만 허용, DNS 라운드 로빈 | 인스턴스별 테스트, DNS 응답 |

서버가 어디에 바인딩했는지도 중요합니다. `127.0.0.1:8000` 은 그 호스트 안에서만 접근할 수 있고, `0.0.0.0:8000` 은 모든 인터페이스에서 받습니다. 컨테이너 안에서 `127.0.0.1` 로 띄운 서버는 컨테이너 밖에서 접근할 수 없습니다.

```bash
ss -lntp | grep 8000          # 어떤 주소·포트에서 듣는가
curl -v http://127.0.0.1:8000/health
```

방화벽 정책은 보통 **방향**과 **출발지/목적지**를 함께 봅니다. 고객망에서 우리 서비스가 외부 API를 호출한다면, 고객 입장에서는 **egress(나가는 트래픽)** 허용이 필요합니다. "443 포트를 열어 주세요"만으로는 부족하고, 목적지 도메인·IP, 프로토콜, 출발지 서버 대역, 필요한 경우 프록시 경유 여부를 적어야 합니다.

```text
요청: hanbit-app 서버(10.20.5.0/24) → api.partner.example:443 TCP outbound
용도: 배송 상태 조회 API(5분 주기 배치)
대안: 정적 IP 203.0.113.20, 또는 사내 프록시 proxy.corp:8080 경유
```

> [!IMPORTANT]
> "포트를 열었다"는 말은 상대편 기준으로 어느 방향인지에 따라 의미가 다릅니다. 고객 네트워크 담당자와 이야기할 때는 **출발지, 목적지, 포트, 방향, 프로토콜**을 항상 명시합니다.

▶ 오른쪽 IDE의 `examples/02_ports_and_proxy.py` 를 실행해 보세요. URL에서 호스트·포트를 분리하고, 로컬 소켓을 두 번 바인딩해 `EADDRINUSE` 를 재현하며, 프록시 우회 규칙(`NO_PROXY`)이 어떤 호스트에 적용되는지 계산합니다.

## 핵심 개념 4: TLS — 암호화보다 먼저 신뢰를 확인한다

TLS는 전송 구간을 암호화하고, 서버가 **자신이 맞다**는 것을 인증서로 증명합니다. 핸드셰이크의 큰 흐름은 다음과 같습니다.

```mermaid
sequenceDiagram
    participant C as 클라이언트
    participant S as 서버
    C->>S: ClientHello (지원 버전, 암호 목록, SNI)
    S-->>C: ServerHello, 인증서 체인
    C->>C: 체인 검증(서명·만료·호스트명)
    C->>S: 키 교환 완료
    C->>S: Finished (이후 암호화)
    S-->>C: Finished
```

클라이언트는 인증서를 다음 순서로 검증합니다.

1. **체인**: 서버 인증서 → 중간 CA → 루트 CA로 이어지는 서명이 유효한가.
2. **신뢰**: 루트 CA가 클라이언트의 신뢰 저장소에 있는가.
3. **호스트명**: 접속한 이름이 인증서의 SAN(Subject Alternative Name)에 있는가.
4. **유효 기간**: `notBefore` 와 `notAfter` 사이인가.
5. **용도**: 서버 인증 용도로 발급됐는가.

`CN`(Common Name)만 보고 판단하면 안 됩니다. 현대 브라우저와 라이브러리는 **SAN** 을 봅니다. 와일드카드 인증서 `*.example.com` 은 `api.example.com` 은 맞지만 `a.b.example.com` 은 맞지 않습니다.

```bash
openssl s_client -connect api.example.com:443 -servername api.example.com </dev/null 2>/dev/null \
  | openssl x509 -noout -subject -issuer -dates -ext subjectAltName
```

`-servername` 은 **SNI**(Server Name Indication)를 보냅니다. 한 IP에서 여러 도메인을 서비스할 때 서버가 인증서를 고르는 기준입니다. SNI 없이 접속하면 기본 인증서가 와서 호스트명 불일치가 날 수 있습니다.

기업 환경에서 자주 만나는 함정은 **TLS 가로채기(interception)** 입니다. 고객사 보안 장비가 중간에서 TLS를 끊고 자체 CA로 다시 서명합니다. 이때 서버 인증서 발급자가 사내 CA로 바뀌므로, 클라이언트 컨테이너·런타임의 신뢰 저장소에 그 CA가 없으면 `certificate verify failed` 가 납니다. 해결은 검증을 끄는 것(`-k`, `verify=False`)이 아니라 **사내 CA를 신뢰 저장소에 추가**하는 것입니다.

> [!CAUTION]
> `curl -k` 나 `requests.get(..., verify=False)` 로 문제를 덮으면 중간자 공격을 구분할 수 없게 됩니다. 임시 진단에만 쓰고, 운영 코드에는 절대 남기지 않습니다. 인증서 만료는 자동 알림으로 관리합니다.

## 핵심 개념 5: 프록시 — 나가는 길이 하나 더 있다

고객망에서는 외부로 직접 나가지 못하고 **프록시**를 거치는 경우가 많습니다. 프록시는 HTTP 요청을 대신 전달하고, HTTPS는 `CONNECT` 메서드로 터널을 엽니다.

```bash
export HTTPS_PROXY=http://proxy.corp.example:8080
export NO_PROXY=localhost,127.0.0.1,.corp.example
curl -v https://api.partner.example/health
```

환경 변수는 대소문자를 모두 읽는 도구가 많습니다. `HTTP_PROXY`, `HTTPS_PROXY`, `ALL_PROXY`, `NO_PROXY`(또는 `no_proxy`)를 확인하고, 상위 변수와 하위 변수가 충돌하지 않게 정리합니다. `curl` 은 `--proxy` 와 `--noproxy` 로 개별 요청에서 덮어쓸 수 있습니다.

`NO_PROXY` 규칙은 도구마다 미묘하게 다릅니다. 실무에서 기대하는 동작을 코드로 명확히 해 두면 장애를 줄일 수 있습니다.

- `*` 는 모든 호스트를 우회합니다.
- `.example.com` 은 `example.com` 과 그 하위 도메인을 우회합니다(도구에 따라 apex 제외가 있으니 확인).
- `example.com` 은 보통 그 호스트만 우회하고 하위 도메인은 포함하지 않습니다.
- `example.com:8080` 처럼 포트를 붙이면 해당 포트만 우회합니다.
- IP 대역은 CIDR(`10.0.0.0/8`)로 지정합니다.

프록시 인증이 필요하면 `407 Proxy Authentication Required` 가 납니다. 이때 자격 증명을 URL에 넣는 방식(`http://user:pass@proxy`)은 로그에 남기 쉬우므로, 프록시 자격 증명 파일이나 비밀 관리자를 사용합니다.

> [!NOTE]
> PAC(Proxy Auto-Config) 파일을 쓰는 조직도 있습니다. 브라우저는 PAC를 실행해 프록시를 고르지만, 서버의 `curl`·Python은 PAC를 해석하지 않습니다. "브라우저는 되는데 서버는 안 된다"면 이 차이를 먼저 의심합니다.

## 핵심 개념 6: 증거로 좁히는 진단 순서

현장에서 쓸 수 있는 순서를 정리하면 다음과 같습니다. 각 단계는 **성공/실패를 한 줄로 남깁니다.**

```bash
# 1. 이름이 어디로 해석되는가
getent hosts hanbit-api.hanbit.co.kr
# 2. 그 주소의 포트에 닿는가 (프록시 환경 변수를 잠시 비우고 직접 확인)
env -u HTTPS_PROXY -u HTTP_PROXY curl -v --max-time 5 https://hanbit-api.hanbit.co.kr/health
# 3. 프록시를 거치면 어떻게 되는가
curl -v --max-time 10 -x http://proxy.corp.example:8080 https://hanbit-api.hanbit.co.kr/health
# 4. TLS만 따로 본다
openssl s_client -connect hanbit-api.hanbit.co.kr:443 -servername hanbit-api.hanbit.co.kr </dev/null
# 5. HTTP 계층(인증·라우팅)
curl -v -H "Authorization: Bearer $TOKEN" https://hanbit-api.hanbit.co.kr/api/orders
```

결과를 표로 만들면 고객과 대화하기 쉬워집니다.

| 확인 | 결과 | 해석 |
|---|---|---|
| DNS | `10.20.7.15` | 내부 주소로 해석됨(split-horizon) |
| 직접 443 | timeout | 내부 주소로 가는 경로 또는 방화벽 문제 |
| 프록시 경유 | 403 CONNECT | 프록시 허용 목록에 도메인 없음 |
| TLS | 인증서 발급자 `Corp Root CA` | TLS 가로채기, 사내 CA 신뢰 필요 |

이 표가 있으면 "우리 코드 문제인가요?"라는 질문에 근거를 가지고 답할 수 있습니다. 반대로 증거 없이 코드부터 고치면 같은 장애가 다음 고객사에서 반복됩니다.

## 실무에서는

**기준선을 먼저 만듭니다.** 배포 전에 고객망의 출발지 서버에서 DNS, 포트, 프록시, TLS를 각각 한 번씩 확인하고 결과를 런북에 남깁니다. 장애 때 "원래 되던 것"과 비교할 수 있어야 합니다.

**고객 네트워크 담당자와 같은 언어를 씁니다.** "연결이 안 됩니다" 대신 "10.20.5.11에서 203.0.113.20:443으로 TCP 연결이 5초 후 timeout입니다. 같은 대역에서 8443은 성공합니다."라고 말합니다. 출발지 IP, 목적지 FQDN/IP, 포트, 방향, 프로토콜, 발생 시각, 요청 ID를 함께 전달합니다.

**방화벽·프록시 변경은 리드 타임이 깁니다.** 고객사는 보안 심의와 변경 창이 필요합니다. 도메인과 IP가 바뀔 수 있는 구조라면 고정 IP나 고객 프록시 경유를 설계 단계에서 협의합니다.

**비밀과 인증서를 코드에 넣지 않습니다.** 프록시 자격 증명, 클라이언트 인증서, API 키는 비밀 관리자에 두고, 컨테이너 이미지와 로그에 남기지 않습니다. 사내 CA는 이미지 빌드 시 신뢰 저장소에 넣되, 출처와 지문(fingerprint)을 기록합니다.

**증상을 계층으로 번역하는 습관**을 들입니다. 다음은 자주 하는 실수입니다.

- DNS 캐시를 지우지 않고 "전파가 안 됐다"고 결론 내립니다.
- `Connection refused` 를 방화벽 문제로 오해합니다(대개 프로세스·바인딩 문제).
- `NO_PROXY` 에 `.corp.example` 만 넣고 apex 도메인을 빼먹습니다.
- 인증서 만료를 `-k` 로 넘깁니다.
- 프록시 환경 변수를 서비스 계정에만 설정하고 배치 작업에는 빠뜨립니다.
- 컨테이너에서 `127.0.0.1` 로 바인딩하고 밖에서 접근하려 합니다.
- 고객망의 시계가 틀어져 TLS 검증이 실패하는데 코드를 의심합니다.

**진단 결과를 자산으로 남깁니다.** 고객별 네트워크 프로필(DNS suffix, 프록시, 허용 목록, CA, 고정 IP)을 문서화하면 다음 배포가 빨라지고, 인수인계 때도 그대로 쓸 수 있습니다.

## 정리

- HTTPS 요청은 DNS → TCP → TLS → HTTP → 앱 순서로 진행되고, `curl` 종료 코드와 메시지가 멈춘 계층을 알려 줍니다.
- DNS는 `/etc/hosts`, search domain, split-horizon, TTL을 함께 봐야 하며 `getent hosts` 로 실제 해석 경로를 확인합니다.
- 연결 거부는 프로세스·바인딩, 시간 초과는 방화벽·라우팅·프록시일 가능성이 큽니다. 방화벽 요청에는 출발지·목적지·포트·방향을 명시합니다.
- TLS는 체인·신뢰 저장소·SAN·만료를 검증합니다. 사내 TLS 가로채기는 검증을 끄지 말고 사내 CA를 신뢰 저장소에 추가합니다.
- 프록시 환경 변수와 `NO_PROXY` 규칙을 이해하고, 브라우저(PAC)와 서버(curl)의 차이를 의심합니다.
- 증거 표를 만들고 한 번에 하나씩 바꾸는 것이 가장 빠른 진단입니다.

## 다음 강의 예고

다음 강의 [Docker와 컨테이너](/courses/fde/08-deploy-operate/02-docker)에서는 이렇게 확인한 실행 환경을 이미지로 고정합니다. 이미지와 레이어가 무엇인지, Dockerfile을 어떻게 써야 재현 가능하고 안전한지, 고객망에 이미지를 어떻게 반입하는지 다룹니다.

## 더 읽을거리

- [RFC 1035 — Domain Names](https://www.rfc-editor.org/rfc/rfc1035)
- [RFC 8446 — TLS 1.3](https://www.rfc-editor.org/rfc/rfc8446)
- [curl — Error codes](https://curl.se/docs/manpage.html#EXITCODES)
- [MDN — Proxy Auto-Configuration (PAC) file](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Proxy_servers_and_tunneling)
- [OpenSSL — s_client](https://docs.openssl.org/master/man1/openssl-s_client/)
