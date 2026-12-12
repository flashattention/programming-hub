---
title: "asyncio 심화: TaskGroup, 취소, 타임아웃, 동시성 제한"
summary: "TaskGroup과 구조적 동시성, ExceptionGroup으로 여러 실패 다루기, CancelledError의 규칙과 정리 코드, asyncio.timeout과 shield, Semaphore·Queue·Lock으로 동시성과 백프레셔 제한하기, to_thread와 run_in_executor, 비동기 제너레이터·컨텍스트 매니저를 배웁니다."
duration: 65
level: 고급
tags: [python, asyncio, taskgroup, cancellation, timeout, semaphore, async-generator]
requiresKey: false
objectives:
  - TaskGroup으로 자식 작업의 수명을 부모 스코프에 묶을 수 있다
  - 취소 전파와 정리 코드를 올바르게 작성할 수 있다
  - asyncio.timeout으로 작업 시간을 제한할 수 있다
  - Semaphore·Queue로 동시성과 백프레셔를 제어할 수 있다
  - 비동기 제너레이터와 컨텍스트 매니저로 자원을 안전하게 다룰 수 있다
---

## 왜 필요한가요?

기초에서 `gather`로 대기를 겹치는 법을 배웠습니다. 하지만 실무에서는 곧 한계에 부딪힙니다. 한 작업이 실패했을 때 나머지를 어떻게 정리할지, 전체 시간을 제한하려면 어떻게 해야 하는지, 외부 API 동시 호출을 5개로 제한하려면 어떻게 해야 하는지가 남습니다.

`gather`는 "모두 실행하고 결과를 모은다"에 가깝습니다. 예외가 나도 나머지 작업은 계속 실행되고, 부모가 취소되면 자식이 어떻게 될지 보장이 약합니다. 취소된 작업이 연결을 열어 둔 채 사라지면 자원 누수가 생깁니다.

`TaskGroup`(3.11+)은 **구조적 동시성**을 제공합니다. 부모 스코프를 벗어나기 전에 모든 자식이 끝나고, 하나가 실패하면 형제 작업을 취소하며, 오류는 `ExceptionGroup`으로 묶입니다. 이 강의는 TaskGroup을 중심으로 취소·타임아웃·동시성 제한·비동기 자원 관리를 정리합니다.

## 핵심 개념 1: TaskGroup과 구조적 동시성

```python
import asyncio

async def fetch(order_id: int) -> str:
    await asyncio.sleep(0.01)
    return f"order-{order_id}"

async def main() -> None:
    results: dict[int, str] = {}

    async def run(order_id: int) -> None:
        results[order_id] = await fetch(order_id)

    async with asyncio.TaskGroup() as tg:
        for order_id in range(3):
            tg.create_task(run(order_id))

    print([results[i] for i in range(3)])

asyncio.run(main())
```

`async with` 블록을 빠져나갈 때 TaskGroup은 모든 자식이 끝날 때까지 기다립니다(TaskGroup 자체도 하나의 Task입니다). 블록 안에서 결과를 모으면 `gather`처럼 반환값 목록이 없으므로 공유 딕셔너리나 인덱스 리스트를 씁니다.

핵심 동작은 다음과 같습니다.

- 자식 하나가 예외로 실패하면 **나머지 자식에게 취소를 요청**합니다.
- 모든 자식이 끝난 뒤 `ExceptionGroup`(또는 `BaseExceptionGroup`)을 던집니다.
- 부모가 취소되면 자식도 취소되고, 정리를 마친 뒤 전파됩니다.
- 자식이 스코프 밖으로 새어 나가지 않습니다. "fire and forget"이 아닙니다.

```python
import asyncio

async def fail() -> None:
    await asyncio.sleep(0)
    raise ValueError("주문 조회 실패")

async def slow() -> None:
    await asyncio.sleep(10)

async def main() -> None:
    try:
        async with asyncio.TaskGroup() as tg:
            tg.create_task(fail())
            tg.create_task(slow())
    except* ValueError as group:
        print("ValueError 묶음:", len(group.exceptions))

asyncio.run(main())
```

`except*`는 3.11에서 추가된 문법으로, 그룹 안의 특정 예외 유형만 처리합니다. `except Exception`으로 그룹 전체를 잡을 수도 있지만, 어떤 실패가 있었는지 유형별로 나누는 편이 좋습니다.

> [!IMPORTANT]
> `ExceptionGroup`은 일반 `except ValueError`로 잡히지 않습니다. `except* ValueError`를 쓰거나 그룹을 풀어서 처리합니다. 기존 코드에 TaskGroup을 도입할 때 가장 자주 만나는 함정입니다.

## 핵심 개념 2: 취소의 규칙

취소는 협조적입니다. `task.cancel()`은 대상 코루틴의 다음 `await` 지점에 `CancelledError`를 주입합니다. 대상은 정리 코드를 실행한 뒤 예외를 다시 던져야 합니다.

```python
import asyncio

async def worker(name: str, closed: list[str]) -> None:
    try:
        await asyncio.sleep(10)
    except asyncio.CancelledError:
        closed.append(name)
        raise                       # 반드시 다시 던집니다.
    finally:
        closed.append(f"{name}:finally")

async def main() -> None:
    closed: list[str] = []
    task = asyncio.create_task(worker("w1", closed))
    await asyncio.sleep(0.01)
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        print("취소 확인")

    print(closed)

asyncio.run(main())
```

- `CancelledError`는 `BaseException`을 상속합니다. `except Exception`으로 잡히지 않습니다.
- 정리 코드는 `finally`에 둡니다. `except CancelledError`에서 로그만 남기고 **다시 던지지 않으면** 취소가 무시됩니다.
- `asyncio.shield(coro)`는 바깥 취소로부터 안쪽 작업을 보호합니다. 다만 shield를 쓴 작업도 부모가 끝나면 정리해야 합니다.
- `task.uncancel()`은 3.11+에서 취소 요청 횟수를 줄입니다. 라이브러리가 취소를 삼키지 않고 정중히 처리할 때 씁니다.
- 취소 후에도 `await`를 계속하면 다시 `CancelledError`가 날 수 있습니다. 정리 코드에서 새 네트워크 호출을 하지 않는 것이 안전합니다.

### 타임아웃

`asyncio.timeout(seconds)`는 블록 안의 작업에 시간 제한을 겁니다. 만료되면 내부에서 취소가 발생하고 `TimeoutError`로 바뀝니다.

```python
import asyncio

async def slow() -> str:
    await asyncio.sleep(10)
    return "done"

async def main() -> None:
    try:
        async with asyncio.timeout(0.05):
            await slow()
    except TimeoutError:
        print("시간 초과")

asyncio.run(main())
```

- `asyncio.wait_for(coro, timeout)`도 같은 역할을 하지만, timeout이 None이면 제한이 없고 취소 처리 방식이 조금 다릅니다.
- 타임아웃은 **대상 작업을 취소**합니다. 정리 코드가 실행될 기회를 줍니다.
- 중첩 타임아웃은 더 짧은 쪽이 먼저 발동합니다.
- `asyncio.timeout_at(loop.time() + seconds)`처럼 절대 시간으로 지정할 수 있습니다.

> [!WARNING]
> `except TimeoutError: pass`로 끝내면 작업이 실제로 정리됐는지 확인하지 못합니다. 연결·파일·트랜잭션 정리를 `finally`에 두고, 타임아웃 후 상태를 로그로 남깁니다.

## 핵심 개념 3: Semaphore·Queue·Lock

동시성 상한은 선택이 아니라 필수입니다. `Semaphore`는 동시에 진입할 수 있는 작업 수를 제한합니다.

```python
import asyncio

async def call_api(call_id: int, limit: asyncio.Semaphore) -> str:
    async with limit:
        await asyncio.sleep(0.02)
        return f"ok:{call_id}"

async def main() -> None:
    limit = asyncio.Semaphore(3)
    async with asyncio.TaskGroup() as tg:
        tasks = [tg.create_task(call_api(i, limit)) for i in range(20)]
    print(len(tasks), tasks[0].result())

asyncio.run(main())
```

- `Semaphore(n)`은 n개까지 `async with` 진입을 허용합니다. 나머지는 대기합니다.
- `BoundedSemaphore`는 초과 release를 오류로 잡습니다.
- `Queue(maxsize=n)`은 생산자와 소비자 사이의 백프레셔를 만듭니다. `await queue.put()`은 큐가 가득 차면 대기합니다.
- `asyncio.Lock`은 공유 상태를 보호합니다. 임계 구역 안에서 `await`를 하면 다른 작업이 들어올 수 있으므로 범위를 최소화합니다.
- `asyncio.Event`는 신호, `asyncio.Condition`은 조건 대기에 씁니다.

```mermaid
flowchart LR
    P["생산자<br/>await queue.put"] --> Q["asyncio.Queue<br/>maxsize=100"]
    Q --> C1["소비자 1"]
    Q --> C2["소비자 2"]
    S["Semaphore(5)"] -.-> C1
    S -.-> C2
```

`asyncio.Queue`는 스레드 안전이 아니라 **코루틴 안전**입니다. 스레드에서 접근하려면 `loop.call_soon_threadsafe`나 `asyncio.run_coroutine_threadsafe`를 씁니다.

## 핵심 개념 4: to_thread와 run_in_executor

블로킹 함수는 이벤트 루프를 멈춥니다. `to_thread`는 기본 Executor의 스레드에서 실행합니다.

```python
import asyncio
import time

def blocking_read(path: str) -> str:
    time.sleep(0.01)
    return f"content:{path}"

async def main() -> None:
    results = await asyncio.gather(
        *(asyncio.to_thread(blocking_read, f"/tmp/{i}") for i in range(4))
    )
    print(results)

asyncio.run(main())
```

- `to_thread`는 컨텍스트 변수를 전달합니다(3.9+). 로그 요청 ID를 유지하기 좋습니다.
- 기본 Executor의 스레드 수는 `min(32, os.cpu_count() + 4)`입니다. 필요하면 `loop.set_default_executor(ThreadPoolExecutor(max_workers=...))`로 조정합니다.
- `loop.run_in_executor(executor, fn, *args)`는 Future를 반환합니다. 저수준 제어가 필요할 때 씁니다.
- CPU 연산은 `to_thread`로 해결되지 않습니다. `ProcessPoolExecutor`와 `loop.run_in_executor`를 조합합니다.

```python
import asyncio
from concurrent.futures import ProcessPoolExecutor

def cpu_task(n: int) -> int:
    return sum(i * i for i in range(n))

async def main() -> None:
    loop = asyncio.get_running_loop()
    with ProcessPoolExecutor(max_workers=2) as pool:
        results = await asyncio.gather(
            loop.run_in_executor(pool, cpu_task, 100_000),
            loop.run_in_executor(pool, cpu_task, 200_000),
        )
    print(results)

asyncio.run(main())
```

## 핵심 개념 5: 비동기 제너레이터와 컨텍스트 매니저

스트리밍 데이터는 `async for`로 소비합니다.

```python
import asyncio

async def read_batches(total: int, size: int):
    for start in range(0, total, size):
        await asyncio.sleep(0)
        yield list(range(start, min(start + size, total)))

async def main() -> None:
    batches = []
    async for batch in read_batches(7, 3):
        batches.append(batch)
    print(batches)

asyncio.run(main())
```

- `async def`에 `yield`가 있으면 비동기 제너레이터입니다. `async for`로 소비합니다.
- 제너레이터를 중간에 닫으려면 `await generator.aclose()`를 호출합니다. `contextlib.aclosing`(3.10+)을 쓰면 안전합니다.
- 비동기 컨텍스트 매니저는 `__aenter__`/`__aexit__` 또는 `@asynccontextmanager`로 만듭니다.

```python
import asyncio
from contextlib import asynccontextmanager

@asynccontextmanager
async def session(name: str):
    print("open", name)
    try:
        yield {"name": name}
    finally:
        await asyncio.sleep(0)      # 비동기 정리
        print("close", name)

async def main() -> None:
    async with session("db") as s:
        print("use", s["name"])

asyncio.run(main())
```

`@asynccontextmanager`는 `yield` 앞이 진입, 뒤가 종료입니다. `try/finally`로 정리를 보장하고, 정리 중에는 새로운 취소가 들어올 수 있음을 염두에 둡니다.

## 실무에서는

**상한 없는 Task 생성을 금지합니다.** 수만 개 Task를 한 번에 만들면 메모리와 상대 서버에 부담이 됩니다. Semaphore나 큐로 제한합니다.

**TaskGroup을 기본으로 씁니다.** 자식 수명이 부모 스코프에 묶이고, 실패 시 형제 취소가 보장됩니다. `gather`는 "모두 성공해야 하는" 간단한 경우에 씁니다.

**취소를 삼키지 않습니다.** `CancelledError`를 잡았다면 정리 후 반드시 다시 던집니다. 로그만 남기고 끝내면 상위 타임아웃이 무력화됩니다.

**타임아웃을 계층적으로 둡니다.** 클라이언트 타임아웃 < 요청 타임아웃 < 배치 타임아웃 순으로 짧게 설정해, 안쪽에서 먼저 정리되게 합니다.

**정리 코드를 테스트합니다.** 취소·타임아웃 시 연결이 닫히는지, 임시 파일이 지워지는지 확인합니다. 정상 경로만 테스트하면 누수를 놓칩니다.

**흔한 실수**를 정리합니다.

- TaskGroup의 `ExceptionGroup`을 일반 `except`로 잡으려 합니다.
- `CancelledError`를 잡고 다시 던지지 않습니다.
- `asyncio.timeout` 안에서 블로킹 호출을 해 타임아웃이 동작하지 않습니다.
- Semaphore를 만들고 `async with` 없이 acquire만 합니다.
- `asyncio.Queue`를 여러 스레드에서 직접 씁니다.
- 비동기 제너레이터를 `aclose` 없이 버립니다.
- `to_thread`로 CPU 작업을 돌립니다.

▶ 오른쪽 IDE의 examples/01_taskgroup.py 를 실행해 보세요. 하나가 실패할 때 형제 작업이 취소되는 모습을 확인합니다.

## 정리

- TaskGroup은 자식 수명을 부모 스코프에 묶고, 실패 시 형제를 취소하며 `ExceptionGroup`을 던집니다.
- `except*`로 그룹 안의 예외 유형을 나눠 처리합니다.
- 취소는 `CancelledError`로 전파되고, 정리 후 반드시 다시 던집니다.
- `asyncio.timeout`은 블록에 시간 제한을 걸고 `TimeoutError`로 바꿉니다.
- Semaphore로 동시성을, Queue로 백프레셔를 제한합니다.
- `to_thread`는 블로킹 I/O를, 프로세스 풀은 CPU 작업을 이벤트 루프 밖으로 옮깁니다.
- 비동기 제너레이터·컨텍스트 매니저로 스트리밍과 자원 정리를 표현합니다.

## 다음 강의 예고

다음 강의 [비동기 패턴](/courses/python/07-concurrency-parallelism/07-async-patterns)에서는 생산자-소비자 파이프라인, 토큰 버킷 레이트 리밋, 재시도와 지수 백오프, anyio의 구조적 동시성, 백프레셔와 디버깅을 다룹니다.

## 더 읽을거리

- [Python — TaskGroup](https://docs.python.org/3/library/asyncio-task.html#asyncio.TaskGroup)
- [Python — asyncio.timeout](https://docs.python.org/3/library/asyncio-task.html#asyncio.timeout)
- [Python — asyncio synchronization primitives](https://docs.python.org/3/library/asyncio-sync.html)
- [Python — contextlib.asynccontextmanager](https://docs.python.org/3/library/contextlib.html#contextlib.asynccontextmanager)
