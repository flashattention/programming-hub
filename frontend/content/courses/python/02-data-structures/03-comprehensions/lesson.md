---
title: "컴프리헨션과 언패킹"
summary: "반복문으로 리스트·딕셔너리·집합을 만드는 패턴을 한 줄로 표현하는 컴프리헨션을 익힙니다. 값을 필요할 때 하나씩 만드는 제너레이터 표현식과 지연 평가, 나머지를 한꺼번에 받는 별표 언패킹까지 다룹니다."
duration: 40
level: 초급
tags: [python, comprehension, generator-expression, unpacking]
requiresKey: false
objectives:
  - for 문으로 쓴 변환·필터 코드를 리스트 컴프리헨션으로 바꿀 수 있다
  - 딕셔너리·집합 컴프리헨션으로 색인과 고유값 묶음을 만들 수 있다
  - 제너레이터 표현식과 리스트 컴프리헨션의 차이(지연 평가, 일회성)를 설명할 수 있다
  - 별표 언패킹으로 시퀀스를 나누고 합칠 수 있다
  - 컴프리헨션을 쓰지 말아야 할 경우를 판단할 수 있다
---

## 왜 필요한가요?

지난 세 강의에서 같은 모양의 코드를 여러 번 썼습니다.

```python
in_stock_names = []
for name, category, price, stock in inventory:
    if stock > 0:
        in_stock_names.append(name)
```

빈 리스트를 만들고, 반복하고, 조건을 검사하고, `append`합니다. 하려는 일은 "재고가 있는 상품의 이름들"이라는 한 문장인데 코드는 네 줄이고, 읽는 사람은 네 줄을 다 읽은 뒤에야 그 문장을 재구성할 수 있습니다.

**컴프리헨션(comprehension)** 은 이 패턴을 한 줄로 씁니다.

```python
in_stock_names = [name for name, category, price, stock in inventory if stock > 0]
```

줄 수가 줄어드는 것보다 중요한 효과는 **의도가 먼저 보인다**는 점입니다. 대괄호로 시작하니 "리스트를 만든다"는 것을, 첫 단어로 "이름을 담는다"는 것을 바로 알 수 있습니다. 파이썬 코드베이스 어디를 열어도 나오는 문법이므로 쓰기 전에 읽을 줄부터 알아야 합니다.

## 핵심 개념 1: 리스트 컴프리헨션

기본 형태는 `[표현식 for 변수 in 묶음]`이고, 뒤에 `if 조건`을 붙여 걸러 낼 수 있습니다.

```python
prices = [36000, 12000, 58000, 9000]

with_vat = [price * 11 // 10 for price in prices]            # 변환
big = [price for price in prices if price >= 30000]          # 필터
big_with_vat = [price * 11 // 10 for price in prices if price >= 30000]   # 필터 + 변환
```

반복문과의 대응 관계를 그림으로 보면 외우지 않아도 읽을 수 있습니다.

```mermaid
flowchart LR
    subgraph loop["for 문"]
        direction TB
        A1["result = []"] --> A2["for price in prices:"]
        A2 --> A3["if price >= 30000:"]
        A3 --> A4["result.append(price * 11 // 10)"]
    end
    subgraph comp["컴프리헨션"]
        direction TB
        B1["[ price * 11 // 10"] --> B2["for price in prices"]
        B2 --> B3["if price >= 30000 ]"]
    end
    A4 -. "append 하는 식이 맨 앞으로" .-> B1
    A2 -. "for 는 그대로" .-> B2
    A3 -. "if 도 그대로 (뒤에)" .-> B3
```

`for`와 `if`는 반복문에 쓴 순서 그대로 이어 적고, `append`에 넣던 식만 맨 앞으로 옮깁니다. 읽을 때는 가운데의 `for`부터 읽고("prices의 각 price에 대해"), `if`를 읽고("3만 원 이상이면"), 마지막에 맨 앞을 읽으면("부가세를 더한 값을 담는다") 자연스럽습니다.

### if의 두 가지 위치

초보자가 가장 헷갈리는 부분입니다. `if`는 위치에 따라 역할이 다릅니다.

```python
# 뒤의 if: 필터 — 조건에 맞는 것만 남깁니다. 결과의 개수가 줄어듭니다
[price for price in prices if price >= 30000]                # [36000, 58000]

# 앞의 if-else: 조건 표현식 — 모든 항목을 남기되 값을 고릅니다. 개수가 그대로입니다
["대형" if price >= 30000 else "일반" for price in prices]    # ['대형', '일반', '대형', '일반']
```

뒤의 `if`는 컴프리헨션 문법의 일부이고 `else`를 붙일 수 없습니다. 앞의 `if-else`는 [조건과 반복](/courses/python/01-getting-started/04-control-flow)에서 본 조건 표현식(`A if 조건 else B`)이 표현식 자리에 들어간 것뿐입니다. "걸러 낼 것인가, 바꿀 것인가"로 구분하면 됩니다.

### 중첩 for

`for`를 두 번 쓸 수 있고, 순서는 중첩 반복문을 쓸 때와 같습니다(바깥이 먼저).

```python
variants = [f"{size}-{color}" for size in ["S", "M"] for color in ["black", "white"]]
# ['S-black', 'S-white', 'M-black', 'M-white']
```

리스트의 리스트를 한 겹으로 펴는 것도 같은 구조입니다. `[item for row in table for item in row]`는 "table의 각 row에 대해, row의 각 item을" 담습니다.

컴프리헨션 안의 변수(`price`, `size`)는 **컴프리헨션 안에서만** 존재합니다. `for` 문의 반복 변수가 반복이 끝난 뒤에도 남아 있던 것과 달리 바깥으로 새지 않으며, 바깥에 같은 이름의 변수가 있어도 덮어쓰지 않습니다.

▶ 오른쪽 IDE의 `examples/01_list_comp.py`를 실행해 반복문 버전과 컴프리헨션 버전의 결과가 같은지 확인해 보세요.

## 핵심 개념 2: 딕셔너리·집합 컴프리헨션

괄호를 중괄호로 바꾸면 딕셔너리와 집합도 같은 방식으로 만듭니다. `키: 값` 형태면 딕셔너리, 값만 있으면 집합입니다.

```python
inventory = [("키보드", "전자", 59000, 12), ("노트", "문구", 3000, 40), ("마우스", "전자", 25000, 0)]

price_by_name = {name: price for name, _, price, _ in inventory}
# {'키보드': 59000, '노트': 3000, '마우스': 25000}

categories = {category for _, category, _, _ in inventory}
# {'전자', '문구'} — 중복은 자동으로 사라집니다
```

실무에서 자주 쓰는 형태 세 가지를 익혀 둡니다.

```python
# 1) 조회용 색인: 리스트를 한 번 돌아 딕셔너리로 만들어 두면 이후 조회가 즉시 끝납니다
order_by_id = {order["id"]: order for order in orders}

# 2) 기존 딕셔너리 걸러 내기·바꾸기: items() 와 함께
on_sale = {name: price * 9 // 10 for name, price in price_by_name.items() if price >= 10000}

# 3) 두 목록을 키와 값으로 짝짓기
stock_by_name = {name: stock for name, stock in zip(names, stocks)}    # dict(zip(names, stocks)) 도 같습니다
```

딕셔너리 컴프리헨션에서 같은 키가 여러 번 나오면 **마지막 값**이 남습니다. 딕셔너리에 같은 키로 다시 대입하면 덮어써지는 것과 같은 이치입니다. 키가 유일하지 않은 데이터(한 고객의 주문 여러 건)를 색인으로 만들면 조용히 데이터가 줄어들므로, 그런 경우에는 지난 강의의 그룹핑 패턴을 써야 합니다.

## 핵심 개념 3: 제너레이터 표현식 — 필요할 때 하나씩

대괄호 대신 **소괄호**를 쓰면 리스트가 아니라 **제너레이터(generator)** 가 만들어집니다.

```python
squares_list = [n * n for n in range(1_000_000)]    # 100만 개의 값을 지금 다 만들어 메모리에 올림
squares_gen = (n * n for n in range(1_000_000))     # 아직 아무것도 계산하지 않음
```

리스트 컴프리헨션은 모든 값을 즉시 계산해 리스트에 담습니다. 제너레이터 표현식은 "값을 만드는 방법"만 기억하고 있다가 누군가 다음 값을 달라고 할 때마다 **하나씩** 계산합니다. 이를 **지연 평가(lazy evaluation)** 라고 합니다.

| | 리스트 컴프리헨션 `[...]` | 제너레이터 표현식 `(...)` |
|---|---|---|
| 계산 시점 | 만드는 즉시 전부 | 꺼낼 때마다 하나씩 |
| 메모리 | 항목 수에 비례 | 항목 수와 무관하게 작음 |
| 여러 번 순회 | 가능 | **한 번만** 가능 |
| `len()`, 인덱싱 | 가능 | 불가능 |

가장 흔한 용도는 `sum`, `max`, `min`, `any`, `all`, `join`처럼 **값을 하나씩 받아 소비하는 함수**에 넘기는 것입니다. 함수 호출의 괄호가 이미 있으므로 괄호를 겹쳐 쓰지 않아도 됩니다.

```python
stock_value = sum(price * stock for _, _, price, stock in inventory)
has_sold_out = any(stock == 0 for _, _, _, stock in inventory)
line = ", ".join(name for name, _, _, _ in inventory)
```

`sum([...])`처럼 대괄호를 넣어도 결과는 같지만, 합계를 내려고 중간 리스트를 통째로 만들었다가 버리게 됩니다. 데이터가 작으면 차이가 없고 수백만 건이면 메모리 사용량이 크게 달라집니다.

주의할 점은 **일회성**입니다.

```python
big = (price for price in prices if price >= 30000)
print(sum(big))       # 94000
print(sum(big))       # 0 — 이미 다 꺼내서 비어 있습니다. 오류도 나지 않습니다
```

한 번 끝까지 꺼낸 제너레이터는 다시 쓸 수 없습니다. 결과를 두 번 이상 쓰거나, 개수를 세거나, 인덱스로 접근해야 한다면 리스트로 만듭니다. 판단 기준은 "결과를 보관할 것인가, 흘려보내며 한 번 쓸 것인가"입니다.

> [!NOTE]
> 소괄호로 감싼다고 "튜플 컴프리헨션"이 되지는 않습니다. `(x for x in items)`는 제너레이터입니다. 튜플이 필요하면 `tuple(x for x in items)`로 씁니다. 제너레이터의 동작 원리와 직접 만드는 방법은 [이터레이터와 제너레이터](/courses/python/03-functions-modules/04-iterators-generators)에서 자세히 다룹니다.

▶ `examples/02_dict_set_gen.py`를 실행해 딕셔너리·집합 컴프리헨션과, 리스트와 제너레이터의 메모리 크기 차이를 확인해 보세요.

## 핵심 개념 4: 별표 언패킹

[리스트와 튜플](/courses/python/02-data-structures/01-list-tuple)에서 배운 언패킹은 왼쪽 이름의 수와 오른쪽 항목의 수가 같아야 했습니다. 이름 하나에 별표(`*`)를 붙이면 그 이름이 **나머지 전부**를 리스트로 받습니다.

```python
table = [["id", "name", "amount"], ["A1", "kim", "59000"], ["A2", "lee", "4500"], ["A3", "park", "289000"]]

header, *rows = table           # 첫 줄은 header, 나머지는 rows (리스트)
first, *middle, last = rows     # 처음과 끝을 떼고 가운데를 모음
oldest, *_ = rows               # 첫 항목만 필요할 때
```

별표 이름은 한 번만 쓸 수 있고, 받을 것이 없으면 빈 리스트가 됩니다. CSV 파일의 머리글 줄과 데이터 줄을 나누는 `header, *rows = table`은 실무에서 그대로 쓰는 표현입니다. `table[0]`, `table[1:]`로 써도 되지만 언패킹 쪽이 의도를 이름으로 드러냅니다. 반복문에서도 쓸 수 있습니다.

```python
records = [("kim", 90, 85, 77), ("lee", 60, 95)]
for name, *scores in records:           # 사람마다 점수 개수가 달라도 됩니다
    print(name, sum(scores) / len(scores))
```

별표는 반대 방향, 곧 **풀어 넣기**에도 씁니다. 리스트나 튜플 리터럴 안에서 `*묶음`은 그 항목들을 그 자리에 펼칩니다. 딕셔너리에는 별표 두 개(`**`)를 씁니다.

```python
morning = ["A1", "A2"]
afternoon = ["B1"]
all_ids = [*morning, *afternoon, "C1"]           # ['A1', 'A2', 'B1', 'C1']

defaults = {"theme": "light", "page_size": 20}
overrides = {"theme": "dark"}
settings = {**defaults, **overrides}             # {'theme': 'dark', 'page_size': 20} — 뒤쪽이 이깁니다

print(*all_ids, sep=" / ")                       # print("A1", "A2", "B1", "C1", sep=" / ") 와 같습니다
```

마지막 줄처럼 함수를 호출할 때 `*묶음`을 쓰면 항목들이 각각의 인자로 풀려 들어갑니다. 함수 쪽에서 이를 받는 문법(`*args`, `**kwargs`)은 [함수](/courses/python/03-functions-modules/01-functions) 강의에서 배웁니다.

▶ `examples/03_star_unpacking.py`를 실행해 보세요.

## 쓰지 말아야 할 때

컴프리헨션은 "기존 묶음에서 새 묶음을 만든다"는 한 가지 일을 위한 문법입니다. 다음 경우에는 평범한 `for` 문이 낫습니다.

- **결과를 쓰지 않을 때.** `[print(x) for x in items]`는 동작은 하지만, 출력이 목적인데 `None`으로 가득 찬 리스트를 만들고 버립니다. 읽는 사람은 "이 리스트를 어디에 쓰지?" 하고 찾게 됩니다. 무언가를 **만드는** 것이 아니라 **하는** 것이 목적이면 `for` 문입니다.
- **한 줄에 다 들어가지 않을 때.** `for` 두 개에 `if` 두 개, 조건 표현식까지 섞이면 한 줄짜리 수수께끼가 됩니다. 기준은 느슨하게 "소리 내어 한 문장으로 읽을 수 있는가"입니다. 안 되면 반복문으로 풀거나 중간 결과에 이름을 붙여 두 단계로 나눕니다.
- **중간에 멈춰야 하거나 여러 결과를 동시에 누적할 때.** 컴프리헨션에는 `break`가 없고, 합계와 개수와 목록을 한 번의 순회로 함께 만드는 일도 맞지 않습니다.
- **단계마다 값을 확인해야 할 때.** 반복문에는 중간에 `print`를 넣기 쉽습니다. 로직이 아직 불확실하면 반복문으로 먼저 쓰고, 동작을 확인한 뒤 컴프리헨션으로 줄여도 늦지 않습니다.

> [!TIP]
> 긴 컴프리헨션은 여러 줄로 나눠 써도 됩니다. 괄호 안에서는 줄을 자유롭게 바꿀 수 있습니다. 표현식, `for`, `if`를 각각 한 줄씩 쓰면 구조가 그대로 보입니다.

## 실무에서는

- **변환 없이 복사만 하는 컴프리헨션은 쓰지 않습니다.** `[x for x in items]`는 `list(items)`로, `{k: v for k, v in pairs}`는 `dict(pairs)`로 쓰는 편이 의도가 분명합니다.
- **조회를 반복하기 전에 색인을 만듭니다.** 주문 목록에서 상품 정보를 찾으려고 주문마다 상품 리스트를 처음부터 뒤지면 두 리스트 크기의 곱만큼 비교합니다. `{p["id"]: p for p in products}`를 한 번 만들어 두면 이후 조회는 즉시 끝납니다. 데이터 처리 코드에서 가장 효과가 큰 한 줄입니다.
- **큰 파일과 스트림에는 제너레이터를 씁니다.** 수 기가바이트짜리 로그를 리스트로 읽으면 메모리가 모자라지만, 한 줄씩 흘려보내며 처리하면 파일 크기와 무관하게 동작합니다. 이 방식의 파이프라인 구성은 [이터레이터와 제너레이터](/courses/python/03-functions-modules/04-iterators-generators)에서 이어집니다.
- **제너레이터를 변수에 담아 여기저기 넘길 때는 일회성을 기억합니다.** 받은 쪽에서 두 번 순회하면 두 번째는 조용히 비어 있습니다. 여러 번 쓸 데이터는 리스트로 확정해서 넘깁니다.
- **딕셔너리 병합에는 `|` 연산자도 있습니다.** `{**a, **b}`와 `a | b`는 같은 결과를 냅니다. 새 코드에서는 `|`가 더 읽기 쉽고, 리터럴 안에서 다른 키와 섞어 쓸 때는 `**`가 편합니다.

## 정리

- `[식 for 변수 in 묶음 if 조건]`은 "빈 리스트 → 반복 → 조건 → append" 패턴의 한 줄 표현입니다.
- 뒤의 `if`는 필터(개수가 줄어듦), 앞의 `if-else`는 값 선택(개수 유지)입니다.
- 중괄호와 `키: 값`이면 딕셔너리, 중괄호와 값만이면 집합 컴프리헨션입니다.
- 소괄호는 제너레이터 표현식입니다. 지연 평가로 메모리를 아끼지만 한 번만 순회할 수 있습니다.
- `first, *rest = 묶음`은 나머지를 리스트로 받고, `[*a, *b]`와 `{**a, **b}`는 풀어 넣습니다.
- 결과를 쓰지 않거나 한 문장으로 읽히지 않으면 `for` 문으로 씁니다.

과제에서는 재고 데이터로 리스트·딕셔너리·집합 컴프리헨션과 제너레이터 표현식을 만들고, 표 데이터를 별표 언패킹으로 나눕니다.

## 다음 강의 예고

데이터를 만들고 걸러 냈으니 이제 순서를 매길 차례입니다. 다음 강의 [정렬·슬라이싱·검색](/courses/python/02-data-structures/04-sorting-slicing)에서는 `sorted`와 `key`로 원하는 기준에 따라 정렬하는 방법, 여러 기준 정렬을 가능하게 하는 안정 정렬, 정렬된 데이터에서 빠르게 찾는 `bisect`를 배웁니다.
