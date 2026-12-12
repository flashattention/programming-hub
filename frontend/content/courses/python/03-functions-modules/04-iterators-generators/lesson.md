---
title: "이터레이터와 제너레이터"
summary: "for 문이 내부에서 따르는 이터레이터 프로토콜(iter, next, StopIteration)을 이해하고, yield로 값을 하나씩 내놓는 제너레이터 함수를 만듭니다. yield from으로 위임하고, 제너레이터를 이어 붙여 큰 로그와 페이지 단위 API를 메모리 걱정 없이 처리하는 지연 평가 파이프라인을 구성합니다."
duration: 50
level: 초급
tags: [python, iterator, generator, yield, lazy-evaluation, pipeline]
requiresKey: false
objectives:
  - 이터러블과 이터레이터를 구분하고 for 문이 iter·next·StopIteration으로 동작하는 과정을 설명할 수 있다
  - yield로 값을 하나씩 내놓는 제너레이터 함수를 작성하고, 실행이 멈췄다 이어지는 시점을 예측할 수 있다
  - yield from으로 다른 이터러블이나 제너레이터에 생성을 위임할 수 있다
  - 제너레이터를 이어 붙인 지연 평가 파이프라인으로 큰 데이터를 일정한 메모리로 처리할 수 있다
  - 일회성, 지연된 실행, 무한 제너레이터 같은 함정을 알아보고 피할 수 있다. 제너레이터는 필요할 때 값을 만들어 메모리를 아끼지만, 재사용·디버깅에는 주의가 필요합니다.
---

## 왜 필요한가요?

결제 서버의 하루치 로그가 8GB라고 해 봅시다. "ERROR 줄만 골라 결제 실패 건수를 세라"는 요청을 받고, 지금까지 배운 대로 파일을 통째로 읽어 리스트로 만들면 노트북의 메모리가 먼저 바닥납니다. 그런데 이 일에 필요한 것은 사실 **한 번에 한 줄**뿐입니다. 읽고, 확인하고, 세고, 버리면 됩니다.

외부 API도 비슷합니다. 주문 목록 API가 한 번에 100건씩 페이지로 나눠 준다면, 모든 페이지를 먼저 받아 큰 리스트를 만들 필요가 없습니다. 처음 몇 건만 필요한데 1,000페이지를 모두 받는 것은 낭비이기도 합니다.

[컴프리헨션과 언패킹](/courses/python/02-data-structures/03-comprehensions)에서 제너레이터 표현식으로 "필요할 때 하나씩" 만드는 **지연 평가(lazy evaluation)** 를 맛보았습니다. 이번 강의에서는 그 밑바닥의 규칙인 **이터레이터 프로토콜**을 이해하고, 한 줄 식으로는 표현할 수 없는 로직을 담은 **제너레이터 함수**를 직접 만듭니다. 이 지식은 뒤에서 배울 `asyncio`의 코루틴과 비동기 제너레이터의 바탕이 됩니다.

## 핵심 개념 1: 이터러블과 이터레이터

두 용어를 먼저 구분합니다.

- **이터러블(iterable)**: `for`로 순회할 수 있는 것. 리스트, 튜플, 문자열, 딕셔너리, 집합, 파일, `range`가 모두 이터러블입니다. `iter()`에 넘기면 이터레이터를 내줍니다.
- **이터레이터(iterator)**: 순회의 **현재 위치를 기억하는 객체**. `next()`에 넘길 때마다 다음 값을 하나 내주고, 더 줄 것이 없으면 `StopIteration` 예외를 일으킵니다.

리스트는 책, 이터레이터는 책갈피에 비유할 수 있습니다. 책 한 권에 책갈피를 여러 개 꽂을 수 있듯이, 리스트 하나에서 이터레이터를 여러 개 만들 수 있고 각자 다른 위치를 기억합니다.

```python
statuses = ["paid", "shipped", "delivered"]
it = iter(statuses)     # 리스트(이터러블)에서 이터레이터를 얻는다
next(it)                # 'paid'
next(it)                # 'shipped'
next(it)                # 'delivered'
next(it)                # StopIteration
```

`for` 문은 내부적으로 정확히 이 일을 합니다.

```mermaid
sequenceDiagram
    participant F as for 문
    participant I as 이터레이터
    F->>I: iter(statuses) 로 이터레이터를 얻음
    loop 값이 있는 동안
        F->>I: next(it)
        I-->>F: 'paid', 'shipped', ...
        Note over F: 본문 실행
    end
    F->>I: next(it)
    I-->>F: StopIteration
    Note over F: 예외를 받으면 조용히 반복 종료
```

```python
# for status in statuses: print(status) 를 풀어 쓰면
it = iter(statuses)
while True:
    try:
        status = next(it)
    except StopIteration:
        break
    print(status)
```

이 약속을 **이터레이터 프로토콜(iterator protocol)** 이라고 합니다. 객체 쪽에서 보면 `__iter__`와 `__next__`라는 두 메서드를 갖추는 것이고, `iter(x)`와 `next(x)`는 각각 이 메서드를 부릅니다. 이 프로토콜만 지키면 무엇이든 `for`, `list()`, `sum()`, 컴프리헨션, 언패킹에 쓸 수 있습니다. 직접 클래스로 구현하는 방법은 [데이터 모델](/courses/python/04-oop-data-model/02-dunder-data-model)에서 다루고, 이번 강의에서는 훨씬 쉬운 방법인 제너레이터를 씁니다.

### 이터레이터는 한 번 쓰면 끝

이터레이터에 `iter()`를 부르면 **자기 자신**을 돌려줍니다. 그래서 이터레이터를 두 번 순회하면 두 번째에는 이미 끝까지 간 책갈피를 다시 쓰는 셈이라 아무것도 나오지 않습니다. [collections와 itertools](/courses/python/02-data-structures/05-collections-itertools)에서 "itertools의 결과는 한 번만 순회할 수 있다"고 한 이유입니다. 반면 리스트는 `for`를 시작할 때마다 새 이터레이터를 만들어 주므로 몇 번이든 처음부터 순회됩니다.

▶ 오른쪽 IDE의 `examples/01_iter_protocol.py`를 실행해 `iter`/`next`로 `for` 문을 흉내 내고, 리스트와 이터레이터의 차이를 확인해 보세요.

## 핵심 개념 2: 제너레이터 함수와 yield

함수 본문에 `yield`가 하나라도 있으면 그 함수는 **제너레이터 함수(generator function)** 가 됩니다.

```python
def order_events():
    print("  [시작]")
    yield "paid"
    print("  [결제 후]")
    yield "shipped"
    print("  [배송 후]")
    yield "delivered"
    print("  [끝]")

gen = order_events()    # 아무것도 출력되지 않습니다!
next(gen)               # [시작] 출력, 'paid' 반환
next(gen)               # [결제 후] 출력, 'shipped' 반환
```

일반 함수와 무엇이 다른지 차례로 보겠습니다.

1. **호출해도 본문이 실행되지 않습니다.** `order_events()`는 본문을 실행하는 대신 **제너레이터 객체**를 돌려줍니다. 제너레이터 객체는 이터레이터입니다.
2. `next()`를 부르면 본문이 실행되다가 **`yield`에서 값을 내놓고 멈춥니다.** 이때 지역 변수와 실행 위치가 모두 그대로 보존됩니다.
3. 다음 `next()`가 오면 **멈췄던 바로 다음 줄부터** 이어서 실행합니다.
4. 본문이 끝나면(또는 `return`을 만나면) `StopIteration`이 발생하고, `for` 문은 조용히 끝납니다.

`return`은 "값을 돌려주는 것"이 아니라 "생성을 끝내는 것"이 됩니다. 일반 함수와 가장 크게 다른 점이 이 "멈췄다가 이어서"입니다. 함수가 한 번에 끝나지 않고 호출한 쪽과 번갈아 실행됩니다.

### 실전 모양: 상태를 가진 생성

제너레이터 표현식은 식 하나만 담을 수 있지만, 제너레이터 함수는 반복문·조건문·지역 변수를 자유롭게 쓸 수 있습니다. 로그 줄을 파싱하면서 빈 줄과 주석을 건너뛰는 예입니다.

```python
def parse_logs(lines):
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#"):
            continue                      # 내놓지 않고 다음 줄로
        timestamp, level, message = line.split(" ", 2)
        yield timestamp, level, message   # 한 건을 내놓고 멈춤
```

`lines`가 리스트든, 파일 객체든, 다른 제너레이터든 상관없습니다. 이터러블이기만 하면 됩니다. 파일 객체는 순회하면 **한 줄씩** 읽어 주는 이터레이터이므로 `parse_logs(open("pay.log"))`는 파일 크기와 상관없이 한 줄 분량의 메모리만 씁니다.

### 끝없는 제너레이터

제너레이터는 필요한 만큼만 값을 만들므로 **끝이 없는** 수열도 표현할 수 있습니다.

```python
def backoff_delays(base=0.5, factor=2, cap=30):
    delay = base
    while True:                 # 무한 반복이지만, 요청받을 때만 한 단계씩 진행
        yield delay
        delay = min(delay * factor, cap)
```

재시도 대기 시간(0.5, 1, 2, 4, …초, 최대 30초)을 만드는 생성기입니다. 쓰는 쪽에서 `itertools.islice(backoff_delays(), 5)`처럼 개수를 정하거나 `zip`으로 다른 유한한 것과 짝지어 멈춥니다. 무한 제너레이터에 `list()`나 `sum()`을 부르면 영원히 끝나지 않는다는 점만 주의합니다.

▶ `examples/02_generator_basics.py`를 실행해 `yield`에서 실행이 멈췄다 이어지는 순서를 출력으로 확인해 보세요.

## 핵심 개념 3: yield from — 생성 위임하기

주문 API가 페이지 단위로 결과를 준다고 해 봅시다. 사용자는 페이지를 신경 쓰지 않고 주문을 한 건씩 받고 싶습니다.

```python
def fetch_all_orders(fetch_page):
    page = 1
    while True:
        orders = fetch_page(page)      # 한 페이지(리스트)를 받아 옴
        if not orders:                 # 빈 페이지 = 끝
            return
        yield from orders              # 이 페이지의 주문을 하나씩 내놓음
        page += 1
```

`yield from 이터러블`은 `for x in 이터러블: yield x`의 줄임입니다. 받은 이터러블의 값을 하나씩 그대로 내보냅니다. 위 함수에는 강력한 성질이 있습니다. 쓰는 쪽이 첫 주문 3건만 꺼내고 멈추면 **2페이지는 아예 요청되지 않습니다.** 다음 값이 요청될 때까지 실행이 멈춰 있기 때문입니다.

`yield from`은 다른 제너레이터에 생성을 **위임**할 때도 씁니다. 큰 제너레이터를 작은 제너레이터 여러 개로 나누어 조립할 수 있습니다.

```python
def all_events(daily_logs):
    for lines in daily_logs:
        yield from parse_logs(lines)     # 하루치 파싱을 하위 제너레이터에 맡김
```

단순히 여러 이터러블을 이어 붙이기만 한다면 `itertools.chain`도 같은 일을 합니다. `yield from`은 그 사이에 로직(페이지 번호 증가, 종료 조건)이 필요할 때 빛납니다.

> [!NOTE]
> 제너레이터는 `send()`로 바깥에서 값을 밀어 넣을 수도 있고, `yield from`은 하위 제너레이터의 `return` 값을 돌려받는 기능도 있습니다. 이 기능들은 파이썬의 코루틴이 발전해 온 바탕이지만, 오늘날 비동기 코드는 `async`/`await`로 작성합니다. [asyncio 기초](/courses/python/07-concurrency-parallelism/05-asyncio-basics)에서 이어집니다.

## 핵심 개념 4: 지연 평가 파이프라인

제너레이터의 진짜 힘은 **이어 붙일 때** 나옵니다. 각 단계가 앞 단계의 제너레이터를 받아 새 제너레이터를 돌려주면, 유닉스 셸의 `cat | grep | head`처럼 데이터가 한 건씩 흐르는 파이프라인이 됩니다.

```python
from itertools import islice

lines = read_lines("pay.log")                        # 1. 한 줄씩 읽기
records = parse_logs(lines)                          # 2. 파싱
errors = (r for r in records if r[1] == "ERROR")     # 3. 거르기 (제너레이터 표현식)
first5 = list(islice(errors, 5))                     # 4. 앞에서 5건만
```

```mermaid
flowchart LR
    S["read_lines<br/>한 줄 읽기"] -->|줄 1개| P["parse_logs<br/>파싱"]
    P -->|레코드 1개| F["ERROR 만<br/>거르기"]
    F -->|레코드 1개| T["islice<br/>5건까지"]
    T -->|"5건 모이면 중단"| R["list"]
```

1~3번 줄은 실행되는 순간 아무 일도 하지 않습니다. 제너레이터를 연결만 해 둡니다. 4번 줄에서 `list`가 값을 요청하면 그제야 요청이 거꾸로 전파됩니다. `islice`가 `errors`에 하나를 요청하고, `errors`는 `records`에, `records`는 `lines`에 요청합니다. 한 줄이 끝까지 흘러가고 나서야 다음 줄을 읽습니다. 그래서 다음 성질이 생깁니다.

- **메모리가 일정합니다.** 어느 순간에도 파이프라인 안에는 한 건만 있습니다. 8GB 로그도 처리할 수 있습니다.
- **필요한 만큼만 일합니다.** ERROR 5건을 찾으면 파일의 나머지는 읽지 않습니다.
- **단계가 독립적입니다.** 각 단계는 "이터러블을 받아 이터레이터를 돌려주는" 작은 함수라서 따로 테스트하고 바꿔 끼우기 쉽습니다. 테스트할 때는 파일 대신 문자열 리스트를 넘기면 됩니다.

리스트로 만들면 각 단계가 전체를 다 처리한 뒤 다음 단계로 넘기므로, 메모리를 데이터 크기만큼 쓰고 앞의 5건만 필요해도 전체를 다 처리합니다.

▶ `examples/03_log_pipeline.py`를 실행해 파이프라인에서 실제로 몇 줄이 읽혔는지, 리스트 방식과 무엇이 다른지 확인해 보세요.

## 흔한 함정

- **두 번 순회하기.** 제너레이터를 변수에 담아 한 번 `sum()`하고 다시 `max()`하면 두 번째는 빈 입력입니다. `max()`는 빈 입력에 `ValueError`를 내지만, `sum()`이나 `for`는 조용히 0과 무반복으로 끝나 버그를 찾기 어렵습니다. 여러 번 쓸 것은 `list()`로 확정합니다.
- **제너레이터 안의 코드가 늦게 실행되는 것을 잊기.** 제너레이터 함수 맨 앞에 입력 검증(`if size < 1: raise ValueError`)을 넣어도 호출 시점에는 실행되지 않고 첫 `next()` 때 실행됩니다. 오류가 엉뚱한 곳에서 터집니다. 호출 즉시 검증하려면 일반 함수에서 검증한 뒤 내부 제너레이터를 돌려주는 방식으로 나눕니다.
- **열어 둔 자원.** 파일을 여는 제너레이터를 끝까지 소비하지 않으면 파일이 늦게 닫힐 수 있습니다. 제너레이터 안에서 `with open(...)`을 쓰면 제너레이터가 닫히거나 정리될 때 함께 닫힙니다. 자세한 것은 [예외와 컨텍스트 매니저](/courses/python/05-robust-code/01-exceptions-context)에서 다룹니다.
- **길이와 인덱스.** 제너레이터에는 `len()`도 `[0]`도 없습니다. 개수가 필요하면 세면서 소비하거나 리스트로 바꿉니다.

## 실무에서는

- **"보관할 것인가, 흘려보낼 것인가"로 정합니다.** 결과를 여러 번 보거나 정렬·인덱싱할 것이면 리스트, 한 번 흘려보내며 처리하면 제너레이터입니다. 데이터 크기를 모르거나 클 수 있는 입력(파일, API 페이지, DB 커서)은 제너레이터를 기본으로 합니다.
- **파이프라인 단계는 이터러블을 받게 만듭니다.** `def clean(records):`가 리스트만 가정하지 않고 아무 이터러블이나 받으면, 테스트에서는 작은 리스트로, 운영에서는 파일·스트림으로 같은 코드를 씁니다.
- **페이지네이션은 제너레이터로 감춥니다.** 호출하는 쪽은 `for order in fetch_all_orders(api):`만 쓰고, 페이지 번호·커서·종료 조건은 한 곳에 숨깁니다. 대부분의 클라우드 SDK가 이런 "paginator"를 제공합니다.
- **표 형태의 대용량 데이터는 전용 도구가 낫습니다.** 수천만 행의 집계를 순수 파이썬 제너레이터로 하면 느립니다. [Polars](/courses/python/09-data-libraries/03-polars)의 lazy 실행이나 [DuckDB](/courses/python/09-data-libraries/04-duckdb-arrow)가 같은 "지연 평가" 아이디어를 훨씬 빠르게 구현합니다.

## 정리

- 이터러블은 `iter()`로 이터레이터를 내주고, 이터레이터는 `next()`로 값을 하나씩 내주다가 `StopIteration`으로 끝을 알립니다. `for`는 이 프로토콜 위에서 동작합니다.
- 이터레이터는 한 번 쓰면 끝입니다. 리스트는 순회할 때마다 새 이터레이터를 만듭니다.
- `yield`가 있는 함수는 호출하면 제너레이터 객체를 돌려주고, `next()`마다 다음 `yield`까지 실행했다가 멈춥니다.
- `yield from`은 다른 이터러블·제너레이터에 생성을 위임합니다.
- 제너레이터를 이어 붙이면 한 건씩 흐르는 지연 평가 파이프라인이 되어, 메모리가 일정하고 필요한 만큼만 일합니다. 다만 일회성·지연 실행·예외 전파 시점을 테스트로 고정해야 합니다.

과제에서는 로그 파싱·필터·묶음 제너레이터와 페이지 단위 API를 한 건씩 펼치는 제너레이터를 만듭니다. 채점 구역은 결과뿐 아니라 "끝없는 입력에서도 동작하는가", "필요 이상으로 페이지를 요청하지 않는가"까지 검사합니다. 지연 평가의 이점과 일회성 함정을 함께 확인합니다.

## 다음 강의 예고

이 모듈에서 만든 함수, 데코레이터, 제너레이터가 한 파일에 쌓이기 시작했습니다. 다음 강의 [모듈과 패키지](/courses/python/03-functions-modules/05-modules-packages)에서는 코드를 여러 파일과 폴더로 나누고 `import`로 연결하는 방법, `import`가 실제로 무슨 일을 하는지, 순환 import 같은 함정을 배웁니다.
