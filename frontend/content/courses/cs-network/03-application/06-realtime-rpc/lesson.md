---
title: "실시간 통신과 RPC: WebSocket, SSE, gRPC, WebRTC"
summary: "요청-응답이라는 HTTP의 기본 틀을 넘어, 서버가 먼저 데이터를 보내야 하는 실시간 통신과 서비스 간 RPC를 다룹니다. 폴링에서 SSE·WebSocket으로의 발전, gRPC가 HTTP/2 위에서 동작하는 방식, WebRTC가 NAT를 넘어 브라우저끼리 직접 연결하는 원리, 그리고 LLM 응답 스트리밍이 실제로 어떤 기술을 쓰는지 이해하고 상황에 맞게 고를 수 있게 됩니다."
duration: 50
level: 중급
tags: [network, websocket, sse, grpc, webrtc, streaming, llm]
requiresKey: false
objectives:
  - 폴링·롱 폴링·SSE·WebSocket의 동작 방식과 비용을 비교할 수 있다
  - WebSocket 업그레이드 핸드셰이크와 SSE 이벤트 형식을 읽을 수 있다
  - gRPC가 HTTP/2의 스트림과 트레일러를 이용하는 방식과 운영상 주의점을 설명할 수 있다
  - WebRTC가 STUN·TURN·ICE로 NAT를 통과하는 원리를 설명할 수 있다
  - LLM 스트리밍 응답이 프록시를 거칠 때 생기는 문제를 진단하고 요구사항에 맞는 통신 방식을 선택할 수 있다
---

## 왜 필요한가요?

사내 AI 상담 챗봇을 개발합니다. 로컬에서는 모델의 답변이 글자 단위로 자연스럽게 흘러나오는데, 스테이징 서버에 배포하자 화면이 10초 동안 멈춰 있다가 답변 전체가 한꺼번에 나타납니다. 모델 API도, 백엔드 코드도 바뀌지 않았습니다. 바뀐 것은 백엔드 앞에 놓인 nginx 리버스 프록시였습니다. nginx는 기본적으로 뒤쪽 서버의 응답을 **버퍼에 모았다가** 클라이언트에 보냅니다. 일반 응답에서는 효율을 높이는 동작이지만, 조각조각 흘려보내야 하는 스트리밍 응답에서는 조각들을 모두 붙잡아 두는 결과가 됩니다. 또 일부 요청은 60초 근처에서 끊겼는데, 이는 프록시의 응답 읽기 타임아웃 때문이었습니다.

LLM 서비스, 채팅, 주식 시세, 협업 편집기, 배달 위치 추적은 모두 "서버가 클라이언트에게 계속 말해야" 합니다. [HTTP/1.1](/courses/cs-network/03-application/02-http1)의 기본 모델인 "클라이언트가 묻고 서버가 한 번 답한다"로는 이를 자연스럽게 표현할 수 없습니다. 이 강의에서는 이 문제를 푸는 기술들이 각각 무엇을 포기하고 무엇을 얻었는지, 그리고 중간의 프록시·로드 밸런서와 어떻게 부딪히는지를 봅니다.

## 핵심 개념 1: 폴링에서 서버 푸시까지

가장 단순한 방법은 **폴링(polling)** 입니다. 클라이언트가 3초마다 "새 메시지 있어?"라고 묻습니다. 구현은 쉽지만 대부분의 요청이 "없음"으로 끝나 낭비가 크고, 새 메시지가 생겨도 다음 질의까지 최대 3초를 기다립니다.

**롱 폴링(long polling)** 은 서버가 새 데이터가 생길 때까지 응답을 미룹니다. 데이터가 생기면 즉시 응답하고, 클라이언트는 받자마자 다시 요청합니다. 지연은 줄지만 메시지마다 요청·응답 헤더가 오가고, 연속된 메시지 사이의 틈에서 데이터를 놓치지 않으려면 커서 관리가 필요합니다.

결국 필요한 것은 **연결 하나를 열어 두고 서버가 원할 때마다 보내는 것**입니다. 이를 HTTP 응답 본문을 길게 늘이는 방식으로 푼 것이 SSE, HTTP에서 출발해 별도의 양방향 프로토콜로 갈아타는 방식으로 푼 것이 WebSocket입니다.

## 핵심 개념 2: SSE — 끝나지 않는 HTTP 응답

**SSE(Server-Sent Events)** 는 WHATWG HTML 표준에 정의된 방식으로, 서버가 `Content-Type: text/event-stream` 응답을 닫지 않고 이벤트를 텍스트로 계속 이어 씁니다.

```text
$ curl -N https://api.example.com/v1/chat/stream -d '{"q":"배송 언제 와요?"}'

event: message_start
data: {"id":"msg_01"}

event: delta
data: {"text":"주문하신 상품은"}

event: delta
data: {"text":" 내일 도착 예정입니다."}

event: message_stop
data: {}
```

형식은 `필드: 값` 줄들과 이벤트를 구분하는 빈 줄이 전부입니다(`-N`은 curl의 출력 버퍼링을 끄는 옵션입니다). 브라우저에는 `EventSource` API가 있어, 연결이 끊기면 **자동으로 재연결**하고, 서버가 이벤트에 `id:`를 붙였다면 재연결 시 `Last-Event-ID` 헤더로 마지막으로 받은 위치를 알려 줍니다.

SSE의 장점은 **그냥 HTTP라는 것**입니다. 기존의 인증(쿠키, 헤더), 로드 밸런서, 프록시, 압축, 그리고 [HTTP/2 멀티플렉싱](/courses/cs-network/03-application/03-http2-http3-quic)이 그대로 동작합니다. 한계는 **단방향**(서버 → 클라이언트)이라는 점과 텍스트 기반이라는 점입니다. HTTP/1.1에서는 호스트당 연결 수 제한(브라우저마다 약 6개) 때문에 탭을 여러 개 열면 SSE 연결이 다른 요청을 막을 수 있지만, HTTP/2에서는 스트림 하나만 쓰므로 이 문제가 사라집니다.

### LLM 스트리밍은 SSE를 씁니다

Anthropic의 Messages API와 OpenAI API는 `stream: true`로 요청하면 SSE로 응답을 흘려보냅니다. LLM 스트리밍은 "질문 하나에 긴 답 하나"이므로 요청은 일반 POST로 한 번 보내고 응답만 조각조각 받으면 됩니다. 양방향 채널이 필요 없으니, HTTP 인프라를 그대로 쓸 수 있는 SSE가 자연스러운 선택입니다. 에이전트가 도구와 통신하는 MCP(Model Context Protocol)도 2025-03-26 사양에서 원격 전송 방식을 "Streamable HTTP"로 바꿨는데, 일반 HTTP POST 응답을 필요할 때 SSE 스트림으로 이어 가는 구조입니다. 실제 코드는 [Messages API](/courses/claude/06-claude-api/01-messages-api) 강의에서 다룹니다.

## 핵심 개념 3: WebSocket — HTTP로 시작해 갈아타기

**WebSocket**(RFC 6455, 2011년)은 진짜 양방향 채널입니다. 클라이언트와 서버가 아무 때나 서로에게 메시지를 보낼 수 있습니다. 연결은 HTTP 요청으로 시작해, 서버의 동의를 받아 같은 TCP 연결에서 프로토콜을 바꿉니다.

```text
> GET /chat HTTP/1.1
> Host: chat.example.com
> Upgrade: websocket
> Connection: Upgrade
> Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==
> Sec-WebSocket-Version: 13
> Origin: https://app.example.com
>
< HTTP/1.1 101 Switching Protocols
< Upgrade: websocket
< Connection: Upgrade
< Sec-WebSocket-Accept: s3pPLMBiTxaQ9kYGzzhZRbK+xOo=
```

왜 HTTP로 시작할까요? 80·443 포트와 기존 프록시·방화벽을 그대로 통과하기 위해서입니다. `101` 이후부터 이 TCP 연결에는 더 이상 HTTP가 아니라 WebSocket **프레임**이 오갑니다. 프레임에는 텍스트·바이너리 메시지, 그리고 연결 확인용 ping/pong, close 같은 제어 프레임이 있습니다.

`Sec-WebSocket-Key`와 `Accept`는 보안 인증이 아니라, 서버가 정말 WebSocket을 이해한다는 확인 절차입니다. WebSocket 핸드셰이크에는 [CORS](/courses/cs-network/03-application/05-web-security)가 적용되지 않으므로, 서버는 `Origin` 헤더를 직접 검사해야 합니다. 이를 빠뜨리면 악성 사이트가 사용자의 쿠키로 WebSocket을 열어 데이터를 주고받는 **교차 사이트 WebSocket 하이재킹**이 가능해집니다.

### WebSocket의 운영 비용

WebSocket 연결은 HTTP 요청이 아니라 **오래 사는 TCP 연결**입니다. 이 점이 운영에서 여러 문제를 만듭니다.

- **상태가 서버에 붙습니다.** 연결된 사용자 목록이 서버마다 흩어져 있으므로, "방 3번의 모든 사용자에게 보내기"를 하려면 서버들 사이에 Redis Pub/Sub 같은 메시지 버스가 필요합니다.
- **배포가 어렵습니다.** 서버를 재시작하면 수만 개의 연결이 동시에 끊기고, 모든 클라이언트가 같은 순간 재연결을 시도합니다(재연결 폭주). 클라이언트는 무작위 지연(지터)을 둔 지수 백오프로 재연결해야 합니다.
- **유휴 타임아웃과 싸웁니다.** 메시지가 없는 동안 로드 밸런서나 NAT가 연결을 조용히 정리합니다. [지난 모듈의 원칙](/courses/cs-network/02-transport/03-sockets-io-models)대로, 중간 장비의 유휴 타임아웃보다 짧은 주기로 ping/pong을 보냅니다.

WebSocket은 HTTP/2(RFC 8441)와 HTTP/3(RFC 9220) 위에서도 스트림 하나로 동작하도록 확장됐지만, 지원 여부는 서버·프록시마다 다르므로 확인이 필요합니다.

## 핵심 개념 4: gRPC — HTTP/2 위의 RPC

**RPC(Remote Procedure Call)** 는 다른 서버의 함수를 로컬 함수처럼 호출하는 모델입니다. 구글이 공개한 **gRPC**는 서비스 간 통신에서 가장 널리 쓰이는 RPC 프레임워크입니다.

```protobuf
service OrderService {
  rpc GetOrder(GetOrderRequest) returns (Order);                       // 단항
  rpc WatchDeliveries(WatchRequest) returns (stream DeliveryEvent);    // 서버 스트리밍
  rpc UploadScans(stream Scan) returns (UploadSummary);                // 클라이언트 스트리밍
  rpc Chat(stream ChatMessage) returns (stream ChatMessage);           // 양방향 스트리밍
}
```

gRPC의 설계는 HTTP/2를 적극적으로 활용합니다.

| gRPC 개념 | HTTP/2에서의 실체 |
|---|---|
| 호출 하나 | 스트림 하나 (`POST /패키지.OrderService/GetOrder`) |
| 요청·응답 메시지 | DATA 프레임에 담긴 Protocol Buffers 바이너리 |
| 스트리밍 | 한 스트림에서 메시지를 여러 개 연달아 전송 |
| 호출 결과 상태 | 본문 뒤에 오는 **트레일러** 헤더 `grpc-status` |
| 마감 시간 | `grpc-timeout` 헤더로 전파 |

**Protocol Buffers**는 스키마(`.proto`)에서 각 언어의 코드를 생성하는 바이너리 직렬화 형식입니다. JSON보다 작고 파싱이 빠르며, 스키마가 계약 역할을 해 필드 번호를 지키면 하위 호환을 유지하며 진화할 수 있습니다.

**트레일러**가 왜 필요할까요? 스트리밍 응답은 메시지를 다 보낸 뒤에야 "결국 성공했는가"를 알 수 있습니다. 그래서 gRPC는 HTTP 상태 코드(항상 200)가 아니라 본문 뒤에 오는 트레일러의 `grpc-status`로 결과를 알립니다. 이 때문에 운영에서 두 가지를 주의해야 합니다.

- **HTTP 상태 코드 기반 모니터링은 gRPC 오류를 보지 못합니다.** 로드 밸런서 대시보드에는 200만 보이는데 실제로는 `UNAVAILABLE` 오류가 쏟아지는 상황이 생깁니다. gRPC 상태 코드를 이해하는 L7 프록시나 애플리케이션 지표가 필요합니다.
- **브라우저는 gRPC를 직접 쓸 수 없습니다.** 브라우저의 fetch API로는 HTTP/2 프레임과 트레일러를 세밀하게 다룰 수 없어서, gRPC-Web 같은 변환 계층(프록시)이 필요합니다. 그래서 gRPC는 주로 **서비스 간** 통신에 쓰고, 브라우저와는 REST/JSON이나 SSE를 씁니다.

[HTTP/2 강의](/courses/cs-network/03-application/03-http2-http3-quic)에서 본 것처럼, gRPC 클라이언트는 연결 하나를 오래 유지하므로 L4 로드 밸런서로는 부하가 고르게 분산되지 않습니다. L7 로드 밸런서나 클라이언트 측 로드 밸런싱을 씁니다. 또 호출마다 **마감 시간(deadline)** 을 설정하는 것이 gRPC의 관례입니다. 마감 시간이 없는 호출은 뒤쪽 서비스가 멈추면 영원히 기다리며 자원을 붙잡습니다.

## 핵심 개념 5: WebRTC — 브라우저끼리 직접

화상 회의와 음성 통화는 앞의 기술들과 요구가 다릅니다. 지연이 수백 ms를 넘으면 대화가 어색해지고, 늦게 도착한 음성 패킷은 재전송받아 봐야 쓸모가 없습니다. 그래서 **WebRTC**(W3C 권고안, 2021년 1월)는 두 가지를 택했습니다.

- **UDP 기반**: 손실된 패킷을 기다리지 않고 건너뛰는 편이 낫습니다(오디오·비디오는 SRTP, 데이터 채널은 SCTP over DTLS).
- **가능하면 P2P**: 서버를 거치지 않고 두 브라우저가 직접 통신하면 지연과 서버 대역폭이 모두 줄어듭니다.

문제는 [NAT](/courses/cs-network/01-foundations/04-nat-dhcp-icmp-ipv6)입니다. 두 사용자 모두 사설 주소 뒤에 있으면 서로의 주소를 모르고, 바깥에서 먼저 들어오는 연결은 NAT가 막습니다. WebRTC는 **ICE(Interactive Connectivity Establishment)** 절차로 이를 넘습니다.

```mermaid
flowchart TD
    A["시그널링 서버로 연결 정보 교환 — 표준 밖, 보통 WebSocket"] --> B["후보 주소 수집"]
    B --> C["호스트 후보: 내 사설 IP"]
    B --> D["STUN 서버에 물어 얻은 공인 IP와 포트"]
    B --> E["TURN 릴레이 서버의 주소"]
    C --> F{"후보 쌍마다 연결 시도"}
    D --> F
    E --> F
    F -- "같은 망" --> G["사설 IP로 직접 연결"]
    F -- "NAT 구멍 뚫기 성공" --> H["공인 주소로 P2P 연결"]
    F -- "모두 실패, 대칭형 NAT·방화벽" --> I["TURN 서버가 중계"]
```

- **STUN**: "바깥에서 보기에 내 주소와 포트가 무엇인가"를 알려 주는 서버입니다. 양쪽이 서로의 공인 주소로 동시에 패킷을 보내면 많은 NAT에서 구멍이 뚫립니다(hole punching).
- **TURN**: 직접 연결이 불가능할 때 모든 미디어를 중계하는 서버입니다. 대칭형 NAT나 UDP를 막는 기업 방화벽에서는 결국 TURN이 필요하며, 모든 트래픽이 지나가므로 대역폭 비용이 큽니다.
- **시그널링**: 서로의 후보 주소와 코덱 정보를 교환하는 단계로, WebRTC 표준은 방법을 정하지 않습니다. 보통 WebSocket 서버로 구현합니다.

참가자가 많은 회의에서는 모든 사람이 서로에게 직접 보내면 업로드가 감당이 안 되므로, 각자 서버(SFU)에 한 번 보내고 서버가 나머지에게 나눠 주는 구조를 씁니다. "P2P"라고 해도 실제 서비스에는 시그널링·STUN·TURN·SFU 서버가 모두 필요합니다.

## 핵심 개념 6: 무엇을 고를 것인가

| 기술 | 방향 | 전송 | 강점 | 약점 | 어울리는 곳 |
|---|---|---|---|---|---|
| 폴링 | 클라이언트 → 서버 | HTTP | 단순, 어디서나 동작 | 지연·낭비 | 분 단위 갱신, 배치 상태 확인 |
| SSE | 서버 → 클라이언트 | HTTP | HTTP 인프라 그대로, 자동 재연결 | 단방향, 텍스트 | LLM 스트리밍, 알림, 진행률 |
| WebSocket | 양방향 | HTTP에서 업그레이드한 TCP | 낮은 지연의 양방향 메시지 | 상태 있는 연결의 운영 비용 | 채팅, 협업 편집, 게임 |
| gRPC | 양방향 스트리밍 | HTTP/2 | 스키마, 성능, 코드 생성 | 브라우저 직접 사용 불가 | 서비스 간 통신 |
| WebRTC | 양방향, P2P | UDP | 최저 지연, 손실 허용 미디어 | NAT 통과용 서버 필요, 복잡 | 화상·음성, 실시간 미디어 |

판단 순서는 단순합니다. 클라이언트가 보낼 것이 가끔이고 서버가 주로 말한다면 SSE부터 검토합니다. 클라이언트도 자주, 낮은 지연으로 말해야 하면 WebSocket. 상대가 브라우저가 아니라 다른 서비스라면 gRPC. 오디오·비디오라면 WebRTC입니다.

## 실무에서는

**스트리밍은 경로 전체가 협조해야 합니다.** 도입부의 문제를 해결하려면 경로의 모든 구간을 확인합니다.

```text
# nginx: 스트리밍 경로의 버퍼링 끄기, 읽기 타임아웃 늘리기
location /v1/chat/stream {
    proxy_pass http://backend;
    proxy_http_version 1.1;
    proxy_buffering off;
    proxy_read_timeout 300s;
}
```

- 리버스 프록시의 응답 버퍼링(nginx는 응답 헤더 `X-Accel-Buffering: no`로도 끌 수 있습니다)
- 응답 압축: gzip 압축기가 데이터를 모았다가 내보내면 스트리밍이 끊겨 보입니다
- 로드 밸런서·CDN의 유휴·응답 타임아웃
- 애플리케이션 프레임워크의 출력 버퍼, 클라이언트 라이브러리의 버퍼

**연결 수를 용량 계획에 넣습니다.** SSE와 WebSocket은 사용자마다 연결 하나를 오래 붙잡습니다. 동시 접속 10만 명이면 연결 10만 개이고, 이는 [이벤트 루프 기반 서버](/courses/cs-network/02-transport/03-sockets-io-models)와 파일 디스크립터 한도, 로드 밸런서의 연결 한도를 함께 봐야 하는 문제입니다.

**재연결과 재개를 설계합니다.** 모바일 네트워크에서 연결은 반드시 끊깁니다. 이벤트에 ID를 붙여 끊긴 지점부터 재개할 수 있게 하고, 재연결에는 지터를 둔 백오프를 씁니다. LLM 스트리밍처럼 재개가 어려운 응답은, 끊기면 서버에서 생성을 중단할지(비용 절감) 끝까지 생성해 저장할지 정책을 정합니다.

## 정리

- 폴링은 단순하지만 낭비와 지연이 있고, 롱 폴링은 지연을 줄이지만 요청 오버헤드가 남습니다.
- SSE는 끝나지 않는 HTTP 응답으로 서버 → 클라이언트 이벤트를 보냅니다. HTTP 인프라를 그대로 쓰고 자동 재연결을 지원해, LLM API 스트리밍의 표준적 선택입니다.
- WebSocket은 HTTP 업그레이드로 시작하는 양방향 채널입니다. Origin 검사, 서버 간 메시지 버스, 재연결 폭주, 유휴 타임아웃을 함께 설계해야 합니다.
- gRPC는 HTTP/2 스트림 위에 Protocol Buffers 메시지를 싣고 결과를 트레일러로 알립니다. 서비스 간 통신에 강하지만 브라우저와 HTTP 상태 기반 모니터링에는 맞지 않습니다.
- WebRTC는 UDP와 P2P로 최저 지연을 얻고, STUN·TURN·ICE로 NAT를 넘습니다. 스트리밍은 프록시 버퍼링·압축·타임아웃까지 경로 전체를 확인해야 합니다.

## 다음 강의 예고

이번 모듈에서 클라이언트와 서버 사이의 프로토콜을 모두 봤습니다. 실제 서비스에서는 그 사이에 로드 밸런서, 리버스 프록시, CDN이 끼어 있고, 오늘 본 문제의 상당수(버퍼링, 타임아웃, 연결 분산)가 그곳에서 생깁니다. 다음 모듈의 첫 강의 [로드 밸런서·프록시·CDN](/courses/cs-network/04-infrastructure-trends/01-load-balancing-cdn)에서 이 중간 계층을 다룹니다.

## 더 읽을거리

- [WHATWG HTML — Server-sent events](https://html.spec.whatwg.org/multipage/server-sent-events.html)
- [RFC 6455 — The WebSocket Protocol](https://www.rfc-editor.org/rfc/rfc6455), [RFC 8441 — WebSockets over HTTP/2](https://www.rfc-editor.org/rfc/rfc8441), [RFC 9220 — WebSockets over HTTP/3](https://www.rfc-editor.org/rfc/rfc9220)
- [gRPC over HTTP/2 프로토콜 명세](https://grpc.github.io/grpc/core/md_doc__p_r_o_t_o_c_o_l-_h_t_t_p2.html)
- [W3C — WebRTC: Real-Time Communication in Browsers](https://www.w3.org/TR/webrtc/)
- [Anthropic — Streaming Messages](https://platform.claude.com/docs/en/build-with-claude/streaming), [OpenAI — Streaming API responses](https://developers.openai.com/api/docs/guides/streaming-responses)
- [Model Context Protocol 2025-03-26 변경 사항 (Streamable HTTP)](https://modelcontextprotocol.io/specification/2025-03-26/changelog)
