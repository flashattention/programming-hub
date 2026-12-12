---
title: "데코레이터"
summary: "함수를 받아 기능을 덧씌운 함수를 돌려주는 데코레이터의 원리를 익히고, @ 문법이 실제로 하는 일을 이해합니다. functools.wraps, 인자를 받는 데코레이터, 상태를 가진 데코레이터와 클래스 데코레이터를 거쳐 재시도·타이머·캐시 같은 실전 데코레이터를 직접 만듭니다."
duration: 50
level: 초급
tags: [python, decorator, functools, wraps, retry, cache]
requiresKey: false
objectives:
  - "@decorator 문법이 func = decorator(func) 와 같다는 것을 설명할 수 있다"
  - "*args/**kwargs와 functools.wraps로 어떤 함수에나 붙일 수 있는 데코레이터를 작성할 수 있다"
  - 인자를 받는 데코레이터(데코레이터 팩토리)를 3단 구조로 작성할 수 있다
  - 여러 데코레이터를 쌓았을 때 적용 순서와 실행 순서를 예측할 수 있다
  - 재시도·실행 시간 측정·캐시 데코레이터를 구현하고 functools.cache의 쓰임과 한계를 판단할 수 있다
---

## 왜 필요한가요?

결제 대행사 API를 부르는 함수, 재고 서버를 부르는 함수, 배송 조회 API를 부르는 함수가 있습니다. 운영을 해 보니 네트워크가 가끔 끊겨서 실패하므로, 세 함수 모두 "실패하면 세 번까지 다시 시도"하는 코드를 넣기로 했습니다. 그리고 느린 호출을 찾기 위해 "실행 시간 기록" 코드도 넣기로 했습니다.

그대로 하면 함수마다 재시도 반복문과 시간 측정 코드가 들어가서, 원래 하던 일(API 호출)이 부가 코드에 묻힙니다. 재시도 정책이 바뀌면 세 군데를 고쳐야 합니다. 지난 두 강의에서 본 문제가 이번에는 "함수의 앞뒤"에서 반복되는 것입니다.

**데코레이터(decorator)** 는 이 부가 기능을 한 곳에 만들어 두고, 함수 위에 `@retry` 한 줄을 붙여 덧씌우게 해 줍니다. 원래 함수의 코드는 한 줄도 바뀌지 않습니다. 웹 프레임워크의 `@app.get("/orders")`, 테스트 도구의 `@pytest.fixture`, 표준 라이브러리의 `@functools.cache`와 `@dataclass`까지, 현업 파이썬 코드에서 `@`를 보지 않는 날은 없습니다. 이번 강의에서는 이것이 마법이 아니라 지난 강의의 클로저라는 것을 확인하고 직접 만들어 봅니다.

## 핵심 개념 1: 데코레이터의 정체

데코레이터는 **함수를 받아서 함수를 돌려주는 함수**입니다. 가장 단순한 예부터 보겠습니다.

```python
def log_calls(func):
    def wrapper(order_id):
        print(f"→ {func.__name__}({order_id!r}) 호출")
        result = func(order_id)                 # 원래 함수 실행
        print(f"← {func.__name__} 결과: {result!r}")
        return result
    return wrapper

def fetch_order(order_id):
    return {"id": order_id, "status": "paid"}

fetch_order = log_calls(fetch_order)    # 원래 함수를 감싼 wrapper 로 이름을 바꿔 끼움
fetch_order("A1")
```

`log_calls`는 원래 함수 `func`를 기억하는 클로저 `wrapper`를 만들어 돌려줍니다. 마지막 대입으로 `fetch_order`라는 이름은 이제 `wrapper`를 가리키고, 호출하면 로그 → 원래 함수 → 로그 순서로 실행됩니다.

`@` 문법은 이 대입을 함수 정의 바로 위에 쓰게 해 주는 **문법 설탕(syntactic sugar)** 일 뿐입니다. 아래 두 코드는 완전히 같습니다.

```python
@log_calls
def fetch_order(order_id):
    ...

# 위와 같은 의미
def fetch_order(order_id):
    ...
fetch_order = log_calls(fetch_order)
```

```mermaid
flowchart LR
    subgraph before ["데코레이터 적용 전"]
        N1["이름 fetch_order"] --> F1["원래 함수"]
    end
    subgraph after ["@log_calls 적용 후"]
        N2["이름 fetch_order"] --> W["wrapper<br/>(클로저)"]
        W -- "func 로 기억" --> F2["원래 함수"]
    end
    before -- "fetch_order = log_calls(fetch_order)" --> after
```

여기서 중요한 사실 두 가지가 나옵니다.

- 데코레이터 함수(`log_calls`)는 **정의 시점에 한 번** 실행됩니다. `def` 문이 실행될 때 `@`가 적용되기 때문입니다. 반면 `wrapper` 안의 코드는 **호출할 때마다** 실행됩니다. 이 둘을 섞어 생각하면 "왜 로그가 한 번만 찍히지?" 같은 혼란이 생깁니다.
- 데코레이터를 붙인 뒤 우리가 부르는 것은 원래 함수가 아니라 `wrapper`입니다. 원래 함수는 `wrapper`의 클로저 안에 있습니다.

## 핵심 개념 2: 어떤 함수에나 붙이기 — *args, **kwargs, wraps

위의 `wrapper(order_id)`는 인자가 하나인 함수에만 붙일 수 있습니다. 어떤 시그니처의 함수에도 붙일 수 있게 하려면 [함수](/courses/python/03-functions-modules/01-functions)에서 배운 `*args`, `**kwargs`로 받아서 그대로 넘깁니다.

```python
import functools

def log_calls(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        print(f"→ {func.__name__} args={args} kwargs={kwargs}")
        result = func(*args, **kwargs)
        print(f"← {func.__name__} = {result!r}")
        return result
    return wrapper
```

데코레이터를 쓸 때 지켜야 할 세 가지가 이 코드에 모두 들어 있습니다.

1. **인자를 모두 받아 그대로 넘깁니다**(`*args, **kwargs`). 그래야 키워드 인자, 기본값을 가진 함수에도 붙일 수 있습니다.
2. **원래 함수의 반환값을 돌려줍니다**(`return result`). 가장 흔한 실수가 `func(*args, **kwargs)`만 호출하고 `return`을 빠뜨리는 것입니다. 그러면 데코레이터를 붙인 순간 함수가 항상 `None`을 돌려줍니다.
3. **`@functools.wraps(func)`를 붙입니다.** 이것이 없으면 `fetch_order.__name__`이 `"wrapper"`가 되고 docstring도 사라집니다. 오류 추적, 로그, `help()`, 문서 생성 도구, 테스트 프레임워크가 모두 엉뚱한 이름을 보게 됩니다. `wraps`는 원래 함수의 `__name__`, `__doc__`, `__module__` 등을 `wrapper`로 복사하고, 원래 함수를 `__wrapped__` 속성에 남겨 둡니다.

`wraps` 자체도 데코레이터라는 점이 눈에 띕니다. 다음 절에서 볼 "인자를 받는 데코레이터"입니다.

▶ 오른쪽 IDE의 `examples/01_decorator_basics.py`를 실행해 데코레이터가 정의 시점과 호출 시점에 각각 무엇을 하는지, `wraps`가 있을 때와 없을 때의 차이를 확인해 보세요.

## 핵심 개념 3: 인자를 받는 데코레이터

재시도 횟수를 함수마다 다르게 하고 싶다면 `@retry(times=3)`처럼 데코레이터에 인자를 넘겨야 합니다. `@` 뒤에는 "함수를 받아 함수를 돌려주는 것"이 와야 하므로, `retry(times=3)`은 **데코레이터를 돌려주는 함수**여야 합니다. 그래서 한 겹이 더 생깁니다.

```python
import functools

def retry(times=3, exceptions=(ConnectionError,)):   # 1단: 설정을 받는다 (데코레이터 팩토리)
    def decorator(func):                              # 2단: 함수를 받는다 (진짜 데코레이터)
        @functools.wraps(func)
        def wrapper(*args, **kwargs):                 # 3단: 호출을 받는다
            for attempt in range(1, times + 1):
                try:
                    return func(*args, **kwargs)      # 성공하면 즉시 반환
                except exceptions as error:
                    print(f"  {func.__name__} {attempt}/{times}회 실패: {error}")
                    if attempt == times:
                        raise                         # 마지막 시도였다면 오류를 그대로 다시 던진다
        return wrapper
    return decorator

@retry(times=3)
def charge(order_id, amount):
    ...
```

`@retry(times=3)`은 `charge = retry(times=3)(charge)`와 같습니다. 괄호가 두 번 호출된다는 점을 보면 3단 구조가 자연스럽게 이해됩니다. 바깥부터 차례로 설정 → 함수 → 호출을 받고, 안쪽 함수는 클로저로 바깥의 `times`와 `func`를 모두 기억합니다.

`except` 블록 안의 `raise`에 이름을 쓰지 않으면 지금 처리 중인 예외를 원래 추적 정보와 함께 **다시 던집니다**. 재시도를 다 써 버렸을 때 "실패했다"는 사실을 숨기지 않고 호출한 쪽에 알리는 것입니다.

> [!WARNING]
> `@retry`와 `@retry()`는 다릅니다. 인자를 받는 데코레이터를 괄호 없이 `@retry`로 쓰면 `retry(charge)`가 호출되어 `times`에 함수가 들어가고, 결국 `charge`가 `decorator` 함수로 바뀌어 버립니다. 호출하면 엉뚱한 `TypeError`가 나거나 함수가 조용히 실행되지 않습니다. 설정이 모두 기본값이라도 괄호를 씁니다.

### 재시도는 아무 데나 붙이면 안 됩니다

재시도는 **같은 요청을 여러 번 해도 결과가 같은(멱등, idempotent)** 연산에만 안전합니다. 주문 조회는 몇 번을 다시 해도 괜찮지만, 결제 요청은 첫 시도가 실제로는 성공했는데 응답만 끊겼을 수 있습니다. 그 상태에서 다시 시도하면 **두 번 결제**됩니다. 현업에서는 결제처럼 부작용이 있는 요청에 "멱등 키(idempotency key)"를 함께 보내 서버가 중복을 걸러 내게 합니다. 또한 모든 예외가 아니라 **일시적인 오류만** 재시도해야 합니다. 잘못된 카드 번호(`ValueError`)를 세 번 다시 보내 봐야 결과는 같습니다. 위 코드가 `exceptions`를 따로 받는 이유입니다.

실제 서비스에서는 재시도 사이에 기다리는 시간을 점점 늘리는 **지수 백오프(exponential backoff)** 를 함께 씁니다. 실패한 서버에 곧바로 요청을 퍼부으면 회복을 방해하기 때문입니다. 이 패턴은 [비동기 패턴](/courses/python/07-concurrency-parallelism/07-async-patterns)에서 다시 다룹니다.

▶ `examples/02_retry.py`를 실행해 일시적으로 실패하는 가짜 결제 API에 재시도 데코레이터를 붙여 보세요.

## 핵심 개념 4: 상태를 가진 데코레이터와 쌓기

### 호출 횟수, 캐시

`wrapper`도 함수 객체이므로 속성을 붙일 수 있고, 클로저로 딕셔너리를 기억할 수도 있습니다. 같은 인자로 다시 부르면 저장해 둔 결과를 돌려주는 **캐시(cache)**, 다른 말로 **메모이제이션(memoization)** 이 대표적인 예입니다.

```python
def memoize(func):
    cache = {}                                  # 클로저가 기억하는 저장소
    @functools.wraps(func)
    def wrapper(*args):
        if args not in cache:                   # args 튜플을 딕셔너리 키로
            cache[args] = func(*args)
        return cache[args]
    wrapper.cache = cache                       # 밖에서 들여다볼 수 있게
    return wrapper

@memoize
def exchange_rate(currency):
    ...  # 느린 외부 API 호출
```

`args`가 딕셔너리 키가 되므로 인자가 모두 [해시 가능](/courses/python/02-data-structures/02-dict-set)해야 합니다. 리스트를 넘기면 `TypeError`가 납니다.

표준 라이브러리에는 이미 잘 만든 캐시 데코레이터가 있습니다.

| 데코레이터 | 동작 |
|---|---|
| `@functools.cache` | 크기 제한 없는 캐시. 모든 결과를 영원히 보관합니다 |
| `@functools.lru_cache(maxsize=128)` | 최근에 쓰지 않은 것부터 버리며 최대 `maxsize`개만 보관(LRU, least recently used). `cache_info()`로 적중률 확인, `cache_clear()`로 비우기 |

캐시는 **같은 입력에 항상 같은 결과를 내는 함수(순수 함수)** 에만 붙입니다. 환율, 재고, 현재 시각처럼 시간이 지나면 바뀌는 값을 `@cache`로 감싸면 처음 값을 영원히 돌려주는 버그가 됩니다. 이런 데이터는 유효 시간(TTL)이 있는 캐시가 필요하고, 현업에서는 보통 Redis 같은 외부 캐시를 씁니다([비동기 백엔드 구성 요소](/courses/python/10-web-backend-libraries/04-async-backend)). 서버처럼 오래 도는 프로그램에서 크기 제한 없는 `@cache`에 사용자 입력을 키로 넣으면 메모리가 끝없이 늘어난다는 점도 기억합니다.

### 데코레이터 쌓기

여러 데코레이터를 쌓으면 **아래(함수에 가까운 쪽)부터 적용**됩니다.

```python
@timer
@retry(times=3)
def fetch_stock(sku): ...

# 같은 의미
fetch_stock = timer(retry(times=3)(fetch_stock))
```

`timer`가 가장 바깥 포장이므로, 호출하면 `timer`의 `wrapper`가 먼저 시작되고 그 안에서 `retry`의 `wrapper`가 실행됩니다. 따라서 위 순서라면 `timer`는 재시도 세 번을 **모두 합친** 시간을 잽니다. 순서를 바꿔 `@retry`를 위에 두면 `timer`가 매 시도마다 따로 기록합니다. 어느 쪽이 맞는지는 무엇을 측정하고 싶은지에 달렸지만, 순서가 결과를 바꾼다는 사실을 의식하고 정해야 합니다.

▶ `examples/03_cache_timer.py`를 실행해 캐시 적중, `lru_cache`의 통계, 쌓는 순서에 따른 차이를 확인해 보세요.

## 핵심 개념 5: 클래스 데코레이터

"클래스 데코레이터"라는 말은 두 가지 뜻으로 쓰입니다. 클래스는 [다음 모듈](/courses/python/04-oop-data-model/01-classes)에서 배우므로 여기서는 개념만 잡아 둡니다.

**1) 클래스에 붙이는 데코레이터.** `@`는 함수뿐 아니라 `class` 문 위에도 붙일 수 있고, 원리는 같습니다. `Cls = deco(Cls)`입니다. 가장 유명한 예가 `@dataclass`로, 클래스를 받아 `__init__` 같은 메서드를 자동으로 채워 넣은 뒤 돌려줍니다([dataclass·Enum·NamedTuple](/courses/python/04-oop-data-model/04-dataclasses-enum)). 아래처럼 받은 것을 **어딘가에 등록만 하고 그대로 돌려주는** 데코레이터는 함수와 클래스 모두에 붙일 수 있습니다.

```python
EXPORTERS = {}

def register(name):
    def decorator(obj):
        EXPORTERS[name] = obj        # 등록만 하고
        return obj                   # 감싸지 않고 원래 객체를 그대로 돌려준다
    return decorator

@register("csv")
def export_csv(orders): ...
```

웹 프레임워크의 `@app.get("/orders")`가 이 구조입니다. 함수를 바꾸지 않고 "이 경로가 오면 이 함수를 불러라"는 표를 만들 뿐입니다. 지난 강의의 디스패치 테이블을 데코레이터로 채우는 셈입니다.

**2) 클래스로 만든 데코레이터.** `__call__` 메서드를 가진 클래스의 인스턴스는 함수처럼 호출할 수 있으므로 데코레이터 역할을 할 수 있습니다. 상태가 많을 때 클로저 대신 쓰기도 하지만, 대부분은 함수 데코레이터로 충분합니다. [데이터 모델](/courses/python/04-oop-data-model/02-dunder-data-model)에서 `__call__`을 배운 뒤 다시 보면 쉽게 읽힙니다.

## 실무에서는

- **직접 만들기 전에 표준 라이브러리와 검증된 라이브러리를 봅니다.** 캐시는 `functools.cache`/`lru_cache`, 재시도는 `tenacity` 같은 전용 라이브러리가 백오프·최대 대기 시간·로그를 모두 갖추고 있습니다. 직접 만들어 보는 것은 원리를 이해하고 읽을 수 있게 되기 위해서입니다.
- **`functools.wraps`는 빠뜨리지 않습니다.** 모니터링 도구, 로그, 웹 프레임워크가 함수 이름과 시그니처를 보고 동작하는 경우가 많습니다. 이름이 모두 `wrapper`로 바뀌면 디버깅이 매우 어려워집니다.
- **데코레이터는 숨어 있는 동작입니다.** 함수 본문만 읽어서는 재시도·캐시·권한 검사가 일어난다는 것을 알 수 없습니다. 이름을 분명히 짓고(`@retry_on_network_error`), 한 함수에 서너 개 이상 쌓지 않습니다. 원래 함수가 필요하면 `func.__wrapped__`로 꺼낼 수 있어 테스트에서 유용합니다.
- **재시도·캐시는 정책입니다.** 무엇을, 몇 번, 어떤 오류에, 얼마나 오래 할지는 서비스의 요구에 따라 정합니다. 멱등이 아닌 요청의 재시도, 바뀌는 데이터의 무기한 캐시가 가장 흔한 사고 원인입니다.

## 정리

- 데코레이터는 함수를 받아 함수를 돌려주는 함수이고, `@deco`는 `func = deco(func)`의 줄임입니다.
- 데코레이터 본체는 정의 시점에 한 번, `wrapper`는 호출할 때마다 실행됩니다.
- `wrapper(*args, **kwargs)`로 받아 넘기고, 반환값을 돌려주고, `@functools.wraps(func)`를 붙입니다.
- 인자를 받는 데코레이터는 설정 → 함수 → 호출의 3단 구조입니다. `@retry()`처럼 괄호를 빠뜨리지 않습니다.
- 쌓으면 아래부터 적용되고, 위쪽이 바깥 포장입니다.
- 캐시는 순수 함수에만, 재시도는 멱등 연산과 일시적 오류에만 씁니다.

과제에서는 호출 횟수 세기, 재시도, 캐시 데코레이터를 직접 구현합니다. 채점 구역이 일정 횟수 실패하다 성공하는 가짜 API 함수 등을 만들어 여러 경우로 검증합니다.

## 다음 강의 예고

지금까지 함수는 호출되면 끝까지 실행하고 값을 하나 돌려주었습니다. 다음 강의 [이터레이터와 제너레이터](/courses/python/03-functions-modules/04-iterators-generators)에서는 실행 도중에 값을 하나 내놓고 **멈췄다가** 다음 요청에 이어서 실행하는 함수, 제너레이터를 배웁니다. 수 기가바이트짜리 로그를 메모리 걱정 없이 처리하는 파이프라인이 그 위에서 만들어집니다.
