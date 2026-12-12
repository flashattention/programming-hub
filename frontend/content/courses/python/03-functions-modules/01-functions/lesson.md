---
title: "함수"
summary: "코드 덩어리에 이름을 붙여 재사용하는 함수를 정의하고 호출하는 방법을 익힙니다. 위치·키워드·기본값 인자와 *args/**kwargs, 키워드 전용 인자로 호출하기 좋은 시그니처를 설계하고, 가변 기본값 함정과 docstring까지 다룹니다."
duration: 45
level: 초급
tags: [python, function, arguments, args, kwargs, docstring]
requiresKey: false
objectives:
  - def와 return으로 값을 돌려주는 함수를 정의하고, print와 return의 차이를 설명할 수 있다
  - 위치·키워드·기본값 인자와 *args/**kwargs가 매개변수에 연결되는 규칙을 설명할 수 있다
  - 키워드 전용(*)·위치 전용(/) 매개변수로 실수하기 어려운 시그니처를 설계할 수 있다
  - 가변 기본값 함정을 알아보고 None 기본값 패턴으로 고칠 수 있다
  - docstring으로 함수의 계약(입력·출력·예외)을 문서화할 수 있다
---

## 왜 필요한가요?

쇼핑몰의 배송비 규칙이 "5만 원 이상 무료, 아니면 3,000원"이라고 해 봅시다. 장바구니 화면, 주문서, 영수증 메일, 관리자 정산 화면에서 모두 이 계산이 필요합니다. 지금까지 배운 방식으로는 같은 `if` 문을 네 군데에 복사해 넣게 됩니다.

어느 날 기준이 "회원은 3만 원 이상 무료"로 바뀝니다. 네 군데 중 세 군데만 고치면, 장바구니에서는 무료였던 배송비가 영수증에는 3,000원으로 찍힙니다. 고객 문의가 들어오고 나서야 빠뜨린 곳을 찾게 됩니다. 이런 버그는 코드가 커질수록 찾기 어려워집니다.

**함수(function)** 는 코드 덩어리에 이름을 붙여 한 곳에 두고, 필요한 곳에서 이름으로 불러 쓰게 해 줍니다. 규칙이 바뀌면 함수 하나만 고치면 됩니다. 함수는 재사용만을 위한 것이 아닙니다. `shipping_fee(total)`이라는 이름은 안에 있는 다섯 줄이 무엇을 하는지 요약해 주므로, 읽는 사람은 세부를 몰라도 흐름을 따라갈 수 있습니다. 이 모듈에서 배울 클로저, 데코레이터, 제너레이터, 모듈은 모두 함수 위에 쌓이는 개념입니다.

## 핵심 개념 1: 정의하고 호출하기

```python
def shipping_fee(total):
    if total >= 50000:
        return 0
    return 3000

fee = shipping_fee(42000)     # 호출: 42000 이 total 에 들어가 실행되고, 돌려준 값이 fee 에 담깁니다
print(fee)                    # 3000
```

- `def 이름(매개변수):`로 **정의**하고, 들여쓴 부분이 함수의 본문입니다. 정의하는 순간에는 본문이 실행되지 않습니다. "이런 함수가 있다"고 등록만 합니다.
- `이름(값)`으로 **호출**하면 그때 본문이 실행됩니다. 정의할 때 쓴 `total`을 **매개변수(parameter)**, 호출할 때 넘긴 `42000`을 **인자(argument)** 라고 부릅니다.
- `return 값`은 함수를 즉시 끝내고 그 값을 호출한 자리로 돌려줍니다. 위에서 `total >= 50000`이면 첫 `return`에서 끝나므로 `else`를 쓰지 않아도 됩니다. 이렇게 조건이 맞으면 일찍 돌려주는 방식을 **조기 반환(early return)** 이라고 하며, 들여쓰기를 얕게 유지해 줍니다.

### return이 없으면 None

`return`을 만나지 않고 본문이 끝나면 함수는 `None`을 돌려줍니다. 가장 흔한 초보자 실수가 여기서 나옵니다.

```python
def fee_wrong(total):
    if total >= 50000:
        print(0)
    else:
        print(3000)

result = fee_wrong(42000)    # 화면에는 3000 이 찍히지만
print(result + 500)          # TypeError: unsupported operand type(s) for +: 'NoneType' and 'int'
```

`print`는 사람에게 **보여 줄** 뿐이고, `return`은 값을 프로그램에 **돌려줍니다**. 다른 코드가 결과를 이어서 써야 한다면 반드시 `return`입니다. 계산하는 함수는 값을 돌려주고, 출력은 그 값을 받은 쪽에서 하는 것이 원칙입니다. 그래야 같은 함수를 화면, 메일, 테스트에서 모두 쓸 수 있습니다.

### 여러 값 돌려주기

`return a, b`라고 쓰면 튜플 하나를 돌려주는 것이고, 받는 쪽에서 [튜플 언패킹](/courses/python/02-data-structures/01-list-tuple)으로 나눠 받습니다.

```python
def split_vat(price):
    supply = round(price / 1.1)
    return supply, price - supply      # (공급가액, 부가세) 튜플

supply, vat = split_vat(11000)          # 10000, 1000
```

돌려주는 값이 서너 개를 넘어가면 순서를 기억하기 어려우므로 딕셔너리나 이름 있는 레코드(namedtuple, dataclass)를 돌려주는 편이 낫습니다.

▶ 오른쪽 IDE의 `examples/01_define_return.py`를 실행해 print와 return의 차이를 확인해 보세요.

## 핵심 개념 2: 인자를 넘기는 방법

### 위치 인자와 키워드 인자

```python
def shipping_fee(total, region, member):
    ...

shipping_fee(42000, "jeju", True)                     # 위치 인자: 순서대로 연결
shipping_fee(total=42000, member=True, region="jeju") # 키워드 인자: 이름으로 연결, 순서 무관
shipping_fee(42000, member=True, region="jeju")       # 섞기: 위치 인자가 반드시 먼저
```

**위치 인자(positional argument)** 는 순서대로 매개변수에 들어가고, **키워드 인자(keyword argument)** 는 `이름=값`으로 짝지어 들어갑니다. 섞어 쓸 때는 위치 인자를 먼저 씁니다. `shipping_fee(total=42000, "jeju")`는 `SyntaxError`입니다.

`shipping_fee(42000, "jeju", True)`만 보고 `True`가 무엇인지 알 수 있을까요? 키워드 인자의 가장 큰 가치는 **호출하는 쪽의 가독성**입니다. 특히 `True`/`False`나 숫자처럼 그 자체로 의미가 드러나지 않는 값은 키워드로 넘기는 습관을 들입니다.

### 기본값

매개변수에 기본값을 주면 호출할 때 생략할 수 있습니다.

```python
def shipping_fee(total, region="domestic", member=False):
    ...

shipping_fee(42000)                  # region="domestic", member=False
shipping_fee(42000, member=True)     # region 은 기본값, member 만 바꿈
```

기본값이 있는 매개변수는 없는 매개변수보다 **뒤에** 와야 합니다(`def f(a=1, b)`는 `SyntaxError`). 대부분의 호출이 같은 값을 쓴다면 기본값으로 두고, 예외적인 경우에만 키워드로 바꾸게 하는 것이 좋은 설계입니다.

### *args와 **kwargs — 개수가 정해지지 않은 인자

```python
def order_total(*prices, discount=0):
    # prices 는 위치 인자를 모두 담은 튜플
    return sum(prices) * (100 - discount) // 100

order_total(12000, 3500, 8000)            # 23500
order_total(12000, 3500, discount=10)     # 13950
order_total()                              # 0 — 빈 튜플
```

매개변수 이름 앞의 `*`는 "남은 위치 인자를 전부 튜플로 모아 달라"는 뜻입니다. `**`는 "남은 키워드 인자를 전부 딕셔너리로 모아 달라"는 뜻입니다.

```python
def log_event(event, **fields):
    pairs = " ".join(f"{k}={v}" for k, v in fields.items())
    return f"[{event}] {pairs}"

log_event("payment", order_id="A1", amount=59000)   # '[payment] order_id=A1 amount=59000'
```

이름은 관례상 `args`, `kwargs`(keyword arguments)를 많이 쓰지만 의미가 드러나는 이름(`prices`, `fields`)이 더 좋습니다. 중요한 것은 별표입니다.

호출할 때도 별표를 쓸 수 있습니다. 이번에는 반대로 **풀어서** 넘깁니다. [별표 언패킹](/courses/python/02-data-structures/03-comprehensions)과 같은 원리입니다.

```python
cart = [12000, 3500, 8000]
options = {"discount": 10}
order_total(*cart, **options)       # order_total(12000, 3500, 8000, discount=10) 과 같음
```

### 인자가 연결되는 순서

매개변수 종류를 모두 쓰면 순서는 다음과 같이 고정됩니다.

```python
def f(pos_only, /, normal, *args, kw_only, **kwargs): ...
```

호출이 들어오면 파이썬은 아래 순서로 매개변수를 채웁니다. 어느 단계에서든 남거나 모자라면 `TypeError`가 나며, 오류 메시지가 어느 단계에서 막혔는지 알려 줍니다.

```mermaid
flowchart TD
    C["호출: f(1, 2, 3, kw_only=4, x=5)"] --> P["① 위치 인자를 앞에서부터<br/>매개변수에 차례로 연결"]
    P --> A["② 남은 위치 인자 → *args 튜플<br/>(*args 가 없으면 TypeError)"]
    A --> K["③ 키워드 인자를 이름으로 연결<br/>(이미 채워졌으면 TypeError: multiple values)"]
    K --> W["④ 남은 키워드 인자 → **kwargs 딕셔너리<br/>(**kwargs 가 없으면 TypeError)"]
    W --> D["⑤ 빈 매개변수는 기본값으로<br/>(기본값도 없으면 TypeError: missing)"]
```

## 핵심 개념 3: 키워드 전용과 위치 전용

### `*` 뒤는 키워드로만

시그니처 중간에 이름 없는 `*`를 두면 그 뒤의 매개변수는 **키워드로만** 넘길 수 있습니다.

```python
def shipping_fee(total, *, region="domestic", member=False):
    ...

shipping_fee(42000, member=True)     # OK
shipping_fee(42000, "jeju", True)    # TypeError: takes 1 positional argument but 3 were given
```

이것은 제약이 아니라 보호 장치입니다. 나중에 `region`과 `member` 사이에 `coupon` 매개변수가 추가되어도, 키워드로만 호출하던 기존 코드는 깨지지 않습니다. 위치로 호출하던 코드가 있었다면 `True`가 조용히 `coupon`에 들어가는 버그가 생겼을 것입니다. **불리언 플래그와 옵션 성격의 매개변수는 키워드 전용으로** 두는 것이 현업의 일반적인 기준입니다.

### `/` 앞은 위치로만

반대로 `/` 앞의 매개변수는 **위치로만** 넘길 수 있습니다. 내장 함수에서 자주 보입니다. `help(len)`을 보면 `len(obj, /)`라고 나오고, 실제로 `len(obj=[1, 2])`는 `TypeError`입니다. 매개변수 이름이 공개 계약의 일부가 되지 않으므로 나중에 이름을 바꿔도 호출하는 쪽이 깨지지 않습니다. 직접 쓸 일은 키워드 전용보다 적지만, 문서에서 `/`를 보았을 때 의미를 알아볼 수 있어야 합니다.

▶ `examples/02_arguments.py`를 실행해 인자 종류별로 어떤 호출이 되고 어떤 호출이 `TypeError`인지 확인해 보세요.

## 핵심 개념 4: 가변 기본값 함정

다음 함수는 주문에 태그를 붙이고, 신규 주문에는 `"new"` 태그를 자동으로 추가합니다.

```python
def tag_order(order_id, tags=[]):
    tags.append("new")
    return {"id": order_id, "tags": tags}

print(tag_order("A1"))   # {'id': 'A1', 'tags': ['new']}
print(tag_order("A2"))   # {'id': 'A2', 'tags': ['new', 'new']}   ← ?!
```

두 번째 주문에 `"new"`가 두 개 붙었습니다. 원인은 **기본값이 `def` 문이 실행될 때 딱 한 번 만들어진다**는 데 있습니다. 호출할 때마다 새 빈 리스트가 만들어지는 것이 아니라, 함수 정의 때 만든 **같은 리스트 객체** 하나를 모든 호출이 나눠 씁니다. 그 리스트는 함수 객체에 붙어 있어서 `tag_order.__defaults__`로 직접 볼 수 있습니다. [리스트와 튜플](/courses/python/02-data-structures/01-list-tuple)에서 본 별칭(aliasing) 문제가 함수 기본값에서 일어나는 것입니다.

더 나쁜 점은 첫 호출의 결과 `{'tags': ['new']}`도 같은 리스트를 가리키므로, 두 번째 호출 뒤에는 첫 주문의 태그도 `['new', 'new']`로 바뀌어 있다는 것입니다. 서버처럼 오래 실행되는 프로그램에서는 요청이 쌓일수록 리스트가 계속 커집니다.

고치는 방법은 관용구로 굳어 있습니다. 기본값을 `None`으로 두고 본문에서 새로 만듭니다.

```python
def tag_order(order_id, tags=None):
    tags = [] if tags is None else list(tags)   # 매 호출마다 새 리스트 (넘겨받은 것도 복사)
    tags.append("new")
    return {"id": order_id, "tags": tags}
```

`list(tags)`로 복사한 데에도 이유가 있습니다. 호출한 쪽이 넘긴 리스트에 함수가 몰래 `"new"`를 추가하면, 호출한 쪽의 데이터가 바뀌는 부작용(side effect)이 생깁니다. 받은 가변 객체를 고쳐야 한다면 복사본을 고치는 것이 안전합니다.

> [!WARNING]
> 리스트·딕셔너리·집합처럼 **가변 객체를 기본값으로 쓰지 않습니다.** `def f(x, cache={})`, `def f(x, seen=set())` 모두 같은 함정입니다. 기본값으로 안전한 것은 숫자·문자열·튜플·`None`·`True`/`False` 같은 불변 객체입니다. `ruff` 같은 린터는 이 패턴을 경고로 잡아 줍니다(B006 규칙).

같은 이유로 "지금 시각"을 기본값으로 쓰는 것도 버그입니다. `def log(msg, at=datetime.now())`의 `at`은 함수를 정의한 시각에 한 번 고정됩니다. 이 경우도 `at=None`으로 두고 본문에서 `datetime.now()`를 부릅니다.

▶ `examples/03_mutable_default.py`를 실행해 기본값 리스트가 호출마다 자라나는 모습과 고친 버전을 비교해 보세요.

## 핵심 개념 5: docstring과 입력 검증

### docstring — 함수의 사용 설명서

함수 본문의 첫 줄에 문자열을 두면 그것이 **docstring**(문서 문자열)이 됩니다.

```python
def shipping_fee(total, *, region="domestic", member=False):
    """주문 금액에 대한 배송비(원)를 돌려준다.

    total 이 기준 금액 이상이면 기본 배송비는 0원이다(회원 3만 원, 비회원 5만 원).
    region="jeju" 이면 기준과 무관하게 추가 배송비 3,000원이 붙는다.
    total 이 0 이하이면 ValueError 를 낸다.
    """
```

docstring은 주석과 달리 실행 중에도 남아 있어서 `help(shipping_fee)`나 `shipping_fee.__doc__`로 볼 수 있고, 편집기가 호출하는 곳에 띄워 줍니다. 쓸 내용은 **무엇을 하는지, 무엇을 받고 돌려주는지, 언제 실패하는지**입니다. 어떻게 구현했는지는 코드가 말해 주므로 반복하지 않습니다. 첫 줄은 한 문장 요약으로 쓰고, 빈 줄 뒤에 자세한 설명을 붙이는 것이 관례(PEP 257)입니다.

### 잘못된 입력은 raise로 알린다

배송비 함수에 `-5000`이 들어오면 어떻게 해야 할까요? 3,000원을 돌려주면 잘못된 데이터가 조용히 다음 단계로 흘러갑니다. 함수가 처리할 수 없는 입력은 **예외를 일으켜** 호출한 쪽에 알립니다.

```python
def shipping_fee(total, *, region="domestic", member=False):
    if total <= 0:
        raise ValueError(f"주문 금액은 0보다 커야 합니다: {total}")
    ...
```

`raise`를 만나면 함수는 그 자리에서 멈추고 오류가 호출한 쪽으로 전달됩니다. 아무도 처리하지 않으면 프로그램이 오류 메시지와 함께 끝납니다. 호출하는 쪽에서 오류를 받아 처리하고 싶다면 `try`/`except`를 씁니다.

```python
try:
    shipping_fee(-5000)
except ValueError as error:
    print("입력 오류:", error)
```

값의 종류는 맞는데 범위가 틀리면 `ValueError`, 종류 자체가 틀리면 `TypeError`가 관례입니다. 예외의 계층과 처리 전략은 [예외와 컨텍스트 매니저](/courses/python/05-robust-code/01-exceptions-context)에서 자세히 다룹니다. 이 모듈에서는 "처리할 수 없는 입력에는 `raise`"와 "`try`/`except`로 받는다" 정도면 충분합니다.

> [!TIP]
> 매개변수와 반환값에 `def shipping_fee(total: int, *, member: bool = False) -> int:`처럼 **타입 힌트**를 적을 수 있습니다. 실행에는 영향이 없지만 편집기와 타입 검사기가 잘못된 호출을 미리 잡아 줍니다. [타입 힌트](/courses/python/05-robust-code/02-type-hints) 강의에서 본격적으로 다룹니다.

## 실무에서는

- **한 함수는 한 가지 일을 합니다.** 이름에 "그리고"가 들어가야 설명된다면(`계산하고_저장하고_메일보내기`) 나눌 때입니다. 계산하는 함수와 출력·저장하는 함수를 나누면 계산 함수는 입력만 주면 결과를 확인할 수 있어 테스트가 쉬워집니다.
- **매개변수가 대여섯 개를 넘으면 설계를 다시 봅니다.** 함께 다니는 값들은 딕셔너리나 레코드 하나로 묶고, 옵션은 키워드 전용으로 뒤로 보냅니다.
- **`**kwargs`는 받은 것을 그대로 다른 함수에 넘길 때 씁니다.** 모든 옵션을 `**kwargs`로 받으면 오타(`dicount=10`)가 오류 없이 무시되고, 편집기 자동 완성도 동작하지 않습니다. 받을 옵션을 알고 있다면 이름을 적은 매개변수가 낫습니다.
- **받은 가변 객체를 함부로 고치지 않습니다.** 고쳐야 한다면 복사본을 고쳐 돌려주거나, 고친다는 사실을 이름과 docstring에 드러냅니다(`list.sort`가 `None`을 돌려주는 것도 "제자리에서 고쳤다"는 신호입니다).
- **조용히 틀린 값을 돌려주기보다 크게 실패합니다.** 잘못된 입력에 그럴듯한 기본값을 돌려주면 버그가 몇 단계 뒤에서 엉뚱한 모습으로 나타납니다.

## 정리

- `def`로 정의하고 `이름(인자)`로 호출합니다. `return`이 없으면 `None`을 돌려줍니다. 결과를 이어 쓰려면 `print`가 아니라 `return`입니다.
- 위치 인자는 순서로, 키워드 인자는 이름으로 연결됩니다. `*args`는 남은 위치 인자를 튜플로, `**kwargs`는 남은 키워드 인자를 딕셔너리로 모읍니다.
- `*` 뒤는 키워드 전용, `/` 앞은 위치 전용입니다. 플래그와 옵션은 키워드 전용으로 둡니다.
- 기본값은 `def` 실행 때 한 번만 만들어집니다. 가변 기본값 대신 `None`을 쓰고 본문에서 새로 만듭니다.
- docstring에 계약을 적고, 처리할 수 없는 입력은 `raise ValueError(...)`로 알립니다.

과제에서는 배송비·주문 합계·태그 함수를 완성합니다. 채점 구역이 경계값을 포함한 여러 입력으로 함수를 호출하므로, 결과를 직접 써넣어서는 통과할 수 없습니다.

## 다음 강의 예고

함수 안에서 만든 변수는 함수 밖에서 보이지 않습니다. 그렇다면 함수 안에서 바깥 변수를 읽거나 바꾸려면 어떻게 될까요? 다음 강의 [스코프와 클로저](/courses/python/03-functions-modules/02-scope-closures)에서는 이름을 찾는 규칙(LEGB)과, 함수를 값처럼 넘기고 돌려주는 일급 함수, 바깥 변수를 기억하는 클로저를 배웁니다.
