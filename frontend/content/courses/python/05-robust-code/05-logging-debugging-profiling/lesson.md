---
title: "로깅·디버깅·프로파일링: 운영을 보이게 만들기"
summary: "logging의 로거·핸들러·포매터·레벨 구조와 전파, 구조화 로그와 민감정보 마스킹, breakpoint·pdb로 상태를 관찰하는 법, cProfile·pstats·timeit·tracemalloc으로 시간·메모리 병목을 찾는 법을 배웁니다. 추측 대신 측정으로 최적화하는 습관을 다룹니다."
duration: 60
level: 중급
tags: [python, logging, debugging, pdb, cprofile, tracemalloc, timeit, profiling]
requiresKey: false
objectives:
  - logging의 로거·핸들러·포매터·레벨 구조와 전파를 설명할 수 있다
  - 구조화 로그를 남기고 민감정보를 마스킹할 수 있다
  - breakpoint와 pdb로 실행 중 상태를 관찰할 수 있다
  - cProfile·timeit으로 시간 병목을, tracemalloc으로 메모리 병목을 찾을 수 있다
  - 측정 결과를 해석해 최적화 우선순위를 정할 수 있다
---

## 왜 필요한가요?

운영에서 문제가 생겼을 때 `print`는 거의 쓸모가 없습니다. 언제, 어느 요청에서, 어떤 레벨로 남았는지 없고, 운영 코드에 남긴 `print`는 성능과 보안 모두를 해칩니다. 반대로 로그가 잘 설계되어 있으면 장애 시점의 흐름을 재구성할 수 있습니다.

디버깅과 프로파일링도 도구가 필요합니다. "어디가 느린 것 같다"는 추측으로 코드를 고치면 대개 엉뚱한 곳을 손봅니다. `cProfile`은 함수별 호출·시간을, `tracemalloc`은 메모리 할당 위치를, `timeit`은 작은 코드 조각의 상대 성능을 알려 줍니다.

이 강의는 **관측 가능성(observability)** 의 기본기를 다룹니다. 좋은 로그를 남기고, 필요할 때 실행을 멈춰 보고, 측정으로 병목을 찾는 순서를 익힙니다.

## 핵심 개념 1: logging 구조

파이썬 `logging`은 네 가지 구성 요소로 이루어집니다.

- **Logger**: 애플리케이션 코드가 호출하는 진입점. 이름으로 계층을 이룹니다.
- **Handler**: 로그를 어디로 보낼지(콘솔·파일·원격) 결정합니다.
- **Formatter**: 로그 한 줄의 형식을 만듭니다.
- **Filter**: 특정 로그를 거르거나 가공합니다.

```python
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)

logger = logging.getLogger("app.orders")
logger.info("주문 접수", extra={"order_id": "HB-1"})
logger.warning("재고 부족", extra={"sku": "P-100"})
```

- 레벨은 `DEBUG < INFO < WARNING < ERROR < CRITICAL` 순서입니다.
- 로거 이름은 점으로 계층을 만듭니다. `app.orders`는 `app`의 자식입니다.
- 자식 로거의 로그는 기본적으로 부모로 **전파(propagate)** 됩니다. 루트에 핸들러가 있으면 한 번만 출력됩니다.
- `basicConfig`는 루트에 핸들러를 붙이는 간단한 설정입니다. 라이브러리 코드에서는 호출하지 않습니다.

> [!WARNING]
> 라이브러리에서 `basicConfig`나 `print`로 로그를 남기면 애플리케이션의 로깅 설정을 덮어씁니다. 라이브러리는 `logging.getLogger(__name__)`로 로거만 얻고, 설정은 애플리케이션에 맡깁니다.

### 핸들러와 포매터

```python
import logging
from logging.handlers import RotatingFileHandler

logger = logging.getLogger("app")
logger.setLevel(logging.INFO)
logger.propagate = False

console = logging.StreamHandler()
console.setFormatter(logging.Formatter("%(levelname)s %(message)s"))

file = RotatingFileHandler("app.log", maxBytes=10_000_000, backupCount=5, encoding="utf-8")
file.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))

logger.addHandler(console)
logger.addHandler(file)
```

- 핸들러마다 레벨·포매터를 따로 설정할 수 있습니다.
- `RotatingFileHandler`는 크기 기준, `TimedRotatingFileHandler`는 시간 기준으로 회전합니다.
- 파일 핸들러에는 `encoding="utf-8"`을 지정합니다.
- 같은 로그가 여러 번 보이면 전파와 핸들러 중복을 확인합니다.

### 예외 로깅

```python
try:
    process_order(order)
except Exception:
    logger.exception("주문 처리 실패: %s", order["id"])
    raise
```

`logger.exception`은 현재 예외의 트레이스백을 포함합니다. `logger.error(..., exc_info=True)`와 같습니다. 예외를 잡았으면 **컨텍스트와 함께** 남기고, 정책에 따라 재던집니다.

## 핵심 개념 2: 구조화 로그와 마스킹

사람이 읽는 문자열 로그는 검색·집계가 어렵습니다. JSON 같은 구조화 로그는 필드로 질의할 수 있습니다.

```python
import json
import logging

class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "time": self.formatTime(record),
        }
        for key in ("order_id", "request_id", "user_id"):
            if hasattr(record, key):
                payload[key] = getattr(record, key)
        return json.dumps(payload, ensure_ascii=False)
```

- `extra`로 넘긴 필드는 `LogRecord`의 속성이 됩니다.
- `record.getMessage()`는 `%` 포매팅을 적용한 메시지를 만듭니다.
- JSON 로그는 로그 수집기(ELK·Loki·CloudWatch)에서 필드 검색에 유리합니다.
- 모든 필드를 넣기보다 중요한 컨텍스트만 일관되게 넣습니다.

### 민감정보 마스킹

```python
SENSITIVE = ("password", "token", "authorization", "card_number")

def redact(value: str) -> str:
    for key in SENSITIVE:
        if key in value.lower():
            return "[REDACTED]"
    return value
```

- 비밀번호·토큰·카드 번호·주민번호는 로그에 남기지 않습니다.
- 예외 메시지·요청 본문·헤더에도 민감정보가 들어갈 수 있습니다.
- 마스킹은 **로그를 만드는 지점**과 **수집기** 양쪽에서 방어합니다.
- 디버그 로그는 운영에서 끄고, 켤 때는 기간·범위를 제한합니다.

> [!TIP]
> 로그 메시지는 "무엇이 일어났는가"를, 필드는 "누구·어디서"를 담당하게 나눕니다. `logger.info("order_placed", extra={"order_id": ...})`처럼 이벤트 이름을 고정하면 집계가 쉬워집니다.

## 핵심 개념 3: 디버깅과 breakpoint

`breakpoint()`는 실행을 멈추고 pdb(또는 설정된 디버거)를 엽니다.

```python
def apply_discount(price: int, rate: float) -> int:
    discounted = price * (1 - rate)
    breakpoint()          # 여기서 멈춘다
    return int(discounted)
```

pdb 주요 명령:

| 명령 | 의미 |
|---|---|
| `n`(next) | 다음 줄로 (함수 안으로 들어가지 않음) |
| `s`(step) | 다음 줄로 (함수 안으로 들어감) |
| `c`(continue) | 다음 중단점까지 계속 |
| `p expr` | 식 평가·출력 |
| `pp expr` | 보기 좋게 출력 |
| `l`(list) | 주변 코드 보기 |
| `w`(where) | 호출 스택 보기 |
| `u`/`d` | 스택 위/아래로 이동 |
| `b file:line` | 중단점 설정 |
| `q`(quit) | 종료 |

- `PYTHONBREAKPOINT=0`으로 `breakpoint()`를 비활성화할 수 있습니다.
- IDE 디버거는 같은 정보를 GUI로 제공합니다. 조건부 중단점·변수 감시가 강력합니다.
- 운영 코드에 `breakpoint()`를 남기면 프로세스가 멈춥니다. 커밋 전에 검색합니다.
- `assert`는 디버깅 보조이지 입력 검증이 아닙니다. `python -O`에서 제거됩니다.

### 로그와 디버거의 역할

- 재현 가능한 문제: 디버거로 상태를 본다.
- 재현이 어렵거나 운영에서만 발생: 로그·메트릭·트레이스로 좁힌다.
- 두 접근을 함께 씁니다. 로그로 범위를 좁히고, 디버거로 정확한 값을 본다.

## 핵심 개념 4: 시간 프로파일링

### cProfile

```python
import cProfile
import pstats

def workload() -> int:
    return sum(i * i for i in range(1_000_000))

profiler = cProfile.Profile()
profiler.enable()
result = workload()
profiler.disable()
stats = pstats.Stats(profiler).sort_stats("cumulative")
stats.print_stats(10)
```

- `ncalls`: 호출 횟수.
- `tottime`: 함수 자체에서 쓴 시간(하위 호출 제외).
- `cumtime`: 하위 호출을 포함한 누적 시간.
- `percall`: 호출당 시간.
- `cumulative` 정렬은 병목 후보를, `tottime` 정렬은 실제 연산을 보여 줍니다.
- 프로파일링은 오버헤드가 있으므로 절대 시간보다 **상대 비율**을 봅니다.

```bash
python -m cProfile -s cumulative script.py
```

### timeit

작은 코드 조각의 상대 성능을 측정합니다.

```python
import timeit

list_time = timeit.timeit("sum([i for i in range(1000)])", number=10_000)
gen_time = timeit.timeit("sum(i for i in range(1000))", number=10_000)
print(f"list={list_time:.4f}s gen={gen_time:.4f}s")
```

- `number`를 충분히 크게 잡아 타이머 해상도 영향을 줄입니다.
- `repeat`로 여러 번 측정해 최솟값·중앙값을 봅니다.
- 설정 코드는 `setup` 인자로 분리합니다.
- 마이크로벤치마크 결과를 실제 워크로드에 그대로 일반화하지 않습니다.

### 측정 순서

1. 사용자 관점의 지표(지연·처리량)를 정합니다.
2. 전체 시간을 측정합니다.
3. 프로파일러로 hot path를 찾습니다.
4. 가장 큰 병목 하나를 고칩니다.
5. 다시 측정해 개선을 확인합니다.

## 핵심 개념 5: 메모리 프로파일링

```python
import tracemalloc

tracemalloc.start()
data = [str(i) for i in range(100_000)]
snapshot = tracemalloc.take_snapshot()
for stat in snapshot.statistics("lineno")[:5]:
    print(stat)
tracemalloc.stop()
```

- `tracemalloc`은 파이썬 할당의 추적을 제공합니다.
- `statistics("lineno")`는 파일·줄별 할당량을 보여 줍니다.
- `snapshot.compare_to(other, "lineno")`로 두 시점의 차이를 봅니다.
- 순환 참조·캐시 누수·큰 리스트 누적을 찾는 데 유용합니다.
- C 확장·네이티브 메모리는 별도 도구가 필요할 수 있습니다.

### 메모리 누수 점검

- 전역 캐시가 무한히 커지지 않는지 확인합니다.
- `functools.lru_cache(maxsize=None)`는 무제한입니다.
- 이벤트 리스너·콜백을 등록만 하고 해제하지 않는지 봅니다.
- 큰 객체를 클로저가 붙잡고 있는지 확인합니다.
- 주기적 스냅샷으로 증가 추세를 봅니다.

## 핵심 개념 6: 로그 레벨과 운영

- **DEBUG**: 개발·진단용. 운영에서는 기본 OFF.
- **INFO**: 정상 흐름의 주요 이벤트(주문 접수, 배포 완료).
- **WARNING**: 예상 밖이지만 처리 가능한 상황(재시도, 폴백).
- **ERROR**: 요청·작업 실패. 알림 대상이 될 수 있습니다.
- **CRITICAL**: 서비스 전체 위험.

모든 함수에 `INFO`를 남기면 로그가 폭발합니다. **경계와 상태 변화**에 남깁니다. 요청 ID로 로그를 연결하면 한 요청의 흐름을 추적할 수 있습니다.

```python
import contextvars

request_id = contextvars.ContextVar("request_id", default="-")

logger.info("order_placed", extra={"request_id": request_id.get(), "order_id": "HB-1"})
```

`contextvars`는 비동기 코드에서도 요청 컨텍스트를 전파합니다.

### 로그 파이프라인

```mermaid
flowchart LR
    A["logger.info()"] --> B["Logger<br/>레벨·전파"]
    B --> C["Handler"]
    C --> D["Formatter"]
    D --> E["콘솔·파일·원격"]
    B -. "부모로 전파" .-> F["상위 Logger"]
```

로거에서 만든 레코드가 핸들러를 거쳐 포매터로 문자열이 되고, 최종 목적지로 나갑니다. 같은 로그가 여러 번 보이면 이 경로 중 어디에서 중복됐는지 확인합니다.

### structlog·loguru

표준 logging은 강력하지만 설정이 장황합니다. 서드파티 도구도 선택지입니다.

- **structlog**: 구조화 이벤트를 기본으로 하고, 컨텍스트 바인딩이 쉽습니다.
- **loguru**: 설정이 간단하고 `logger.add()`로 싱크를 붙입니다.
- 표준 logging과의 연동·마이그레이션 비용을 고려합니다.
- 라이브러리는 표준 logging을 쓰고, 애플리케이션에서 어댑터를 두는 방식이 안전합니다.

### 운영 프로파일링

cProfile은 함수 호출을 모두 추적해 오버헤드가 큽니다. 운영에서는 샘플링 방식이 낫습니다.

- **py-spy**: 실행 중인 프로세스의 스택을 샘플링합니다. `py-spy top --pid`, `py-spy dump`.
- **Scalene**: CPU·메모리·GPU를 함께 프로파일링합니다.
- **APM**: 요청 트레이스·DB 쿼리·외부 호출 지연을 수집합니다.
- **지속 프로파일링**: 일부 요청만 낮은 비율로 샘플링합니다.

### 디버깅 체크리스트

1. 재현 절차를 최소화합니다.
2. 기대값과 실제값을 명확히 적습니다.
3. 최근 변경·설정·데이터 차이를 확인합니다.
4. 로그로 범위를 좁히고, 필요하면 디버거로 상태를 봅니다.
5. 가설을 세우고 **하나씩** 검증합니다.
6. 원인을 찾으면 재현 테스트를 추가합니다.
7. 같은 문제가 재발하지 않도록 관측·알림을 보강합니다.

## 실무에서는

**경계에서 로깅합니다.** API 진입점·워커·외부 호출 경계에서 요청 ID와 결과를 남깁니다. 내부 함수마다 로그를 남기면 중복·노이즈가 됩니다.

**구조화 필드를 일관되게.** `request_id`, `order_id`, `user_id`, `duration_ms`, `status` 같은 필드를 정해 집계·대시보드에 씁니다.

**민감정보를 마스킹합니다.** 로그·예외·헤더·본문 모두 점검합니다. 디버그 로그는 운영에서 끕니다.

**측정 후 최적화합니다.** cProfile·timeit·tracemalloc으로 병목을 확인하고, 한 번에 하나씩 바꿉니다. 추측으로 여러 곳을 동시에 바꾸면 원인을 알 수 없습니다.

**프로파일링을 운영에 남기지 않습니다.** cProfile·tracemalloc은 오버헤드가 큽니다. 필요할 때 짧게 켜고, 상시로는 샘플링 프로파일러·APM을 씁니다.

**흔한 실수**를 정리합니다.

- `print`로 운영 로그를 남깁니다.
- `basicConfig`를 라이브러리에서 호출합니다.
- 핸들러를 중복 추가해 같은 로그가 여러 번 나옵니다.
- f-string으로 로그를 미리 포매팅해 레벨 필터의 이점을 잃습니다.
- 예외를 로깅만 하고 재던지지 않아 실패를 숨깁니다.
- 민감정보를 로그에 남깁니다.
- 프로파일링 없이 추측으로 최적화합니다.

## 정리

- logging은 로거·핸들러·포매터·필터로 구성되고, 로거 이름이 계층을 이룹니다.
- 구조화 로그와 요청 ID로 검색·추적이 가능하게 만들고, 민감정보는 마스킹합니다.
- `breakpoint()`·pdb와 IDE 디버거로 실행 중 상태를 관찰합니다.
- cProfile·timeit으로 시간을, tracemalloc으로 메모리를 측정합니다.
- 측정 → 병목 선택 → 한 가지 변경 → 재측정 순서로 최적화합니다.

## 다음 강의 예고

다음 강의 [최신 문법](/courses/python/05-robust-code/06-modern-syntax)에서는 `match` 문, 왈러스 연산자, PEP 695 `type` 문, 3.12~3.14의 t-string·지연 평가 애너테이션 등 최신 변화를 다룹니다.

## 더 읽을거리

- [Python — logging](https://docs.python.org/3/library/logging.html)
- [Python — logging HOWTO](https://docs.python.org/3/howto/logging.html)
- [Python — pdb](https://docs.python.org/3/library/pdb.html)
- [Python — cProfile](https://docs.python.org/3/library/profile.html)
- [Python — tracemalloc](https://docs.python.org/3/library/tracemalloc.html)
