---
title: "비동기 패턴: 생산자-소비자, 레이트 리밋, 재시도와 백오프"
summary: "현업 비동기 코드에 필요한 생산자-소비자 파이프라인과 백프레셔, 토큰 버킷 레이트 리밋, 지수 백오프와 지터를 적용한 재시도, anyio의 구조적 동시성과 취소 스코프, asyncio 디버깅과 관측 방법을 패턴 중심으로 정리합니다."
duration: 65
level: 고급
tags: [python, asyncio, anyio, backpressure, rate-limit, retry, backoff, producer-consumer]
requiresKey: false
objectives:
  - 큐의 maxsize로 백프레셔가 있는 파이프라인을 설계할 수 있다
  - 토큰 버킷으로 호출 속도를 제한할 수 있다
  - 지수 백오프와 지터를 적용한 재시도를 구현할 수 있다
  - anyio의 태스크 그룹과 취소 스코프를 사용할 수 있다
  - 비동기 코드의 지연·대기·취소를 관측하고 디버깅할 수 있다
---

## 왜 필요한가요?

`gather`와 `TaskGroup`을 알면 동시에 실행하는 코드는 만들 수 있습니다. 하지만 운영에 필요한 것은 그 다음입니다. 외부 API가 초당 10회로 제한되어 있고, 일시적 오류가 나면 재시도해야 하고, 생산자가 소비자보다 빠르면 메모리가 터지지 않게 막아야 합니다. 이런 요구는 문법이 아니라 **패턴**으로 해결합니다.

비동기 코드의 실패는 대개 세 곳에서 나옵니다. 첫째, 상한 없는 동시성으로 상대 시스템을 압박합니다. 둘째, 재시도를 즉시 반복해 장애를 증폭시킵니다. 셋째, 큐가 무한히 쌓여 지연이 끝없이 늘어납니다.

이 강의는 현업에서 반복되는 패턴을 다룹니다. 생산자-소비자와 백프레셔, 레이트 리밋, 재시도·백오프, 구조적 동시성과 디버깅, 서킷 브레이커와 장애 격리입니다. 각 패턴을 **작은 결정적 예제**로 구현해, 타이밍에 의존하지 않고도 동작을 검증하는 방법을 함께 봅니다.

## 핵심 개념 1: 생산자-소비자와 백프레셔

생산자는 작업을 큐에 넣고, 소비자는 꺼내 처리합니다. `maxsize`를 두면 생산자가 앞서가지 못합니다. `await queue.put()`이 가득 찬 큐에서 대기하는 것이 **백프레셔**입니다.

```python
import asyncio

async def producer(queue: asyncio.Queue) -> None:
    for order_id in range(20):
        await queue.put(order_id)      # 큐가 가득 차면 대기
    for _ in range(3):                 # 소비자 수만큼 종료 신호
        await queue.put(None)

async def consumer(queue: asyncio.Queue, seen: list[int]) -> None:
    while True:
        item = await queue.get()
        try:
            if item is None:
                return
            seen.append(item)
            await asyncio.sleep(0)     # 처리 시간
        finally:
            queue.task_done()

async def main() -> None:
    queue: asyncio.Queue[int | None] = asyncio.Queue(maxsize=5)
    seen: list[int] = []
    async with asyncio.TaskGroup() as tg:
        tg.create_task(producer(queue))
        for _ in range(3):
            tg.create_task(consumer(queue, seen))
    print(len(seen))

asyncio.run(main())
```

- `maxsize`는 메모리 보호와 지연 상한을 함께 제공합니다.
- 종료 신호는 소비자 수만큼 넣습니다. 하나만 넣으면 나머지 소비자가 영원히 기다립니다.
- `task_done()`은 `queue.join()`을 쓸 때 필요합니다. TaskGroup으로 소비자를 기다리는 경우에도 습관적으로 짝을 맞춥니다.
- 소비자가 예외로 죽으면 생산자가 큐에 계속 넣다가 멈출 수 있습니다. TaskGroup이 형제를 취소하므로 대부분 정리되지만, 종료 경로를 테스트합니다.

```mermaid
flowchart LR
    API["주문 API"] --> P["생산자"]
    P -->|"put (maxsize=100)"| Q["asyncio.Queue"]
    Q -->|"get"| C1["소비자 1"]
    Q --> C2["소비자 2"]
    C1 --> DB[("DB")]
    C2 --> DB
    P -.->|"가득 차면 대기"| P
```

> [!TIP]
> 큐 길이를 메트릭으로 남깁니다. 큐가 계속 가득 차 있으면 소비자 수나 처리 속도가 부족하다는 신호입니다. 반대로 항상 비어 있으면 소비자가 놀고 있다는 뜻입니다.

## 핵심 개념 2: 레이트 리밋

레이트 리밋은 "단위 시간에 몇 번까지"를 제한합니다. 가장 단순한 구현은 **토큰 버킷**입니다.

- 버킷에 초당 `rate`개의 토큰이 채워집니다.
- 버킷 용량은 `capacity`까지입니다.
- 요청은 토큰을 소비하고, 토큰이 없으면 거절하거나 대기합니다.

```python
import time

class TokenBucket:
    def __init__(self, rate: float, capacity: float, clock=time.monotonic) -> None:
        self.rate = rate
        self.capacity = capacity
        self._tokens = capacity
        self._clock = clock
        self._last = clock()

    def try_acquire(self, amount: float = 1.0) -> bool:
        now = self._clock()
        elapsed = now - self._last
        self._tokens = min(self.capacity, self._tokens + elapsed * self.rate)
        self._last = now
        if self._tokens >= amount:
            self._tokens -= amount
            return True
        return False
```

`clock`을 주입하면 테스트에서 시간을 조작할 수 있습니다. 실제 시간에 의존하는 테스트는 CI에서 간헐적으로 깨집니다.

레이트 리밋을 적용하는 방법은 세 가지입니다.

| 방식 | 동작 | 적합 |
|---|---|---|
| 거절 | 토큰이 없으면 즉시 실패 | 사용자 요청, 429 응답 |
| 대기 | 토큰이 생길 때까지 await | 배치 수집 |
| 큐 지연 | 큐에 넣고 소비자가 rate에 맞춰 처리 | 비동기 파이프라인 |

여러 프로세스·서버가 같은 한도를 공유해야 하면 로컬 버킷으로는 부족합니다. Redis 같은 중앙 저장소의 원자적 연산이나 API 게이트웨이의 레이트 리밋을 사용합니다.

> [!WARNING]
> `Semaphore`는 **동시 실행 수**를 제한하고, 토큰 버킷은 **시간당 호출 수**를 제한합니다. 둘은 다릅니다. 빠른 호출 5개를 동시에 보내는 것은 Semaphore로 막을 수 있지만, 초당 100회를 넘는 것은 막지 못합니다.

## 핵심 개념 3: 재시도와 지수 백오프

일시적 오류(타임아웃, 503, 연결 끊김)는 재시도로 해결되는 경우가 많습니다. 하지만 즉시 재시도는 장애를 증폭시킵니다. **지수 백오프**로 간격을 늘리고, **지터**로 동시 재시도를 흩뜨립니다.

```python
import asyncio
import random

async def retry(call, attempts: int = 4, base: float = 0.2) -> str:
    for attempt in range(attempts):
        try:
            return await call()
        except (TimeoutError, ConnectionError):
            if attempt == attempts - 1:
                raise
            delay = base * (2 ** attempt)
            delay *= random.uniform(0.5, 1.0)      # jitter
            await asyncio.sleep(delay)
    raise AssertionError("도달하지 않습니다")
```

- 재시도 대상 예외를 좁힙니다. `ValueError` 같은 영구 오류는 재시도해도 결과가 같습니다.
- 최대 시도 횟수와 전체 시간 예산을 함께 둡니다. 무한 재시도는 장애를 숨깁니다.
- 지터를 넣어 여러 클라이언트가 같은 순간에 몰리지 않게 합니다.
- 재시도되는 작업은 **멱등**해야 합니다. 결제·주문 생성은 중복 방지 키가 필요합니다.
- 서킷 브레이커로 연속 실패 시 호출을 잠시 차단합니다. 재시도만으로는 다운스트림을 보호하지 못합니다.

> [!CAUTION]
> `POST /orders`를 응답 유실로 재시도하면 주문이 두 번 생성될 수 있습니다. 재시도는 "같은 요청을 여러 번 보내도 결과가 같은가"를 먼저 확인한 뒤 적용합니다.

## 핵심 개념 4: anyio와 구조적 동시성

`anyio`는 asyncio와 trio에서 같은 코드를 쓰게 해 주는 라이브러리입니다. 샌드박스에 설치되어 있어 예제로 확인할 수 있습니다.

```python
import anyio

async def fetch(item: int) -> int:
    await anyio.sleep(0.01)
    return item * 2

async def main() -> None:
    results: list[int] = []

    async def run(item: int) -> None:
        results.append(await fetch(item))

    async with anyio.create_task_group() as tg:
        for item in range(5):
            tg.start_soon(run, item)

    print(sorted(results))

anyio.run(main)
```

- `create_task_group()`은 TaskGroup과 같은 구조적 동시성을 제공합니다.
- `fail_after(seconds)`는 블록 전체에 타임아웃을 겁니다.
- `move_on_after(seconds)`는 타임아웃 시 예외 대신 블록을 조용히 빠져나갑니다.
- `CancelScope`로 취소 범위를 직접 관리할 수 있습니다.
- `anyio.to_thread.run_sync()`는 블로킹 함수를 스레드로 보냅니다.
- `anyio.from_thread`·`anyio.to_thread`는 스레드 경계를 다룰 때 유용합니다.

```python
import anyio

async def main() -> None:
    with anyio.move_on_after(0.05):
        await anyio.sleep(1)
    print("타임아웃 후 계속")

    try:
        with anyio.fail_after(0.05):
            await anyio.sleep(1)
    except TimeoutError:
        print("fail_after 는 예외")

anyio.run(main)
```

asyncio만 써도 충분한 팀이라면 anyio 도입이 필수는 아닙니다. 다만 라이브러리를 trio와 asyncio 모두에서 쓰게 하거나, 취소 스코프를 더 명시적으로 다루고 싶을 때 유용합니다.

## 핵심 개념 5: 디버깅과 관측

비동기 버그는 재현이 어렵습니다. asyncio는 디버그 모드를 제공합니다.

```python
import asyncio

async def main() -> None:
    await asyncio.sleep(0)

asyncio.run(main(), debug=True)
```

- 디버그 모드는 느린 콜백, await하지 않은 코루틴, 제대로 정리되지 않은 Task를 경고합니다.
- `loop.slow_callback_duration`으로 "느린 콜백" 기준을 조정합니다.
- `asyncio.create_task(coro, name="...")`로 이름을 붙이고, `asyncio.all_tasks()`로 남은 Task를 확인합니다.
- 로그에는 요청 ID, 시도 횟수, 대기 시간, 큐 길이를 남깁니다. `contextvars`는 Task마다 컨텍스트를 전파합니다.
- `asyncio.get_running_loop().set_exception_handler()`로 잡히지 않은 Task 예외를 수집합니다.

```python
import asyncio
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

async def main() -> None:
    task = asyncio.create_task(asyncio.sleep(0), name="noop")
    logging.info("실행 중인 Task: %s", [t.get_name() for t in asyncio.all_tasks()])
    await task

asyncio.run(main())
```

## 핵심 개념 6: 서킷 브레이커와 장애 격리

재시도는 일시적 오류에는 효과적이지만, 다운스트림이 완전히 죽었을 때는 부하만 키웁니다. **서킷 브레이커**는 연속 실패가 임계값을 넘으면 일정 시간 호출을 차단하고, 회복되면 다시 허용합니다.

```python
import time

class CircuitBreaker:
    def __init__(self, threshold: int = 3, cooldown: float = 5.0, clock=time.monotonic) -> None:
        self.threshold = threshold
        self.cooldown = cooldown
        self._clock = clock
        self._failures = 0
        self._open_until = 0.0

    def allow(self) -> bool:
        if self._failures < self.threshold:
            return True
        if self._clock() >= self._open_until:
            self._failures = 0          # half-open: 한 번 시도 허용
            return True
        return False

    def record(self, ok: bool) -> None:
        if ok:
            self._failures = 0
            return
        self._failures += 1
        if self._failures >= self.threshold:
            self._open_until = self._clock() + self.cooldown
```

- 상태는 **closed**(정상), **open**(차단), **half-open**(시험 호출)으로 나눕니다.
- 차단 중에는 즉시 실패해 스레드·연결·시간을 아낍니다. 사용자에게는 캐시·기본값·명확한 오류를 돌려줍니다.
- 재시도와 서킷 브레이커는 함께 씁니다. 서킷이 열려 있으면 재시도하지 않습니다.
- 서비스마다 별도 서킷을 두어 한 의존성의 장애가 전체로 번지지 않게 합니다.
- 차단·복구 전환을 메트릭과 로그로 남깁니다. 임계값은 부하 테스트로 정합니다.

장애 격리의 또 다른 축은 **벌크헤드**입니다. 기능별로 연결 풀·스레드 풀·큐를 분리하면 한 기능의 폭주가 다른 기능을 멈추지 않습니다. 예를 들어 주문 조회와 리포트 생성을 같은 Executor에 넣지 않습니다.

## 실무에서는

**동시성·속도·큐 길이를 모두 제한합니다.** Semaphore는 동시 실행, 토큰 버킷은 시간당 호출, 큐 maxsize는 대기량을 제한합니다. 하나만으로는 충분하지 않습니다.

**재시도 예산을 정합니다.** 전체 요청 시간의 일부만 재시도에 쓰고, 재시도 불가능한 오류는 즉시 실패시킵니다. 재시도 횟수를 로그·메트릭으로 남깁니다.

**타임아웃을 계층화합니다.** 연결 타임아웃, 읽기 타임아웃, 전체 요청 타임아웃, 배치 타임아웃을 안쪽부터 짧게 둡니다.

**종료를 테스트합니다.** 취소·타임아웃·소비자 실패 시 큐와 Task가 정리되는지 확인합니다. 정상 경로만 테스트하면 누수를 놓칩니다.

**흔한 실수**를 정리합니다.

- 재시도에 상한이 없습니다.
- 영구 오류까지 재시도합니다.
- 재시도 간격 없이 즉시 반복합니다.
- 멱등하지 않은 작업을 재시도합니다.
- 큐에 maxsize를 두지 않아 메모리가 증가합니다.
- 소비자 수만큼 센티널을 넣지 않습니다.
- `except Exception`으로 취소까지 삼킵니다.
- 디버그 모드 없이 "가끔 멈춘다"를 추적합니다.

▶ 오른쪽 IDE의 examples/02_retry_backoff.py 를 실행해 보세요. 가짜 sleep으로 재시도 간격을 결정적으로 검증합니다.

## 정리

- 생산자-소비자는 `Queue(maxsize)`로 백프레셔를 만들고, 센티널·`task_done`으로 종료를 설계합니다.
- 레이트 리밋은 토큰 버킷으로 시간당 호출 수를 제한하며, Semaphore와 역할이 다릅니다.
- 재시도는 지수 백오프·지터·예산·멱등성을 함께 갖춰야 합니다.
- anyio는 asyncio와 trio를 아우르는 구조적 동시성과 취소 스코프를 제공합니다.
- 디버그 모드, Task 이름, 구조화 로그, 메트릭으로 비동기 흐름을 관측합니다.

## 다음 강의 예고

다음 강의 [서브인터프리터와 free-threaded 실전](/courses/python/07-concurrency-parallelism/08-parallel-future)에서는 PEP 734의 `concurrent.interpreters`, `InterpreterPoolExecutor`, free-threaded 빌드에서의 병렬 실행, 그리고 지금까지 배운 도구를 아우르는 종합 선택 가이드를 다룹니다.

## 더 읽을거리

- [Python — asyncio Queue](https://docs.python.org/3/library/asyncio-queue.html)
- [anyio 문서](https://anyio.readthedocs.io/)
- [Python — asyncio 디버깅](https://docs.python.org/3/library/asyncio-dev.html)
- [AWS — Timeouts, retries and backoff with jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/)
