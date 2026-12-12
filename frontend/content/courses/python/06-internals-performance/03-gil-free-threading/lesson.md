---
title: "GIL과 free-threading: 스레드가 막히는 곳과 뚫리는 곳"
summary: "CPython의 GIL이 무엇을 보호하고 무엇을 막는지, I/O·C 확장·numpy에서 GIL이 어떻게 해제되는지, 3.13 실험적 free-threading과 3.14t 빌드의 현황, 데이터 레이스·락·큐·ThreadPoolExecutor로 스레드 안전성을 설계하는 법을 배웁니다."
duration: 60
level: 고급
tags: [python, gil, free-threading, threading, race-condition, lock, pep703, python314]
requiresKey: false
objectives:
  - GIL이 존재하는 이유와 보호하는 대상을 설명할 수 있다
  - GIL이 막는 작업과 막지 않는 작업을 구분할 수 있다
  - free-threading 빌드의 현황과 도입 시 고려사항을 설명할 수 있다
  - 데이터 레이스와 임계 구역을 식별하고 락으로 보호할 수 있다
  - ThreadPoolExecutor·큐로 스레드 안전한 작업 분배를 설계할 수 있다
---

## 왜 필요한가요?

"파이썬은 GIL 때문에 멀티코어를 못 쓴다"는 말을 자주 듣습니다. 절반은 맞고 절반은 틀립니다. GIL은 한 번에 하나의 스레드만 파이썬 바이트코드를 실행하게 하지만, I/O 대기·C 확장·numpy 연산에서는 해제됩니다. 그래서 네트워크 수집·이미지 처리·수치 연산은 스레드로도 이득을 봅니다. 반대로 순수 파이썬 CPU 연산은 스레드로 병렬화되지 않습니다.

최근에는 상황이 바뀌고 있습니다. 3.13의 실험적 free-threading 빌드와 3.14의 공식 지원은 GIL 없는 파이썬을 현실로 만들고 있습니다. 다만 기존 C 확장·스레드 안전성·성능 특성이 달라져, 무작정 켜면 안 됩니다.

이 강의는 GIL을 **정확히 이해하고**, 스레드 안전한 코드를 설계하며, free-threading을 언제 검토할지 판단하는 데 초점을 둡니다.

## 핵심 개념 1: GIL이란

GIL(Global Interpreter Lock)은 CPython 인터프리터의 **전역 락**입니다. 한 프로세스에서 한 번에 하나의 스레드만 파이썬 바이트코드를 실행하도록 합니다.

```python
import sys
import threading

print("threads:", threading.active_count())
print("switch interval:", sys.getswitchinterval())
```

- GIL은 바이트코드 실행을 직렬화합니다.
- 스레드는 일정 간격(`sys.setswitchinterval`)으로 GIL을 양보합니다.
- I/O·`time.sleep`·C 함수 호출에서 GIL이 해제될 수 있습니다.
- GIL은 **파이썬 객체의 참조 카운트와 인터프리터 상태**를 보호합니다.

### 왜 GIL이 있나

- 참조 카운트 증감을 원자적으로 만들기 위해.
- C 확장이 별도 락 없이 파이썬 객체를 다룰 수 있게 하기 위해.
- 단일 스레드 성능과 구현 단순성.

GIL은 언어 명세가 아니라 **CPython 구현의 선택**입니다. Jython·IronPython은 GIL이 없고, PyPy는 다른 전략을 씁니다.

## 핵심 개념 2: GIL이 막는 것과 막지 않는 것

### 막는 것

- 순수 파이썬 CPU 연산(루프·재귀·문자열 처리).
- 여러 스레드로 계산을 나눠도 동시에 실행되지 않습니다.

```python
import threading
import time

def cpu_work(n: int) -> int:
    total = 0
    for i in range(n):
        total += i * i
    return total

def run_threads(n: int) -> None:
    threads = [threading.Thread(target=cpu_work, args=(n,)) for _ in range(4)]
    start = time.perf_counter()
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    print(f"threads: {time.perf_counter() - start:.2f}s")

run_threads(2_000_000)
```

스레드 4개를 써도 순수 파이썬 CPU 작업은 거의 빨라지지 않습니다.

### 막지 않는 것

- 파일·네트워크 I/O 대기.
- `time.sleep`.
- GIL을 해제하는 C 확장(numpy, pandas 내부 연산, 압축, 암호화).
- `concurrent.futures.ThreadPoolExecutor`로 I/O 작업을 겹칠 때.

```python
import time
from concurrent.futures import ThreadPoolExecutor

def io_task(seconds: float) -> float:
    time.sleep(seconds)
    return seconds

start = time.perf_counter()
with ThreadPoolExecutor(max_workers=4) as pool:
    list(pool.map(io_task, [0.2] * 4))
print(f"io: {time.perf_counter() - start:.2f}s")
```

대기 시간은 겹칠 수 있으므로 4개 작업이 약 0.2초에 끝납니다.

> [!WARNING]
> "스레드 = 병렬"이 아닙니다. I/O 대기에는 스레드·asyncio가, CPU 연산에는 멀티프로세싱·네이티브 확장·free-threading이 적합합니다.

## 핵심 개념 3: CPU 병렬화 선택지

| 방식 | 적합 | 비용 |
|---|---|---|
| threading | I/O 대기 | GIL로 CPU 병렬 불가 |
| asyncio | 대량 I/O | 블로킹 호출 주의 |
| multiprocessing | CPU 병렬 | 프로세스·직렬화 비용 |
| concurrent.futures | 균일 작업 분배 | 워커 수·백프레셔 |
| numpy·네이티브 | 벡터화 연산 | 라이브러리 의존 |
| free-threading | 공유 메모리 병렬 | 호환성·안전성 |

- CPU 병렬에는 프로세스 풀이 기본입니다.
- 데이터가 크면 직렬화(pickle) 비용을 고려합니다.
- 공유 메모리(`multiprocessing.shared_memory`)·메모리 맵을 쓸 수 있습니다.
- numpy 연산은 내부에서 GIL을 풀어 여러 코어를 활용합니다.

## 핵심 개념 4: free-threading 빌드

PEP 703은 GIL을 선택적으로 제거하는 설계를 정의합니다.

- 3.13: 실험적 free-threaded 빌드(`python3.13t`) 제공.
- 3.14: free-threaded 빌드가 공식 지원 단계로 진입(PEP 779 기준).
- 기본 빌드는 여전히 GIL을 사용합니다.
- `python3.14t` 실행 파일 또는 `PYTHON_GIL=0`·`-X gil=0`으로 동작을 제어합니다.
- `sys._is_gil_enabled()`로 현재 상태를 확인할 수 있습니다.

```python
import sys

if hasattr(sys, "_is_gil_enabled"):
    print("GIL enabled:", sys._is_gil_enabled())
else:
    print("이 빌드는 free-threading API가 없습니다")
```

### free-threading에서 달라지는 것

- 참조 카운트가 원자적·지연 방식으로 바뀝니다.
- 객체 접근에 더 많은 동기화 비용이 들어 단일 스레드 성능이 낮아질 수 있습니다.
- C 확장은 free-threading용으로 빌드·검증되어야 합니다.
- 데이터 레이스가 실제로 발생할 수 있습니다.
- `dict`·`list` 등 일부 연산의 원자성 가정이 달라집니다.

> [!NOTE]
> free-threading은 "기존 코드를 그대로 병렬화"하는 버튼이 아닙니다. 스레드 안전성 검토·C 확장 호환성·성능 측정이 필요합니다. 라이브러리 생태계 지원을 확인한 뒤 도입합니다.

## 핵심 개념 5: 데이터 레이스와 락

```python
import threading

counter = 0

def increment() -> None:
    global counter
    for _ in range(100_000):
        counter += 1

threads = [threading.Thread(target=increment) for _ in range(4)]
for t in threads:
    t.start()
for t in threads:
    t.join()
print(counter)   # 400000보다 작을 수 있음
```

`counter += 1`은 읽기·더하기·쓰기의 세 단계입니다. 스레드가 중간에 끼어들면 갱신이 유실됩니다. GIL이 있어도 이 연산 전체가 원자적이지는 않습니다.

```python
lock = threading.Lock()
counter = 0

def safe_increment() -> None:
    global counter
    for _ in range(100_000):
        with lock:
            counter += 1
```

- 임계 구역을 락으로 보호합니다.
- 락 범위를 최소화합니다.
- 락 순서를 정해 교착을 피합니다.
- `RLock`은 같은 스레드의 재진입을 허용합니다.
- `Semaphore`·`Condition`·`Event`·`Barrier`도 상황에 맞게 씁니다.

### 원자적으로 보이는 연산도 주의

- `list.append`는 CPython에서 원자적이지만, 복합 연산은 아닙니다.
- `dict.setdefault`·`Counter` 갱신은 여러 단계일 수 있습니다.
- free-threading에서는 원자성 가정이 더 위험합니다.
- 공유 상태를 줄이고, 메시지 패싱(`queue.Queue`)을 우선합니다.

```mermaid
flowchart LR
    A["스레드 1: read counter=0"] --> B["스레드 2: read counter=0"]
    B --> C["스레드 1: write 1"]
    C --> D["스레드 2: write 1"]
    D --> E["결과 1 (갱신 유실)"]
```

## 핵심 개념 6: 큐와 실행기

공유 상태 대신 **작업 큐**로 데이터를 넘깁니다.

```python
from queue import Queue
from threading import Thread

def worker(q: Queue, out: list) -> None:
    while True:
        item = q.get()
        if item is None:
            q.task_done()
            break
        out.append(item * 2)
        q.task_done()

q: Queue = Queue()
out: list[int] = []
threads = [Thread(target=worker, args=(q, out)) for _ in range(4)]
for t in threads:
    t.start()
for i in range(10):
    q.put(i)
for _ in threads:
    q.put(None)
q.join()
for t in threads:
    t.join()
print(sorted(out))
```

- `queue.Queue`는 스레드 안전합니다.
- `None` 센티널로 종료를 알립니다.
- `task_done`·`join`으로 완료를 기다립니다.
- 결과 수집 리스트는 여러 스레드가 append하므로, 순서가 중요하면 정렬하거나 인덱스를 씁니다.

### ThreadPoolExecutor

```python
from concurrent.futures import ThreadPoolExecutor, as_completed

def fetch(url: str) -> str:
    return f"ok:{url}"

with ThreadPoolExecutor(max_workers=8) as pool:
    futures = {pool.submit(fetch, f"/{i}"): i for i in range(20)}
    for future in as_completed(futures):
        print(future.result())
```

- 작업 제출·결과 수집·예외 전파를 단순화합니다.
- `max_workers`로 동시성을 제한합니다.
- `as_completed`는 완료 순서로 처리합니다.
- `map`은 입력 순서를 유지합니다.
- 컨텍스트 매니저 종료 시 워커를 정리합니다.

## 핵심 개념 7: 스레드 안전성 설계

- **공유 상태를 최소화합니다.** 가능하면 각 스레드가 독립 데이터를 처리합니다.
- **불변 데이터를 공유합니다.** 읽기 전용은 락이 필요 없습니다.
- **메시지 패싱을 우선합니다.** 큐로 소유권을 넘깁니다.
- **락은 짧게, 순서를 일정하게.** 교착·기아를 피합니다.
- **전역 상태를 피합니다.** 모듈 전역 캐시·설정은 초기화 후 읽기 전용으로.
- **스레드 이름·로그 컨텍스트를 남깁니다.** 디버깅에 필수입니다.
- **종료·취소를 설계합니다.** `Event`·센티널·타임아웃.

### 테스트

- 동시성 버그는 재현이 어렵습니다. 스트레스 테스트·반복 실행을 합니다.
- `threading.Barrier`로 스레드를 동시에 출발시킵니다.
- 결과의 합·개수·순서를 검증합니다.
- 타이밍 assert는 피합니다.
- free-threading 빌드에서도 테스트합니다.

### GIL과 C 확장

C 확장이 GIL을 해제하면 다른 스레드가 파이썬 코드를 실행할 수 있습니다.

- numpy의 대형 배열 연산은 내부 루프에서 GIL을 해제합니다.
- 압축(zlib)·암호화(hashlib)·이미지 처리 라이브러리도 마찬가지입니다.
- 콜백으로 파이썬 객체를 다시 다룰 때는 GIL을 재획득해야 합니다.
- free-threading 빌드에서는 C 확장이 별도 동기화를 해야 합니다.

따라서 "numpy를 쓰면 스레드로 병렬화된다"는 연산 종류에 따라 다릅니다. 작은 배열을 반복 호출하면 GIL 재획득·호출 오버헤드가 지배적일 수 있습니다.

### 서브인터프리터

PEP 684로 도입된 서브인터프리터는 한 프로세스 안에서 독립된 인터프리터 상태를 가집니다.

- 각 서브인터프리터는 별도 GIL을 가질 수 있습니다(버전·빌드에 따라).
- 전역 상태를 공유하지 않아 격리에 유리합니다.
- 프로세스보다 가볍지만, 객체 공유에는 제약이 있습니다.
- `concurrent.interpreters` 모듈(3.14+)이 표준화를 진행하고 있습니다.

서브인터프리터는 아직 생태계 지원이 제한적입니다. 라이브러리 호환성을 확인합니다.

### free-threading 마이그레이션

- 먼저 **의존성**을 확인합니다. C 확장이 free-threading용 휠을 제공하는지 봅니다.
- 단일 스레드 성능이 낮아질 수 있으므로 워크로드별로 측정합니다.
- 공유 상태를 줄이고, 락·큐·불변 데이터를 사용합니다.
- `sys._is_gil_enabled()`로 실행 환경을 확인합니다.
- CI에서 GIL 빌드와 free-threading 빌드를 모두 테스트합니다.
- 프로덕션 도입은 제한된 서비스·실험적 플래그로 시작합니다.

### asyncio와 스레드 선택

| 상황 | 선택 |
|---|---|
| 대량의 짧은 네트워크 I/O | asyncio |
| 블로킹 라이브러리만 존재 | 스레드 풀 |
| CPU 병렬 | 프로세스·네이티브 |
| 공유 메모리 병렬(실험) | free-threading |
| 간단한 백그라운드 작업 | ThreadPoolExecutor |

asyncio는 단일 스레드에서 많은 연결을 처리하지만, 블로킹 호출 하나가 전체 루프를 멈춥니다. 스레드는 블로킹 라이브러리를 격리하는 데 적합합니다. 두 모델을 섞을 때는 `asyncio.to_thread`로 경계를 명확히 합니다.

## 실무에서는

**I/O에는 스레드·asyncio, CPU에는 프로세스.** 작업 성격을 먼저 분류합니다. 네트워크·파일 대기는 스레드/async, 순수 계산은 프로세스·네이티브·free-threading입니다.

**공유 상태를 줄입니다.** 큐·불변 데이터·독립 작업으로 설계하면 락이 줄고 버그가 사라집니다.

**락 범위를 측정합니다.** 락을 오래 잡으면 동시성이 사라집니다. 임계 구역을 최소화합니다.

**free-threading은 실험적으로.** 라이브러리 호환성·성능·안전성을 검증한 뒤 제한된 워크로드에서 시작합니다.

**관측합니다.** 스레드 수·큐 길이·대기 시간·락 경합을 메트릭으로 남깁니다.

**흔한 실수**를 정리합니다.

- 순수 파이썬 CPU 작업을 스레드로 병렬화하려 합니다.
- `counter += 1`이 원자적이라고 믿습니다.
- 락을 너무 넓게 잡아 직렬화합니다.
- 락 순서가 달라 교착이 생깁니다.
- 전역 캐시를 여러 스레드가 동시에 갱신합니다.
- free-threading을 기존 코드에 그대로 적용합니다.
- 타이밍에 의존하는 테스트를 씁니다.

## 정리

- GIL은 CPython의 전역 락으로, 바이트코드 실행을 직렬화하고 참조 카운트를 보호합니다.
- I/O·C 확장·numpy에서는 GIL이 해제되어 스레드로 이득을 볼 수 있습니다.
- 순수 CPU 병렬에는 멀티프로세싱·네이티브·free-threading이 필요합니다.
- 3.13 실험적, 3.14 공식 지원 단계의 free-threading은 호환성·안전성·성능 검증이 필요합니다.
- 데이터 레이스는 락·큐·불변 데이터·메시지 패싱으로 줄이고, 동시성 테스트를 설계합니다. 스레드 모델은 작업 성격과 라이브러리 지원을 함께 보고 고릅니다.

## 다음 강의 예고

다음 강의 [성능 최적화](/courses/python/06-internals-performance/04-performance)에서는 측정 우선 원칙, 자료구조 선택, 내장 함수·벡터화, `lru_cache`, 문자열·루프 비용을 다룹니다.

## 더 읽을거리

- [Python — threading](https://docs.python.org/3/library/threading.html)
- [Python — concurrent.futures](https://docs.python.org/3/library/concurrent.futures.html)
- [PEP 703 — Making the GIL Optional](https://peps.python.org/pep-0703/)
- [PEP 779 — Criteria for accepting free-threading](https://peps.python.org/pep-0779/)
- [Python — free-threaded build](https://docs.python.org/3/howto/free-threading-python.html)
