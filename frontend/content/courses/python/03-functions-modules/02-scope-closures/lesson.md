---
title: "스코프와 클로저"
summary: "파이썬이 이름을 찾는 규칙(LEGB)과, 함수 안에서 바깥 변수를 바꿀 때 필요한 nonlocal·global을 익힙니다. 함수를 값처럼 넘기고 돌려주는 일급 함수, 바깥 변수를 기억하는 클로저, lambda와 functools.partial로 '설정이 들어간 함수'를 만드는 방법을 배웁니다."
duration: 45
level: 초급
tags: [python, scope, closure, nonlocal, lambda, partial]
requiresKey: false
objectives:
  - LEGB 규칙으로 어떤 이름이 어느 스코프에서 찾아지는지 예측할 수 있다
  - UnboundLocalError가 나는 이유를 설명하고 nonlocal로 고칠 수 있다
  - 함수를 인자로 넘기고 반환하는 일급 함수와 디스패치 딕셔너리를 쓸 수 있다
  - 클로저로 설정값을 기억하는 함수를 만들고, 반복문 안 클로저의 늦은 바인딩 함정을 피할 수 있다
  - lambda와 functools.partial을 언제 쓰고 언제 피할지 판단할 수 있다
---

## 왜 필요한가요?

주문 번호를 `ORD-0001`, `ORD-0002`처럼 차례로 발급하는 함수를 만든다고 해 봅시다. 마지막 번호를 어딘가에 기억해야 합니다. 함수 밖에 `last = 0`을 두고 함수 안에서 `last += 1`을 하면 될 것 같지만, 실행해 보면 이런 오류가 납니다.

```text
UnboundLocalError: cannot access local variable 'last' where it is not associated with a value
```

바로 위에 `last = 0`이 있는데 왜 "값이 없다"고 할까요? 이 오류를 이해하려면 파이썬이 **이름을 어디서 찾는지**, 즉 **스코프(scope)** 규칙을 알아야 합니다.

스코프를 이해하면 그 위에서 아주 강력한 도구 하나를 얻습니다. 쿠폰마다 할인율이 다른 할인 함수, 고객 등급마다 기준이 다른 검증 함수처럼 **설정값이 들어 있는 함수**를 찍어 내는 것입니다. 이것이 **클로저(closure)** 이고, 다음 강의의 데코레이터가 바로 이 원리로 동작합니다.

## 핵심 개념 1: LEGB — 이름을 찾는 순서

코드에서 이름(변수, 함수 이름 등)을 쓰면 파이썬은 네 겹의 스코프를 안쪽부터 차례로 뒤집니다.

```mermaid
flowchart LR
    L["L · Local<br/>지금 실행 중인 함수 안"] -->|없으면| E["E · Enclosing<br/>감싸고 있는 바깥 함수"]
    E -->|없으면| G["G · Global<br/>이 파일(모듈)의 최상위"]
    G -->|없으면| B["B · Built-in<br/>len, print, sum 같은 내장 이름"]
    B -->|없으면| X["NameError"]
```

```python
rate = 10                      # G: 모듈 최상위

def make_report():
    title = "일일 매출"         # E: make_report 의 지역 = 안쪽 함수에게는 Enclosing
    def line(amount):
        discounted = amount * (100 - rate) // 100   # amount, discounted: L / rate: G
        return f"{title}: {discounted:,}원"          # title: E
    return line(59000)

print(len(make_report()))      # len: B
```

- **지역(Local)**: 함수 안에서 **값을 대입한** 이름과 매개변수입니다. 호출이 끝나면 사라지고, 호출할 때마다 새로 만들어집니다. 그래서 함수 안의 변수는 밖에서 보이지 않습니다.
- **감싸는(Enclosing)**: 함수 안에 또 함수를 정의했을 때, 안쪽 함수 입장에서 바깥 함수의 지역 변수입니다.
- **전역(Global)**: 파일의 맨 바깥에서 만든 이름입니다. 파이썬에서 "전역"은 프로그램 전체가 아니라 **그 모듈(파일) 하나**의 범위입니다.
- **내장(Built-in)**: 어디서나 쓸 수 있는 `len`, `print`, `sum`, `list` 같은 이름입니다.

`if`, `for`, `while`은 스코프를 만들지 않는다는 점도 알아 둡니다. `for` 안에서 만든 변수는 반복이 끝난 뒤에도 남아 있습니다. 스코프를 만드는 것은 함수(그리고 다음 모듈의 클래스)뿐입니다.

### 흔한 실수: 내장 이름 가리기

```python
list = ["A1", "A2"]           # 전역에 list 라는 이름을 만들어 버림
orders = list(range(3))       # TypeError: 'list' object is not callable
```

LEGB에서 전역(G)이 내장(B)보다 먼저 찾아지므로, 전역에 만든 `list`가 내장 함수 `list`를 **가립니다(shadowing)**. `list`, `dict`, `id`, `type`, `input`, `sum`, `max`는 변수 이름으로 쓰고 싶어지는 대표적인 내장 이름입니다. `order_list`, `order_id`, `total`처럼 의미 있는 이름을 씁니다.

## 핵심 개념 2: 대입하면 지역 — global과 nonlocal

이제 처음의 오류를 설명할 수 있습니다.

```python
last = 0

def next_order_id():
    last += 1                 # UnboundLocalError
    return f"ORD-{last:04d}"
```

파이썬은 함수를 **실행하기 전에**, 함수 본문 어디든 `last = ...`(또는 `+=`) 같은 대입이 있으면 `last`를 **그 함수의 지역 변수**로 정해 둡니다. 따라서 `last += 1`의 `last`는 전역의 `last`가 아니라 아직 값이 없는 지역 변수이고, 값을 읽으려는 순간 오류가 납니다. 규칙을 한 줄로 줄이면 이렇습니다.

> **읽기만 하면 바깥에서 찾고, 대입하면 지역이 된다.**

바깥 변수에 대입하려면 선언으로 의도를 밝힙니다.

| 선언 | 의미 | 대상 |
|---|---|---|
| `global name` | 이 이름은 모듈 최상위의 것이다 | 전역 변수 |
| `nonlocal name` | 이 이름은 감싸는 함수의 것이다 | 바깥 함수의 지역 변수 |

```python
def make_order_counter():
    last = 0
    def next_order_id():
        nonlocal last          # 바깥 함수의 last 를 쓰겠다
        last += 1
        return f"ORD-{last:04d}"
    return next_order_id
```

`global`은 쓰지 않는 것이 좋습니다. 어느 함수가 언제 전역 값을 바꾸는지 추적하기 어렵고, 테스트할 때마다 값을 초기화해야 하며, 여러 스레드가 동시에 바꾸면 결과가 어긋납니다. 위처럼 상태를 함수 안에 가두는 방법이 다음 절의 클로저입니다.

한 가지 구분할 것이 있습니다. **이름에 대입하는 것**과 **객체를 고치는 것**은 다릅니다. 바깥의 딕셔너리에 `counts[key] += 1`을 하는 것은 `counts`라는 이름에 새 값을 대입하는 것이 아니라 `counts`가 가리키는 객체 안을 고치는 것이므로 `nonlocal` 없이도 동작합니다.

▶ 오른쪽 IDE의 `examples/01_legb.py`를 실행해 LEGB 순서, 내장 이름 가리기, `UnboundLocalError`와 `nonlocal`을 확인해 보세요.

## 핵심 개념 3: 일급 함수 — 함수도 값이다

파이썬에서 함수는 숫자나 문자열처럼 **값(객체)** 입니다. 이를 **일급 함수(first-class function)** 라고 합니다. 그래서 함수로 다음 일을 모두 할 수 있습니다.

```python
def krw(amount):
    return f"{amount:,}원"

fmt = krw                         # 1) 변수에 담기 (괄호가 없으면 호출이 아니라 함수 자체)
print(fmt(59000))                 # '59,000원'

def render(amounts, formatter):   # 2) 인자로 넘기기
    return [formatter(a) for a in amounts]

render([59000, 4500], krw)        # ['59,000원', '4,500원']
```

[정렬](/courses/python/02-data-structures/04-sorting-slicing)에서 쓴 `sorted(orders, key=len)`, [collections](/courses/python/02-data-structures/05-collections-itertools)의 `defaultdict(list)`가 모두 함수 자체를 넘긴 것이었습니다. 받은 쪽이 필요할 때 그 함수를 호출합니다.

함수를 딕셔너리에 담으면 긴 `if`/`elif` 사슬을 표로 바꿀 수 있습니다. 이를 **디스패치 테이블(dispatch table)** 이라고 합니다.

```python
def handle_paid(order): ...
def handle_cancelled(order): ...
def handle_refunded(order): ...

HANDLERS = {
    "paid": handle_paid,
    "cancelled": handle_cancelled,
    "refunded": handle_refunded,
}

def on_event(status, order):
    handler = HANDLERS.get(status)
    if handler is None:
        raise ValueError(f"모르는 상태: {status}")
    return handler(order)
```

상태가 추가되면 딕셔너리에 한 줄만 더하면 됩니다. 웹 프레임워크의 라우팅(URL → 처리 함수), 명령줄 도구의 하위 명령, 이벤트 처리기가 모두 이 구조입니다.

## 핵심 개념 4: 클로저 — 바깥 변수를 기억하는 함수

3) 함수는 **반환값**이 될 수도 있습니다. 함수 안에서 함수를 만들어 돌려주면 재미있는 일이 생깁니다.

```python
def make_discount(rate):
    def apply(price):
        return price * (100 - rate) // 100     # rate 는 바깥 함수의 지역 변수
    return apply

welcome10 = make_discount(10)
vip25 = make_discount(25)

welcome10(20000)    # 18000
vip25(20000)        # 15000
```

`make_discount(10)` 호출은 이미 끝났고, 원래라면 지역 변수 `rate`도 사라져야 합니다. 그런데 `welcome10`은 여전히 `rate=10`을 알고 있습니다. 안쪽 함수가 바깥 변수를 참조하면, 파이썬은 그 변수를 함수 객체에 함께 붙여 둡니다. 이렇게 **자신이 만들어진 환경의 변수를 기억하는 함수**를 클로저라고 합니다. 기억하는 변수는 `welcome10.__closure__`에서 직접 볼 수 있습니다.

클로저는 "설정을 한 번 받아 두고, 실제 일은 나중에 여러 번 하는" 상황에 맞습니다. 쿠폰별 할인 함수, 등급별 검증 함수, 위의 주문 번호 발급기처럼 **상태를 가진 함수**가 예입니다. `make_order_counter()`를 두 번 부르면 서로 독립된 번호 발급기 두 개가 생깁니다. 각자 자기 `last`를 가지기 때문입니다.

### 함정: 반복문 안의 클로저와 늦은 바인딩

```python
rates = [10, 20, 30]
discounts = []
for rate in rates:
    def apply(price):
        return price * (100 - rate) // 100
    discounts.append(apply)

print([d(10000) for d in discounts])     # [7000, 7000, 7000]  ← 9000, 8000, 7000 이 아니다!
```

클로저는 변수의 **값**이 아니라 **변수 자체**를 기억합니다. 세 함수 모두 같은 변수 `rate`를 보고 있고, 값은 함수를 **호출하는 시점**에 읽습니다. 호출할 때 반복은 이미 끝나 `rate`는 30입니다. 이를 **늦은 바인딩(late binding)** 이라고 합니다.

해결책은 반복마다 값을 고정하는 것입니다. 가장 깔끔한 방법은 클로저를 만드는 함수를 따로 두는 것입니다. 호출할 때마다 새 지역 변수가 생기기 때문입니다.

```python
discounts = [make_discount(rate) for rate in rates]   # [9000, 8000, 7000]
```

기본값을 이용하는 관용구(`def apply(price, rate=rate):`)도 자주 보입니다. 기본값은 `def`가 실행될 때 평가된다는 지난 강의의 성질을 이용한 것입니다. 다만 호출하는 쪽에서 `rate`를 덮어쓸 수 있다는 단점이 있습니다.

▶ `examples/02_closures.py`를 실행해 클로저가 기억하는 값, 독립된 카운터, 늦은 바인딩 함정을 확인해 보세요.

## 핵심 개념 5: lambda와 functools.partial

### lambda — 이름 없는 한 줄 함수

```python
sorted(orders, key=lambda order: order["amount"])
```

`lambda 매개변수: 식`은 식 하나를 돌려주는 함수를 그 자리에서 만듭니다. `def`로 쓴 함수와 똑같은 함수 객체이고, 차이는 이름이 없고(`<lambda>`) 본문에 **식 하나**만 올 수 있다는 것뿐입니다. `if` 문이나 대입은 쓸 수 없습니다.

lambda는 `key=`처럼 **다른 함수에 잠깐 넘기는 짧은 함수**에 씁니다. 반대로 다음 경우에는 `def`를 씁니다.

- `discount = lambda p: p * 0.9`처럼 **이름에 대입할 거라면** `def`가 낫습니다. 오류 추적(traceback)에 `<lambda>` 대신 진짜 이름이 나오고, docstring을 달 수 있습니다. 린터도 이 패턴을 경고합니다(PEP 8, ruff E731).
- 식이 길어져 한눈에 읽히지 않으면 이름을 붙일 때입니다.
- 단순히 키나 인덱스를 꺼내는 것이라면 [정렬](/courses/python/02-data-structures/04-sorting-slicing)에서 본 `operator.itemgetter`, `attrgetter`가 더 빠르고 명확합니다.

lambda도 클로저이므로 반복문 안에서 만들면 같은 늦은 바인딩 함정에 빠집니다.

### functools.partial — 인자 일부를 미리 채운 함수

```python
from functools import partial

def shipping_fee(total, *, region="domestic", member=False): ...

jeju_fee = partial(shipping_fee, region="jeju")
jeju_fee(42000)                    # shipping_fee(42000, region="jeju") 와 같음
jeju_fee(42000, member=True)       # 나중에 넘긴 인자가 더해짐
```

`partial(함수, 인자들...)`은 일부 인자를 고정한 새 호출 가능 객체를 돌려줍니다. 앞의 `make_discount`처럼 클로저를 직접 짜도 되지만, "기존 함수에 인자 몇 개만 고정"하는 것이라면 `partial`이 의도를 더 분명히 보여 줍니다. 고정한 내용은 `jeju_fee.func`, `jeju_fee.keywords`로 확인할 수 있어서 디버깅도 쉽습니다. 파이썬 3.14에서는 `functools.Placeholder`로 앞쪽이 아닌 중간 위치 인자를 비워 두고 고정하는 것도 가능해졌습니다.

| 하고 싶은 일 | 도구 |
|---|---|
| `key=`에 넘길 짧은 계산 | `lambda` (키 꺼내기만이면 `itemgetter`) |
| 기존 함수의 인자 일부를 고정 | `functools.partial` |
| 설정과 함께 상태·로직이 있는 함수 | 클로저 (`def` 안의 `def`) |
| 이름 붙여 여러 곳에서 쓸 함수 | `def` |

▶ `examples/03_lambda_partial.py`를 실행해 lambda·partial·디스패치 테이블을 확인해 보세요.

## 실무에서는

- **전역 상태 대신 클로저나 인자로 넘깁니다.** 전역 변수를 바꾸는 함수는 호출 순서에 따라 결과가 달라지고, 테스트마다 초기화가 필요합니다. 상태가 필요하면 클로저 안에 가두거나, 상태와 메서드를 함께 묶는 클래스로 만듭니다. 상태가 여럿이고 메서드가 늘어나면 클래스가 맞습니다([클래스 기초](/courses/python/04-oop-data-model/01-classes)).
- **모듈 최상위의 상수는 괜찮습니다.** `VAT_RATE = 10`, `HANDLERS = {...}`처럼 읽기만 하는 전역은 흔하고 바람직합니다. 대문자 이름은 "바꾸지 않는다"는 관례입니다.
- **콜백(callback)을 반복문에서 등록할 때 늦은 바인딩을 의심합니다.** 버튼마다, URL마다, 작업마다 함수를 등록했는데 모두 마지막 값으로 동작한다면 십중팔구 이 함정입니다.
- **클로저는 메모리에 값을 붙잡아 둡니다.** 큰 데이터를 참조하는 클로저를 오래 보관하면 그 데이터도 해제되지 않습니다. 필요한 값만 꺼내 넘기는 습관이 좋습니다.

## 정리

- 이름은 Local → Enclosing → Global → Built-in 순서로 찾습니다. 내장 이름을 변수로 쓰면 가려집니다.
- 함수 안에서 **대입한** 이름은 지역입니다. 바깥 변수에 대입하려면 `nonlocal`(감싸는 함수) 또는 `global`(모듈)을 선언합니다. 객체 안을 고치는 것은 대입이 아닙니다.
- 함수는 값입니다. 변수에 담고, 인자로 넘기고, 딕셔너리에 담아 디스패치 테이블을 만듭니다.
- 클로저는 바깥 변수를 기억하는 함수입니다. 변수는 호출 시점에 읽히므로(늦은 바인딩) 반복문 안에서는 팩토리 함수로 값을 고정합니다.
- `lambda`는 잠깐 넘기는 짧은 식, `partial`은 인자 고정, 이름을 붙일 함수는 `def`입니다.

과제에서는 주문 번호 발급기, 상한이 있는 할인 함수 팩토리, 늦은 바인딩 버그 수정, `partial`과 디스패치 테이블을 구현합니다.

## 다음 강의 예고

"함수를 받아 함수를 돌려주는 함수"를 만들 수 있게 되었습니다. 이것을 한 단계 더 밀고 나가면, 기존 함수를 고치지 않고 앞뒤에 로그·시간 측정·재시도 같은 기능을 덧씌울 수 있습니다. 다음 강의 [데코레이터](/courses/python/03-functions-modules/03-decorators)에서 `@` 문법의 정체와 실전 데코레이터를 직접 만들어 봅니다.
