---
title: "multiprocessing: 프로세스로 진짜 CPU 병렬을 얻는 법"
summary: "프로세스의 메모리 격리 모델과 start method(fork·spawn·forkserver), Process와 Queue·Pipe, Pool의 map·imap·chunksize, shared_memory로 큰 배열을 복사 없이 공유하는 법, 피클 비용과 import-safe 코드, 자식 프로세스 정리까지 다룹니다."
duration: 60
level: 중급
tags: [python, multiprocessing, process, pool, shared-memory, pickle, cpu-bound]
requiresKey: false
objectives:
  - 프로세스와 스레드의 메모리 모델 차이를 설명할 수 있다
  - start method를 이해하고 import-safe한 엔트리를 작성할 수 있다
  - Queue·Pipe로 프로세스 사이에서 데이터를 주고받을 수 있다
  - Pool과 chunksize로 CPU 작업을 효율적으로 분배할 수 있다
  - shared_memory로 큰 데이터의 복사 비용을 줄일 수 있다
---

## 왜 필요한가요?

순수 파이썬 CPU 연산은 GIL 때문에 스레드로 병렬화되지 않습니다. 이미지 변환, 대량 텍스트 파싱, 정산 집계처럼 CPU를 오래 쓰는 작업은 **프로세스**를 나눠야 여러 코어를 사용할 수 있습니다. 각 프로세스는 독립된 인터프리터와 메모리를 가지므로 GIL도 따로 가집니다.

대가는 분명합니다. 프로세스를 만들고 없애는 비용이 스레드보다 크고, 데이터를 주고받으려면 직렬화(pickle)가 필요합니다. 자식 프로세스의 예외는 부모로 자동 전파되지 않고, 전역 상태도 공유되지 않습니다. 이 비용을 이해하지 못하면 "프로세스 풀을 썼는데 더 느려졌다"는 결과를 만납니다.

이 강의는 프로세스 모델을 **비용과 제약의 관점**에서 정리합니다. 언제 프로세스가 이득인지, 데이터를 어떻게 넘겨야 하는지, 시작 방식이 코드 구조에 어떤 제약을 주는지 다룹니다.

## 핵심 개념 1: 프로세스는 메모리를 공유하지 않습니다

스레드는 같은 주소 공간을 공유합니다. 그래서 리스트 하나를 여러 스레드가 수정할 수 있지만 락이 필요합니다. 프로세스는 각자 별도 주소 공간을 가집니다. 부모에서 만든 리스트를 자식이 수정해도 부모에는 반영되지 않습니다.

```python
import multiprocessing as mp

values = [1, 2, 3]

def append_item() -> None:
    values.append(4)          # 자식 프로세스의 복사본만 바뀝니다.

if __name__ == "__main__":
    p = mp.Process(target=append_item)
    p.start()
    p.join()
    print(values)             # [1, 2, 3]
```

이 격리는 장점이기도 합니다. 자식이 전역 상태를 오염시키지 않고, 크래시가 부모 전체를 죽이지 않습니다. 대신 결과를 돌려받으려면 **명시적인 통신**이 필요합니다.

| 항목 | 스레드 | 프로세스 |
|---|---|---|
| 메모리 | 공유 | 격리 |
| 생성 비용 | 작음 | 큼 |
| 데이터 전달 | 참조 | 직렬화 |
| GIL | 공유 | 각자 보유 |
| 크래시 영향 | 전체 | 자식만 |

## 핵심 개념 2: start method와 import-safe 코드

프로세스를 시작하는 방식은 운영체제와 설정에 따라 다릅니다.

| start method | 동작 | 특징 |
|---|---|---|
| `fork` | 부모 메모리를 복사 | 빠르지만 스레드·락 상태가 위험 |
| `spawn` | 새 인터프리터 시작 | 안전, 느림, import 필요 |
| `forkserver` | 서버 프로세스가 fork | spawn보다 빠르고 안전 |

Python 3.14의 리눅스 기본값은 `forkserver`입니다. macOS·Windows는 `spawn`이 기본입니다. 현재 값을 확인하고 명시할 수 있습니다.

```python
import multiprocessing as mp

if __name__ == "__main__":
    print("기본 시작 방식:", mp.get_start_method())
    ctx = mp.get_context("spawn")
    print("선택한 방식:", ctx.get_start_method())
```

`spawn`과 `forkserver`는 자식이 **엔트리 모듈을 다시 import**합니다. 그래서 최상위 코드가 실행되면 무한 재귀가 나거나 테스트가 두 번 실행됩니다. 반드시 `if __name__ == "__main__":` 가드 안에서 프로세스를 시작합니다.

```mermaid
flowchart TD
    P["부모: if __name__ == '__main__'"] --> S["자식 프로세스 시작"]
    S --> I["엔트리 모듈 import<br/>(__mp_main__)"]
    I --> G{"main 가드 안인가?"}
    G -->|"예"| W["작업 함수 실행"]
    G -->|"아니오"| R["풀 생성 코드 재실행<br/>무한 재귀 위험"]
    W --> Q["결과를 Queue/Pipe로 전달"]
    Q --> J["부모: join 과 exitcode 확인"]
```

```python
import multiprocessing as mp

def work(x: int) -> int:
    return x * 2

if __name__ == "__main__":        # 이 가드가 없으면 자식이 다시 실행합니다.
    with mp.get_context("spawn").Pool(2) as pool:
        print(pool.map(work, range(5)))
```

> [!WARNING]
> `fork`는 부모의 락·스레드 상태를 그대로 복사합니다. 부모가 다른 스레드를 실행 중이거나 락을 잡고 있었다면 자식에서 교착이 생길 수 있습니다. 3.14에서 리눅스 기본값이 `forkserver`로 바뀐 이유도 이런 위험 때문입니다.

## 핵심 개념 3: Process와 Queue·Pipe

가장 기본은 `Process`에 대상 함수와 인자를 넘기는 것입니다. 결과는 `Queue`로 받습니다.

```python
import multiprocessing as mp

def sum_range(start: int, end: int, out: mp.Queue) -> None:
    out.put(sum(range(start, end)))

if __name__ == "__main__":
    ctx = mp.get_context("spawn")
    out = ctx.Queue()
    parts = [(0, 1000), (1000, 2000)]
    procs = [ctx.Process(target=sum_range, args=(a, b, out)) for a, b in parts]
    for p in procs:
        p.start()
    results = [out.get(timeout=10) for _ in procs]
    for p in procs:
        p.join()
    print(results)                # 순서는 도착 순서에 따라 달라집니다.
```

- `Queue`는 프로세스 사이에서 안전하게 객체를 주고받습니다. 내부적으로 피클을 사용합니다.
- `out.get(timeout=...)`을 습관화합니다. 자식이 죽으면 영원히 기다릴 수 있습니다.
- `Queue`의 순서는 **put 순서**이지 프로세스 시작 순서가 아닙니다. 인덱스를 함께 넣어 정렬합니다.
- `Pipe`는 두 프로세스 사이의 단방향/양방향 채널입니다. 큐보다 가볍지만 다자간 통신에는 부적합합니다.

```python
import multiprocessing as mp

def worker(conn: mp.connection.Connection) -> None:
    conn.send({"status": "ok", "value": 42})
    conn.close()

if __name__ == "__main__":
    ctx = mp.get_context("spawn")
    parent, child = ctx.Pipe()
    p = ctx.Process(target=worker, args=(child,))
    p.start()
    print(parent.recv())
    p.join()
```

`Pipe`는 `recv()`가 블로킹입니다. 상대가 보내지 않으면 멈추므로, 타임아웃이 필요하면 `poll(timeout)`을 함께 씁니다.

## 핵심 개념 4: Pool과 chunksize

`Pool`은 워커 프로세스를 재사용하며 작업을 분배합니다. `concurrent.futures.ProcessPoolExecutor`와 비슷하지만 `imap`·`imap_unordered` 같은 스트리밍 API가 있습니다.

```python
import multiprocessing as mp

def score(text: str) -> int:
    return sum(ord(ch) for ch in text)

if __name__ == "__main__":
    texts = ["alpha", "beta", "gamma", "delta", "epsilon"]
    with mp.get_context("spawn").Pool(2) as pool:
        ordered = pool.map(score, texts, chunksize=2)
        unordered = list(pool.imap_unordered(score, texts, chunksize=2))
    print("map:", ordered)
    print("unordered:", sorted(unordered))
```

- `map`은 결과를 입력 순서로 반환합니다.
- `imap`은 입력 순서를 유지하며 결과를 하나씩 돌려줍니다.
- `imap_unordered`는 완료 순서로 돌려줍니다. 순서가 중요하지 않을 때 가장 빠릅니다.
- `chunksize`는 작업을 몇 개씩 묶어 보낼지 정합니다. 작업이 아주 작으면 IPC 오버헤드가 지배적이므로 청크를 키웁니다.
- `Pool`은 컨텍스트 매니저로 닫아야 워커가 정리됩니다.

> [!TIP]
> 작업 하나가 수 밀리초라면 `chunksize`를 10~100으로 키우는 것만으로도 처리량이 크게 달라집니다. 반대로 작업 하나가 수 초라면 청크가 크면 부하 분산이 나빠집니다. 작업 시간과 개수를 함께 봅니다.

## 핵심 개념 5: shared_memory와 피클 비용

프로세스 사이에 100MB 배열을 넘기면 피클·복사·언피클 비용이 큽니다. `multiprocessing.shared_memory`는 같은 메모리 블록을 이름으로 공유해 복사를 줄입니다.

```python
import array
from multiprocessing import shared_memory

if __name__ == "__main__":
    values = array.array("i", [1, 2, 3, 4])
    shm = shared_memory.SharedMemory(create=True, size=values.itemsize * len(values))
    try:
        shm.buf[:] = values.tobytes()
        copied = array.array("i")
        copied.frombytes(bytes(shm.buf))
        print(list(copied))          # [1, 2, 3, 4]
    finally:
        shm.close()
        shm.unlink()                 # 이름을 가진 블록은 반드시 해제합니다.
```

- 공유 메모리는 **바이트 버퍼**입니다. `array`, `numpy.ndarray`, `struct`로 해석합니다.
- 생성한 쪽이 `unlink()`까지 책임집니다. 남으면 시스템에 이름이 남습니다.
- 여러 프로세스가 같은 블록을 수정하면 동기화가 필요합니다. `Lock`이나 `Barrier`를 함께 씁니다.
- 작은 객체에는 오히려 오버헤드입니다. 큰 배열·이미지·수치 데이터에 씁니다.

`multiprocessing.Value`·`Array`는 간단한 공유 변수에 쓸 수 있지만, 내부적으로 동기화 비용이 있습니다. 복잡한 구조는 공유하지 말고 메시지로 넘기는 편이 안전합니다.

### 피클 비용

- 함수와 인자는 피클 가능해야 합니다. 모듈 최상위 함수·클래스 인스턴스는 대부분 가능합니다.
- 람다, 지역 함수, 열린 파일, 소켓, DB 연결은 보낼 수 없습니다.
- 큰 리스트를 여러 작업에 반복 전달하면 작업마다 복사됩니다. 공유 메모리나 청크 단위 전달로 줄입니다.
- 반환값도 피클됩니다. 자식에서 큰 객체를 반환하면 다시 복사됩니다.

## 핵심 개념 6: 종료와 오류 처리

프로세스는 스레드보다 정리가 엄격합니다.

```python
import multiprocessing as mp
import time

def hang() -> None:
    time.sleep(60)

if __name__ == "__main__":
    ctx = mp.get_context("spawn")
    p = ctx.Process(target=hang)
    p.start()
    p.join(timeout=0.5)
    if p.is_alive():
        p.terminate()          # 강제 종료
        p.join(timeout=5)
    print("종료 코드:", p.exitcode)
```

- `join(timeout)` 후에도 살아 있으면 `terminate()`로 종료하고 다시 `join()`합니다.
- `terminate()`는 정리 코드를 실행하지 않습니다. 파일·DB 트랜잭션이 열려 있으면 손상될 수 있습니다. 가능하면 자식이 스스로 끝나도록 종료 신호를 보냅니다.
- 자식의 예외는 부모로 전파되지 않습니다. `Pool`·`Executor`는 예외를 부모로 다시 던지지만, `Process`는 직접 확인해야 합니다.
- `exitcode`가 0이 아니면 실패입니다. 음수는 시그널 종료를 뜻합니다.
- `ProcessPoolExecutor`에서 워커가 죽으면 `BrokenProcessPool`이 발생합니다. 재시도 정책을 정합니다.

> [!CAUTION]
> 자식 프로세스가 부모의 stdout을 물고 있으면 출력이 섞이거나 버퍼링됩니다. 로그는 파일이나 큐로 모으고, 부모에서 한 번에 출력하는 편이 안전합니다.

### Pool과 ProcessPoolExecutor 중 무엇을 쓸까

둘 다 프로세스 풀을 제공합니다. 새 코드라면 `concurrent.futures.ProcessPoolExecutor`가 인터페이스가 단순하고 Future·타임아웃·예외 전달이 일관됩니다. 반면 `multiprocessing.Pool`은 `imap`·`imap_unordered`·`apply_async` 같은 스트리밍 API와 `initializer`가 오래전부터 안정적으로 제공됩니다.

| 기준 | Pool | ProcessPoolExecutor |
|---|---|---|
| API | map·imap·apply_async | submit·map |
| 결과 스트리밍 | imap 계열 | as_completed |
| 예외 전달 | apply_async에서 확인 | Future.result() |
| 초기화 함수 | initializer | initializer |
| 다른 실행기와 교체 | 어려움 | 쉬움 |

이미 `Pool`을 쓰는 코드를 굳이 바꿀 필요는 없습니다. 다만 스레드 풀과 프로세스 풀을 설정으로 전환하거나, `Future` 기반으로 취소·타임아웃을 다루려면 Executor 쪽이 편합니다.

### 로깅과 디버깅

프로세스 환경에서는 로그가 섞이기 쉽습니다. 다음을 지킵니다.

- 자식 프로세스에서 `print` 대신 `logging`을 쓰고, 포맷에 `%(processName)s`와 `%(process)d`를 넣습니다.
- 여러 프로세스가 같은 파일에 직접 쓰지 않습니다. `QueueHandler`로 로그를 모아 부모에서 기록하거나, 프로세스별 파일로 나눕니다.
- 자식의 예외는 트레이스백을 문자열로 만들어 결과 큐에 담습니다. 부모 로그에 그대로 남깁니다.
- `faulthandler`를 켜 두면 세그멘테이션·교착 시 스택을 얻을 수 있습니다.
- 재현이 어려운 문제는 워커 수를 1로 줄여 순차 실행과 비교합니다.

## 실무에서는

**CPU 작업에만 프로세스를 씁니다.** I/O 작업은 스레드·asyncio가 더 가볍습니다. 프로세스 풀은 직렬화 비용이 크므로 작업당 계산량이 충분해야 합니다.

**작업 단위를 크게 만듭니다.** 프로세스 왕복 비용을 상쇄하려면 작업 하나가 최소 수십 밀리초는 되어야 합니다. 너무 작으면 청크로 묶습니다.

**데이터 전달량을 줄입니다.** 입력은 파일 경로·ID·인덱스만 넘기고, 자식이 직접 읽게 합니다. 큰 배열은 `shared_memory`를 씁니다.

**import-safe를 습관화합니다.** 패키지로 감싸고 엔트리에서만 실행합니다. 테스트에서도 `spawn`으로 한 번 돌려 봅니다.

**관측합니다.** 워커 수, 작업 시간 분포, 큐 대기, 실패·재시작 수를 남깁니다. 프로세스 풀은 실패가 조용히 묻히기 쉽습니다.

**흔한 실수**를 정리합니다.

- main 가드 없이 풀을 만들어 무한 재귀를 일으킵니다.
- 람다를 작업 함수로 넘깁니다.
- 부모의 큰 리스트를 작업마다 통째로 넘깁니다.
- `Queue.get()`에 타임아웃을 두지 않아 멈춥니다.
- `terminate()`만 호출하고 자원 정리를 기대합니다.
- 공유 메모리를 `unlink()`하지 않습니다.
- 로그를 여러 프로세스가 같은 파일에 동시에 씁니다.

▶ 오른쪽 IDE의 examples/01_process_queue.py 를 실행해 보세요. 두 자식 프로세스가 계산 결과를 큐로 돌려줍니다.

## 정리

- 프로세스는 메모리를 공유하지 않아 GIL을 우회한 CPU 병렬이 가능합니다.
- `spawn`·`forkserver`는 엔트리를 다시 import하므로 main 가드가 필수입니다.
- 3.14 리눅스 기본 start method는 `forkserver`입니다.
- `Queue`·`Pipe`는 피클 기반 통신이고, 순서·타임아웃·종료를 설계해야 합니다.
- `Pool`의 `map`·`imap`·`imap_unordered`와 `chunksize`로 작업을 분배합니다.
- 큰 데이터는 `shared_memory`로 복사를 줄이고, 생성자가 `unlink()`까지 책임집니다.
- 자식 예외·exitcode·종료를 직접 확인하고, 작업 단위를 충분히 크게 만듭니다.

## 다음 강의 예고

다음 강의 [asyncio 기초](/courses/python/07-concurrency-parallelism/05-asyncio-basics)에서는 코루틴과 이벤트 루프, `await`와 `Task`, `gather`로 대기를 겹치는 법, 블로킹 호출이 루프를 멈추는 함정을 다룹니다.

## 더 읽을거리

- [Python — multiprocessing](https://docs.python.org/3/library/multiprocessing.html)
- [Python — multiprocessing.shared_memory](https://docs.python.org/3/library/multiprocessing.shared_memory.html)
- [Python — context and start methods](https://docs.python.org/3/library/multiprocessing.html#contexts-and-start-methods)
