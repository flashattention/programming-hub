---
title: "TLS와 PKI: 암호화된 연결과 '진짜 그 서버'라는 보증"
summary: "HTTPS의 S를 담당하는 TLS가 대칭 암호와 비대칭 암호를 어떻게 조합해 기밀성·무결성·인증을 제공하는지, TLS 1.3 핸드셰이크가 왜 1왕복으로 줄었는지 배웁니다. 인증서 체인과 신뢰 저장소, 인증서 투명성, 짧아지는 인증서 수명과 자동화, 서비스 간 mTLS까지 운영 관점에서 판단할 수 있게 됩니다."
duration: 55
level: 중급
tags: [network, tls, pki, certificate, mtls, openssl, acme]
requiresKey: false
objectives:
  - 대칭 암호, 키 교환, 전자 서명이 TLS에서 각각 맡는 역할을 설명할 수 있다
  - TLS 1.3 핸드셰이크의 흐름과 전방 비밀성이 보장되는 이유를 설명할 수 있다
  - 인증서 체인 검증 과정을 따라가고, openssl s_client 출력으로 체인 문제를 진단할 수 있다
  - 인증서 수명 단축 일정에 맞춰 발급·갱신 자동화의 필요성을 판단할 수 있다
  - mTLS가 해결하는 문제와 운영 비용을 설명할 수 있다
---

## 왜 필요한가요?

2021년 9월 30일, 세계에서 가장 많은 인증서를 발급하는 Let's Encrypt의 오래된 교차 서명 루트인 **DST Root CA X3**가 예정대로 만료됐습니다. 대부분의 브라우저와 최신 기기는 이미 Let's Encrypt 자체 루트(ISRG Root X1)를 신뢰하고 있어서 아무 일도 없었습니다. 그런데 일부 서버 간 통신이 갑자기 실패하기 시작했습니다. 원인은 오래된 클라이언트 쪽이었습니다. Let's Encrypt의 안내에 따르면 OpenSSL 1.0.x 계열은 ISRG Root X1을 신뢰하더라도 인증서 경로를 검증하는 방식의 특성 때문에 만료된 경로를 고르고 실패할 수 있었습니다. 오래된 운영체제 이미지에서 돌던 배치 작업, IoT 기기, 레거시 결제 연동이 "certificate has expired" 오류를 냈습니다.

서버 인증서는 멀쩡했는데 왜 실패했을까요? TLS 연결에서는 서버 인증서 한 장이 아니라 **루트까지 이어지는 신뢰의 사슬** 전체가 검증되고, 그 사슬을 어떻게 만들지는 클라이언트의 신뢰 저장소와 구현에 달려 있기 때문입니다. 인증서 만료는 지금도 대형 서비스 장애의 단골 원인이고, 2026년 3월부터는 공개 인증서의 최대 수명이 단계적으로 줄어들어 2029년에는 47일이 됩니다. 이 강의에서는 TLS가 무엇을 보장하고 어떻게 동작하는지, 그리고 인증서를 어떻게 운영해야 하는지를 봅니다.

## 핵심 개념 1: TLS가 보장하는 세 가지

TLS(Transport Layer Security)는 [TCP](/courses/cs-network/02-transport/01-udp-tcp-basics) 위(또는 [QUIC](/courses/cs-network/03-application/03-http2-http3-quic) 안)에서 다음 세 가지를 제공합니다.

| 성질 | 의미 | 없으면 생기는 일 |
|---|---|---|
| 기밀성(confidentiality) | 경로상의 누구도 내용을 읽을 수 없음 | 카페 와이파이에서 비밀번호·토큰 탈취 |
| 무결성(integrity) | 내용이 바뀌면 탐지됨 | 통신사·공격자가 페이지에 광고나 악성 코드 삽입 |
| 인증(authentication) | 상대가 정말 그 도메인의 주인임 | 공격자가 중간에서 서버인 척하는 중간자 공격(MITM) |

셋 중 가장 어려운 것은 인증입니다. 암호화만 하고 상대를 확인하지 않으면, 중간자와 아주 안전하게 암호화된 대화를 나누게 될 뿐입니다.

## 핵심 개념 2: 대칭 암호와 비대칭 암호의 분업

TLS는 성격이 다른 두 종류의 암호를 조합합니다.

- **대칭 암호(symmetric)**: 암호화와 복호화에 같은 키를 씁니다. AES-GCM, ChaCha20-Poly1305가 대표적입니다. 매우 빠르고(현대 CPU에는 AES 전용 명령어가 있습니다), 암호화와 동시에 변조 탐지(AEAD)까지 합니다. 문제는 **처음 보는 상대와 어떻게 같은 키를 나눠 갖는가**입니다.
- **비대칭 암호(asymmetric)**: 공개 키와 개인 키 한 쌍을 씁니다. 느리지만 두 가지를 할 수 있습니다.
  - **키 교환**: (EC)DHE에서 양쪽이 각자 비밀 값을 만들고 공개 값만 교환하면, 둘은 같은 비밀을 계산할 수 있지만 엿들은 사람은 계산할 수 없습니다.
  - **전자 서명**: 개인 키로 서명하면 누구나 공개 키로 검증할 수 있습니다. "이 데이터는 그 개인 키를 가진 쪽이 만들었다"는 증명입니다.

그래서 분업은 이렇습니다. **비대칭 암호로 상대를 확인하고 대칭 키를 합의한 뒤, 실제 데이터는 대칭 암호로 보냅니다.** 핸드셰이크에서만 비싼 연산을 하고, 이후 수 기가바이트의 데이터는 빠른 연산으로 처리합니다.

### 전방 비밀성

TLS 1.2 이전에는 클라이언트가 대칭 키 재료를 **서버 인증서의 RSA 공개 키로 암호화해** 보내는 방식(RSA 키 교환)이 흔했습니다. 이 방식은 치명적인 약점이 있습니다. 누군가 암호화된 트래픽을 몇 년 동안 녹화해 두었다가 나중에 서버의 개인 키를 손에 넣으면, **과거의 모든 대화**를 복호화할 수 있습니다.

(EC)DHE는 연결마다 일회용 키 쌍을 만들고 버립니다. 서버의 장기 개인 키는 서명(인증)에만 쓰이고 키 합의에는 관여하지 않으므로, 나중에 개인 키가 유출되어도 과거 대화는 안전합니다. 이를 **전방 비밀성(forward secrecy)** 이라 합니다. TLS 1.3은 RSA 키 교환을 아예 없애고 전방 비밀성을 필수로 만들었습니다.

> [!NOTE]
> "지금 녹화하고 나중에 복호화한다(harvest now, decrypt later)"는 위협은 양자 컴퓨터와 관련해 다시 주목받고 있습니다. 미래의 양자 컴퓨터가 현재의 키 교환(ECDHE)을 깰 수 있다면, 지금 녹화된 트래픽이 위험해집니다. 그래서 키 교환부터 양자 내성 알고리즘으로 바뀌고 있으며, 이는 [최신 트렌드](/courses/cs-network/04-infrastructure-trends/04-network-trends)에서 다룹니다.

## 핵심 개념 3: TLS 1.3 핸드셰이크

TLS 1.3(2018년 RFC 8446, 2026년 7월 개정판 RFC 9846으로 대체)은 이전 버전의 복잡성과 약점을 크게 정리했습니다. 키 교환은 (EC)DHE만, 대칭 암호는 AEAD만 남겼고, 그 결과 클라이언트가 첫 메시지에 **키 교환 값을 미리 넣어 보낼 수 있게** 되어 핸드셰이크가 1왕복으로 줄었습니다.

```mermaid
sequenceDiagram
    participant C as 클라이언트
    participant S as 서버
    C->>S: ClientHello — 지원 암호 목록, SNI 서버 이름, 키 교환 공개 값
    Note over S: 키 교환 계산, 이후 모든 메시지 암호화
    S-->>C: ServerHello — 선택한 암호, 서버의 키 교환 공개 값
    S-->>C: 인증서 체인
    S-->>C: CertificateVerify — 핸드셰이크 내용에 대한 서명
    S-->>C: Finished
    Note over C: 체인 검증, 서명 확인
    C->>S: Finished + 첫 HTTP 요청
```

각 단계의 역할을 짚어 보겠습니다.

1. **ClientHello**: 클라이언트는 지원하는 암호 조합과 함께, 서버가 고를 것 같은 키 교환 방식(예: X25519)의 공개 값을 미리 보냅니다. 서버가 그 방식을 지원하지 않으면 한 왕복이 추가됩니다(HelloRetryRequest). **SNI(Server Name Indication)** 에 접속하려는 도메인 이름을 적어, 한 IP에서 여러 인증서를 쓰는 서버가 알맞은 인증서를 고르게 합니다. [HTTP의 Host 헤더](/courses/cs-network/03-application/02-http1)와 같은 이유입니다.
2. **ServerHello**: 서버가 자기 공개 값을 보내면, 이 시점에 양쪽 모두 같은 비밀을 계산할 수 있습니다. 이후 메시지는 모두 암호화됩니다. TLS 1.2에서는 인증서가 평문으로 오갔지만 1.3에서는 인증서도 암호화되어 엿보는 사람이 어느 인증서인지 알 수 없습니다.
3. **Certificate + CertificateVerify**: 서버는 인증서 체인을 보내고, 지금까지의 핸드셰이크 내용 전체에 **개인 키로 서명**합니다. 이 서명이 "나는 이 인증서의 개인 키를 가진 진짜 서버이며, 방금 이 키 교환을 한 당사자다"를 증명합니다. 인증서는 공개된 정보라 누구나 복사해 보낼 수 있지만, 서명은 개인 키 없이는 만들 수 없습니다.
4. **Finished**: 양쪽이 핸드셰이크 전체의 무결성을 확인합니다. 중간자가 ClientHello에서 강한 암호를 지워 약한 암호를 쓰게 만드는 **다운그레이드 공격**이 여기서 탐지됩니다.

SNI는 ClientHello에 평문으로 들어 있어, 경로상의 관찰자가 접속하는 도메인을 볼 수 있습니다. 이를 암호화하는 ECH(Encrypted Client Hello)가 개발되어 일부 브라우저와 CDN에서 쓰이고 있습니다.

## 핵심 개념 4: 인증서와 신뢰의 사슬

서명이 "이 공개 키의 주인이 보냈다"를 증명한다면, 남은 질문은 "이 공개 키가 정말 `shop.example.com`의 것인가"입니다. 이를 보증하는 것이 **인증서(certificate)** 와 **PKI(Public Key Infrastructure)** 입니다.

X.509 인증서에는 주체(어떤 도메인인지, SAN 필드), 공개 키, 유효 기간, 발급자, 그리고 **발급자의 서명**이 들어 있습니다. 발급자는 **인증 기관(CA, Certificate Authority)** 입니다. 그런데 그 CA는 누가 보증할까요? 상위 CA입니다. 이렇게 올라가다 보면 스스로 서명한 **루트 인증서**에 닿고, 루트는 운영체제와 브라우저에 미리 설치된 **신뢰 저장소(trust store)** 에 들어 있습니다.

```mermaid
flowchart TD
    R["루트 CA 인증서 — 자체 서명, OS·브라우저 신뢰 저장소에 내장"] -->|"서명"| I["중간 CA 인증서"]
    I -->|"서명"| L["서버 인증서 shop.example.com"]
    L -.->|"서버가 핸드셰이크에서 전송"| C["클라이언트"]
    I -.->|"서버가 함께 전송해야 함"| C
    R -.->|"클라이언트가 이미 보유"| C
```

루트의 개인 키는 오프라인 금고에 보관하고, 일상적인 발급은 **중간 CA**가 합니다. 중간 CA가 유출되면 그것만 폐기하면 되기 때문입니다. 클라이언트의 검증 과정은 다음과 같습니다.

1. 서버 인증서의 서명을 중간 CA의 공개 키로 검증합니다.
2. 중간 CA 인증서의 서명을 루트의 공개 키로 검증합니다. 루트가 신뢰 저장소에 있으면 사슬이 완성됩니다.
3. 모든 인증서의 유효 기간, 용도, 그리고 서버 인증서의 SAN에 접속한 도메인이 있는지 확인합니다.

### openssl s_client로 체인 읽기

```text
$ openssl s_client -connect shop.example.com:443 -servername shop.example.com </dev/null
CONNECTED(00000003)
---
Certificate chain
 0 s:CN=shop.example.com
   i:C=US, O=Let's Encrypt, CN=R11
   a:PKEY: rsaEncryption, 2048 (bit); sigalg: RSA-SHA256
   v:NotBefore: Oct  2 08:11:40 2026 GMT; NotAfter: Dec 31 08:11:39 2026 GMT
 1 s:C=US, O=Let's Encrypt, CN=R11
   i:C=US, O=Internet Security Research Group, CN=ISRG Root X1
---
New, TLSv1.3, Cipher is TLS_AES_256_GCM_SHA384
Protocol: TLSv1.3
Verify return code: 0 (ok)
```

- `0`은 서버 인증서, `s:`는 주체, `i:`는 발급자입니다. 0번의 발급자가 1번의 주체와 같아야 사슬이 이어집니다.
- 1번의 발급자인 루트는 서버가 보내지 않아도 됩니다. 클라이언트가 이미 갖고 있습니다.
- `Verify return code: 0 (ok)`이면 검증 성공입니다. `21 (unable to verify the first certificate)`이 나오면 서버가 **중간 인증서를 빠뜨린** 것입니다.
- `-servername`은 SNI입니다. 빠뜨리면 서버가 기본 인증서를 보내 엉뚱한 결과를 볼 수 있습니다.

> [!WARNING]
> 중간 인증서 누락은 "브라우저에서는 되는데 서버 간 호출(curl, Java, Python)에서는 실패한다"로 나타납니다. 브라우저는 예전에 본 중간 인증서를 캐시하거나 인증서 안의 주소로 직접 내려받아 사슬을 채우지만, 대부분의 라이브러리는 그렇게 하지 않습니다. 서버에는 항상 **전체 체인(fullchain)** 을 설정합니다.

### 잘못 발급된 인증서는 어떻게 잡는가

신뢰 저장소에 있는 CA는 원칙적으로 **어떤 도메인의 인증서든** 발급할 수 있습니다. CA 하나가 해킹되거나 실수하면 남의 도메인 인증서가 만들어질 수 있습니다. 2011년 네덜란드 CA DigiNotar가 해킹되어 구글 도메인의 위조 인증서가 발급된 사건이 대표적입니다. 대책은 두 가지입니다.

- **인증서 투명성(CT, Certificate Transparency, RFC 6962)**: CA는 발급한 인증서를 누구나 볼 수 있는 추가 전용 공개 로그에 기록해야 하고, 브라우저는 로그 기록 증명이 없는 인증서를 거부합니다. 도메인 소유자는 CT 로그를 감시해 자기 도메인으로 모르는 인증서가 발급됐는지 확인할 수 있습니다(crt.sh 같은 검색 서비스).
- **CAA DNS 레코드**: [DNS](/courses/cs-network/03-application/01-dns)에 "이 도메인의 인증서는 이 CA만 발급할 수 있다"고 적어 두면, 다른 CA는 발급을 거부해야 합니다.

### 폐기와 짧아지는 수명

개인 키가 유출되면 인증서를 만료 전에 폐기해야 합니다. 그런데 폐기 확인 방식(CRL, OCSP)은 오랫동안 제대로 동작하지 않았습니다. 브라우저는 OCSP 서버가 응답하지 않으면 그냥 통과시키는 경우가 많았고(soft-fail), OCSP 질의는 사용자가 어느 사이트에 가는지 CA에 알려 주는 프라이버시 문제도 있었습니다. Let's Encrypt는 2025년 8월 6일 OCSP 서비스를 종료하고 CRL만 제공합니다.

업계의 결론은 "폐기에 기대지 말고 **수명을 짧게** 하자"입니다. CA/브라우저 포럼(CA/Browser Forum)의 결정(SC-081)에 따라 공개 TLS 인증서의 최대 수명은 다음과 같이 줄어듭니다.

| 적용 시점 | 최대 수명 |
|---|---|
| 2026년 3월 15일 이전 | 398일 |
| 2026년 3월 15일부터 | 200일 |
| 2027년 3월 15일부터 | 100일 |
| 2029년 3월 15일부터 | 47일 |

Let's Encrypt는 현재 90일 인증서를 기본으로 발급하며, 2028년까지 기본 수명을 45일로 줄이는 일정을 발표했습니다. 이 정도 주기라면 사람이 달력을 보고 갱신하는 운영은 불가능합니다. **ACME 프로토콜**(certbot, cert-manager, 클라우드 관리형 인증서)로 발급과 갱신을 자동화하는 것이 전제가 됩니다.

## 핵심 개념 5: mTLS — 클라이언트도 증명한다

일반 TLS에서는 서버만 인증서를 제시합니다. 클라이언트 인증은 그 위의 애플리케이션 계층(비밀번호, 토큰)이 합니다. **mTLS(mutual TLS)** 는 핸드셰이크에서 서버가 클라이언트에게도 인증서를 요구해, 양쪽이 서로를 인증합니다.

| 구분 | 일반 TLS | mTLS |
|---|---|---|
| 인증서를 제시하는 쪽 | 서버 | 서버와 클라이언트 모두 |
| 주 용도 | 브라우저 ↔ 웹사이트 | 서비스 ↔ 서비스, 기기 ↔ 서버, 금융 API |
| CA | 공개 CA | 대개 조직 내부의 사설 CA |
| 운영 부담 | 서버 인증서 갱신 | 모든 워크로드의 인증서 발급·교체·폐기 |

mTLS의 장점은 **네트워크 위치가 아니라 신원으로 접근을 통제**할 수 있다는 것입니다. "같은 VPC에 있으니 믿는다"가 아니라 "주문 서비스의 인증서를 가졌으니 결제 API 호출을 허용한다"가 됩니다. 이는 [제로 트러스트](/courses/cs-network/04-infrastructure-trends/04-network-trends)의 핵심 원리이고, 서비스 메시가 사이드카나 노드 프록시에서 mTLS를 자동으로 처리해 주는 이유입니다([클라우드 네트워킹](/courses/cs-network/04-infrastructure-trends/02-cloud-networking)). 비용은 인증서 수명 관리입니다. 수천 개의 워크로드 인증서를 몇 시간~며칠 주기로 자동 교체하는 체계 없이 mTLS를 도입하면, 인증서 만료가 곧 서비스 간 통신 장애가 됩니다.

## 실무에서는

**만료 감시는 외부에서 합니다.** 인증서 만료일을 사내 문서에 적어 두는 방식은 언젠가 실패합니다. 외부 모니터링이 실제 엔드포인트에 접속해 남은 일수를 확인하고, 자동 갱신이 실패하면 경고를 보내게 합니다. 자동화가 있으면 감시할 대상은 "만료일"이 아니라 "갱신 작업의 실패"입니다.

**TLS 종료 위치를 의식합니다.** 대부분의 구성에서 TLS는 로드 밸런서나 CDN에서 끝나고(TLS termination), 그 뒤는 평문이거나 별도의 TLS로 다시 암호화됩니다. "HTTPS를 쓴다"가 "끝에서 끝까지 암호화된다"를 뜻하지 않습니다. 규제가 있는 데이터라면 내부 구간의 암호화 여부를 확인합니다.

**인증서 검증을 끄지 않습니다.** 개발 중 `verify=False`, `curl -k`, `InsecureSkipVerify: true`로 오류를 넘긴 코드가 운영에 들어가면, 암호화는 되지만 인증이 없는 연결이 됩니다. 중간자 공격에 그대로 노출됩니다. 사설 CA를 쓴다면 그 CA 인증서를 신뢰 저장소에 추가하는 것이 올바른 해법입니다.

**자주 쓰는 진단 명령.**

| 목적 | 명령 |
|---|---|
| 체인·프로토콜·검증 결과 확인 | `openssl s_client -connect host:443 -servername host` |
| 인증서 만료일 확인 | `openssl s_client ... </dev/null 2>/dev/null \| openssl x509 -noout -dates` |
| 인증서의 도메인 목록(SAN) 확인 | `openssl x509 -noout -ext subjectAltName` |
| 핸드셰이크 과정 보기 | `curl -v https://host` 의 `* SSL connection using TLSv1.3` 줄 |

## 정리

- TLS는 기밀성·무결성·인증을 제공하며, 가장 어려운 것은 "상대가 정말 그 도메인의 주인인가"라는 인증입니다.
- 비대칭 암호로 키를 합의하고 상대를 인증한 뒤, 데이터는 빠른 대칭 암호(AEAD)로 보냅니다. 일회용 (EC)DHE 키 교환이 전방 비밀성을 보장합니다.
- TLS 1.3은 약한 방식을 제거하고 클라이언트가 키 교환 값을 먼저 보내게 해 핸드셰이크를 1왕복으로 줄였습니다. CertificateVerify 서명이 개인 키 소유를 증명합니다.
- 인증서는 중간 CA를 거쳐 신뢰 저장소의 루트까지 이어지는 사슬로 검증됩니다. 서버는 전체 체인을 보내야 하고, CT와 CAA가 오발급을 감시·제한합니다.
- 인증서 수명은 2029년 47일까지 줄어들므로 ACME 자동화가 필수입니다. mTLS는 서비스 간 신원 기반 접근 통제를 가능하게 하지만 인증서 수명 관리 체계가 필요합니다.

## 다음 강의 예고

TLS는 "통로"를 안전하게 만듭니다. 하지만 통로가 안전해도, 브라우저 안에서 악성 사이트가 내 쿠키를 이용해 요청을 보내거나 남의 스크립트가 내 페이지에서 실행되는 문제는 막지 못합니다. 다음 강의 [웹 보안과 인증](/courses/cs-network/03-application/05-web-security)에서는 동일 출처 정책, CORS, XSS·CSRF, 그리고 OAuth 2.0과 OIDC를 다룹니다.

## 더 읽을거리

- [RFC 8446 — TLS 1.3](https://www.rfc-editor.org/rfc/rfc8446), [RFC 9846 — TLS 1.3 개정판(2026년 7월)](https://www.rfc-editor.org/info/rfc9846)
- [RFC 6962 — Certificate Transparency](https://www.rfc-editor.org/rfc/rfc6962)
- [Let's Encrypt — DST Root CA X3 Expiration (September 2021)](https://letsencrypt.org/docs/dst-root-ca-x3-expiration-september-2021/)
- [Let's Encrypt — OCSP Service Has Reached End of Life (2025년 8월)](https://letsencrypt.org/2025/08/06/ocsp-service-has-reached-end-of-life)
- [Let's Encrypt — Decreasing Certificate Lifetimes to 45 Days](https://letsencrypt.org/2025/12/02/from-90-to-45.html)
- [MIT Technology Review — Fake Certificates Reveal Flaws in the Internet's Security (DigiNotar, 2011)](https://www.technologyreview.com/2011/09/16/191264/fake-certificates-reveal-flaws-in-the-internets-security/)
- [DigiCert — TLS certificate lifetimes will officially reduce to 47 days (SC-081 일정)](https://www.digicert.com/blog/tls-certificate-lifetimes-will-officially-reduce-to-47-days)
