---
title: "asyncio 기초: 하나의 스레드로 수많은 대기를 겹치는 법"
summary: "코루틴과 이벤트 루프, await가 양보 지점이라는 사실, Task와 create_task의 차이, gather로 대기를 동시에 겹치는 법, 블로킹 호출이 루프 전체를 멈추는 함정과 to_thread 대안, asyncio를 선택해야 하는 기준을 배웁니다."
duration: 60
level: 중급
tags: [python, asyncio, coroutine, event-loop, task, gather, async]
requiresKey: false
objectives:
  - 코루틴과 이벤트 루프의 관계를 설명할 수 있다
  - await가 실행을 양보하는 지점임을 이해하고 순차·동시 실행을 구분할 수 있다
  - Task와 create_task로 작업을 스케줄링할 수 있다
  - gather의 결과 순서와 예외 처리 방식을 설명할 수 있다
  - 블로킹 호출의 문제를 식별하고 to_thread로 격리할 수 있다
---

## 왜 필요한가요?

스레드는 I/O 대기를 겹치는 데 효과적이지만, 연결이 수천 개로 늘어나면 비용이 커집니다. 스레드마다 스택과 커널 자원이 필요하고, 컨텍스트 스위칭도 늘어납니다. `asyncio`는 **하나의 스레드에서 이벤트 루프가 여러 작업을 번갈아 실행**하는 방식으로 이 문제를 해결합니다.

핵심은 "대기하는 동안 다른 일을 한다"는 것입니다. 네트워크 응답을 기다리는 코루틴은 `await`에서 제어권을 루프에 돌려주고, 루프는 다른 준비된 코루틴을 실행합니다. 스레드 수백 개 없이도 수천 개의 연결을 다룰 수 있습니다.

하지만 asyncio는 공짜가 아닙니다. **블로킹 호출 하나가 루프 전체를 멈춥니다.** `requests.get()`이나 `time.sleep()`을 코루틴 안에서 호출하면 다른 모든 작업이 기다립니다. 또 `async def`를 호출했다고 자동으로 실행되지 않습니다. 코루틴 객체를 만들 뿐이고, `await`하거나 Task로 스케줄해야 실행됩니다.

이 강의는 asyncio의 **실행 모델**을 정확히 이해하는 데 집중합니다. 문법보다 "언제 제어권이 넘어가는가"가 중요합니다.

## 핵심 개념 1: 코루틴과 이벤트 루프

`async def`로 정의한 함수를 호출하면 **코루틴 객체**가 반환됩니다. 이것만으로는 아무 일도 일어나지 않습니다.

```python
import asyncio

async def greet(name: str) -> str:
    await asyncio.sleep(0.01)
    return f"안녕하세요, {name}"

coro = greet("kim")
print(type(coro).__name__)       # coroutine
# print(coro)                    # await 하지 않으면 경고가 납니다.

result = asyncio.run(coro)        # 이벤트 루프를 만들고 끝까지 실행
print(result)
```

- `asyncio.run()`은 새 이벤트 루프를 만들고, 코루틴이 끝나면 루프를 닫습니다. 프로그램의 진입점에서 한 번 호출합니다.
- 코루틴 안에서는 `asyncio.run()`을 다시 호출하지 않습니다. 이미 실행 중인 루프 안에서 새 루프를 만들면 오류입니다.
- `await`는 "이 작업이 끝날 때까지 기다리되, 그동안 루프가 다른 작업을 실행하게 한다"는 뜻입니다.
- `await`할 수 있는 대상은 코루틴, Task, Future, 그리고 `__await__`를 구현한 객체입니다.

이벤트 루프는 **준비된 콜백을 반복 실행**합니다. 소켓이 읽을 준비가 되면 콜백을 큐에 넣고, 타이머가 만료되면 깨웁니다. 우리가 직접 루프를 돌리지 않고 `asyncio.run()`에 맡깁니다.

## 핵심 개념 2: await는 양보 지점입니다

같은 코드라도 `await`를 어디에 두느냐에 따라 실행 시간이 달라집니다.

```python
import asyncio
import time

async def fetch(order_id: int) -> str:
    await asyncio.sleep(0.05)
    return f"order-{order_id}"

async def sequential() -> list[str]:
    return [await fetch(i) for i in range(3)]

async def concurrent() -> list[str]:
    return await asyncio.gather(*(fetch(i) for i in range(3)))

async def main() -> None:
    start = time.perf_counter()
    await sequential()
    print(f"순차: {time.perf_counter() - start:.2f}초")

    start = time.perf_counter()
    await concurrent()
    print(f"동시: {time.perf_counter() - start:.2f}초")

asyncio.run(main())
```

순차 실행은 3번의 0.05초를 그대로 더합니다. `gather`는 세 코루틴을 거의 동시에 시작해 대기를 겹칩니다. **동시성은 `await` 자체가 아니라 여러 작업을 동시에 스케줄하는 데서 나옵니다.**

```mermaid
sequenceDiagram
    participant L as 이벤트 루프
    participant A as fetch(1)
    participant B as fetch(2)
    L->>A: 실행 시작
    A-->>L: sleep 대기 (제어권 반환)
    L->>B: 실행 시작
    B-->>L: sleep 대기
    L->>A: 시간 만료, 재개
    L->>B: 시간 만료, 재개
```

> [!IMPORTANT]
> `await`는 "블로킹"이 아닙니다. 코루틴이 제어권을 루프에 돌려주는 지점입니다. 반대로 `await` 없는 무거운 루프는 루프를 독점합니다.

## 핵심 개념 3: Task와 create_task

`gather`는 코루틴을 받아 내부적으로 Task로 감쌉니다. Task는 이벤트 루프에 스케줄된 실행 단위입니다.

```python
import asyncio

async def load(name: str) -> str:
    await asyncio.sleep(0.01)
    return name

async def main() -> None:
    task1 = asyncio.create_task(load("orders"))
    task2 = asyncio.create_task(load("customers"))

    print("Task 생성 직후:", task1.done())
    print(await task1, await task2)

asyncio.run(main())
```

- `create_task()`는 즉시 스케줄합니다. 다음 `await`에서 실행 기회를 얻습니다.
- **Task 참조를 유지해야 합니다.** 만들고 참조를 버리면 가비지 컬렉션으로 취소될 수 있습니다. `set()`에 담아 두는 패턴을 씁니다.
- `task.done()`·`task.cancel()`·`task.exception()`로 상태를 다룹니다.
- `asyncio.gather`는 여러 awaitable을 동시에 실행하고 **입력 순서대로** 결과를 반환합니다.
- `asyncio.wait`는 완료/미완료 집합을 돌려줘 "먼저 끝난 것"을 처리할 때 씁니다.

```python
background = set()

def spawn(coro):
    task = asyncio.create_task(coro)
    background.add(task)
    task.add_done_callback(background.discard)
    return task
```

이렇게 하면 백그라운드 Task가 사라지지 않고, 완료 시 자동으로 정리됩니다.

## 핵심 개념 4: gather의 예외와 취소

기본적으로 `gather`는 **첫 예외를 즉시 전파**합니다. 다른 작업은 계속 실행 중일 수 있습니다.

```python
import asyncio

async def parse(raw: str) -> int:
    await asyncio.sleep(0)
    return int(raw)

async def main() -> None:
    try:
        await asyncio.gather(parse("1"), parse("x"), parse("3"))
    except ValueError as exc:
        print("실패:", exc)

    results = await asyncio.gather(
        parse("1"), parse("x"), parse("3"), return_exceptions=True
    )
    print(results)      # [1, ValueError(...), 3]

asyncio.run(main())
```

- `return_exceptions=True`는 예외를 결과 목록에 섞어 반환합니다. 부분 실패를 허용할 때 유용합니다.
- `return_exceptions=False`(기본)에서 예외가 나면 나머지 작업은 취소되지 않습니다. 필요하면 직접 취소합니다.
- `gather`에 코루틴을 넘기면 Task로 감싸지만, 이미 만든 Task를 넘기면 그 Task를 그대로 사용합니다.
- 취소는 `CancelledError`로 전파됩니다. `except Exception`으로 잡히지 않는다는 점에 주의합니다(`BaseException` 계열).

> [!WARNING]
> `gather`에서 하나가 실패했을 때 나머지를 멈추고 싶다면 `TaskGroup`(3.11+)을 씁니다. 다음 강의에서 다룹니다. `gather`는 "모두 실행하고 결과를 모은다"에 가깝습니다.

## 핵심 개념 5: 블로킹 호출의 함정

이벤트 루프는 단일 스레드입니다. 코루틴 안에서 블로킹 호출을 하면 루프가 멈춥니다.

```python
import asyncio
import time

async def blocking_io() -> str:
    time.sleep(0.2)              # 루프를 0.2초 멈춥니다.
    return "blocking"

async def async_io() -> str:
    await asyncio.sleep(0.2)     # 루프가 다른 일을 할 수 있습니다.
    return "async"

async def ticker() -> None:
    for i in range(3):
        await asyncio.sleep(0.05)
        print("tick", i)

async def main() -> None:
    await asyncio.gather(blocking_io(), ticker())
    print("---")
    await asyncio.gather(async_io(), ticker())

asyncio.run(main())
```

첫 구간에서는 `tick`이 늦게 몰려 나오고, 두 번째 구간에서는 고르게 나옵니다. 실행 시간을 assert로 검증하지 말고 출력 순서로 확인합니다.

### to_thread

블로킹 라이브러리를 꼭 써야 한다면 `asyncio.to_thread()`로 별도 스레드에 넘깁니다.

```python
import asyncio
import time

def legacy_fetch(url: str) -> str:
    time.sleep(0.05)
    return f"ok:{url}"

async def main() -> None:
    results = await asyncio.gather(
        *(asyncio.to_thread(legacy_fetch, f"/{i}") for i in range(3))
    )
    print(results)

asyncio.run(main())
```

`to_thread`는 기본 Executor의 스레드에서 실행합니다. 스레드 풀 크기는 `loop.set_default_executor()`나 `ThreadPoolExecutor`로 조정할 수 있습니다. CPU 연산에는 `to_thread`가 아니라 프로세스 풀이 맞습니다.

### 흔한 블로킹 호출

- `time.sleep`
- `requests`·동기 DB 드라이버·동기 파일 I/O
- 무거운 JSON 파싱, 이미지 처리, 암호화
- `subprocess.run` (동기)
- 락을 오래 기다리는 호출

이들은 `await asyncio.sleep(0)`으로 해결되지 않습니다. 루프에 양보 지점을 넣어도 블로킹 자체는 그대로입니다.

## 핵심 개념 6: asyncio를 선택하는 기준

| 상황 | asyncio 적합도 |
|---|---|
| 수백~수천 개의 동시 HTTP 연결 | 높음 |
| 웹소켓·스트리밍 | 높음 |
| 블로킹 라이브러리만 존재 | 낮음(스레드·to_thread) |
| CPU 바운드 | 낮음(프로세스) |
| 소수의 긴 배치 작업 | 보통(스레드도 충분) |

asyncio는 **I/O가 많고 각 작업이 짧을수록** 유리합니다. 연결 수가 적고 작업이 길면 스레드가 더 단순할 수 있습니다. 팀의 라이브러리 생태계도 중요합니다. 비동기 드라이버가 없으면 `to_thread` 경계가 늘어나 복잡해집니다.

## 핵심 개념 7: 이벤트 루프의 생명주기와 경계

이벤트 루프는 프로그램마다 하나씩, 오래 살아 있는 자원입니다. 라이브러리 안에서 루프를 새로 만들면 호출자의 루프와 충돌합니다.

```python
import asyncio

async def current_loop_info() -> None:
    loop = asyncio.get_running_loop()
    print("실행 중:", loop.is_running())
    print("디버그:", loop.get_debug())

asyncio.run(current_loop_info())
```

- `asyncio.get_running_loop()`은 **실행 중인 루프**를 반환하고, 없으면 `RuntimeError`를 냅니다. 루프를 새로 만들지 않습니다.
- `asyncio.get_event_loop()`는 실행 중인 루프가 없을 때 정책에 따라 루프를 만들 수 있어, 라이브러리 코드에서는 피합니다.
- `asyncio.run()`은 진입점에서 한 번만 호출합니다. 두 번 호출하면 각각 별도 루프가 만들어지고, 이전 루프의 Task는 살아남지 못합니다.
- 이미 루프가 도는 프로그램에 동기 코드로 진입해야 하면 `asyncio.run_coroutine_threadsafe(coro, loop)`로 스레드 경계를 넘깁니다.
- 노트북·웹 프레임워크처럼 루프를 소유한 환경에서는 프레임워크가 제공하는 실행 API를 씁니다.

### 동기 코드와의 경계

동기 함수가 비동기 함수를 호출해야 하는 경우는 흔합니다. 이때 루프를 직접 만들지 말고, 상위 계층에서 루프를 소유하게 설계합니다.

```python
import asyncio
import threading

def run_in_background(coro) -> None:
    def runner() -> None:
        asyncio.run(coro)

    thread = threading.Thread(target=runner, daemon=True)
    thread.start()
```

이 패턴은 간단한 CLI·스크립트에 적합합니다. 서버에서는 스레드마다 루프를 만드는 대신, 하나의 루프에 작업을 제출하는 구조가 자원을 아낍니다.

> [!NOTE]
> 비동기 함수를 라이브러리로 배포할 때는 `asyncio.run()`을 내부에서 호출하지 않습니다. 코루틴을 반환하고, 실행 시점은 애플리케이션에 맡깁니다. 그래야 테스트와 다른 프레임워크에서 재사용할 수 있습니다.

## 실무에서는

**진입점에서만 `asyncio.run()`을 호출합니다.** 라이브러리 함수는 코루틴을 반환하고, 호출자가 실행을 결정하게 합니다. 라이브러리가 루프를 만들면 중첩 실행 문제가 생깁니다.

**Task 참조를 유지합니다.** 백그라운드 작업은 집합에 담고 완료 콜백으로 제거합니다. 참조를 잃으면 조용히 취소될 수 있습니다.

**블로킹 경계를 명시합니다.** `to_thread`로 넘기는 함수는 짧게 유지하고, 스레드 풀 크기를 제한합니다. CPU 작업은 프로세스 풀로 분리합니다.

**타임아웃을 둡니다.** 외부 호출에는 `asyncio.timeout`이나 클라이언트 타임아웃을 겁니다. 타임아웃 없는 await는 장애 때 무한 대기가 됩니다.

**로그에 task 이름을 남깁니다.** `asyncio.create_task(coro, name="fetch-orders")`와 `task.get_name()`을 쓰면 디버깅이 쉬워집니다.

**흔한 실수**를 정리합니다.

- `async def`를 호출만 하고 await하지 않아 아무 일도 일어나지 않습니다.
- 코루틴 안에서 `time.sleep`·`requests`를 씁니다.
- Task를 만들고 참조를 버립니다.
- `gather`가 예외 시 나머지를 자동 취소한다고 믿습니다.
- `asyncio.run()`을 이미 루프가 도는 코드 안에서 호출합니다.
- 동시성 상한 없이 수만 개 Task를 만듭니다.

▶ 오른쪽 IDE의 examples/01_coroutine_basics.py 를 실행해 보세요. 순차 await와 gather의 차이를 시간으로 확인합니다.

## 정리

- `async def` 호출은 코루틴 객체를 만들 뿐이고, `await`나 Task 스케줄로 실행됩니다.
- 이벤트 루프는 단일 스레드에서 준비된 작업을 번갈아 실행합니다.
- `await`는 제어권을 루프에 돌려주는 양보 지점입니다.
- `create_task`는 즉시 스케줄하고, 참조를 유지해야 합니다.
- `gather`는 입력 순서로 결과를 모으고, `return_exceptions`로 부분 실패를 다룹니다.
- 블로킹 호출은 루프를 멈추므로 `to_thread`나 전용 스레드로 격리합니다.

## 다음 강의 예고

다음 강의 [asyncio 심화](/courses/python/07-concurrency-parallelism/06-asyncio-advanced)에서는 `TaskGroup`과 구조적 동시성, 취소와 타임아웃, `Semaphore`·`Queue`·`Lock`, `to_thread`, 비동기 제너레이터와 컨텍스트 매니저를 다룹니다.

## 더 읽을거리

- [Python — asyncio](https://docs.python.org/3/library/asyncio.html)
- [Python — Coroutines and Tasks](https://docs.python.org/3/library/asyncio-task.html)
- [Python — asyncio.to_thread](https://docs.python.org/3/library/asyncio-task.html#asyncio.to_thread)
