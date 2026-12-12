---
title: "진단과 'URL을 입력하면 일어나는 일': 계층별 디버깅 절차"
summary: "브라우저에 URL을 입력한 순간부터 화면이 뜨기까지의 과정을 지금까지 배운 계층으로 꿰어 보고, 각 단계에서 무엇이 실패할 수 있는지 정리합니다. ping·traceroute·dig·curl·openssl·ss·tcpdump의 출력을 읽는 법과, '안 돼요'·'느려요'라는 막연한 신고를 계층별로 좁혀 원인을 찾는 절차를 익힙니다."
duration: 55
level: 중급
tags: [network, troubleshooting, curl, dig, tcpdump, traceroute, wireshark]
requiresKey: false
objectives:
  - URL 입력부터 응답 수신까지의 단계를 계층별로 설명하고 각 단계의 실패 증상을 연결할 수 있다
  - curl -w 의 시간 분해로 지연이 DNS·연결·TLS·서버 처리 중 어디서 생기는지 판별할 수 있다
  - ping·traceroute 결과의 한계(ICMP 차단, 비대칭 경로)를 알고 올바르게 해석할 수 있다
  - tcpdump로 핸드셰이크 실패·RST·재전송 같은 전송 계층 증상을 식별할 수 있다
  - 막연한 장애 신고를 재현 조건 수집 → 계층별 분할 → 가설 검증 순서로 진단할 수 있다
---

## 왜 필요한가요?

금요일 오후, 고객사 담당자에게서 메시지가 옵니다. "어제부터 저희 사무실에서 대시보드가 안 열려요. 집에서는 됩니다." 개발팀은 서버 로그를 보지만 해당 고객의 요청은 한 건도 없습니다. 서버 지표도 정상입니다. 누군가는 "고객 쪽 문제"라고 하고, 누군가는 방화벽을 의심하고, 누군가는 일단 서버를 재시작해 보자고 합니다.

이런 상황에서 필요한 것은 감이 아니라 **절차**입니다. 요청은 여러 계층과 여러 장비를 차례로 통과하고, 각 단계는 고유한 방식으로 실패합니다. "서버 로그에 요청이 없다"는 것은 이미 큰 단서입니다. 요청이 HTTP 계층에 도달하기 전, 즉 DNS·라우팅·TCP·TLS 중 어딘가에서 멈췄다는 뜻입니다. 이 강의에서는 지금까지 배운 모든 계층을 한 번의 요청으로 꿰어 보고, 각 계층을 확인하는 도구와 그 출력을 읽는 법을 익힙니다. 고객 현장에서 이 절차를 쓰는 장면은 [FDE 코스의 서버와 네트워크 실전](/courses/fde/08-deploy-operate/01-linux-network-practice)에서 이어집니다.

## 핵심 개념 1: URL을 입력하면 일어나는 일

`https://dash.example.com/reports`를 입력하고 Enter를 누르면 다음이 순서대로 일어납니다.

```mermaid
sequenceDiagram
    participant B as 브라우저
    participant R as DNS 리졸버
    participant E as CDN·로드 밸런서
    participant A as 애플리케이션 서버
    Note over B: 1. URL 해석, HSTS 목록 확인, 캐시 확인
    B->>R: 2. dash.example.com 의 A·AAAA·HTTPS 레코드?
    R-->>B: 203.0.113.50 등
    Note over B: 3. 라우팅 — 기본 게이트웨이, ARP, NAT, BGP 경로
    B->>E: 4. TCP SYN, 또는 QUIC Initial
    E-->>B: SYN-ACK
    B->>E: 5. TLS ClientHello, SNI dash.example.com
    E-->>B: 인증서 체인, Finished
    B->>E: 6. GET /reports, 쿠키
    E->>A: 7. 새 연결로 요청 전달, X-Forwarded-For
    A-->>E: 200 OK, HTML
    E-->>B: 응답, 압축, 캐시 헤더
    Note over B: 8. HTML 파싱, CSS·JS·이미지 추가 요청, 렌더링
```

각 단계와 이를 다룬 강의, 그리고 대표적인 실패를 정리하면 이렇습니다.

| 단계 | 일어나는 일 | 대표적인 실패 | 관련 강의 |
|---|---|---|---|
| 1. URL·캐시 | 스킴·호스트 해석, HSTS로 https 강제, 브라우저 캐시 확인 | 오래된 캐시, 301 캐시 | [HTTP/1.1](/courses/cs-network/03-application/02-http1) |
| 2. DNS | 이름 → IP | NXDOMAIN, SERVFAIL, 옛 주소(TTL), 분할 DNS | [DNS](/courses/cs-network/03-application/01-dns) |
| 3. 라우팅 | 게이트웨이까지 ARP, NAT, 인터넷 경로 | 경로 없음, 비대칭 경로, MTU | [IP](/courses/cs-network/01-foundations/03-ip-addressing), [BGP](/courses/cs-network/01-foundations/05-routing-bgp) |
| 4. 연결 | TCP 핸드셰이크(또는 QUIC) | 타임아웃(방화벽이 버림), 거부(RST), UDP 차단 | [TCP](/courses/cs-network/02-transport/01-udp-tcp-basics) |
| 5. TLS | 버전·암호 협상, 인증서 검증 | 만료, 체인 누락, 이름 불일치, 프록시의 가로채기 | [TLS](/courses/cs-network/03-application/04-tls-pki) |
| 6~7. HTTP | 요청·응답, 프록시 경유 | 4xx/5xx, 타임아웃, 버퍼링 | [LB·CDN](/courses/cs-network/04-infrastructure-trends/01-load-balancing-cdn) |
| 8. 렌더링 | 하위 리소스 요청, 스크립트 실행 | CORS, 혼합 콘텐츠, 느린 서드파티 스크립트 | [웹 보안](/courses/cs-network/03-application/05-web-security) |

이 표가 진단의 지도입니다. 증상이 어느 단계에서 멈췄는지를 알아내면 원인 후보가 크게 줄어듭니다.

## 핵심 개념 2: 진단의 원칙

**1) 재현 조건을 먼저 모읍니다.** "안 돼요"는 정보가 아닙니다. 다음을 물어야 합니다.

- 언제부터? 무엇이 바뀌었나?(배포, 설정, 인증서 갱신, 네트워크 변경)
- 누가? 모든 사용자인가, 특정 지역·회사·통신사·브라우저인가?
- 정확히 어떤 증상? 오류 메시지, 상태 코드, 멈추는 시간(즉시 실패 vs 30초 후 타임아웃)
- 다른 곳에서는? 다른 네트워크(휴대폰 테더링), 다른 기기에서는 되는가?

도입부의 "사무실에서는 안 되고 집에서는 된다"는 이미 원인을 **사무실 네트워크와 우리 서버 사이 어딘가의 경로 차이**로 좁혀 줍니다. 서버 자체의 문제라면 집에서도 안 됐을 것입니다.

**2) 계층을 나눠 확인합니다.** 아래에서 위로(DNS → 연결 → TLS → HTTP) 올라가며 각 단계가 성공하는지 확인하는 것이 기본입니다. 중간부터 시작해 이분 탐색할 수도 있습니다. 예를 들어 `curl`이 TLS 핸드셰이크까지 성공했다면 DNS·라우팅·TCP는 정상이므로 아래 계층은 볼 필요가 없습니다.

**3) 한 번에 하나만 바꾸고, 가설을 검증합니다.** 서버 재시작, 캐시 삭제, 설정 변경을 한꺼번에 하면 문제가 사라져도 원인을 모릅니다. 그리고 같은 문제가 다시 옵니다.

**4) 시간 패턴은 강력한 단서입니다.** 정확히 몇 초 뒤에 실패하는지가 원인을 가리킵니다.

| 실패까지의 시간 | 의심할 것 |
|---|---|
| 즉시 실패 | 연결 거부(RST, 포트에 서버 없음), DNS NXDOMAIN, 인증서 오류 |
| 약 1·3·7초 단위로 늘어나는 지연 | SYN 재전송(첫 패킷 유실, 대기 큐 넘침) |
| 약 5초 단위의 지연 | DNS 질의 타임아웃 후 재시도 |
| 정확히 30·60초 등 둥근 숫자 | 어딘가의 타임아웃 설정(프록시, 로드 밸런서, 클라이언트) |
| 큰 응답에서만 멈춤, 작은 요청은 성공 | MTU 블랙홀(큰 패킷만 버려짐) |

## 핵심 개념 3: curl — 계층별 시간을 한눈에

`curl`은 진단의 주력 도구입니다. `-v`로 각 단계를 보고, `-w`로 단계별 시간을 잴 수 있습니다.

```text
$ curl -o /dev/null -s -w @- https://dash.example.com/reports <<'EOF'
dns       %{time_namelookup}s
connect   %{time_connect}s
tls       %{time_appconnect}s
ttfb      %{time_starttransfer}s
total     %{time_total}s
code      %{http_code}  ip %{remote_ip}  ver %{http_version}
EOF

dns       0.004s
connect   0.032s
tls       0.071s
ttfb      2.418s
total     2.433s
code      200  ip 203.0.113.50  ver 2
```

각 값은 요청 시작부터의 **누적 시간**입니다. 차이를 보면 구간별 시간이 나옵니다.

| 구간 | 계산 | 이 예의 값 | 길면 의심할 것 |
|---|---|---|---|
| DNS 조회 | `dns` | 4ms | 리졸버 문제, 검색 도메인·ndots |
| TCP 연결 | `connect - dns` | 28ms (≈ 1 RTT) | 먼 거리, SYN 재전송 |
| TLS 핸드셰이크 | `tls - connect` | 39ms | 먼 거리, 인증서 체인이 큼, OCSP 등 |
| 서버 처리 | `ttfb - tls` | 2,347ms | **애플리케이션·DB·뒤쪽 의존성** |
| 본문 전송 | `total - ttfb` | 15ms | 큰 응답, 대역폭, 혼잡 |

이 예에서는 네트워크가 아니라 서버 처리 시간이 문제입니다. "네트워크가 느린 것 같다"는 신고의 상당수가 이렇게 첫 바이트까지의 시간(TTFB)에서 끝납니다. 반대로 `connect`가 1초, 3초처럼 튄다면 SYN이 유실되어 재전송된 것입니다.

유용한 curl 옵션을 정리하면 다음과 같습니다.

| 목적 | 옵션 |
|---|---|
| DNS를 건너뛰고 특정 IP로 연결(SNI·Host는 유지) | `--resolve dash.example.com:443:203.0.113.51` |
| 특정 원본 서버나 CDN을 우회해 비교 | `--connect-to dash.example.com:443:origin.internal:443` |
| HTTP 버전 고정 | `--http1.1`, `--http2`, `--http3-only` |
| IPv4/IPv6 고정 | `-4`, `-6` |
| 프록시 경유 여부 확인 | `-x http://proxy:3128`, 환경 변수 `HTTPS_PROXY` 확인 |

`--resolve`는 특히 강력합니다. DNS가 범인인지, 특정 서버 한 대가 범인인지를 바로 가를 수 있습니다.

## 핵심 개념 4: 계층별 도구와 출력 읽기

### DNS: dig

```text
$ dig +short dash.example.com
203.0.113.50
$ dig @8.8.8.8 +short dash.example.com
198.51.100.7
```

같은 이름이 리졸버마다 다른 주소를 준다면 분할 DNS(사내 리졸버의 내부 레코드), 지역별 응답(GeoDNS), 또는 전환 중인 레코드의 캐시 차이입니다. 사내망 문제라면 사내 리졸버에 직접 물어보는 것이 첫 단계입니다.

### 도달성과 경로: ping, traceroute, mtr

```text
$ ping -c 3 203.0.113.50
64 bytes from 203.0.113.50: icmp_seq=1 ttl=54 time=31.2 ms
64 bytes from 203.0.113.50: icmp_seq=2 ttl=54 time=30.8 ms
64 bytes from 203.0.113.50: icmp_seq=3 ttl=54 time=31.0 ms
```

`ping`은 [ICMP](/courses/cs-network/01-foundations/04-nat-dhcp-icmp-ipv6) 에코로 도달성과 왕복 시간을 봅니다. 하지만 해석에 주의할 점이 있습니다.

- **ping이 안 된다고 서버가 죽은 것은 아닙니다.** 클라우드 보안 그룹과 많은 방화벽은 ICMP를 기본으로 막습니다. 반대로 ping이 된다고 서비스 포트가 열려 있는 것도 아닙니다.
- **traceroute 중간의 `* * *`는 대개 문제가 아닙니다.** 많은 라우터가 ICMP 응답의 우선순위를 낮추거나 막습니다. 중간 홉에서만 지연이나 손실이 보이고 **마지막 홉은 정상**이라면, 그 홉이 ICMP 응답을 천천히 만들 뿐 통과하는 트래픽은 문제없는 것입니다. 손실은 **그 지점부터 끝까지 계속될 때**만 의미가 있습니다.
- **경로는 비대칭일 수 있습니다.** traceroute는 가는 경로만 보여 줍니다. 돌아오는 경로는 다를 수 있습니다.

`mtr`은 traceroute와 ping을 합쳐 각 홉의 손실률과 지연을 계속 측정해 주므로, 간헐적인 손실을 볼 때 유용합니다. 서비스 포트로 직접 확인하려면 `nc -vz host 443` 이나 `curl`을 씁니다.

### 연결 상태: ss

```text
$ ss -tn state syn-sent
Recv-Q Send-Q   Local Address:Port      Peer Address:Port
0      1           10.0.10.25:51544    203.0.113.50:443
0      1           10.0.10.25:51552    203.0.113.50:443
```

`SYN-SENT` 상태에 머무는 연결이 쌓인다면 SYN을 보냈는데 응답이 없는 것입니다. 경로 중간의 방화벽이 패킷을 **조용히 버리고**(drop) 있다는 강력한 신호입니다. 반대로 즉시 "Connection refused"가 나오면 상대 호스트까지는 도달했지만 그 포트에 듣고 있는 프로세스가 없거나 방화벽이 RST로 **거부**(reject)한 것입니다.

### 패킷 수준: tcpdump와 Wireshark

다른 도구로 결론이 나지 않을 때는 실제 패킷을 봅니다.

```text
$ sudo tcpdump -ni eth0 'host 203.0.113.50 and tcp port 443'
10:02:11.120 IP 10.0.10.25.51544 > 203.0.113.50.443: Flags [S], seq 1203, win 64240, options [mss 1460,...]
10:02:12.151 IP 10.0.10.25.51544 > 203.0.113.50.443: Flags [S], seq 1203, win 64240, options [mss 1460,...]
10:02:14.199 IP 10.0.10.25.51544 > 203.0.113.50.443: Flags [S], seq 1203, win 64240, options [mss 1460,...]
```

`Flags [S]`가 같은 시퀀스 번호로 약 1초, 2초 간격을 두고 반복됩니다. SYN 재전송이고, SYN-ACK가 돌아오지 않습니다. 플래그 표기는 `[S]` SYN, `[S.]` SYN-ACK, `[.]` ACK, `[P.]` 데이터, `[F.]` FIN, `[R]` RST입니다. 진단 패턴을 정리하면 다음과 같습니다.

| 관찰 | 해석 |
|---|---|
| `[S]`만 반복 | 가는 길 또는 오는 길에서 버려짐(방화벽, 라우팅, 보안 그룹) |
| `[S]` 다음 즉시 `[R.]` | 상대가 거부(포트 닫힘, 방화벽 reject) |
| 핸드셰이크 후 ClientHello 다음 `[R]` 또는 무응답 | TLS 단계에서 차단(SNI 기반 필터, 프록시 정책) |
| 작은 패킷은 오가는데 큰 데이터 패킷 뒤로 진행 없음 | MTU 블랙홀 의심 |
| 같은 데이터의 재전송이 많음 | 경로상의 손실·혼잡 |

양쪽 끝에서 동시에 캡처하면 더 확실합니다. 클라이언트에서는 SYN이 나갔는데 서버에서 SYN이 보이지 않으면 그 사이 어딘가에서 버려진 것이고, 서버가 SYN-ACK를 보냈는데 클라이언트에 도착하지 않으면 돌아오는 경로의 문제입니다. `tcpdump -w capture.pcap`으로 저장해 **Wireshark**에서 열면 TCP 스트림 재조립, 재전송 표시, 왕복 시간 그래프 같은 분석 기능을 쓸 수 있습니다. 단, TLS 이후의 내용은 암호화되어 있어 보이지 않고, [QUIC](/courses/cs-network/03-application/03-http2-http3-quic)은 전송 계층 헤더까지 암호화되어 있습니다.

## 핵심 개념 5: 사례로 보는 절차

도입부의 "사무실에서만 대시보드가 안 열린다"를 절차대로 풀어 봅니다. 고객 사무실의 PC에서 명령을 실행해 달라고 요청합니다.

1. **DNS**: `nslookup dash.example.com` → 정상 IP가 나옵니다. DNS는 아닙니다.
2. **연결**: `curl -v https://dash.example.com` → `Connected to dash.example.com` 다음 TLS 핸드셰이크에서 멈췄다가 실패합니다. TCP는 되고 TLS 단계에서 문제가 생깁니다.
3. **TLS 상세**: `openssl s_client -connect dash.example.com:443 -servername dash.example.com` → 받은 인증서의 발급자가 우리 CA가 아니라 고객사 보안 장비의 이름입니다. 사무실의 보안 프록시가 TLS를 가로채 검사(TLS 가로채기, TLS inspection)하고 있습니다.
4. **가설**: 어제 우리 쪽에서 무엇이 바뀌었는가? 인증서를 갱신하면서 키 알고리즘을 바꿨거나, 서버가 TLS 1.3만 허용하도록 바꿨다면 오래된 보안 장비가 협상에 실패할 수 있습니다. 또는 고객사가 어제 보안 장비 정책을 바꿨을 수 있습니다.
5. **검증과 조치**: 우리 변경 이력과 고객사 변경 이력을 대조하고, 고객 보안팀에 우리 도메인을 검사 예외로 등록하거나 장비를 업데이트하도록 요청합니다.

서버 로그에 요청이 없었던 이유도 설명됩니다. TLS가 성립하지 않았으니 HTTP 요청은 서버에 도달한 적이 없습니다.

### 증상별 빠른 대응표

| 증상 | 첫 번째 확인 | 도구 |
|---|---|---|
| 특정 네트워크에서만 안 됨 | 그 네트워크의 프록시·방화벽·DNS | `curl -v`, `openssl s_client`, `dig @사내리졸버` |
| 간헐적 502 | 유휴 타임아웃 순서, 배포 시점과의 상관관계 | LB 로그, 서버 keep-alive 설정 |
| 모든 요청이 정확히 60초에 실패 | 경로상의 60초 타임아웃 | 구간별 타임아웃 목록 |
| 작은 API는 되는데 파일 업로드·큰 응답만 멈춤 | MTU·PMTUD 블랙홀(ICMP 차단), VPN·터널 구간 | `ping -M do -s 1472`, tcpdump |
| 새 서버로 전환했는데 일부 사용자가 옛 서버로 감 | DNS TTL, 클라이언트·커넥션 풀의 캐시 | `dig`, 풀의 최대 수명 설정 |
| 컨테이너 안에서만 외부 호출 실패 | 컨테이너 DNS 설정, 프록시 환경 변수, 네트워크 정책 | 컨테이너 안에서 `curl -v`, `cat /etc/resolv.conf` |

> [!TIP]
> MTU 블랙홀은 진단하기 어려운 대표적인 문제입니다. VPN이나 터널은 헤더를 덧붙여 실제로 실을 수 있는 패킷 크기를 줄입니다. 큰 패킷은 "너무 크다"는 ICMP 메시지로 크기를 줄이라는 신호를 받아야 하는데(경로 MTU 탐색), 중간 방화벽이 ICMP를 전부 막으면 신호가 오지 않아 큰 패킷만 영원히 사라집니다. `ping -M do -s 1472 host`(리눅스, 단편화 금지 + 1500바이트 패킷)가 실패하고 더 작은 크기는 성공한다면 의심할 만합니다.

## 실무에서는

**관측성을 미리 깔아 둡니다.** 장애가 난 뒤에 도구를 설치하는 것은 늦습니다. 로드 밸런서·CDN 접근 로그(요청별 상태 코드, 뒤쪽 응답 시간, 연결 오류 사유), VPC 흐름 로그, 외부 합성 모니터링(여러 지역에서 주기적으로 실제 요청을 보내 DNS·연결·TLS·TTFB를 기록)을 평소에 켜 둡니다. "언제부터?"라는 질문에 데이터로 답할 수 있어야 합니다.

**고객에게 보낼 진단 명령 묶음을 준비해 둡니다.** 고객 환경에는 직접 접근할 수 없는 경우가 많습니다. 운영체제별로 `nslookup`, `curl -v`, `curl -w` 시간 분해, 프록시 설정 확인 명령을 묶은 스크립트를 준비해 두면, 한 번의 왕복으로 계층별 정보를 모을 수 있습니다.

**결과를 계층 언어로 기록합니다.** "네트워크 문제였음"이 아니라 "고객사 보안 프록시의 TLS 가로채기가 TLS 1.3 핸드셰이크에 실패, 해당 도메인 예외 처리로 해결"처럼 어느 계층의 어떤 장비가 무엇을 했는지 적습니다. 다음 장애의 진단 시간을 줄여 주는 것은 이런 기록입니다.

## 정리

- URL 입력 후 요청은 캐시 → DNS → 라우팅 → TCP/QUIC → TLS → HTTP(프록시 경유) → 렌더링을 거치며, 단계마다 고유한 실패 증상이 있습니다.
- 진단은 재현 조건 수집 → 계층별 분할 → 한 번에 하나씩 가설 검증 순서로 합니다. 실패까지 걸리는 시간 패턴이 원인을 가리킵니다.
- `curl -w`의 누적 시간으로 DNS·연결·TLS·서버 처리·전송 구간을 분리하고, `--resolve`로 DNS와 특정 서버를 분리해 시험합니다.
- ping·traceroute는 ICMP 차단과 비대칭 경로 때문에 해석에 주의해야 하며, 중간 홉의 손실은 끝까지 이어질 때만 의미가 있습니다.
- `ss`의 SYN-SENT와 `tcpdump`의 SYN 재전송·RST 패턴으로 "버려짐"과 "거부됨"을 구분하고, 양쪽 캡처로 문제 구간을 찾습니다.

## 다음 강의 예고

이 코스의 마지막 강의 [최신 트렌드](/courses/cs-network/04-infrastructure-trends/04-network-trends)에서는 2026년 말 현재 네트워크가 어디로 가고 있는지 봅니다. HTTP/3의 실제 보급률, 양자 컴퓨터에 대비한 포스트 양자 TLS, 커널을 프로그래밍하는 eBPF, 경계 없는 보안인 제로 트러스트, 그리고 AI 학습 클러스터가 요구하는 새로운 네트워크입니다.

## 더 읽을거리

- [curl — Write out (-w) 변수 문서](https://everything.curl.dev/usingcurl/verbose/writeout.html)
- [curl — HTTP/3 지원 현황](https://curl.se/docs/http3.html)
- [tcpdump 매뉴얼 페이지](https://www.tcpdump.org/manpages/tcpdump.1.html)
- [Wireshark 4.6.0 릴리스 노트](https://www.wireshark.org/docs/relnotes/wireshark-4.6.0.html)
- [AWS re:Post — NAT 게이트웨이 연결 문제 해결](https://repost.aws/knowledge-center/vpc-troubleshoot-nat-gateway-connection)
