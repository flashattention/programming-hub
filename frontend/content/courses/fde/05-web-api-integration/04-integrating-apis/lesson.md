---
title: "외부 API 통합: 페이지네이션, 레이트 리밋, 재시도·백오프, 웹훅"
summary: "고객·파트너 API를 안정적으로 호출하는 법을 배웁니다. 커서 페이지네이션의 종료 조건, 429와 Retry-After를 존중하는 지수 백오프, 멱등성 키, 타임아웃·서킷 브레이커, 웹훅 서명 검증과 재전송 대응을 MockTransport로 실습합니다."
duration: 65
level: 중급
tags: [python, httpx, api, retry, backoff, pagination, webhook, rate-limit]
requiresKey: false
objectives:
  - 커서·오프셋 페이지네이션을 끝까지 안전하게 순회할 수 있다
  - 429·5xx·네트워크 오류를 구분해 지수 백오프와 Retry-After로 재시도할 수 있다
  - 멱등성 키와 타임아웃으로 중복 부작용과 무한 대기를 막을 수 있다
  - 웹훅 서명을 검증하고 재전송·순서 뒤바뀜을 견디는 처리기를 만들 수 있다
  - 서킷 브레이커·메트릭·로그로 외부 의존성 장애를 관측할 수 있다
---

## 왜 필요한가요?

고객 API가 가끔 503을 돌려줍니다. 처음에는 재시도 없이 실패했고, 다음에는 무한 재시도로 상대 서버를 더 괴롭혔습니다. 어떤 날은 429와 함께 `Retry-After: 30`이 왔는데도 즉시 다시 호출해 차단이 길어졌습니다. 주문 목록은 커서 페이지네이션인데 `page` 파라미터를 보내 같은 데이터를 계속 읽었습니다. 웹훅은 서명을 확인하지 않아 누구나 보낸 가짜 이벤트를 처리했습니다.

외부 API 통합은 **내 코드가 통제할 수 없는 실패**를 다루는 일입니다. 이 강의는 재시도·페이지네이션·웹훅을 **작은 재현 가능한 코드**로 익히고, 어떤 실패를 재시도하고 어떤 실패를 포기해야 하는지 판단하는 기준을 세웁니다.

## 핵심 개념 1: 타임아웃과 재시도 분류

외부 호출에는 항상 타임아웃을 겁니다.

```python
import httpx

with httpx.Client(timeout=httpx.Timeout(5.0, connect=2.0)) as client:
    res = client.get("https://api.example/orders", params={"limit": 20})
```

- **연결 타임아웃**: TCP/TLS 연결까지 기다리는 시간.
- **읽기 타임아웃**: 응답 바이트를 기다리는 시간.
- **전체 타임아웃**: 요청 전체 예산.

`httpx`에서는 `ConnectTimeout`·`ReadTimeout`·`WriteTimeout`·`PoolTimeout`이 `TimeoutException`으로 묶이고, `TimeoutException`은 `TransportError`의 하위입니다. 재시도 코드에서 `httpx.TransportError`를 잡으면 연결 오류·타임아웃을 함께 처리할 수 있지만, **에러 종류별로 다른 대응**이 필요할 때는 세부 예외를 구분합니다. 예를 들어 커넥션 풀 고갈(`PoolTimeout`)은 재시도보다 풀 크기·동시성 조정이 먼저입니다.

재시도는 실패를 분류한 뒤 결정합니다.

| 실패 | 재시도 | 이유 |
|---|---|---|
| 429 | `Retry-After` 후 | 레이트 리밋, 기다리면 성공 가능 |
| 500·502·503·504 | 지수 백오프 | 일시적 서버·프록시 장애 |
| 연결 오류·읽기 타임아웃 | 멱등 요청만 | 도달 여부를 알 수 없음 |
| 400·401·403·404·409·422 | 안 함 | 요청·권한·상태 문제 |
| 501·505 | 보통 안 함 | 구현·프로토콜 불일치 |

재시도 횟수는 2~3회로 제한하고, **지수 백오프 + 지터(jitter)** 를 더합니다. 지터는 여러 클라이언트가 같은 시점에 몰리는 thundering herd를 줄입니다.

```python
delay = min(base * (2 ** attempt), cap)
delay += random.uniform(0, delay * 0.1)
```

> [!WARNING]
> POST를 응답 유실 후 재시도하면 주문·결제가 두 번 생길 수 있습니다. **멱등성 키**가 있거나 서버가 멱등성을 보장할 때만 자동 재시도합니다. 그렇지 않으면 "결과 확인 API"로 상태를 조회한 뒤 결정합니다.

▶ 오른쪽 IDE의 `examples/01_retry_backoff.py`를 실행해 보세요. 503 → 429(Retry-After) → 200 순서로 재시도하고, 각 시도의 상태 코드와 최종 결과를 볼 수 있습니다.

## 핵심 개념 2: 페이지네이션

페이지네이션은 세 가지를 확인해야 합니다.

1. **방식**: offset/page인지 cursor인지.
2. **종료 조건**: `next_cursor`가 null인지, `has_more`가 false인지, 빈 배열인지.
3. **중복·누락**: 페이지 사이 데이터가 바뀌면 같은 항목이 다시 오거나 빠질 수 있습니다.

```python
cursor = None
seen = set()
ids = []
for _ in range(100):
    params = {"limit": 100}
    if cursor:
        params["cursor"] = cursor
    res = client.get("/orders", params=params)
    res.raise_for_status()
    body = res.json()
    for row in body["data"]:
        if row["order_id"] not in seen:
            seen.add(row["order_id"])
            ids.append(row["order_id"])
    cursor = body.get("meta", {}).get("next_cursor")
    if not cursor:
        break
else:
    raise RuntimeError("페이지가 100개를 넘었습니다")
```

- 최대 페이지 수를 둡니다.
- 같은 커서가 반복되면 중단합니다.
- 중복 ID는 비즈니스 키로 제거하되, 중복이 **정상**인지(여러 이벤트) 확인합니다.
- `Link` 헤더를 쓰는 API는 `rel="next"` URL을 파싱합니다. 절대 URL과 base URL을 중복 결합하지 않습니다.

▶ 오른쪽 IDE의 `examples/02_pagination.py`를 실행해 보세요. 첫 요청에는 커서가 없고, `next_cursor`가 있을 때만 두 번째 요청에 `cursor=abc`가 붙는지 확인할 수 있습니다.

## 핵심 개념 3: 레이트 리밋

레이트 리밋은 API 제공자가 정한 호출 한도입니다. 429와 `Retry-After`가 오면 그 시간을 존중합니다.

- `Retry-After`는 초 단위 숫자일 수도 있고 HTTP 날짜일 수도 있습니다.
- 서버가 `X-RateLimit-Remaining`·`X-RateLimit-Reset`을 주면 남은 한도를 보고 호출 속도를 조절합니다.
- 클라이언트 측에서도 동시 호출 수를 제한합니다. 스레드 풀·세마포어·큐로 최대 동시성을 정합니다.
- 배치 작업은 작은 청크로 나누고, 진행 상태를 저장해 재시작할 수 있게 합니다.

서버가 주는 레이트 리밋 헤더도 읽습니다.

```http
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 3
X-RateLimit-Reset: 1780000000
Retry-After: 2
```

`Remaining`이 0에 가까우면 미리 속도를 낮추고, `Reset` 시각까지 기다립니다. 헤더 이름과 단위는 API마다 다르므로 문서를 확인합니다. 여러 워커가 같은 한도를 공유해야 한다면 각자 계산하지 말고 Redis 같은 중앙 저장소의 토큰 버킷을 씁니다.

> [!TIP]
> 429를 받고도 즉시 재시도하면 차단이 길어질 수 있습니다. `Retry-After`를 우선하고, 없으면 지수 백오프를 씁니다. 여러 워커가 있으면 **중앙의 토큰 버킷**이나 큐로 한도를 공유하는 편이 안전합니다.

## 핵심 개념 4: 멱등성과 결과 확인

외부 API가 멱등성 키를 지원하면 요청에 고유 키를 붙입니다.

```http
POST /payments
Idempotency-Key: pay-HB-8001
```

- 같은 키의 재시도는 같은 결과를 돌려줘야 합니다.
- 키는 클라이언트가 생성하고, 재시도에도 **같은 키**를 유지합니다.
- 키의 보관 기간과 충돌 정책을 문서에서 확인합니다.
- 지원하지 않으면 주문 ID 같은 자연 키로 결과를 조회하는 API를 찾습니다.

"정확히 한 번"은 네트워크에서 보장하기 어렵습니다. 목표는 **부작용이 한 번만** 일어나는 멱등성입니다.

멱등성 키의 수명도 정합니다. 너무 짧으면 늦은 재시도가 새 요청이 되고, 너무 길면 저장 공간과 충돌이 늘어납니다. 보통 업무상 재시도가 일어날 수 있는 기간(수 시간~수일)을 덮고, 키와 함께 요청 본문 해시·응답을 저장해 같은 키로 다른 본문이 오면 409로 거부합니다. 키는 로그에 원문 대신 해시나 prefix로 남깁니다.

## 핵심 개념 5: 웹훅

웹훅은 상대 서비스가 우리 엔드포인트로 이벤트를 보내는 방식입니다.

1. **서명 검증**: `X-Signature`가 `HMAC-SHA256(secret, timestamp + "." + raw_body)`인지 확인합니다. JSON을 다시 직렬화하면 바이트가 달라지므로 **원문 바이트**로 검증합니다.
2. **타임스탬프**: 너무 오래된 서명은 거부해 재전송 공격을 줄입니다.
3. **멱등성**: 이벤트 ID를 저장해 같은 이벤트를 두 번 처리하지 않습니다.
4. **빠른 응답**: 무거운 작업은 큐에 넣고 2xx를 먼저 돌려줍니다. 상대는 타임아웃 후 재전송할 수 있습니다.
5. **순서**: 이벤트가 순서대로 오지 않을 수 있습니다. `event_at`·버전으로 최신 상태를 판단합니다.

```python
import hashlib
import hmac

def verify(raw_body: bytes, timestamp: str, signature: str, secret: bytes) -> bool:
    expected = hmac.new(secret, timestamp.encode() + b"." + raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)
```

> [!CAUTION]
> 서명 검증 없이 웹훅을 처리하면 누구나 가짜 결제·배송 이벤트를 보낼 수 있습니다. 검증에 실패하면 401/400을 돌려주고, 본문을 신뢰하지 않습니다. 비밀은 로그에 남기지 않습니다.

▶ 오른쪽 IDE의 `examples/03_webhook_verify.py`를 실행해 보세요. 원문 바이트와 타임스탬프로 HMAC 서명을 만들고, 본문을 변조하거나 오래된 타임스탬프를 보냈을 때 검증이 실패하는지 확인할 수 있습니다.

웹훅 처리 순서는 다음처럼 고정합니다.

```text
1. 원문 바이트로 서명 검증 (실패 → 401)
2. 타임스탬프 신선도 확인 (실패 → 400)
3. event_id 중복 확인 (이미 처리 → 200, skip)
4. 큐에 적재
5. 200/202 응답
6. 워커가 비즈니스 로직 처리, 실패 시 재시도
```

3번과 4번 사이에 같은 이벤트가 동시에 들어올 수 있으므로, `event_id`에 유니크 제약을 두고 업서트하거나 처리 상태를 원자적으로 바꿉니다.

웹훅은 **재전송과 순서 뒤바뀜을 정상으로 가정**합니다. 같은 이벤트가 5분 뒤 다시 올 수 있고, `shipped`보다 `delivered`가 먼저 올 수도 있습니다. 이벤트의 `occurred_at`이나 버전을 보고 최신 상태만 반영하며, 오래된 이벤트는 무시합니다. 처리 실패를 200으로 숨기면 상대가 재전송하지 않아 이벤트를 잃습니다. 재시도 가능한 실패는 5xx로 돌려주고, 영구 실패는 격리 큐에 남깁니다.

## 핵심 개념 6: 서킷 브레이커와 관측성

외부 API가 오래 죽어 있으면 매 요청마다 타임아웃을 기다리며 자원을 낭비합니다. **서킷 브레이커**는 연속 실패가 일정 수를 넘으면 일정 시간 호출을 차단하고, 일부 요청으로 회복을 확인합니다.

- **닫힘(closed)**: 정상 호출.
- **열림(open)**: 즉시 실패, 대체 응답·캐시 사용.
- **반열림(half-open)**: 제한된 요청으로 회복 확인.

```python
class CircuitBreaker:
    def __init__(self, threshold: int = 5, reset_after: float = 30.0):
        self.failures = 0
        self.threshold = threshold
        self.reset_after = reset_after
        self.opened_at = 0.0

    def allow(self, now: float) -> bool:
        if self.failures < self.threshold:
            return True
        if now - self.opened_at >= self.reset_after:
            self.failures = self.threshold - 1  # 반열림: 한 번 시도
            return True
        return False

    def success(self) -> None:
        self.failures = 0

    def failure(self, now: float) -> None:
        self.failures += 1
        if self.failures >= self.threshold:
            self.opened_at = now
```

서킷 브레이커는 "실패를 빨리 감지해 자원을 보호"하는 장치입니다. 외부 API가 완전히 죽었는데 계속 타임아웃을 기다리면 우리 스레드·커넥션 풀이 고갈됩니다. 열림 상태에서는 캐시된 값이나 명확한 오류를 돌려주고, 반열림에서 소수의 요청으로 회복을 확인합니다.

관측성은 다음을 남깁니다.

- 외부 API별 호출 수, 성공·실패·재시도·타임아웃 비율.
- p50/p95/p99 지연, 429/5xx 비율.
- 서킷 상태, 큐 적체, 마지막 성공 시각.
- 요청 ID와 상대 응답의 요청 ID를 함께 기록.

배포 전에는 다음을 확인합니다.

| 항목 | 확인할 것 |
|---|---|
| 타임아웃 | 연결·읽기·전체 예산이 있는가? |
| 재시도 | 429·5xx·네트워크만, 최대 횟수·지터가 있는가? |
| Retry-After | 초/날짜 형식을 모두 처리하는가? |
| 멱등성 | POST 재시도에 같은 키를 유지하는가? |
| 페이지네이션 | 종료 조건·최대 페이지·중복 ID 검사가 있는가? |
| 웹훅 | 원문 서명·타임스탬프·event_id 중복을 확인하는가? |
| 서킷 | 열림/반열림 상태와 대체 응답이 있는가? |
| 관측 | 외부 API별 지연·오류·재시도 메트릭이 있는가? |

**흔한 실수**를 정리합니다.

- 타임아웃 없이 호출합니다.
- 4xx를 모두 재시도합니다.
- `Retry-After`를 무시합니다.
- 페이지 종료 조건을 확인하지 않아 무한 루프를 돕니다.
- 웹훅 서명을 검증하지 않습니다.
- 웹훅 처리 안에서 오래 걸리는 작업을 동기로 실행합니다.
- 재시도마다 새로운 멱등성 키를 만듭니다.

```mermaid
sequenceDiagram
    participant C as 클라이언트
    participant A as 외부 API
    C->>A: GET /orders (timeout 5s)
    A-->>C: 503 Service Unavailable
    C->>C: 백오프 대기 (지터)
    C->>A: GET /orders (재시도 1)
    A-->>C: 429 Too Many Requests, Retry-After: 2
    C->>C: 2초 대기
    C->>A: GET /orders (재시도 2)
    A-->>C: 200 OK
```

## 실무에서는

**호출 예산을 정합니다.** 요청 하나의 전체 시간, 재시도 횟수, 배치 하나의 최대 시간을 정합니다. 무제한 재시도는 장애를 증폭합니다. 예산을 넘으면 작업을 중단하고 진행 상태를 저장해, 다음 실행에서 이어서 처리할 수 있게 합니다.

**재시도는 중앙 정책으로.** 서비스마다 제각각 재시도하지 말고, HTTP 클라이언트 래퍼에 타임아웃·재시도·서킷 브레이커·메트릭을 모읍니다. 그래야 정책을 한곳에서 바꿀 수 있습니다.

**웹훅은 원문으로 검증하고 빠르게 응답합니다.** 서명 검증 → 이벤트 ID 중복 확인 → 큐 적재 → 2xx. 무거운 처리는 워커가 합니다. 재전송을 정상으로 가정합니다.

**실패를 사용자에게 설명합니다.** "외부 API 오류"가 아니라 "주문 조회가 지연되고 있습니다. 잠시 후 다시 시도해 주세요"처럼 행동을 안내합니다.

**흔한 실수를 테스트합니다.** 429·503·타임아웃·잘못된 서명·중복 웹훅·빈 페이지를 자동 테스트에 넣습니다.

## 정리

- 타임아웃을 걸고, 429·5xx·네트워크 오류만 제한적으로 재시도하며 `Retry-After`와 지수 백오프·지터를 존중합니다.
- 페이지네이션은 방식·종료 조건·중복을 확인하고, 최대 페이지 수와 커서 반복 검사를 둡니다.
- 멱등성 키를 유지해 재시도에도 부작용이 한 번만 생기게 합니다.
- 웹훅은 원문 바이트로 서명을 검증하고, 이벤트 ID로 중복을 막고, 빠르게 2xx를 돌려준 뒤 큐에서 처리합니다.
- 서킷 브레이커·메트릭·로그로 외부 의존성의 상태를 관측하고, 실패를 사용자 행동으로 번역합니다. 재시도·타임아웃·페이지네이션·웹훅 검증은 테스트로 고정합니다.

## 다음 강의 예고

다음 강의 [레거시 시스템 연동](/courses/fde/05-web-api-integration/05-legacy-integration)에서는 SFTP·CSV 드롭, SOAP/XML, DB 직접 연결, 스크린 스크래핑/RPA, CDC처럼 HTTP API가 아닌 고객 시스템과 데이터를 주고받는 법을 다룹니다.

## 더 읽을거리

- [httpx — Timeouts](https://www.python-httpx.org/advanced/timeouts/)
- [AWS — Exponential Backoff and Jitter](https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/)
- [Stripe — Idempotent requests](https://docs.stripe.com/api/idempotent_requests)
