---
title: "HTTP와 REST 해부: 메서드·상태 코드·헤더·OpenAPI"
summary: "고객 API 문서를 읽고 실제 요청·응답을 해석하는 법을 배웁니다. HTTP 메시지의 구조, 메서드의 안전성·멱등성, 상태 코드의 의미, REST 리소스 설계, 페이지네이션과 오류 응답, OpenAPI로 계약을 확인하는 절차를 로컬 서버와 MockTransport로 실습합니다."
duration: 55
level: 초급
tags: [http, rest, api, curl, openapi, status-code, pagination]
requiresKey: false
objectives:
  - HTTP 요청·응답 메시지의 시작 줄·헤더·본문을 읽고 설명할 수 있다
  - 메서드의 안전성·멱등성을 구분하고 재시도해도 되는 요청을 판단할 수 있다
  - 상태 코드와 오류 본문을 보고 성공·클라이언트 오류·서버 오류·재시도를 구분할 수 있다
  - REST 리소스와 페이지네이션·필터·오류 형식을 설계하거나 비판할 수 있다
  - OpenAPI 문서에서 경로·메서드·파라미터·스키마를 찾아 통합 계획을 세울 수 있다
---

## 왜 필요한가요?

고객이 API 문서를 보내 왔습니다. "주문 조회는 `GET /api/orders`이고, 페이지네이션은 `page` 파라미터를 쓰세요"라고 적혀 있습니다. 그런데 실제로 호출해 보니 200 응답의 본문이 `{"data": [...], "meta": {"next_cursor": "..."}}`이고, `page=2`를 보내도 같은 데이터가 돌아옵니다. 문서와 실제가 다릅니다.

또 어떤 고객 API는 재고 부족을 `400 Bad Request`로, 다른 API는 `409 Conflict`로 돌려줍니다. 결제 API는 같은 요청을 재시도해도 괜찮지만, 주문 생성 API는 재시도하면 주문이 두 개 생깁니다. **HTTP를 읽을 줄 알면 "무엇이 잘못됐고, 다시 보내도 되는가"를 판단할 수 있습니다.** 이 강의는 그 판단의 기본기를 다집니다.

## 핵심 개념 1: HTTP 메시지의 구조

HTTP 요청은 세 부분으로 이루어집니다.

```http
POST /api/orders HTTP/1.1
Host: api.hanbit.example
Content-Type: application/json
Authorization: Bearer <token>
Idempotency-Key: 7f3c2a1e

{"product_id": "P-200", "qty": 2}
```

- **시작 줄**: 메서드, 경로, HTTP 버전.
- **헤더**: `Host`, `Content-Type`, `Authorization`, `Accept`, `Idempotency-Key` 같은 메타데이터.
- **본문**: JSON·폼·바이너리. `GET`은 보통 본문이 없습니다.

응답도 비슷합니다.

```http
HTTP/1.1 201 Created
Content-Type: application/json
Location: /api/orders/HB-9002
X-Request-Id: req-8f21

{"order_id": "HB-9002", "status": "PAID"}
```

- 시작 줄의 **상태 코드**가 결과의 큰 분류를 알려 줍니다.
- `Location`은 새 리소스의 위치, `X-Request-Id`는 로그 추적에 쓰입니다.
- `Content-Type`은 본문 해석 방법을 알려 줍니다. JSON인데 `text/html`로 오면 파싱이 깨집니다.

> [!TIP]
> `curl -i`로 응답 헤더와 본문을 함께 보고, `curl -v`로 요청·응답 전체를 봅니다. 문제를 재현할 때는 **요청 ID, 상태 코드, 응답 본문, 걸린 시간**을 함께 남깁니다.

▶ 오른쪽 IDE의 `examples/01_http_server.py`를 실행해 보세요. 로컬 서버에 GET·POST를 보내고, 200·404·201 응답의 헤더와 본문, 같은 `Idempotency-Key`로 다시 보냈을 때의 차이를 직접 볼 수 있습니다.

같은 요청을 터미널에서 재현할 때는 `curl`의 출력 옵션을 조합합니다.

```bash
curl -i https://api.example/orders/HB-8001                 # 헤더 + 본문
curl -sS --max-time 5 https://api.example/orders            # 조용히, 5초 제한
curl -i -X POST https://api.example/orders \
  -H 'Content-Type: application/json' \
  -H 'Idempotency-Key: pay-HB-9002' \
  -d '{"product_id":"P-200","qty":2}'
```

`-i`는 응답 헤더를, `-sS`는 진행 표시를 숨기되 오류는 보여 주고, `--max-time`은 전체 요청 시간을 제한합니다. 장애 티켓에는 이 명령과 응답의 요청 ID를 함께 붙이면 재현이 빨라집니다.

## 핵심 개념 2: 메서드의 안전성과 멱등성

| 메서드 | 의미 | 안전(safe) | 멱등(idempotent) | 재시도 |
|---|---|---|---|---|
| GET | 조회 | 예 | 예 | 안전 |
| HEAD | 헤더만 조회 | 예 | 예 | 안전 |
| PUT | 전체 교체/생성 | 아니오 | 예 | 같은 결과면 안전 |
| PATCH | 부분 수정 | 아니오 | 보통 아니오 | 설계에 따라 다름 |
| POST | 생성/처리 | 아니오 | 아니오 | 멱등성 키 없으면 위험 |
| DELETE | 삭제 | 아니오 | 예 | 보통 안전 |

- **안전(safe)**: 서버 상태를 바꾸지 않습니다. GET을 재시도해도 부작용이 없어야 합니다.
- **멱등(idempotent)**: 같은 요청을 여러 번 보내도 결과가 한 번 보낸 것과 같습니다. PUT/DELETE는 멱등으로 설계할 수 있고, POST는 멱등성 키로 보완합니다.
- 결제·주문 생성처럼 POST로 부작용을 만드는 요청은 **Idempotency-Key**를 함께 보내고, 서버가 키를 유니크하게 저장해 중복 처리를 막습니다.

```text
POST /api/payments
Idempotency-Key: pay-HB-8001
```

같은 키로 재시도하면 서버는 새 결제를 만들지 않고 이전 결과를 돌려줍니다. 키 없이 재시도하면 고객에게 이중 결제가 생길 수 있습니다.

> [!WARNING]
> "네트워크 오류면 무조건 재시도"는 위험합니다. 요청이 서버에 도달했지만 응답이 유실됐을 수 있기 때문입니다. **멱등한 요청만 자동 재시도**하고, POST는 멱등성 키가 있을 때만 재시도합니다.

## 핵심 개념 3: 상태 코드 읽기

상태 코드는 첫 번째 숫자로 큰 의미가 나뉩니다.

| 범위 | 의미 | 예 |
|---|---|---|
| 1xx | 정보 | 101 Switching Protocols |
| 2xx | 성공 | 200 OK, 201 Created, 204 No Content |
| 3xx | 리다이렉션 | 301, 302, 304 Not Modified |
| 4xx | 클라이언트 오류 | 400, 401, 403, 404, 409, 422, 429 |
| 5xx | 서버 오류 | 500, 502, 503, 504 |

자주 만나는 코드를 구분합니다.

- **400 Bad Request**: 요청 형식·값이 잘못됨. 재시도해도 같은 결과입니다.
- **401 Unauthorized**: 인증이 없거나 만료됨. 실제 의미는 "unauthenticated"입니다.
- **403 Forbidden**: 인증은 됐지만 권한이 없음.
- **404 Not Found**: 리소스가 없음. 경로 오타인지, 정말 없는지 확인합니다.
- **409 Conflict**: 현재 상태와 충돌. 중복 주문, 재고 부족, 버전 충돌.
- **422 Unprocessable Entity**: 문법은 맞지만 의미 검증 실패(FastAPI가 자주 씀).
- **429 Too Many Requests**: 레이트 리밋. `Retry-After` 헤더를 확인합니다.
- **500 Internal Server Error**: 서버 버그. 재시도로 해결되지 않을 수 있습니다.
- **502 Bad Gateway / 503 Service Unavailable / 504 Gateway Timeout**: 앞단 프록시·과부하·업스트림 지연. 일시적일 수 있어 제한적 재시도 대상입니다.

오류 본문도 읽습니다. 좋은 API는 `{"error": {"code": "OUT_OF_STOCK", "message": "...", "details": {...}}}`처럼 기계가 읽을 코드와 사람이 읽을 메시지를 함께 줍니다. 상태 코드만 보고 추측하지 말고 본문의 오류 코드를 봅니다.

## 핵심 개념 4: REST 리소스와 페이지네이션

REST는 리소스를 URI로 표현하고 HTTP 메서드로 행위를 나타내는 스타일입니다.

```text
GET    /api/orders?status=PAID&limit=20
GET    /api/orders/HB-9002
POST   /api/orders
PATCH  /api/orders/HB-9002
DELETE /api/orders/HB-9002
```

- 리소스는 명사·복수형으로 씁니다. `/getOrders`보다 `/orders`가 읽기 쉽습니다.
- 동작은 메서드로 표현합니다. `/orders/HB-9002/cancel` 같은 액션 경로는 불가피할 때만 씁니다.
- 필터·정렬·페이지네이션은 쿼리 파라미터로 둡니다.
- 응답에는 다음 페이지 정보가 필요합니다.

페이지네이션은 크게 세 가지입니다.

| 방식 | 예 | 특징 |
|---|---|---|
| 오프셋 | `?offset=40&limit=20` | 구현 쉽지만 깊은 페이지에서 느리고, 중간 삽입 시 중복·누락 |
| 페이지 번호 | `?page=3&size=20` | 사람이 읽기 쉽지만 같은 문제 |
| 커서 | `?cursor=eyJpZCI6MTIzfQ` | 안정적, 대량 데이터에 적합, 커서 불투명 |

`Link` 헤더를 쓰는 API도 있습니다.

```text
Link: <https://api.example/orders?cursor=abc>; rel="next", <...>; rel="last"
```

통합 코드는 **다음 페이지가 없을 때까지** 반복하되, 무한 루프를 막는 최대 페이지 수와 중복 ID 검사를 둡니다. `next`가 `null`인지, `has_more`가 `false`인지, 빈 배열인지 등 종료 조건을 문서에서 확인합니다.

▶ 오른쪽 IDE의 `examples/02_rest_client.py`를 실행해 보세요. `httpx.MockTransport`로 커서 페이지네이션을 흉내 내고, 두 번째 요청에 `cursor=abc`가 붙는지, `next_cursor`가 `null`일 때 반복이 끝나는지 확인할 수 있습니다.

## 핵심 개념 5: OpenAPI로 계약 확인하기

OpenAPI는 HTTP API의 경로·메서드·파라미터·요청/응답 스키마를 기계가 읽을 수 있는 JSON/YAML로 적은 문서입니다.

```json
{
  "openapi": "3.1.0",
  "paths": {
    "/orders": {
      "get": {
        "parameters": [
          {"name": "status", "in": "query", "schema": {"type": "string"}},
          {"name": "cursor", "in": "query", "schema": {"type": "string"}}
        ],
        "responses": {"200": {"description": "주문 목록"}}
      }
    }
  }
}
```

OpenAPI가 있으면 다음을 할 수 있습니다.

- 경로·메서드·필수 파라미터를 한눈에 봅니다.
- 응답 스키마로 타입을 생성하거나 검증합니다.
- 예제 요청을 만들고, 계약 테스트를 자동화합니다.
- 문서와 실제 응답이 다른 부분을 찾습니다.

문서가 없거나 오래됐다면 실제 응답을 캡처해 **관찰된 계약**을 만들고, 고객에게 확인합니다. 문서만 믿고 통합하면 운영에서 깨집니다.

▶ 오른쪽 IDE의 `examples/03_openapi.py`를 실행해 보세요. OpenAPI의 `paths`에서 오퍼레이션과 필수 파라미터를 뽑고, 응답 코드 목록을 읽어 재시도·오류 처리 계획의 재료로 쓰는 방법을 볼 수 있습니다.

> [!IMPORTANT]
> API 통합의 첫 산출물은 코드가 아니라 **계약 표**입니다. 경로, 메서드, 인증, 필수 파라미터, 성공·오류 응답, 페이지네이션, 레이트 리밋, 재시도 가능 여부를 적습니다. 이 표가 테스트와 문서의 기준이 됩니다.

## 핵심 개념 6: 캐싱과 조건부 요청

GET 응답은 캐시될 수 있습니다. 캐시는 네트워크와 서버 부하를 줄이지만, 오래된 데이터를 보여 줄 위험도 있습니다.

```http
Cache-Control: public, max-age=60
ETag: "v42"
Vary: Accept-Encoding, Authorization
```

- `Cache-Control: max-age=60`은 60초 동안 캐시해도 된다는 뜻입니다.
- `ETag`는 응답 내용의 버전입니다. 클라이언트가 `If-None-Match: "v42"`로 다시 요청하면, 내용이 그대로일 때 서버는 본문 없이 `304 Not Modified`를 돌려줍니다.
- `Vary`는 캐시 키에 포함할 요청 헤더입니다. 인증된 응답을 공유 캐시에 저장하면 다른 사용자의 데이터가 노출될 수 있으므로 `Cache-Control: private`을 쓰거나 캐시를 피합니다.

조건부 요청은 대역폭을 아끼고, 변경되지 않은 데이터를 다시 내려받지 않게 합니다. 하지만 **캐시된 404나 오래된 200**이 장애를 만드는 경우도 있습니다. 배포 직후 캐시 무효화 전략, `Cache-Control: no-store`가 필요한 민감 응답, CDN의 TTL을 함께 설계합니다.

## 실무에서는

**계약 표를 먼저 만듭니다.** 코드를 쓰기 전에 고객과 다음 항목을 표로 확인합니다.

| 항목 | 확인할 내용 |
|---|---|
| 경로·메서드 | 리소스 URL, 지원 메서드, 버전 |
| 인증 | API 키·OAuth2·mTLS, 토큰 만료와 갱신 |
| 필수 파라미터 | 이름, 위치(query/path/header), 타입, 기본값 |
| 성공 응답 | 상태 코드, 본문 스키마, `Location` |
| 오류 응답 | 코드·메시지 형식, 재시도 가능 여부 |
| 페이지네이션 | 방식, 종료 조건, 최대 크기 |
| 레이트 리밋 | 한도, `Retry-After`, 버스트 정책 |
| 멱등성 | 지원 여부, 키 헤더 이름, 보관 기간 |

**타임아웃을 반드시 겁니다.** 연결 타임아웃과 읽기 타임아웃을 구분하고, 전체 요청 예산을 정합니다. 타임아웃 없는 HTTP 클라이언트는 장애 때 스레드를 무한정 잡습니다.

**재시도는 제한적으로.** 429·502·503·504와 네트워크 오류는 지수 백오프로 재시도할 수 있습니다. 400·401·403·404·409는 재시도해도 같은 결과이므로 고치거나 사용자에게 알립니다. POST는 멱등성 키가 있을 때만 재시도합니다.

| 상황 | 자동 재시도 | 이유 |
|---|---|---|
| GET 500/502/503/504 | 가능 | 일시적 서버·프록시 장애일 수 있음 |
| GET 429 | `Retry-After`만큼 대기 후 | 레이트 리밋 |
| POST 500 (키 없음) | 하지 않음 | 서버가 처리했을 수 있음 |
| POST 500 (멱등성 키 있음) | 가능 | 같은 키로 중복 방지 |
| 400/401/403/404/409 | 하지 않음 | 요청·권한·상태 문제 |
| 연결 타임아웃 | 멱등 요청만 | 도달 여부를 알 수 없음 |

재시도 횟수는 2~3회로 제한하고, 지터를 더해 여러 클라이언트가 동시에 몰리지 않게 합니다. 재시도 사이에 요청 ID를 유지하면 서버 로그에서 같은 요청의 재시도를 추적할 수 있습니다.

**오류를 구조화해 기록합니다.** 상태 코드, 오류 코드, 요청 ID, 경로, 걸린 시간, 재시도 횟수를 로그에 남깁니다. 고객에게 "500이 났어요"가 아니라 "이 요청 ID가 503을 세 번 받았고, Retry-After는 2초였습니다"라고 말할 수 있어야 합니다.

**페이지네이션 종료 조건을 테스트합니다.** 마지막 페이지, 빈 페이지, 중간에 삭제된 항목, 중복 커서를 테스트합니다. 무한 루프는 실제 장애로 이어집니다.

**흔한 실수**를 정리합니다.

- `GET`에 부작용을 넣습니다.
- POST를 멱등성 키 없이 재시도합니다.
- 모든 4xx를 같은 방식으로 처리합니다.
- 응답의 `Content-Type`을 확인하지 않고 `json()`을 호출합니다.
- `next` 링크를 절대 URL로 착각해 base URL과 중복 결합합니다.
- 오류 본문을 버리고 상태 코드만 로그에 남깁니다.

```mermaid
sequenceDiagram
    participant C as 클라이언트
    participant A as API
    C->>A: GET /orders?status=PAID&limit=2
    A-->>C: 200 OK, data + next_cursor
    C->>A: GET /orders?cursor=abc
    A-->>C: 200 OK, data + next_cursor=null
    Note over C: 다음 커서가 없으면 종료
    C->>A: POST /orders (Idempotency-Key)
    A-->>C: 201 Created, Location
```

## 정리

- HTTP 메시지는 시작 줄·헤더·본문으로 구성되고, 상태 코드와 `Content-Type`·`Location`·`Retry-After` 같은 헤더가 의미를 전달합니다.
- 메서드의 안전성·멱등성을 이해해야 재시도 여부를 판단할 수 있습니다. POST는 멱등성 키로 보완합니다.
- 상태 코드는 2xx/3xx/4xx/5xx로 분류하고, 오류 본문의 코드와 메시지까지 읽습니다.
- REST는 리소스와 메서드로 설계하고, 페이지네이션은 종료 조건과 중복을 테스트합니다.
- OpenAPI와 관찰된 응답으로 계약 표를 만들고, 타임아웃·재시도·오류 로깅을 함께 설계합니다.

## 다음 강의 예고

다음 강의 [인증과 인가](/courses/fde/05-web-api-integration/02-auth)에서는 API 키, OAuth2의 주요 흐름, JWT의 구조와 검증, SSO(SAML/OIDC), 서비스 계정과 최소 권한을 다룹니다. 이번 강의의 `Authorization` 헤더가 어디서 오고 어떻게 검증되는지 이어집니다.

## 더 읽을거리

- [MDN — HTTP 메시지](https://developer.mozilla.org/ko/docs/Web/HTTP/Messages)
- [RFC 9110 — HTTP Semantics](https://www.rfc-editor.org/rfc/rfc9110)
- [OpenAPI Specification](https://spec.openapis.org/oas/latest.html)
