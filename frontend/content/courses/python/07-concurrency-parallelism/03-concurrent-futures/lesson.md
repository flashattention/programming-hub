---
title: "concurrent.futures: Future로 작업을 제출하고 결과를 수집하는 법"
summary: "ThreadPoolExecutor·ProcessPoolExecutor·InterpreterPoolExecutor를 하나의 인터페이스로 다루는 법, Future의 상태와 result·exception, map과 as_completed의 차이, 예외 전파와 취소·타임아웃, 워커 수와 백프레셔 설계를 배웁니다."
duration: 55
level: 중급
tags: [python, concurrent-futures, threadpool, processpool, future, executor, as-completed]
requiresKey: false
objectives:
  - Executor와 Future의 역할을 설명하고 작업을 제출할 수 있다
  - map과 as_completed를 결과 순서에 따라 선택할 수 있다
  - 작업 성격에 맞는 Executor를 선택할 수 있다
  - Future의 예외·취소·타임아웃을 처리할 수 있다
  - 워커 수와 제출량을 제한해 안정적인 배치를 설계할 수 있다
---

## 왜 필요한가요?

스레드를 직접 만들면 금방 반복 코드가 늘어납니다. 스레드 목록을 만들고, 시작하고, join하고, 각 스레드의 결과를 담을 곳을 따로 만들고, 예외를 수집해야 합니다. 작업마다 스레드를 새로 만들면 생성 비용도 큽니다.

`concurrent.futures`는 이 반복을 **작업 제출과 결과 수집**이라는 두 동작으로 정리합니다. 실행 방식(스레드·프로세스·서브인터프리터)을 바꿔도 코드는 거의 같습니다. 결과는 `Future`라는 객체로 받고, 완료 여부·예외·취소를 일관된 방식으로 다룹니다.

이 강의는 Executor를 **도구 선택의 관점**에서 정리합니다. 같은 코드에서 실행기만 바꿔 성능 특성을 비교하고, `map`과 `as_completed`를 상황에 맞게 고르고, 실패한 작업을 어떻게 표현할지 설계합니다.

## 핵심 개념 1: Executor와 Future

Executor는 워커 풀을 관리하고, `submit()`은 작업을 큐에 넣은 뒤 `Future`를 즉시 반환합니다. 작업이 끝나기를 기다리지 않습니다.

```python
from concurrent.futures import ThreadPoolExecutor

def charge(order_id: int) -> str:
    return f"charged:{order_id}"

with ThreadPoolExecutor(max_workers=3) as pool:
    future = pool.submit(charge, 101)
    print("완료 여부:", future.done())
    print("결과:", future.result())      # 끝날 때까지 기다립니다.
```

- `future.result()`는 작업이 끝날 때까지 블로킹하고, 예외가 있었다면 그 예외를 다시 던집니다.
- `future.done()`은 완료·실패·취소 중 하나면 True입니다.
- `future.exception()`은 예외 객체를 반환하고, 없으면 None입니다.
- `future.cancelled()`는 취소 여부를 알려 줍니다.
- `with` 블록을 빠져나가면 `shutdown(wait=True)`가 호출되어 제출된 작업이 끝날 때까지 기다립니다.

Future는 **결과를 담는 상자**이자 **상태를 확인하는 핸들**입니다. 스레드 객체와 달리 반환값과 예외를 안전하게 전달합니다.

## 핵심 개념 2: map, as_completed, wait

결과를 어떤 순서로 받을지가 중요합니다.

| API | 순서 | 적합한 상황 |
|---|---|---|
| `executor.map` | 입력 순서 유지 | 결과를 순서대로 소비, 스트리밍 처리 |
| `as_completed` | 완료 순서 | 먼저 끝난 것부터 처리, 진행 표시 |
| `wait` | 완료/미완료 집합 | 여러 Future를 한 번에 대기, 타임아웃 |

```python
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

def fetch(order_id: int) -> str:
    time.sleep(0.01 * (order_id % 3))
    return f"order-{order_id}"

orders = [3, 1, 2]

with ThreadPoolExecutor(max_workers=3) as pool:
    ordered = list(pool.map(fetch, orders))
    print("map:", ordered)                    # 입력 순서 [3, 1, 2]

    futures = {pool.submit(fetch, o): o for o in orders}
    completed = [f.result() for f in as_completed(futures)]
    print("as_completed:", completed)         # 완료 순서에 따라 달라짐
```

`map`은 내부적으로 Future를 만들지만 하나씩 순서대로 결과를 꺼냅니다. 첫 작업이 오래 걸리면 뒤 작업이 끝났어도 기다립니다. `as_completed`는 끝난 것부터 처리하므로 진행률 표시나 "먼저 성공한 결과 사용"에 적합합니다.

> [!TIP]
> `map`에 `timeout`을 주면 전체 반복에 대한 시간 제한이 아니라 **다음 결과를 기다리는 시간**의 제한으로 동작합니다. 전체 제한이 필요하면 `wait(futures, timeout=...)`을 씁니다.

## 핵심 개념 3: 세 가지 Executor

`concurrent.futures`의 인터페이스는 같지만 내부 실행 모델이 다릅니다.

| Executor | 실행 단위 | 메모리 | 적합 |
|---|---|---|---|
| `ThreadPoolExecutor` | 스레드 | 공유 | I/O 대기, 블로킹 라이브러리 |
| `ProcessPoolExecutor` | 프로세스 | 격리 | 순수 파이썬 CPU 연산 |
| `InterpreterPoolExecutor` | 서브인터프리터 | 격리(제한적 공유) | 가벼운 격리, 3.14+ |

`ProcessPoolExecutor`는 함수와 인자를 **피클**로 직렬화해 자식 프로세스로 보냅니다. 그래서 람다·지역 함수·열 수 없는 객체는 보낼 수 없습니다. 함수는 모듈 최상위에 정의하고, 엔트리 파일은 `if __name__ == "__main__":`으로 보호해야 합니다.

```python
from concurrent.futures import ProcessPoolExecutor

def sum_squares(n: int) -> int:
    return sum(i * i for i in range(n))

if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=2) as pool:
        print(list(pool.map(sum_squares, [10_000, 20_000])))
```

`InterpreterPoolExecutor`는 3.14에서 추가되었습니다. 프로세스보다 시작이 가볍지만, 서브인터프리터 사이의 객체 공유에는 제약이 있습니다. 뒤 강의에서 자세히 다룹니다.

> [!NOTE]
> 실행기를 바꿔도 코드가 같다고 해서 성능이 같지는 않습니다. CPU 작업에 ThreadPoolExecutor를 쓰면 GIL 때문에 병렬화되지 않고, I/O 작업에 ProcessPoolExecutor를 쓰면 직렬화 비용만 늘어납니다.

## 핵심 개념 4: 예외, 취소, 타임아웃

Future는 예외를 **보관했다가 결과를 꺼낼 때 다시 던집니다**. 따라서 실패를 조용히 삼키지 않습니다.

```python
from concurrent.futures import ThreadPoolExecutor

def parse(raw: str) -> int:
    return int(raw)

with ThreadPoolExecutor(max_workers=2) as pool:
    good = pool.submit(parse, "42")
    bad = pool.submit(parse, "사십이")

    print(good.result())
    try:
        bad.result()
    except ValueError as exc:
        print("실패:", exc)
```

`map`의 반복자는 예외를 만나는 순간 멈춥니다. 일부 실패를 허용하려면 `as_completed`로 하나씩 처리하며 예외를 기록하거나, 작업 함수 안에서 예외를 결과 객체로 바꿉니다.

### 취소

`future.cancel()`은 **아직 시작하지 않은 작업**만 취소할 수 있습니다. 이미 실행 중이면 False를 반환합니다.

```python
import threading
from concurrent.futures import ThreadPoolExecutor

gate = threading.Event()

def task(x: int) -> int:
    gate.wait(2)
    return x

with ThreadPoolExecutor(max_workers=1) as pool:
    running = pool.submit(task, 1)
    queued = pool.submit(task, 2)
    while not running.running():
        pass
    print("대기 작업 취소:", queued.cancel())   # True
    gate.set()
    print("실행 결과:", running.result())
```

취소는 협조적입니다. 실행 중인 작업은 스스로 중단 지점을 확인해야 합니다. 외부 요청을 보내는 작업이라면 HTTP 클라이언트의 타임아웃을 함께 설정합니다.

### 타임아웃

`future.result(timeout=1)`은 1초 안에 끝나지 않으면 `TimeoutError`를 던집니다. 작업 자체를 중단시키지는 않습니다. 스레드는 계속 실행되므로, 타임아웃 후 정리 전략이 필요합니다.

## 핵심 개념 5: 워커 수와 백프레셔

`max_workers`는 동시에 실행할 작업 수입니다. 기본값은 I/O에 맞춰져 있지만, 항상 명시하는 편이 좋습니다.

- I/O 바운드: 상대 시스템의 한도(연결 풀, 레이트 리밋)에 맞춥니다.
- CPU 바운드: 보통 `os.cpu_count()` 이하로 시작합니다.
- 메모리: 작업 하나가 큰 데이터를 들고 있으면 워커 수 × 데이터 크기를 계산합니다.

제출량도 제한합니다. 100만 건을 한 번에 `submit`하면 Future 객체와 입력 데이터가 메모리에 쌓입니다.

```python
from concurrent.futures import ThreadPoolExecutor

def submit_in_batches(pool, fn, items, batch_size=100):
    results = []
    for start in range(0, len(items), batch_size):
        batch = items[start:start + batch_size]
        results.extend(pool.map(fn, batch))
    return results
```

배치 단위로 제출하면 백프레셔가 생기고, 중간에 실패했을 때 재시작 지점도 명확해집니다.

> [!WARNING]
> `max_workers`를 크게 잡는다고 처리량이 계속 늘지 않습니다. 컨텍스트 스위칭, 연결 경합, 상대 서버의 스로틀링이 한계를 만듭니다. 부하 테스트로 최적점을 찾습니다.

## 핵심 개념 6: 종료와 자원 정리

Executor는 사용 후 반드시 종료합니다. `with` 문이 가장 안전합니다.

```python
from concurrent.futures import ThreadPoolExecutor

pool = ThreadPoolExecutor(max_workers=2)
try:
    futures = [pool.submit(pow, 2, n) for n in range(5)]
    print([f.result() for f in futures])
finally:
    pool.shutdown(wait=True)
```

- `shutdown(wait=True)`는 진행 중인 작업이 끝날 때까지 기다립니다.
- `shutdown(cancel_futures=True)`는 아직 시작하지 않은 작업을 취소합니다.
- 프로그램 종료 시 Executor의 워커는 데몬이 아니므로, 정리하지 않으면 종료가 지연될 수 있습니다.
- `ProcessPoolExecutor`는 자식 프로세스를 정리하므로 `with`를 특히 권장합니다.

## 핵심 개념 7: 작업을 어떻게 쪼갤까

Executor를 잘 골라도 작업 단위가 나쁘면 성능이 나오지 않습니다. 작업 하나가 너무 작으면 제출·직렬화·스케줄링 오버헤드가 계산 시간을 덮습니다. 너무 크면 부하 분산이 나빠지고, 워커 하나가 오래 놀거나 늦게 끝납니다.

```text
작은 작업 10,000개 (각 1ms)
  제출·Future 생성·직렬화 비용 > 실제 계산

큰 작업 4개 (각 30초)
  워커 8개 중 4개만 일하고, 마지막 작업이 전체 시간을 결정
```

기준은 **작업 하나가 최소 수십 밀리초**가 되도록 묶는 것입니다. 입력을 청크로 나누고, 청크 하나를 작업 하나로 제출합니다.

```python
from concurrent.futures import ThreadPoolExecutor

def score_chunk(chunk: list[str]) -> int:
    return sum(len(text) for text in chunk)

def chunked(items: list[str], size: int) -> list[list[str]]:
    return [items[i:i + size] for i in range(0, len(items), size)]

texts = [f"order-{i}" for i in range(1_000)]
with ThreadPoolExecutor(max_workers=4) as pool:
    totals = list(pool.map(score_chunk, chunked(texts, 100)))
print(sum(totals))
```

- I/O 작업은 청크 크기를 작게 유지합니다. 한 청크가 오래 걸리면 지연이 커집니다.
- CPU 작업은 청크를 크게 잡아 프로세스 간 왕복을 줄입니다. `ProcessPoolExecutor.map`의 `chunksize` 인자를 쓰면 자동으로 묶입니다.
- 청크 크기를 바꿔 가며 처리량을 측정합니다. 최적값은 작업 시간 분포에 따라 달라집니다.
- 청크 단위로 실패를 기록하면 재시도 범위도 명확해집니다. 전체 배치를 다시 돌리지 않아도 됩니다.

### Future의 상태 전이

Future는 다음 상태를 가집니다.

```mermaid
stateDiagram-v2
    [*] --> PENDING: submit
    PENDING --> RUNNING: 워커가 가져감
    PENDING --> CANCELLED: cancel 성공
    RUNNING --> FINISHED: 반환값 저장
    RUNNING --> FINISHED: 예외 저장
    FINISHED --> [*]
    CANCELLED --> [*]
```

`done()`은 `FINISHED`와 `CANCELLED` 모두에서 True입니다. 그래서 "끝났다"와 "성공했다"를 구분하려면 `cancelled()`와 `exception()`을 함께 봅니다. 실행 중인 Future의 `cancel()`은 실패하고 False를 반환합니다.

## 실무에서는

**결과의 순서를 먼저 정합니다.** API 응답 순서를 유지해야 하면 `map`, 완료된 것부터 저장하면 `as_completed`입니다. 순서를 잃으면 재현과 디버깅이 어려워집니다.

**작업 단위를 작게 만듭니다.** 작업 하나가 10분이면 취소·재시도·진행률이 모두 어려워집니다. 1~2분 단위로 쪼개고, 각 작업을 멱등하게 만듭니다.

**부분 실패를 표현합니다.** `Outcome(index, value, error)` 같은 결과 객체를 만들면 성공·실패를 한 목록에서 다룰 수 있습니다. 전체를 중단할지, 실패만 재시도할지 정책을 코드로 남깁니다.

**진행률을 관측합니다.** 제출 수, 완료 수, 실패 수, 큐 대기 시간을 로그·메트릭으로 남깁니다. `as_completed`는 진행률 계산과 잘 맞습니다.

**흔한 실수**를 정리합니다.

- `future.result()`를 호출하지 않아 예외를 놓칩니다.
- `map` 결과를 소비하지 않아 작업이 실행되지 않는다고 오해합니다(제출은 이미 됐습니다).
- CPU 작업에 스레드 풀을 씁니다.
- 프로세스 풀에 람다나 지역 함수를 넘깁니다.
- 무제한으로 `submit`해 메모리가 폭증합니다.
- 취소가 실행 중인 작업도 멈춘다고 믿습니다.
- Executor를 종료하지 않아 프로세스가 남습니다.

▶ 오른쪽 IDE의 examples/01_map_vs_as_completed.py 를 실행해 보세요. `map`은 입력 순서를, `as_completed`는 완료 순서를 보여 줍니다.

## 정리

- Executor는 워커 풀을 관리하고 `submit`은 `Future`를 즉시 반환합니다.
- `Future.result()`는 결과를 기다리며 예외를 다시 던집니다. 예외를 반드시 소비해야 합니다.
- `map`은 입력 순서, `as_completed`는 완료 순서, `wait`는 집합 단위 대기에 씁니다.
- ThreadPool은 I/O, ProcessPool은 CPU, InterpreterPool은 가벼운 격리에 맞습니다.
- 취소는 시작 전 작업에만 유효하고, 타임아웃은 작업을 중단하지 않습니다.
- 워커 수와 제출량을 제한하고 `with`로 반드시 정리합니다.

## 다음 강의 예고

다음 강의 [multiprocessing](/courses/python/07-concurrency-parallelism/04-multiprocessing)에서는 프로세스 모델과 시작 방식(`spawn`·`forkserver`), `Process`·`Pool`·`Queue`·`Pipe`, `shared_memory`로 큰 데이터를 복사 없이 공유하는 법, 피클 비용과 import-safe 코드를 다룹니다.

## 더 읽을거리

- [Python — concurrent.futures](https://docs.python.org/3/library/concurrent.futures.html)
- [Python — Executor.map](https://docs.python.org/3/library/concurrent.futures.html#concurrent.futures.Executor.map)
- [Python — ProcessPoolExecutor](https://docs.python.org/3/library/concurrent.futures.html#processpoolexecutor)
