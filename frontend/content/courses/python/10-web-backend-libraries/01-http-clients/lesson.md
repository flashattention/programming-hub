---
title: "HTTP 클라이언트: httpx로 안전하게 호출하기"
summary: "외부 API를 호출할 때 반드시 정해야 하는 타임아웃·연결 재사용·재시도·오류 분류를 httpx로 구현합니다. 세션과 비동기 클라이언트, 페이지네이션, MockTransport 테스트까지 실무 기준으로 다룹니다."
duration: 55
level: 중급
tags: [python, httpx, requests, http, retry, async]
requiresKey: false
objectives:
  - httpx.Client와 AsyncClient의 차이와 재사용 이유를 설명할 수 있다
  - 연결·읽기·전체 시간 예산을 구분해 타임아웃을 설정할 수 있다
  - 재시도 가능한 오류와 그렇지 않은 오류를 구분해 백오프를 구현할 수 있다
  - 페이지네이션을 따라가며 중복 없이 결과를 모을 수 있다
  - MockTransport로 네트워크 없이 클라이언트 코드를 테스트할 수 있다
---

## 왜 필요한가요?

백엔드 서비스는 혼자 동작하지 않습니다. 주문을 만들 때 결제사 API를 호출하고, 상품 목록을 갱신할 때 공급사 API를 읽고, 알림을 보낼 때 메시지 서비스에 요청합니다. 이때 `requests.get(url)` 한 줄로 시작한 코드가 운영에서 문제를 일으키는 장면은 비슷합니다.

첫째, 외부 API가 응답하지 않으면 **워커가 무한정 묶입니다**. 타임아웃이 없으면 소켓은 열린 채로 남고, 요청이 쌓이면서 스레드 풀이 고갈됩니다. 둘째, 일시적인 503이나 네트워크 끊김을 모두 예외로 처리하면 사용자는 새로고침을 반복해야 합니다. 셋째, 매 요청마다 새 연결을 만들면 TLS 핸드셰이크 비용이 붙고 상대 서비스에 불필요한 부하를 줍니다. 넷째, 실패한 요청을 무조건 재시도하면 결제가 두 번 승인되는 사고가 납니다.

HTTP 클라이언트는 라이브러리 사용법보다 **경계에서의 계약**이 중요합니다. 이 강의는 `requests`와 `httpx`를 비교하면서, 타임아웃·연결 풀·재시도·오류 분류·페이지네이션·테스트를 하나의 호출 규칙으로 정리합니다. 예제는 모두 `httpx.MockTransport`를 사용하므로 외부 네트워크 없이 실행됩니다.

## 핵심 개념 1: requests와 httpx, 무엇을 고를까

두 라이브러리 모두 동기 HTTP 호출을 지원합니다. 차이는 비동기 지원, HTTP/2, 세밀한 타임아웃, 테스트 도구에 있습니다.

| 항목 | requests | httpx |
|---|---|---|
| 동기 호출 | 지원 | 지원 |
| 비동기 호출 | 없음 | `AsyncClient` |
| HTTP/2 | 별도 확장 필요 | 옵션으로 지원 |
| 타임아웃 | 단일 값 중심 | 연결·읽기·쓰기·풀을 각각 지정 |
| 연결 풀 | `Session` | `Client` |
| 테스트 | `responses` 등 별도 | `MockTransport` 내장 |
| 기본 API | `requests.get` | `httpx.get`, `httpx.Client` |

기존 코드가 `requests`로 안정적으로 동작한다면 굳이 바꿀 이유는 없습니다. 새 코드에서 비동기 서버와 같은 이벤트 루프를 써야 하거나, 연결 단위의 타임아웃과 전송 계층 테스트를 함께 가져가고 싶다면 `httpx`가 편합니다. 중요한 것은 라이브러리 이름이 아니라 **클라이언트를 한 번 만들어 재사용하고, 모든 호출에 시간 예산을 두는 습관**입니다.

```python
import httpx

with httpx.Client(base_url="https://api.example.com", timeout=5.0) as client:
    response = client.get("/orders", params={"status": "paid"})
    response.raise_for_status()
    orders = response.json()
```

`httpx.get()` 같은 최상위 함수는 편의를 위해 매번 클라이언트를 만듭니다. 반복 호출이 있는 서버 코드에서는 `Client`를 명시적으로 만들어 재사용합니다.

```mermaid
sequenceDiagram
    participant A as 애플리케이션
    participant C as httpx.Client
    participant P as 연결 풀
    participant S as 외부 API
    A->>C: get("/orders", timeout=5)
    C->>P: 유휴 연결 확인
    P->>S: HTTP 요청
    S-->>P: 200 JSON
    P-->>C: 응답
    C-->>A: Response
```

연결 풀은 요청이 끝난 연결을 닫지 않고 재사용합니다. 같은 호스트에 반복 호출할수록 이득이 큽니다.

## 핵심 개념 2: 타임아웃은 선택이 아니라 필수

타임아웃은 "얼마나 기다릴까"가 아니라 "이 작업에 쓸 수 있는 시간은 얼마인가"입니다. `httpx`는 다음 단계를 구분합니다.

- **connect**: TCP 연결과 TLS 핸드셰이크를 기다리는 시간
- **read**: 서버가 응답 바이트를 보내기를 기다리는 시간
- **write**: 요청 본문을 보내는 시간
- **pool**: 연결 풀에서 빈 연결을 기다리는 시간

```python
timeout = httpx.Timeout(
    connect=2.0,   # 연결은 빠르게 포기
    read=8.0,      # 응답 본문은 조금 더 기다림
    write=3.0,
    pool=1.0,      # 풀이 꽉 차면 오래 기다리지 않음
)
client = httpx.Client(timeout=timeout)
```

전체 요청 시간을 제한하고 싶다면 `asyncio.timeout`이나 호출부의 데드라인을 함께 씁니다. `timeout=None`은 "영원히 기다림"이므로 운영 코드에서는 피합니다. 배치 작업처럼 오래 걸리는 호출은 전체 배치의 데드라인을 정하고, 남은 시간을 개별 호출에 나눠 주는 편이 안전합니다.

> [!WARNING]
> 연결 타임아웃만 설정하면 서버가 연결은 받고 응답을 보내지 않는 상황에서 계속 기다릴 수 있습니다. 읽기 타임아웃을 반드시 함께 설정합니다.

## 핵심 개념 3: 세션과 클라이언트 재사용

`Client`는 연결 풀뿐 아니라 기본 헤더, 인증, 쿠키, base URL을 공유합니다.

```python
client = httpx.Client(
    base_url="https://api.example.com",
    headers={"User-Agent": "order-worker/1.2", "Accept": "application/json"},
    timeout=5.0,
    limits=httpx.Limits(max_connections=20, max_keepalive_connections=10),
)
```

- `base_url`을 쓰면 경로가 상대 경로로 정리되어 오타가 줄어듭니다.
- `headers`에 공통 `User-Agent`와 인증 헤더를 두되, 비밀 값은 코드에 하드코딩하지 않습니다.
- `limits`로 동시 연결 수를 제한하면 외부 서비스와 내 프로세스 모두 보호됩니다.
- `with` 문으로 닫아야 연결과 백그라운드 리소스가 정리됩니다.

FastAPI처럼 요청마다 함수가 실행되는 환경에서는 클라이언트를 전역으로 하나 만들어 앱 수명 동안 재사용하고, 종료 시 닫습니다. 요청마다 새 `Client`를 만들면 연결 재사용의 이점이 사라집니다. 반대로 멀티스레드에서 하나의 클라이언트를 공유해도 `httpx`가 내부적으로 안전하게 처리합니다.

## 핵심 개념 4: 상태 코드와 오류를 분류하기

HTTP 응답은 크게 성공, 클라이언트 오류, 서버 오류로 나뉩니다. 재시도 정책은 이 분류에 따라 달라집니다.

| 상태 | 의미 | 일반적인 처리 |
|---|---|---|
| 200, 201, 204 | 성공 | 본문 파싱, 없으면 빈 결과 |
| 400 | 잘못된 요청 | 재시도 금지, 입력 수정 |
| 401, 403 | 인증·권한 | 토큰 갱신 또는 실패 처리 |
| 404 | 없음 | 도메인에 따라 None 또는 오류 |
| 409 | 충돌 | 멱등 키·상태 확인 |
| 429 | 요청 한도 | `Retry-After` 존중 후 재시도 |
| 500, 502, 503, 504 | 서버·게이트웨이 | 제한적 재시도 |
| 연결 오류, 읽기 타임아웃 | 일시 장애 가능 | 제한적 재시도 |

`response.raise_for_status()`는 4xx·5xx를 `httpx.HTTPStatusError`로 바꿉니다. 모든 오류를 하나의 예외로 뭉뚱그리면 호출부에서 판단할 수 없으므로, 도메인 예외로 변환하는 경계를 둡니다.

```python
def get_order(client: httpx.Client, order_id: str) -> dict | None:
    response = client.get(f"/orders/{order_id}")
    if response.status_code == 404:
        return None
    if response.status_code == 429 or response.status_code >= 500:
        raise TransientError(response.status_code)
    response.raise_for_status()
    return response.json()
```

`TransientError`와 `PermanentError`를 나눠 두면 상위 정책이 단순해집니다. 재시도는 일시 오류에만, 사용자 입력 오류는 즉시 반환합니다.

## 핵심 개념 5: 재시도와 백오프

재시도는 공짜가 아닙니다. 같은 요청을 여러 번 보내므로 상대 서비스의 부하가 커지고, 부작용이 있는 요청은 중복 실행될 수 있습니다.

- **GET, HEAD, PUT, DELETE**는 일반적으로 멱등입니다. 같은 요청을 다시 보내도 결과가 같아야 합니다.
- **POST**는 멱등이 아닙니다. 결제·주문 생성은 `Idempotency-Key` 같은 키를 함께 보내야 안전합니다.
- 재시도 횟수는 2~3회로 제한하고, 지수 백오프와 짧은 지터를 더합니다.
- `Retry-After` 헤더가 있으면 그 값을 우선합니다.
- 전체 시간 예산을 넘으면 재시도를 중단합니다.

```python
import time

RETRYABLE = {429, 500, 502, 503, 504}

def request_with_retry(client, method, url, *, attempts=3, base_delay=0.2, sleep=time.sleep):
    last_error = None
    for attempt in range(attempts):
        try:
            response = client.request(method, url)
        except (httpx.ConnectError, httpx.ReadTimeout) as exc:
            last_error = exc
        else:
            if response.status_code not in RETRYABLE:
                response.raise_for_status()
                return response
            last_error = httpx.HTTPStatusError(
                f"retryable status {response.status_code}",
                request=response.request,
                response=response,
            )
        if attempt < attempts - 1:
            sleep(base_delay * (2 ** attempt))
    raise last_error
```

예제에서는 `sleep`을 주입해 실제로 기다리지 않고 호출 횟수만 검증합니다. 운영에서는 지터를 더해 여러 워커가 동시에 재시도하는 thundering herd를 줄입니다. `tenacity`를 쓰면 정책을 선언적으로 표현할 수 있지만, 어떤 예외와 상태 코드를 재시도할지 직접 정하는 일은 여전히 필요합니다.

## 핵심 개념 6: 페이지네이션과 부분 실패

목록 API는 한 번에 모두 주지 않습니다. 커서 방식과 오프셋 방식이 대표적입니다.

```python
def iter_orders(client, page_size=100, max_pages=100):
    cursor = None
    for _ in range(max_pages):
        params = {"limit": page_size}
        if cursor:
            params["cursor"] = cursor
        response = client.get("/orders", params=params)
        response.raise_for_status()
        payload = response.json()
        yield from payload["items"]
        cursor = payload.get("next_cursor")
        if not cursor:
            return
    raise RuntimeError("페이지 상한에 도달했습니다")
```

- 커서가 `None`이 될 때까지 반복하고, 무한 루프를 막을 상한을 둡니다.
- 같은 항목이 여러 페이지에 나올 수 있으므로 ID 기준으로 중복을 제거합니다.
- 중간 페이지가 실패하면 전체를 버릴지, 지금까지 모은 결과를 쓸지 결정해야 합니다.
- 페이지 크기를 너무 크게 잡으면 상대 서버와 응답 파싱 쪽에 부담이 됩니다.

부분 실패를 다룰 때는 결과와 오류를 함께 남깁니다. "10,000건 중 9,800건 수집, 2페이지 실패"를 알 수 있어야 재처리할 수 있습니다.

## 핵심 개념 7: 비동기 호출

비동기 서버에서는 동기 클라이언트가 이벤트 루프를 막습니다. `AsyncClient`를 사용하고, 동시 호출 수를 세마포어로 제한합니다.

```python
import asyncio

async def fetch_many(urls: list[str]) -> list[dict]:
    semaphore = asyncio.Semaphore(5)

    async with httpx.AsyncClient(timeout=5.0) as client:
        async def one(url: str) -> dict:
            async with semaphore:
                response = await client.get(url)
                response.raise_for_status()
                return response.json()

        return await asyncio.gather(*(one(url) for url in urls))
```

- 클라이언트는 코루틴 밖에서 한 번 만들고 안에서 공유합니다.
- `asyncio.gather`는 순서를 보존하지만, 하나가 실패하면 전체가 실패합니다. 부분 실패를 허용하려면 `return_exceptions=True`로 받아 직접 분류합니다.
- 동시에 1,000개를 던지면 상대 서비스가 죽습니다. 세마포어로 5~20개 수준의 상한을 둡니다.
- 이벤트 루프가 다른 스레드에서 돌아간다면 클라이언트를 루프 사이에 공유하지 않습니다.

▶ 오른쪽 IDE의 examples/03_async_client.py 를 실행해 보세요.

## 핵심 개념 8: 네트워크 없이 테스트하기

외부 API에 의존하는 테스트는 느리고 불안정합니다. `httpx.MockTransport`는 요청을 가로채 정해진 응답을 돌려줍니다.

```python
def handler(request: httpx.Request) -> httpx.Response:
    assert request.url.path == "/orders"
    return httpx.Response(200, json={"items": [{"id": "A-1"}]})

client = httpx.Client(transport=httpx.MockTransport(handler))
assert client.get("/orders").json()["items"][0]["id"] == "A-1"
```

핸들러 안에서 경로·쿼리·헤더를 검증하면 클라이언트 코드가 보내는 **계약**을 테스트할 수 있습니다. 상태 코드별 분기, 재시도 횟수, 페이지네이션 종료 조건도 네트워크 없이 검증합니다. 실제 API와의 계약은 별도의 소수 통합 테스트나 스키마 검사로 확인합니다.

> [!TIP]
> 테스트에서 `time.sleep`을 직접 호출하지 말고 주입합니다. 그래야 재시도 테스트가 즉시 끝나고, 실행 시간이 환경에 따라 흔들리지 않습니다.

## 실무에서는

**모든 외부 호출에 이름을 붙입니다.** 로그에 `payment_api`, `inventory_api` 같은 의존성 이름과 경로, 상태 코드, 소요 시간, 재시도 횟수를 남깁니다. URL 전체에 토큰이 들어가지 않도록 쿼리를 마스킹합니다.

**호출 예산을 정합니다.** API 요청 하나가 3초를 넘으면 사용자 응답도 3초를 넘습니다. 서버의 전체 데드라인에서 외부 호출 몫을 역산하고, 재시도까지 포함한 최악의 시간을 계산합니다.

**서킷 브레이커를 고려합니다.** 외부 서비스가 계속 실패하면 재시도보다 빠르게 실패하고 캐시나 기본값으로 대체하는 편이 낫습니다. 장애가 길어지면 요청을 쌓아 두지 말고 제한합니다.

**멱등 키를 설계합니다.** 주문 생성 요청에는 클라이언트가 만든 고유 키를 붙이고, 서버는 같은 키의 재요청에 같은 결과를 돌려줍니다. 재시도와 사용자의 새로고침을 구분할 수 있습니다.

**응답 스키마를 검증합니다.** `response.json()`은 어떤 JSON이든 받아들입니다. 외부 API가 필드를 바꾸면 한참 뒤에 이상한 데이터로 터집니다. Pydantic 모델로 파싱하고 필수 필드를 검증합니다.

**흔한 실수**를 정리합니다.

- 타임아웃 없이 호출합니다.
- 요청마다 새 클라이언트를 만듭니다.
- 4xx와 5xx를 모두 재시도합니다.
- POST를 멱등 키 없이 재시도합니다.
- 페이지네이션 상한 없이 `while True`를 씁니다.
- 비동기 함수 안에서 동기 클라이언트를 호출합니다.
- 테스트에서 실제 외부 API를 호출합니다.

## 정리

- HTTP 호출은 라이브러리 선택보다 타임아웃·재사용·재시도·오류 분류의 설계가 중요합니다.
- `httpx.Client`로 연결을 재사용하고, 연결·읽기·쓰기·풀 타임아웃을 각각 설정합니다.
- 4xx는 즉시 처리하고, 429·5xx·일시 네트워크 오류만 제한적으로 재시도합니다.
- POST 재시도에는 멱등 키가 필요합니다.
- 페이지네이션은 상한과 중복 제거를 두고, 부분 실패를 기록합니다.
- `MockTransport`로 계약과 재시도 정책을 네트워크 없이 검증합니다.

## 다음 강의 예고

다음 강의 [FastAPI](/courses/python/10-web-backend-libraries/02-fastapi)에서는 지금 만든 클라이언트를 안쪽에서 받는 서버를 만듭니다. 라우팅, Pydantic 검증, 의존성 주입, 미들웨어, 백그라운드 작업, `TestClient` 테스트를 다룹니다.

## 더 읽을거리

- [httpx 문서](https://www.python-httpx.org/)
- [httpx — Timeouts](https://www.python-httpx.org/advanced/timeouts/)
- [httpx — MockTransport](https://www.python-httpx.org/advanced/transports/#mock-transports)
- [RFC 9110 — HTTP Semantics](https://www.rfc-editor.org/rfc/rfc9110)
- [AWS — Exponential Backoff and Jitter](https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/)
