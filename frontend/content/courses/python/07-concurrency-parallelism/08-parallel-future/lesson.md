---
title: "서브인터프리터와 free-threaded 실전: GIL 이후의 선택지"
summary: "PEP 684의 서브인터프리터와 3.14 표준 라이브러리 concurrent.interpreters(PEP 734), InterpreterPoolExecutor로 격리된 병렬 실행을 구성하는 법, 3.13 실험적·3.14 공식 지원 free-threaded 빌드의 성능과 안전성, 라이브러리 호환성 검증과 종합 선택 가이드를 다룹니다."
duration: 70
level: 전문가
tags: [python, subinterpreters, free-threading, pep734, pep703, interpreter-pool, gil]
requiresKey: false
objectives:
  - 서브인터프리터의 격리 모델과 프로세스와의 차이를 설명할 수 있다
  - concurrent.interpreters로 인터프리터를 만들고 실행할 수 있다
  - InterpreterPoolExecutor로 격리된 병렬 작업을 구성할 수 있다
  - free-threaded 빌드의 성능 특성과 스레드 안전성 위험을 설명할 수 있다
  - 워크로드와 생태계에 맞는 실행 모델을 종합적으로 선택할 수 있다
---

## 왜 필요한가요?

지금까지 CPU 병렬의 답은 대부분 "프로세스"였습니다. 확실하지만 무겁습니다. 프로세스마다 별도 인터프리터를 시작하고, 데이터를 피클로 주고받고, 메모리를 공유하지 않습니다. 작업이 잘게 쪼개져 있으면 이 비용이 계산 시간보다 커집니다.

CPython은 이 문제를 두 방향에서 풀고 있습니다. 하나는 **서브인터프리터(subinterpreter)** 입니다. 한 프로세스 안에서 독립된 인터프리터 상태를 여러 개 띄워, 프로세스보다 가벼운 격리를 얻습니다. 다른 하나는 **free-threaded 빌드**입니다. GIL 자체를 선택적으로 제거해, 스레드가 실제로 병렬로 파이썬 코드를 실행하게 합니다.

둘 다 만능이 아닙니다. 서브인터프리터는 객체 공유에 제약이 있고, free-threaded 빌드는 라이브러리 호환성과 스레드 안전성 검증이 필요합니다. 이 강의는 두 기술의 **현재 상태와 적용 조건**을 정리하고, 마지막에 전체 동시성 도구의 선택 가이드를 완성합니다.

## 핵심 개념 1: 서브인터프리터란

서브인터프리터는 **한 프로세스 안의 독립된 파이썬 인터프리터**입니다. PEP 684로 각 인터프리터가 자체 GIL과 상태를 가질 수 있게 되었고, PEP 734로 3.14 표준 라이브러리에 `concurrent.interpreters`가 추가되었습니다.

| 항목 | 스레드 | 서브인터프리터 | 프로세스 |
|---|---|---|---|
| 주소 공간 | 공유 | 공유(객체는 격리) | 격리 |
| GIL | 공유 | 인터프리터별 | 프로세스별 |
| 시작 비용 | 매우 작음 | 작음 | 큼 |
| 객체 공유 | 자유 | 제한적(큐 등) | 직렬화 |
| 전역 상태 | 공유 | 격리 | 격리 |

서브인터프리터는 같은 프로세스에 있으므로 메모리 매핑과 파일 디스크립터를 공유할 수 있습니다. 하지만 파이썬 객체는 기본적으로 공유되지 않습니다. 모듈 전역 변수, `sys.modules`, 클래스 상태가 인터프리터마다 따로 존재합니다.

> [!NOTE]
> "서브인터프리터 = 스레드"가 아닙니다. 같은 프로세스에 있지만 실행 상태와 GIL이 분리되어 있고, 객체를 넘기려면 명시적인 통신(큐)이나 복사가 필요합니다.

## 핵심 개념 2: concurrent.interpreters API

3.14의 `concurrent.interpreters`는 인터프리터 생성과 실행을 감쌉니다.

```python
import concurrent.interpreters as interpreters

interp = interpreters.create()
try:
    interp.exec("value = 21 * 2")
    result = interp.call(lambda: 1 + 1)
    print("call 결과:", result)
finally:
    interp.close()
```

주요 API는 다음과 같습니다.

| API | 역할 |
|---|---|
| `create()` | 새 인터프리터 생성 |
| `get_current()` | 현재 인터프리터 핸들 |
| `list_all()` | 살아 있는 인터프리터 목록 |
| `Interpreter.exec(code)` | 코드 문자열 실행 |
| `Interpreter.call(fn, *args)` | 함수를 실행하고 결과 반환 |
| `create_queue()` | 인터프리터 사이 통신 큐 |
| `prepare_main(**kwargs)` | 메인 모듈에 값을 준비 |
| `is_shareable(obj)` | 공유 가능한 객체인지 확인 |

인터프리터 사이에 객체를 넘길 때는 큐를 메인 모듈에 준비해 둘 수 있습니다.

```python
import concurrent.interpreters as interpreters

queue = interpreters.create_queue()
interp = interpreters.create()
try:
    interp.prepare_main(q=queue)
    interp.exec("q.put(21 * 2)")
    print(queue.get(timeout=5))
finally:
    interp.close()
```

`prepare_main(q=...)`은 인터프리터의 메인 모듈에 이름을 준비합니다. 코드 문자열 대신 `Interpreter.call`로 함수와 인자를 넘기는 편이 읽기 쉽습니다.

```python
import concurrent.interpreters as interpreters

def worker(n: int) -> tuple[int, int]:
    current = interpreters.get_current()
    return n * n, current.id

interp = interpreters.create()
try:
    results = [interp.call(worker, n) for n in range(3)]
    print(results)
    print("메인 id:", interpreters.get_current().id)
finally:
    interp.close()
```

- `call()`은 함수를 인터프리터에서 실행하고 반환값을 가져옵니다. 함수와 인자는 피클 가능해야 합니다.
- `exec()`는 문자열 코드를 실행합니다. 반환값은 없습니다.
- 인터프리터는 사용 후 `close()`합니다. 컨텍스트 매니저를 지원하지 않으면 `try/finally`를 씁니다.
- 인터프리터마다 `sys.modules`가 분리되므로, 같은 모듈을 다시 import합니다. 시작 비용과 메모리 사용을 고려합니다.

> [!WARNING]
> 서브인터프리터에서 모든 C 확장이 안전하게 동작한다고 가정하지 않습니다. 일부 확장은 전역 상태를 공유하거나 서브인터프리터를 지원하지 않습니다. 사용하는 라이브러리의 문서를 확인합니다.

## 핵심 개념 3: InterpreterPoolExecutor

`concurrent.futures`에는 3.14에서 `InterpreterPoolExecutor`가 추가되었습니다. `ThreadPoolExecutor`와 같은 인터페이스로 서브인터프리터 풀을 사용합니다.

```python
from concurrent.futures import InterpreterPoolExecutor

def cpu_task(n: int) -> int:
    total = 0
    for i in range(n):
        total += i * i
    return total

if __name__ == "__main__":
    with InterpreterPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(cpu_task, [100_000, 200_000]))
    print(results)
```

- 함수는 모듈 최상위에 두고, 피클 가능해야 합니다.
- 워커마다 별도 인터프리터가 만들어지고 재사용됩니다.
- 각 인터프리터는 자체 GIL을 가지므로, C 확장이 GIL을 해제하지 않아도 병렬 실행이 가능합니다(구현·빌드에 따라 다름).
- 프로세스보다 시작이 빠르지만, 모듈 import와 객체 복사 비용은 있습니다.
- 큰 객체를 자주 넘기면 피클 비용이 지배적입니다. 공유 메모리나 파일 경로를 넘기는 편이 낫습니다.

```mermaid
flowchart TD
    M["메인 인터프리터"] -->|"submit"| P["InterpreterPoolExecutor"]
    P --> I1["서브인터프리터 1<br/>자체 GIL"]
    P --> I2["서브인터프리터 2<br/>자체 GIL"]
    I1 -->|"pickle 결과"| M
    I2 -->|"pickle 결과"| M
```

`InterpreterPoolExecutor`는 `ThreadPoolExecutor`처럼 예외를 Future로 전달합니다. 워커 인터프리터가 죽으면 `BrokenExecutor`가 날 수 있으므로 재시도 정책을 둡니다.

## 핵심 개념 4: free-threaded 빌드

free-threaded 빌드는 GIL을 제거한 CPython 빌드입니다. 3.13에서 실험적으로 도입되었고, 3.14에서 공식 지원 단계에 들어섰습니다(PEP 779).

- 실행 파일 이름은 보통 `python3.14t`입니다.
- `-X gil=0` 또는 `PYTHON_GIL=0`으로 GIL을 끕니다. 기본 빌드는 여전히 GIL을 사용합니다.
- `sys._is_gil_enabled()`로 현재 상태를 확인합니다.
- 참조 카운트가 지연·원자적 방식으로 바뀌어 단일 스레드 성능이 낮아질 수 있습니다.
- 객체 접근에 더 많은 동기화 비용이 들어, 모든 워크로드가 빨라지는 것은 아닙니다.
- C 확장은 free-threaded용으로 빌드·검증되어야 합니다.

```python
import sys

print("구현:", sys.implementation.name)
print("버전:", sys.version.split()[0])
print("GIL 사용:", sys._is_gil_enabled())
```

free-threaded 빌드에서도 **데이터 레이스는 개발자 책임**입니다. GIL이 없어졌다고 `counter += 1`이 자동으로 안전해지지 않습니다. 오히려 GIL이 가려 주던 경쟁 조건이 드러납니다.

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
print(counter)     # free-threaded 빌드에서는 400000보다 작을 수 있습니다.
```

> [!CAUTION]
> free-threaded 빌드는 "기존 코드를 그대로 병렬화하는 스위치"가 아닙니다. 락·불변 데이터·메시지 패싱으로 공유 상태를 설계하고, C 확장 호환성과 단일 스레드 성능 저하를 측정한 뒤 제한적으로 도입합니다.

## 핵심 개념 5: 스레드 안전성 재검토

free-threaded 환경에서는 다음 가정을 다시 봅니다.

- `list.append`·`dict` 연산의 원자성은 빌드·버전에 따라 다를 수 있습니다. 복합 연산은 락으로 보호합니다.
- 전역 캐시·설정은 초기화 후 읽기 전용으로 만듭니다.
- `queue.Queue`는 여전히 스레드 안전하지만, 직접 만든 자료구조는 아닙니다.
- C 확장이 내부 전역 상태를 공유하면 인터프리터·스레드 안전성이 깨질 수 있습니다.
- `threading.local`은 스레드별 상태를 격리하지만, 서브인터프리터와는 다릅니다.

테스트 전략은 다음과 같습니다.

- GIL 빌드와 free-threaded 빌드에서 같은 테스트를 돌립니다.
- 스트레스 테스트로 경쟁 조건을 드러냅니다. `Barrier`로 스레드를 동시에 출발시킵니다.
- 결과의 합·개수·순서를 검증하고, 타이밍 assert는 피합니다.
- C 확장 의존성을 목록화하고, free-threaded 휠이 있는지 확인합니다.

## 핵심 개념 6: 종합 선택 가이드

지금까지의 도구를 한 장으로 정리합니다.

```mermaid
flowchart TD
    START["작업 특성"] --> IO{"I/O 대기가<br/>대부분인가?"}
    IO -->|"예"| MANY{"동시 연결이<br/>매우 많은가?"}
    MANY -->|"예"| ASYNC["asyncio<br/>+ 동시성 상한"]
    MANY -->|"아니오"| THR["ThreadPoolExecutor"]
    IO -->|"아니오"| CPU{"순수 파이썬<br/>CPU 연산인가?"}
    CPU -->|"예"| SIZE{"작업이 작고<br/>공유 상태가 적은가?"}
    SIZE -->|"예"| SUB["InterpreterPoolExecutor"]
    SIZE -->|"아니오"| PROC["ProcessPoolExecutor"]
    CPU -->|"아니오 (C 확장)"| NATIVE["네이티브 병렬<br/>numpy 등"]
    CPU -->|"free-threaded 검증됨"| FT["free-threaded 스레드"]
```

판단 기준을 표로 정리합니다.

| 조건 | 권장 |
|---|---|
| 네트워크 I/O 다수, 짧은 작업 | asyncio + Semaphore |
| 블로킹 SDK만 존재 | ThreadPoolExecutor 또는 asyncio.to_thread |
| CPU 연산, 데이터 큼 | ProcessPoolExecutor + shared_memory |
| CPU 연산, 작은 작업 다수 | InterpreterPoolExecutor |
| C 확장이 GIL 해제 | 스레드 병렬 |
| free-threaded 검증 완료 | free-threaded 스레드 |
| 라이브러리 호환성 불확실 | 프로세스 또는 스레드 유지 |

선택은 한 번에 끝나지 않습니다. 워크로드가 바뀌고 라이브러리가 업데이트되면 다시 측정합니다. 중요한 것은 **측정 가능한 근거**와 **되돌릴 수 있는 구성**입니다.

### 데이터 전달 전략

실행 모델을 바꿔도 데이터 전달 비용은 사라지지 않습니다. 다음 순서로 줄입니다.

1. **경로·ID만 넘깁니다.** 자식이 파일·DB에서 직접 읽게 합니다. 부모가 읽은 큰 객체를 넘기지 않습니다.
2. **청크로 묶습니다.** 작은 객체를 수천 번 넘기지 말고, 한 번에 수백 개씩 묶어 전달합니다.
3. **공유 메모리를 씁니다.** 수치 배열·이미지처럼 큰 바이트 데이터는 `shared_memory`로 복사를 줄입니다.
4. **결과도 작게 만듭니다.** 집계값·인덱스·오류 코드만 반환하고, 원본 데이터는 저장소에 둡니다.
5. **전송 형식을 확인합니다.** JSON·pickle·Arrow 중 어느 것이 비용이 낮은지 워크로드에서 측정합니다.

```text
나쁜 예: 작업마다 100MB DataFrame 전달 → 직렬화가 계산보다 오래 걸림
좋은 예: 파일 경로 + 행 범위 전달 → 자식이 Parquet 일부만 읽음
```

### 도입 체크리스트

새 실행 모델을 도입하기 전에 다음을 확인합니다.

- [ ] 작업이 CPU 바운드인가, I/O 바운드인가
- [ ] 작업 하나의 실행 시간이 오버헤드를 상쇄할 만큼 긴가
- [ ] 함수와 인자가 피클 가능한가
- [ ] 사용하는 C 확장이 서브인터프리터·free-threading을 지원하는가
- [ ] 공유 가변 상태가 없는가, 있다면 락으로 보호되는가
- [ ] 단일 스레드 성능 저하를 측정했는가
- [ ] GIL 빌드와 free-threaded 빌드에서 테스트했는가
- [ ] 실패·취소·종료 시 자원이 정리되는가
- [ ] 문제 시 기존 모델로 되돌릴 설정이 있는가

체크리스트를 통과하지 못하면 아직 도입할 때가 아닙니다. 특히 라이브러리 호환성과 스레드 안전성은 벤치마크보다 먼저 확인합니다.

## 실무에서는

**작게 시작합니다.** 새 실행 모델은 한 서비스·한 배치 작업에만 적용하고, 지연·처리량·오류율·메모리를 비교합니다. 전체 코드베이스를 한 번에 바꾸지 않습니다.

**CI를 매트릭스로 돌립니다.** GIL 빌드와 free-threaded 빌드, 스레드·프로세스·인터프리터 풀을 조합해 테스트합니다. 빌드별 차이를 조기에 잡습니다.

**의존성을 먼저 확인합니다.** C 확장이 서브인터프리터와 free-threading을 지원하는지 확인합니다. 지원하지 않으면 그 경로는 후보에서 제외합니다.

**공유 상태를 줄입니다.** 어떤 실행 모델이든 공유 가변 상태는 위험합니다. 큐·불변 데이터·독립 작업이 가장 안전합니다.

**관측과 롤백을 준비합니다.** 실행 모델을 설정값으로 바꿀 수 있게 하고, 문제가 생기면 기존 모델로 되돌립니다.

**흔한 실수**를 정리합니다.

- 서브인터프리터에서 전역 변수가 공유된다고 가정합니다.
- `InterpreterPoolExecutor`에 클로저를 넘깁니다.
- free-threaded 빌드에서 기존 코드를 그대로 병렬화합니다.
- C 확장 호환성을 확인하지 않습니다.
- 단일 스레드 성능 저하를 측정하지 않습니다.
- 서브인터프리터를 만든 뒤 닫지 않습니다.
- 인터프리터 간 통신에서 큰 객체를 반복 복사합니다.

▶ 오른쪽 IDE의 examples/01_subinterpreters.py 를 실행해 보세요. 서브인터프리터가 별도 id와 격리된 전역 상태를 가지는 것을 확인합니다.

## 정리

- 서브인터프리터는 한 프로세스 안의 독립 인터프리터로, 프로세스보다 가벼운 격리를 제공합니다.
- 3.14의 `concurrent.interpreters`(PEP 734)로 생성·실행·통신을 다룹니다.
- `InterpreterPoolExecutor`는 같은 Executor 인터페이스로 서브인터프리터 풀을 사용합니다.
- free-threaded 빌드는 3.13 실험적, 3.14 공식 지원 단계이며, 기본 빌드는 여전히 GIL을 씁니다.
- free-threading은 데이터 레이스와 C 확장 호환성 검증이 필수입니다.
- 실행 모델은 작업 성격·데이터 크기·생태계 지원·측정 결과를 함께 보고 고릅니다.

## 다음 강의 예고

다음 모듈 [프로젝트와 툴링](/courses/python/08-tooling-projects/01-uv-packaging)에서는 uv와 패키징, 품질 도구, 프로젝트 구조, 배포를 다룹니다. 동시성 코드도 결국 패키지·CI·배포의 틀 안에서 운영됩니다.

## 더 읽을거리

- [PEP 734 — Multiple interpreters in the standard library](https://peps.python.org/pep-0734/)
- [PEP 684 — A per-interpreter GIL](https://peps.python.org/pep-0684/)
- [PEP 703 — Making the GIL Optional](https://peps.python.org/pep-0703/)
- [PEP 779 — Criteria for accepting free-threading](https://peps.python.org/pep-0779/)
- [Python — concurrent.interpreters](https://docs.python.org/3/library/concurrent.interpreters.html)
- [Python — free-threaded build](https://docs.python.org/3/howto/free-threading-python.html)
