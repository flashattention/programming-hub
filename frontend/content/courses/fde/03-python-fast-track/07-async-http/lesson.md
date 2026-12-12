---
title: "비동기와 HTTP 클라이언트: asyncio·httpx로 동시 요청 다루기"
summary: "I/O 대기가 많은 작업을 asyncio로 동시에 처리하는 법을 배웁니다. 이벤트 루프·코루틴·await·Task·gather, httpx.AsyncClient와 연결 풀, Semaphore로 동시성 제한, 타임아웃·재시도, 취소·예외 처리, 블로킹 호출을 피하는 방법을 실습합니다."
duration: 60
level: 중급
tags: [python, asyncio, httpx, async, concurrency, timeout, retry]
requiresKey: false
objectives:
  - 이벤트 루프·코루틴·await·Task의 관계를 설명할 수 있다. Task는 이벤트 루프가 스케줄하며 취소·예외를 가진다.
  - asyncio.gather와 Semaphore로 동시 요청 수를 제한할 수 있다
  - httpx.AsyncClient의 타임아웃·연결 풀·재시도를 설정할 수 있다
  - async 함수 안에서 블로킹 호출이 이벤트 루프를 막는 문제를 피할 수 있다
  - 취소·예외·부분 실패를 안전하게 처리할 수 있다
---

## 왜 필요한가요?

고객 API에서 주문 100건의 상태를 조회해야 합니다. 한 건에 200ms씩 걸리면 순차 호출은 20초입니다. 대부분의 시간은 CPU가 아니라 **네트워크 대기**입니다. 이 대기를 겹쳐서 보내면 1~2초로 줄일 수 있습니다.

동시성은 스레드·프로세스·비동기로 얻을 수 있습니다. I/O 대기가 많은 HTTP 호출에는 **asyncio**가 적합합니다. 하나의 스레드에서 이벤트 루프가 여러 코루틴을 번갈아 실행하므로, 스레드 수천 개를 만들지 않고도 많은 요청을 동시에 처리합니다. 다만 `requests`, `time.sleep`, 무거운 CPU 계산을 async 함수 안에서 호출하면 이벤트 루프가 멈춥니다.

## 핵심 개념 1: 이벤트 루프와 코루틴

```python
import asyncio

async def fetch_one(name: str, delay: float) -> str:
    await asyncio.sleep(delay)   # I/O 대기 지점
    return name

async def main():
    results = await asyncio.gather(
        fetch_one("a", 0.1),
        fetch_one("b", 0.1),
        fetch_one("c", 0.1),
    )
    print(results)

asyncio.run(main())
```

- `async def`는 **코루틴 함수**입니다. 호출하면 코루틴 객체가 만들어지고, `await`하거나 Task로 감싸야 실행됩니다.
- `await`는 그 지점에서 다른 코루틴이 실행될 수 있게 양보합니다.
- `asyncio.run`은 이벤트 루프를 만들고 main을 실행합니다.
- `asyncio.gather`는 여러 awaitable을 동시에 실행하고 결과를 순서대로 모읍니다.
- `asyncio.create_task`는 코루틴을 백그라운드 Task로 예약합니다.

```mermaid
flowchart LR
    A["main"] --> B["Task A"]
    A --> C["Task B"]
    A --> D["Task C"]
    B --> E["이벤트 루프"]
    C --> E
    D --> E
    E -->|"await 대기"| F["다른 Task 실행"]
```

> [!IMPORTANT]
> 비동기는 "더 빠른 CPU"가 아니라 **대기 시간을 겹치는** 기술입니다. CPU 계산이 많으면 프로세스·스레드·벡터화가 더 적합합니다.

### Task와 스케줄링

- `asyncio.create_task(coro)`는 코루틴을 Task로 예약하고 즉시 반환합니다.
- Task는 이벤트 루프의 준비 큐에서 실행됩니다.
- `await task`는 완료를 기다리고 결과/예외를 받습니다.
- `task.cancel()`은 취소를 요청하고, 코루틴의 `await` 지점에서 `CancelledError`가 발생합니다.
- Task 참조를 잃으면 가비지 컬렉션될 수 있으므로, 백그라운드 Task는 집합에 보관합니다.

```python
tasks = [asyncio.create_task(fetch_one(u)) for u in urls]
try:
    results = await asyncio.gather(*tasks)
finally:
    for t in tasks:
        if not t.done():
            t.cancel()
```

## 핵심 개념 2: httpx.AsyncClient

```python
import httpx

async def get_orders(url: str):
    async with httpx.AsyncClient(timeout=5.0) as client:
        res = await client.get(url)
        res.raise_for_status()
        return res.json()
```

- `AsyncClient`는 연결 풀을 재사용합니다. 요청마다 새 Client를 만들면 연결·TLS 비용이 반복됩니다.
- `timeout`은 연결·읽기·쓰기·풀 대기를 세밀하게 설정할 수 있습니다.
- `limits=httpx.Limits(max_connections=20, max_keepalive_connections=10)`로 연결 수를 제한합니다.
- `raise_for_status()`는 4xx/5xx를 예외로 바꿉니다. `httpx`는 기본적으로 상태 코드로 예외를 내지 않습니다.

### 연결 풀과 제한

`httpx.Limits`로 연결 풀을 조정합니다.

```python
limits = httpx.Limits(max_connections=20, max_keepalive_connections=10)
async with httpx.AsyncClient(limits=limits, timeout=5) as client:
    ...
```

- `max_connections`: 동시에 열 수 있는 연결 수.
- `max_keepalive_connections`: 재사용할 유휴 연결 수.
- 연결 풀이 가득 차면 `PoolTimeout`이 날 수 있습니다.
- 동시성(Semaphore)과 연결 풀 크기를 함께 맞춥니다. Semaphore가 100인데 풀이 20이면 80개는 풀을 기다립니다.

## 핵심 개념 3: 동시성 제한

`gather`에 1,000개를 한꺼번에 넣으면 상대 서버·우리 소켓·메모리에 부담이 됩니다. **Semaphore**로 동시 실행 수를 제한합니다.

```python
import asyncio

async def fetch_all(client, urls, concurrency=10):
    sem = asyncio.Semaphore(concurrency)

    async def one(url):
        async with sem:
            res = await client.get(url)
            return res.status_code

    return await asyncio.gather(*(one(u) for u in urls))
```

- `Semaphore`는 동시에 잡을 수 있는 permit 수를 제한합니다.
- 상대 API의 레이트 리밋·연결 한도를 존중합니다.
- 동시성만으로 처리량이 무한히 늘지 않습니다. 대역폭·서버 처리량·DNS·TLS가 병목입니다.

### 백프레셔

생산자가 소비자보다 빠르면 큐·메모리가 넘칩니다.

- `asyncio.Queue(maxsize=N)`으로 대기열 크기를 제한합니다.
- `Semaphore`로 동시 실행을 제한합니다.
- 배치를 작은 청크로 나누고, 각 청크가 끝난 뒤 다음을 읽습니다.
- 상대 API의 429·`Retry-After`를 존중합니다.
- 처리량보다 **지연·오류율·자원 사용**을 함께 봅니다.

## 핵심 개념 4: 타임아웃과 재시도

```python
timeout = httpx.Timeout(5.0, connect=2.0)
```

- 연결 타임아웃과 읽기 타임아웃을 구분합니다.
- 재시도는 429·5xx·네트워크 오류에만, 제한 횟수·지수 백오프로.
- POST는 멱등성 키가 있을 때만 재시도합니다.
- `Retry-After`를 존중합니다.

```python
async def fetch_with_retry(client, url, attempts=3):
    for i in range(attempts):
        try:
            res = await client.get(url)
            if res.status_code < 500 and res.status_code != 429:
                return res
        except httpx.TransportError:
            if i == attempts - 1:
                raise
        if i < attempts - 1:
            await asyncio.sleep(0.1 * (2**i))
    raise RuntimeError("재시도 실패")
```

## 핵심 개념 5: 예외와 취소

`asyncio.gather`는 기본적으로 첫 예외를 전파하고 나머지 Task를 취소합니다.

- `return_exceptions=True`로 예외를 결과에 포함해 부분 실패를 처리할 수 있습니다.
- `asyncio.timeout(seconds)`로 블록 전체 시간을 제한합니다.
- Task는 취소될 수 있으므로 `finally`에서 자원을 정리합니다.
- `KeyboardInterrupt`/서버 종료 시 진행 중 Task를 취소하고 연결을 닫습니다.

```python
results = await asyncio.gather(*(one(u) for u in urls), return_exceptions=True)
for url, result in zip(urls, results):
    if isinstance(result, Exception):
        print("실패", url, result)
```

## 핵심 개념 6: 블로킹 호출을 피하기

async 함수 안에서 블로킹 호출을 하면 이벤트 루프 전체가 멈춥니다.

- `requests.get`, `time.sleep`, 동기 DB 드라이버, 큰 파일 읽기.
- 대안: `httpx.AsyncClient`, `asyncio.sleep`, 비동기 DB 드라이버.
- 꼭 필요한 동기 호출은 `await asyncio.to_thread(func, ...)`로 스레드에 넘깁니다.
- CPU 집약 작업은 `ProcessPoolExecutor`·별도 워커로 분리합니다.

> [!WARNING]
> `async def`에 `requests`를 넣으면 동시 요청이 순차처럼 동작합니다. 코드 모양은 async지만 이벤트 루프가 블로킹되기 때문입니다. 라이브러리가 비동기를 지원하는지 확인합니다.

### async vs 스레드 vs 프로세스

| 방식 | 적합 | 비용 |
|---|---|---|
| asyncio | I/O 대기 많은 네트워크·파일 | 이벤트 루프·블로킹 주의 |
| 스레드 | 블로킹 I/O 라이브러리 | 컨텍스트 스위치·GIL |
| 프로세스 | CPU 집약 계산 | 메모리·IPC |
| 조합 | async + `to_thread`/프로세스 풀 | 경계 설계 |

- I/O 대기는 asyncio가 적은 자원으로 많은 동시성을 제공합니다.
- 동기 라이브러리만 있으면 스레드 풀(`asyncio.to_thread`)로 격리합니다.
- CPU 계산은 프로세스 풀·별도 워커로 보냅니다.
- GIL 때문에 스레드가 CPU 병렬성을 보장하지 않는다는 점을 기억합니다.

### 취소와 종료

```python
try:
    await asyncio.sleep(10)
except asyncio.CancelledError:
    cleanup()
    raise
```

- 취소는 `CancelledError`로 전파됩니다. 삼키지 말고 정리 후 다시 raise합니다.
- `finally`에서 연결·파일·락을 정리합니다.
- 서버 종료 시 새 요청을 막고, 진행 중 Task를 취소·대기합니다.
- `AsyncClient.aclose()`로 연결을 닫습니다.

### async 컨텍스트 관리자

```python
class Timer:
    async def __aenter__(self):
        self.start = time.perf_counter()
        return self

    async def __aexit__(self, *exc):
        self.elapsed = time.perf_counter() - self.start
```

`async with`는 비동기 자원(연결·세션·락)을 안전하게 열고 닫을 때 씁니다. `AsyncClient`, DB 세션, 파일 등이 대표적입니다.

### 테스트

- `pytest-asyncio`로 async 테스트를 작성합니다.
- `httpx.MockTransport`로 네트워크 없이 응답을 주입합니다.
- 동시성 제한·재시도·타임아웃을 테스트합니다.
- 시간 의존 테스트는 `asyncio.sleep(0)`·가짜 시계로 빠르게 만듭니다.

### 에러 처리 패턴

```python
async def safe_fetch(client, url):
    try:
        res = await client.get(url)
        if res.status_code >= 400:
            return {"url": url, "error": f"HTTP {res.status_code}"}
        return {"url": url, "data": res.json()}
    except httpx.TransportError as e:
        return {"url": url, "error": type(e).__name__}
```

- 부분 실패를 결과에 담아 전체 작업을 계속할 수 있습니다.
- 실패를 조용히 `None`으로 바꾸지 말고 사유를 남깁니다.
- 전체 실패가 치명적이면 예외를 전파하고, 부분 허용이면 결과에 포함합니다.

### 재시도 안전성

- GET·PUT·DELETE는 멱등하므로 제한적 재시도가 안전합니다.
- POST는 멱등성 키가 있을 때만 재시도합니다.
- 재시도 사이에 같은 요청 ID를 유지합니다.
- 4xx는 재시도하지 않고, 429·5xx·네트워크만 재시도합니다.
- 최대 시간 예산을 넘으면 중단합니다.

### 로컬 서버로 통합 테스트

외부 네트워크 없이 `ThreadingHTTPServer`로 실제 HTTP 동작을 테스트할 수 있습니다.

- 지연·오류·타임아웃을 핸들러에서 흉내 냅니다.
- 동시 요청 수를 서버에서 기록해 Semaphore가 동작하는지 확인합니다.
- 서버를 스레드로 띄우고, 테스트 후 `shutdown()`합니다.
- 실제 API와 같은 경로·헤더·상태 코드를 사용합니다.

## 실무에서는

**클라이언트를 재사용합니다.** 애플리케이션 수명 동안 하나의 `AsyncClient`를 두고 연결 풀을 재사용합니다. 요청마다 생성·종료하면 TLS 핸드셰이크가 반복됩니다.

**동시성을 제한합니다.** 상대 API·우리 시스템의 한도를 넘지 않도록 Semaphore·큐를 씁니다. 429·Retry-After를 존중합니다.

**타임아웃을 겁니다.** 연결·읽기·전체 예산을 정하고, 재시도 횟수와 함께 제한합니다.

**관측합니다.** 요청 수·성공률·지연·재시도·동시성·연결 풀 사용률을 메트릭으로 남깁니다. 요청 ID로 로그를 연결합니다.

**우아하게 종료합니다.** 서버 종료 시 새 요청을 막고, 진행 중 Task를 취소·대기하고, Client를 닫습니다.

**타임아웃을 세분화합니다.** `httpx.Timeout(5.0, connect=2.0, read=4.0, write=4.0, pool=1.0)`처럼 연결·읽기·쓰기·풀 대기를 구분합니다. 풀 대기 타임아웃이 길면 동시성 설정이 잘못됐다는 신호입니다.

**연결 오류와 HTTP 오류를 구분합니다.** `httpx.ConnectError`·`ReadTimeout`은 `TransportError`, 4xx/5xx는 응답 상태입니다. 재시도·사용자 안내를 다르게 합니다.

**동시성을 산정합니다.** 상대 API 한도, 우리 연결 풀, 메모리, 평균 지연으로 `동시성 ≈ 처리량 × 지연`을 계산합니다. 예: 초당 50건, 평균 0.2초 → 약 10 동시성. 여유를 두고 시작합니다.

요청 메트릭은 다음과 같습니다.

| 지표 | 의미 | 이상 신호 |
|---|---|---|
| 요청 수/초 | 처리량 | 급증·급감 |
| 성공률 | 2xx 비율 | 하락 |
| p50/p95/p99 지연 | 응답 시간 | p99 증가 |
| 재시도율 | 재시도/전체 | 증가 |
| 동시성 | 진행 중 요청 | 한도 근접 |
| 풀 대기 | 연결 대기 시간 | 증가 |

**흔한 실수**를 정리합니다.

- async 함수에서 `requests`·`time.sleep`을 씁니다.
- 요청마다 `AsyncClient`를 만듭니다.
- `gather`에 무제한 요청을 넣습니다.
- 타임아웃을 설정하지 않습니다.
- 4xx를 재시도합니다.
- POST를 멱등성 키 없이 재시도합니다.
- 취소·예외 시 연결을 닫지 않습니다.

## 정리

- asyncio는 이벤트 루프에서 코루틴을 협력적으로 실행해 I/O 대기를 겹칩니다.
- `async def`·`await`·`asyncio.gather`·Task·Semaphore로 동시성을 구성합니다.
- `httpx.AsyncClient`는 연결 풀·타임아웃·제한을 제공하고, 요청마다 만들지 않습니다.
- 동시성은 Semaphore로 제한하고, 429·5xx·네트워크 오류만 제한적으로 재시도합니다.
- async 안에서 블로킹 호출을 피하고, 취소·예외·종료 시 자원을 정리합니다. 동시성·타임아웃·재시도·메트릭을 함께 설계해야 안정적인 수집기가 됩니다.

## 다음 강의 예고

다음 모듈 [데이터와 SQL](/courses/fde/04-data-sql/01-relational-select)에서는 지금까지 호출한 API와 파일 데이터를 SQL로 질문하고, 조인·집계·윈도로 리포트를 만드는 법을 다룹니다.

## 더 읽을거리

- [Python — asyncio](https://docs.python.org/3/library/asyncio.html)
- [httpx — Async](https://www.python-httpx.org/async/)
- [httpx — Timeouts](https://www.python-httpx.org/advanced/timeouts/)
