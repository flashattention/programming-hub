---
title: "threading: 스레드로 대기를 겹치고 공유 상태를 지키는 법"
summary: "Thread의 생명주기와 join, 데몬 스레드의 함정, 경쟁 조건이 생기는 이유와 Lock/RLock으로 임계 구역을 보호하는 법, Event·Condition·Semaphore·Barrier의 쓰임, queue.Queue로 만드는 생산자-소비자 구조와 안전한 종료 설계를 배웁니다."
duration: 60
level: 중급
tags: [python, threading, lock, race-condition, queue, producer-consumer, daemon]
requiresKey: false
objectives:
  - Thread를 생성하고 join으로 완료를 기다릴 수 있다
  - 경쟁 조건을 식별하고 Lock·RLock으로 임계 구역을 보호할 수 있다
  - Event·Condition·Semaphore·Barrier를 상황에 맞게 선택할 수 있다
  - queue.Queue로 생산자-소비자 파이프라인을 구현할 수 있다
  - 데몬 스레드와 종료 신호를 고려해 안전하게 정리할 수 있다
---

## 왜 필요한가요?

동시성 지도에서 봤듯이 I/O 대기가 큰 작업에는 스레드가 잘 맞습니다. 그런데 스레드를 처음 쓰면 두 가지 벽에 부딪힙니다. 첫째, 프로그램이 예상과 다른 결과를 냅니다. 둘째, 가끔 멈추거나 끝나지 않습니다. 둘 다 대부분 **공유 상태**와 **종료 설계** 문제입니다.

예를 들어 주문 처리 서비스가 재고를 차감한다고 합시다. 두 스레드가 동시에 "재고 1"을 읽고 각자 0으로 쓰면, 재고는 두 번 팔렸는데 0이 됩니다. `counter += 1` 한 줄도 읽기·더하기·쓰기로 나뉘므로 안전하지 않습니다. GIL이 있으니 괜찮다는 말은 틀립니다. GIL은 바이트코드 실행을 직렬화할 뿐, 여러 줄에 걸친 연산을 원자적으로 만들어 주지 않습니다.

이 강의는 스레드를 **안전하게** 쓰는 방법을 다룹니다. 스레드를 만드는 문법은 금방 배우지만, 락의 범위를 정하고, 큐로 소유권을 넘기고, 종료를 설계하는 일이 실제 난이도입니다.

## 핵심 개념 1: Thread의 생명주기

스레드는 `Thread(target=..., args=...)`로 만들고 `start()`로 실행합니다. 생성만으로는 실행되지 않습니다. `join()`은 해당 스레드가 끝날 때까지 기다립니다.

```python
import threading
import time

def send_email(order_id: int) -> None:
    time.sleep(0.02)
    print(f"메일 발송: {order_id}")

thread = threading.Thread(target=send_email, args=(101,), name="mail-101")
print("시작 전:", thread.is_alive())

thread.start()
print("시작 후:", thread.is_alive())

thread.join()
print("종료 후:", thread.is_alive())
print("스레드 이름:", thread.name)
```

- `start()`는 스레드를 만들고 실행을 예약합니다. `run()`을 직접 호출하면 새 스레드가 아니라 현재 스레드에서 실행됩니다.
- `join()`에 타임아웃을 줄 수 있습니다. `join(timeout=1)`은 1초까지만 기다리고 반환합니다. 반환 후에도 살아 있을 수 있으므로 `is_alive()`로 확인합니다.
- 스레드는 한 번만 시작할 수 있습니다. 같은 객체에 `start()`를 두 번 호출하면 `RuntimeError`입니다.
- `name`을 지정하면 로그와 프로파일러에서 구분하기 쉽습니다.

### 데몬 스레드

`daemon=True`인 스레드는 메인 스레드가 끝나면 함께 종료됩니다. 백그라운드 하트비트처럼 "끝나지 않아도 되는" 작업에 씁니다. 반대로 데이터 저장·로그 flush처럼 반드시 끝내야 하는 작업에는 쓰면 안 됩니다.

```python
import threading
import time

def heartbeat() -> None:
    while True:
        print("heartbeat")
        time.sleep(0.1)

t = threading.Thread(target=heartbeat, daemon=True)
t.start()
time.sleep(0.25)
print("메인 종료")
# 데몬 스레드는 여기서 강제로 끝납니다. finally 가 실행되지 않을 수 있습니다.
```

> [!WARNING]
> 데몬 스레드는 인터프리터 종료 시 정리 없이 멈출 수 있습니다. 파일 핸들·DB 트랜잭션·네트워크 연결을 데몬 스레드에 맡기면 데이터가 유실될 수 있습니다. `daemon=True`는 정말로 희생 가능한 작업에만 씁니다.

## 핵심 개념 2: 경쟁 조건과 Lock

경쟁 조건(race condition)은 **두 스레드의 실행 순서에 따라 결과가 달라지는** 상태입니다.

```python
import threading

counter = 0

def increment() -> None:
    global counter
    for _ in range(50_000):
        counter += 1

threads = [threading.Thread(target=increment) for _ in range(4)]
for t in threads:
    t.start()
for t in threads:
    t.join()

print(counter)   # 200000 이 아닐 수 있습니다
```

`counter += 1`은 다음과 같이 세 단계입니다.

1. `counter`를 읽는다.
2. 1을 더한다.
3. 결과를 `counter`에 쓴다.

스레드 A가 1단계를 마친 뒤 GIL을 양보하고 스레드 B가 같은 값을 읽으면, 두 스레드 모두 같은 값에 1을 더해 하나의 갱신이 사라집니다. 실행할 때마다 결과가 달라지는 것이 전형적인 경쟁 조건입니다.

```mermaid
sequenceDiagram
    participant A as 스레드 A
    participant B as 스레드 B
    participant C as counter
    A->>C: read 0
    B->>C: read 0
    A->>C: write 1
    B->>C: write 1
    Note over C: 갱신 1회 유실, 결과 1
```

해결은 **임계 구역(critical section)** 을 락으로 감싸는 것입니다.

```python
import threading

lock = threading.Lock()
counter = 0

def safe_increment() -> None:
    global counter
    for _ in range(50_000):
        with lock:
            counter += 1
```

- `with lock:`은 예외가 나도 반드시 락을 해제합니다. `acquire()`/`release()`를 직접 쓰면 `try/finally`가 필요합니다.
- 락은 **공유 자원 하나**를 보호합니다. 서로 다른 자원에는 별도 락을 씁니다.
- 임계 구역은 짧게 유지합니다. 락 안에서 네트워크 호출이나 긴 연산을 하면 동시성이 사라집니다.
- 락은 재진입할 수 없습니다. 같은 스레드가 같은 `Lock`을 다시 획득하면 교착 상태가 됩니다.

### RLock

`RLock`은 같은 스레드가 여러 번 획득할 수 있는 재진입 락입니다. 락을 잡은 메서드가 같은 락을 쓰는 다른 메서드를 호출할 때 필요합니다.

```python
import threading

class Inventory:
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._stock = 10

    def reserve(self, quantity: int) -> bool:
        with self._lock:
            if self._stock < quantity:
                return False
            self._stock -= quantity
            return True

    def describe(self) -> str:
        with self._lock:
            return f"재고 {self._stock}개"
```

`reserve`와 `describe`가 같은 락을 쓰고, 한 메서드가 다른 메서드를 호출하는 구조라면 `RLock`이 안전합니다. 다만 `RLock`은 "락을 중첩해도 된다"는 신호일 뿐, 설계가 좋다는 뜻은 아닙니다. 중첩이 많아지면 락 범위를 다시 점검합니다.

> [!TIP]
> 락을 추가하기 전에 **공유 상태를 없앨 수 있는지** 먼저 봅니다. 각 스레드가 자기 데이터를 계산하고 마지막에 합치는 구조가 락보다 단순하고 빠릅니다.

## 핵심 개념 3: Event·Condition·Semaphore·Barrier

락 외에도 상황별 동기화 도구가 있습니다.

| 도구 | 용도 | 전형적인 장면 |
|---|---|---|
| `Event` | 한 번의 신호를 기다림 | 설정 로드 완료, 종료 요청 |
| `Condition` | 조건이 참이 될 때까지 대기 | 재고가 생기면 소비 |
| `Semaphore` | 동시 실행 수 제한 | 외부 API 동시 호출 5개 |
| `Barrier` | 여러 스레드를 같은 지점에서 출발 | 테스트·부하 분산 시작 |

### Event

`Event.wait(timeout)`은 신호가 올 때까지 기다리고, `set()`은 기다리는 모든 스레드를 깨웁니다.

```python
import threading

ready = threading.Event()
config: dict[str, str] = {}

def load_config() -> None:
    config["db"] = "orders"
    ready.set()

def worker() -> None:
    ready.wait()
    print("설정 로드 후 작업 시작:", config["db"])

t = threading.Thread(target=worker)
t.start()
t2 = threading.Thread(target=load_config)
t2.start()
t.join()
t2.join()
```

`Event`는 한 번 set 되면 계속 true입니다. 다시 초기화하려면 `clear()`를 씁니다. 종료 신호에도 자주 씁니다. 워커 루프가 `stop_event.is_set()`을 확인하고 빠져나가는 패턴입니다.

### Condition

`Condition`은 락과 "조건 대기"를 결합합니다. `wait()`는 락을 놓고 기다리며, `notify()`/`notify_all()`이 호출되면 락을 다시 획득하고 진행합니다.

```python
import threading
from collections import deque

cond = threading.Condition()
items: deque[int] = deque()

def produce() -> None:
    with cond:
        items.append(1)
        cond.notify()

def consume() -> None:
    with cond:
        while not items:
            cond.wait()
        print("소비:", items.popleft())
```

`wait()`는 반드시 `while` 루프 안에서 호출합니다. 깨어났다고 조건이 참이라는 보장이 없기 때문입니다(허위 기상). `Condition`은 직접 큐를 구현할 때 유용하지만, 대부분은 `queue.Queue`가 더 단순합니다.

### Semaphore

`Semaphore(n)`은 동시에 n개까지만 진입을 허용합니다. 외부 API의 동시 호출 수를 제한할 때 유용합니다.

```python
import threading
import time

limit = threading.Semaphore(2)

def call_api(call_id: int) -> None:
    with limit:
        print("호출 시작:", call_id)
        time.sleep(0.05)
        print("호출 끝:", call_id)

threads = [threading.Thread(target=call_api, args=(i,)) for i in range(5)]
for t in threads:
    t.start()
for t in threads:
    t.join()
```

`Barrier(n)`은 n개 스레드가 모두 도착할 때까지 기다렸다가 동시에 출발시킵니다. 성능 테스트나 경쟁 조건 재현에 씁니다.

## 핵심 개념 4: queue.Queue로 생산자-소비자 만들기

공유 리스트와 락을 직접 조합하기보다 **큐로 데이터를 넘기는** 편이 안전합니다. `queue.Queue`는 내부적으로 락을 쓰며 스레드 안전합니다.

```python
import queue
import threading

q: queue.Queue[int | None] = queue.Queue(maxsize=10)
results: list[int] = []

def worker() -> None:
    while True:
        item = q.get()
        try:
            if item is None:
                return
            results.append(item * 2)
        finally:
            q.task_done()

threads = [threading.Thread(target=worker) for _ in range(3)]
for t in threads:
    t.start()

for i in range(6):
    q.put(i)
for _ in threads:
    q.put(None)          # 워커 수만큼 종료 신호를 보냅니다.

q.join()                 # put 된 항목이 모두 task_done 될 때까지 대기
for t in threads:
    t.join()
print(sorted(results))
```

```mermaid
flowchart LR
    P["생산자<br/>주문 이벤트"] --> Q["queue.Queue<br/>maxsize=10"]
    Q --> W1["워커 1"]
    Q --> W2["워커 2"]
    W1 --> R["결과 수집"]
    W2 --> R
```

- `maxsize`를 두면 생산자가 너무 앞서가지 못합니다. 이것이 **백프레셔(backpressure)** 입니다.
- `q.put(item, timeout=...)`·`q.get(timeout=...)`으로 영원히 멈추는 것을 피할 수 있습니다.
- 종료는 `None` 센티널로 알립니다. 워커 수만큼 넣어야 모두 빠져나옵니다.
- `q.join()`은 `task_done()` 호출과 짝을 이룹니다. `get()`만 하고 `task_done()`을 잊으면 영원히 기다립니다.
- 결과 리스트에 여러 스레드가 `append`하면 순서는 실행 순서에 따라 달라집니다. 순서가 중요하면 인덱스를 함께 저장하거나 정렬합니다.

> [!NOTE]
> `queue.Queue`의 `get()`은 기본적으로 무한 대기입니다. 서비스 종료 시 워커가 멈추지 않는 원인이 되므로, 종료 신호와 타임아웃을 함께 설계합니다.

## 핵심 개념 5: 예외와 안전한 종료

스레드 안에서 발생한 예외는 메인 스레드로 자동 전파되지 않습니다. `join()`은 예외를 다시 던지지 않습니다.

```python
import threading

def fail() -> None:
    raise ValueError("스레드 내부 오류")

t = threading.Thread(target=fail)
t.start()
t.join()
print("메인은 계속 진행합니다")
```

이 코드는 트레이스백을 출력하지만 메인은 정상 종료합니다. 운영에서는 이런 오류가 조용히 묻히기 쉽습니다. 대응 방법은 다음과 같습니다.

- `threading.excepthook`으로 처리되지 않은 스레드 예외를 로깅합니다.
- 워커 함수 전체를 `try/except`로 감싸고 결과 큐에 오류를 담습니다.
- `concurrent.futures`를 쓰면 `Future.result()`가 예외를 다시 던져 줍니다. 직접 스레드를 쓰는 것보다 안전합니다.
- 종료는 `Event`나 센티널로 알리고, `join(timeout)` 후에도 살아 있으면 로그를 남깁니다.

```python
import threading

def install_hook() -> None:
    def hook(args: threading.ExceptHookArgs) -> None:
        print(f"[스레드 오류] {args.thread.name}: {args.exc_value!r}")
    threading.excepthook = hook
```

스레드 이름을 지정하면 이런 로그가 훨씬 유용해집니다.

## 핵심 개념 6: 스레드 안전 설계 수칙

- **공유 상태를 최소화합니다.** 가능하면 각 스레드가 독립 입력을 받아 독립 출력을 만듭니다.
- **불변 데이터를 공유합니다.** 읽기 전용 설정·튜플은 락이 필요 없습니다.
- **소유권을 넘깁니다.** 큐에 넣는 순간 그 객체는 소비자 소유라고 규칙을 정합니다.
- **락 범위를 좁힙니다.** 락 안에서 I/O·로그·콜백을 호출하지 않습니다.
- **락 순서를 고정합니다.** 두 개 이상의 락을 잡을 때는 항상 같은 순서로 잡습니다.
- **전역 가변 상태를 피합니다.** 모듈 전역 캐시는 초기화 후 읽기 전용으로 만듭니다.
- **종료를 설계합니다.** 이벤트·센티널·타임아웃·데몬 여부를 명시합니다.

▶ 오른쪽 IDE의 examples/01_race_and_lock.py 를 실행해 보세요. 락이 없는 카운터와 있는 카운터를 비교합니다.

## 실무에서는

**스레드 풀을 기본으로 씁니다.** 요청마다 스레드를 새로 만들면 생성·소멸 비용과 자원 고갈 위험이 큽니다. `ThreadPoolExecutor`로 재사용하고, 워커 수는 외부 시스템의 한도에 맞춥니다.

**블로킹 라이브러리를 격리합니다.** 동기 DB 드라이버, 오래된 SDK, `requests`는 스레드 풀에 넣습니다. 이벤트 루프 안에서 직접 호출하면 전체가 멈춥니다.

**로그에 스레드 이름을 남깁니다.** `logging` 포맷에 `%(threadName)s`를 넣으면 동시 실행 흐름을 추적하기 쉽습니다. 요청 ID까지 함께 남기면 더 좋습니다.

**동시성 테스트는 결과로 검증합니다.** "0.2초 안에 끝나야 한다" 대신 "합계가 정확하다", "호출 횟수가 100이다", "모든 스레드가 종료됐다"를 검증합니다. 경쟁 조건은 반복 실행으로 확률을 높입니다.

**흔한 실수**를 정리합니다.

- `counter += 1`이 원자적이라고 믿습니다.
- 락을 잡은 채 외부 API를 호출해 동시성을 잃습니다.
- 두 자원을 서로 다른 순서로 잠가 교착 상태를 만듭니다.
- 데몬 스레드에서 파일을 쓰고 정리를 기대합니다.
- 워커 수만큼 센티널을 넣지 않아 프로그램이 끝나지 않습니다.
- 스레드 예외를 아무도 수집하지 않아 실패를 놓칩니다.
- 공유 리스트의 순서를 실행 순서라고 가정합니다.

## 정리

- `Thread`는 `start()`로 실행하고 `join()`으로 완료를 기다립니다. 데몬 스레드는 정리 없이 종료될 수 있습니다.
- `counter += 1` 같은 복합 연산은 원자적이지 않으므로 `Lock`으로 임계 구역을 보호합니다.
- `RLock`은 재진입, `Event`는 신호, `Condition`은 조건 대기, `Semaphore`는 동시성 제한, `Barrier`는 동시 출발에 씁니다.
- `queue.Queue`와 센티널로 생산자-소비자를 만들면 공유 상태와 락을 줄일 수 있습니다.
- 스레드 예외는 자동 전파되지 않으므로 수집·로깅·종료 설계가 필요합니다.

## 다음 강의 예고

다음 강의 [concurrent.futures](/courses/python/07-concurrency-parallelism/03-concurrent-futures)에서는 `ThreadPoolExecutor`·`ProcessPoolExecutor`·`InterpreterPoolExecutor`를 하나의 인터페이스로 다루는 법, `Future`의 상태와 예외 전파, `as_completed`·`map`의 차이, 취소와 타임아웃을 정리합니다.

## 더 읽을거리

- [Python — threading](https://docs.python.org/3/library/threading.html)
- [Python — queue](https://docs.python.org/3/library/queue.html)
- [Python — threading.excepthook](https://docs.python.org/3/library/threading.html#threading.excepthook)
