---
title: "collections와 itertools"
summary: "세기·묶기·대기열·레코드라는 반복되는 패턴을 대신해 주는 collections의 Counter·defaultdict·deque·namedtuple과, 반복을 조립하는 itertools의 chain·groupby·product·batched를 익힙니다. 직접 짠 코드를 표준 도구로 바꾸는 판단 기준을 세웁니다."
duration: 45
level: 초급
tags: [python, collections, itertools, counter, defaultdict, deque, namedtuple]
requiresKey: false
objectives:
  - Counter와 defaultdict로 세기·묶기 패턴을 간결하게 구현할 수 있다
  - deque를 써야 하는 상황(양 끝 삽입·삭제, 최근 N개 유지)을 판단할 수 있다
  - namedtuple로 필드에 이름이 있는 불변 레코드를 만들 수 있다
  - chain·groupby·product·batched로 중첩 반복과 묶음 처리를 표현할 수 있다
  - groupby가 연속된 항목만 묶는다는 점과 이터레이터의 일회성을 설명할 수 있다
---

## 왜 필요한가요?

이 모듈에서 같은 코드를 여러 번 손으로 썼습니다. `counts[k] = counts.get(k, 0) + 1`로 세었고, `groups.setdefault(k, []).append(v)`로 묶었고, `order[3]`이 금액이었는지 수량이었는지 매번 기억해야 했습니다. 동작은 하지만 쓸 때마다 틀릴 자리가 있고, 읽는 사람은 그 줄들이 "세는 중"이라는 사실을 해석해야 합니다.

파이썬의 표준 라이브러리에는 이런 패턴에 이름을 붙인 도구가 들어 있습니다. `Counter(actions)`라고 쓰면 세고 있다는 사실이 코드에 그대로 드러납니다. 설치할 필요가 없고, 수많은 사용자가 오랫동안 검증했으며, 내부가 C로 구현되어 직접 짠 반복문보다 빠릅니다. 현업 코드 리뷰에서 "이건 `defaultdict` 쓰면 됩니다"는 가장 흔한 지적 가운데 하나입니다.

이번 강의에서는 두 모듈을 다룹니다. `collections`는 특수한 용도의 **그릇**을, `itertools`는 반복을 조립하는 **부품**을 제공합니다.

```mermaid
flowchart TD
    Q{"무엇을 하려는가?"}
    Q -- "항목별 개수 세기" --> C["Counter"]
    Q -- "키별로 묶기·누적" --> D["defaultdict"]
    Q -- "앞에서 꺼내기,<br/>최근 N개만 유지" --> E["deque"]
    Q -- "필드에 이름이 있는<br/>불변 레코드" --> N["namedtuple"]
    Q -- "여러 묶음을 이어서 순회" --> CH["itertools.chain"]
    Q -- "모든 조합 (중첩 for)" --> P["itertools.product"]
    Q -- "n개씩 끊어 처리" --> B["itertools.batched"]
    Q -- "연속된 같은 값끼리 묶기" --> G["itertools.groupby"]
```

## 핵심 개념 1: Counter — 세기

`Counter`는 묶음을 넘기면 항목별 개수를 세어 주는 딕셔너리입니다.

```python
from collections import Counter

actions = ["view", "view", "cart", "view", "buy", "cart"]
counts = Counter(actions)

print(counts)                    # Counter({'view': 3, 'cart': 2, 'buy': 1})
print(counts["view"])            # 3
print(counts["refund"])          # 0 — 없는 키는 KeyError 가 아니라 0
print(counts.most_common(2))     # [('view', 3), ('cart', 2)] — 많은 순서대로 상위 2개
```

딕셔너리의 한 종류이므로 `items()`, `in`, `len` 같은 딕셔너리 기능을 모두 쓸 수 있습니다. 거기에 더해지는 것이 세 가지입니다.

- **없는 키를 조회하면 0**입니다. 조회만으로는 키가 추가되지 않습니다(`"refund" in counts`는 여전히 False).
- **`most_common(n)`** 이 (항목, 개수) 튜플을 많은 순서로 돌려줍니다. 개수가 같으면 먼저 등장한 항목이 앞에 옵니다. `n`을 생략하면 전체를 돌려줍니다.
- **Counter끼리 더하고 뺄 수 있습니다.** `어제 + 오늘`은 개수를 합치고, `입고 - 출고`는 빼되 0 이하가 된 항목은 결과에서 사라집니다.

나중에 데이터가 더 들어오면 `counts.update(더_많은_actions)`로 누적합니다. 문자열을 넘기면 글자 단위로 세므로(`Counter("banana")`), 단어를 셀 때는 `split()`한 리스트를 넘깁니다.

## 핵심 개념 2: defaultdict — 묶기

`defaultdict`는 **없는 키를 조회하면 기본값을 만들어 저장하는** 딕셔너리입니다. 만들 때 "기본값을 만드는 함수"를 넘깁니다.

```python
from collections import defaultdict

events = [("kim", 120), ("lee", 200), ("kim", 80)]

ms_by_user = defaultdict(list)          # 없는 키는 list() 곧 빈 리스트로 시작
for user, ms in events:
    ms_by_user[user].append(ms)

print(dict(ms_by_user))                 # {'kim': [120, 80], 'lee': [200]}
```

`setdefault(user, []).append(ms)`와 같은 일을 하지만 "이 딕셔너리의 값은 리스트"라는 사실을 만드는 시점에 한 번만 선언합니다. 자주 쓰는 조합은 세 가지입니다.

| 선언 | 없는 키의 기본값 | 용도 |
|---|---|---|
| `defaultdict(list)` | `[]` | 키별로 항목 모으기 |
| `defaultdict(int)` | `0` | 키별 합계 (`d[k] += amount`) |
| `defaultdict(set)` | `set()` | 키별 고유 항목 모으기 |

`list`, `int`, `set` 뒤에 괄호가 없다는 점에 주의합니다. 지난 강의의 `key=len`처럼 값이 아니라 **함수 자체**를 넘기는 것이고, 필요할 때 `defaultdict`가 대신 호출합니다. `defaultdict([])`는 `TypeError`입니다.

> [!WARNING]
> `defaultdict`는 **대괄호로 조회만 해도 키가 생깁니다.** `if ms_by_user["park"]:`라고 검사하는 순간 `"park": []`가 저장됩니다. 존재하지 않는 고객이 결과에 빈 목록으로 나타나는 버그가 됩니다. 있는지 확인할 때는 `"park" in ms_by_user`나 `ms_by_user.get("park")`를 씁니다. 이 둘은 키를 만들지 않습니다. 집계가 끝난 결과를 다른 코드에 넘길 때는 `dict(ms_by_user)`로 보통 딕셔너리로 바꿔 두면 이런 사고를 막을 수 있습니다.

단순히 개수만 세는 것이라면 `defaultdict(int)`보다 `Counter`가 맞고, 합계나 목록처럼 개수가 아닌 것을 모을 때 `defaultdict`를 씁니다.

▶ 오른쪽 IDE의 `examples/01_counter_defaultdict.py`를 실행해 지난 강의에서 손으로 쓴 패턴과 비교해 보세요.

## 핵심 개념 3: deque — 양 끝이 빠른 줄

[리스트와 튜플](/courses/python/02-data-structures/01-list-tuple)에서 리스트는 맨 뒤에서 넣고 빼는 것만 빠르다고 했습니다. `pop(0)`이나 `insert(0, x)`는 나머지 항목을 모두 한 칸씩 옮겨야 해서 리스트가 길수록 느려집니다. **deque**("덱"이라고 읽습니다. double-ended queue)는 **양 끝 모두에서** 넣고 빼는 것이 빠른 시퀀스입니다.

```python
from collections import deque

queue = deque(["A1", "A2"])
queue.append("A3")              # 오른쪽에 추가
first = queue.popleft()         # 왼쪽에서 꺼냄 — 리스트의 pop(0) 과 달리 빠릅니다
queue.appendleft("A0")          # 왼쪽에 추가
```

먼저 들어온 것을 먼저 처리하는 대기열(FIFO 큐)이 대표적인 용도입니다. `append`로 넣고 `popleft`로 꺼냅니다.

두 번째 용도는 `maxlen`입니다. 최대 길이를 정해 두면 가득 찬 상태에서 새 항목을 넣을 때 **반대쪽 끝의 가장 오래된 항목이 자동으로 밀려납니다.**

```python
recent = deque(maxlen=3)
for action in ["view", "cart", "view", "buy", "view"]:
    recent.append(action)
print(recent)                   # deque(['view', 'buy', 'view'], maxlen=3)
```

"최근 본 상품 5개", "마지막 로그 100줄", "직전 10회 응답 시간의 평균"처럼 **최근 N개만 유지**하는 일이 길이를 검사하고 잘라 내는 코드 없이 끝납니다. `deque(묶음, maxlen=3)`처럼 한 번에 만들면 마지막 3개만 남습니다.

대신 deque는 가운데를 인덱스로 접근하는 것이 리스트보다 느리고 슬라이싱을 지원하지 않습니다. 양 끝만 다룬다면 deque, 위치로 자주 접근한다면 리스트입니다.

## 핵심 개념 4: namedtuple — 이름으로 꺼내는 튜플

튜플 레코드의 약점은 `order[2]`가 무엇인지 코드만 봐서는 알 수 없다는 것입니다. `namedtuple`은 각 자리에 이름을 붙인 튜플 타입을 만들어 줍니다.

```python
from collections import namedtuple

Order = namedtuple("Order", ["id", "customer", "amount"])    # 새로운 타입을 만듭니다

order = Order("A1", "kim", 59000)
print(order.amount)          # 59000 — 이름으로
print(order[2])              # 59000 — 여전히 튜플이라 인덱스로도
order_id, customer, amount = order      # 언패킹도 그대로
```

이름으로 접근할 수 있다는 점만 빼면 튜플 그대로입니다. 불변이고, 해시 가능해서 딕셔너리 키가 될 수 있고, 정렬과 언패킹이 됩니다. 값을 바꾼 새 레코드가 필요하면 `order._replace(amount=49000)`으로 복사본을 만들고, `order._asdict()`로 딕셔너리로 바꿀 수 있습니다. 표 형태의 행을 레코드로 바꿀 때는 지난 강의의 별표를 써서 `Order(*row)`로 풀어 넣습니다.

정렬의 `key`에는 `operator.attrgetter("amount")`를 씁니다. `itemgetter`의 속성 버전입니다.

> [!NOTE]
> 필드에 타입을 적거나 기본값·메서드가 필요해지면 `typing.NamedTuple`이나 dataclass가 더 적합합니다. [dataclass·Enum·NamedTuple](/courses/python/04-oop-data-model/04-dataclasses-enum)에서 비교합니다. `namedtuple`은 "튜플에 이름만 붙이고 싶다"는 가벼운 경우에 여전히 유용합니다.

▶ `examples/02_deque_namedtuple.py`를 실행해 보세요.

## 핵심 개념 5: itertools — 반복을 조립하는 부품

`itertools`의 함수들은 묶음을 받아 **이터레이터(iterator)** 를 돌려줍니다. 이터레이터는 [컴프리헨션과 언패킹](/courses/python/02-data-structures/03-comprehensions)에서 본 제너레이터와 성질이 같습니다. 값을 미리 만들어 두지 않고 요청받을 때 하나씩 내놓으며, **한 번만** 순회할 수 있습니다. 결과를 보관하거나 출력하려면 `list()`로 감쌉니다.

### chain — 이어 붙이기

```python
from itertools import chain

morning, afternoon = ["A1", "A2"], ["B1"]
for order_id in chain(morning, afternoon):      # 새 리스트를 만들지 않고 차례로 순회
    print(order_id)

pages = [["A1", "A2"], ["B1"], ["C1", "C2"]]
flat = list(chain.from_iterable(pages))         # 리스트의 리스트를 한 겹으로: ['A1', 'A2', 'B1', 'C1', 'C2']
```

묶음이 변수 몇 개로 따로 있으면 `chain(a, b)`, 묶음들의 묶음으로 있으면 `chain.from_iterable(pages)`입니다. 페이지 단위로 받은 API 응답을 하나로 펴는 일에 자주 씁니다.

### product — 모든 조합

```python
from itertools import product

for size, color in product(["S", "M"], ["black", "white", "navy"]):
    print(size, color)                           # 6가지 조합. 오른쪽이 먼저 바뀝니다
```

중첩 `for` 두 개와 같은 순서로 (바깥, 안쪽) 튜플을 만듭니다. 묶음이 셋, 넷으로 늘어도 들여쓰기가 깊어지지 않습니다. 조합의 수는 각 묶음 크기의 곱이므로 금세 커진다는 점은 기억해 둡니다.

### batched — n개씩 끊기

```python
from itertools import batched

for batch in batched(["A1", "A2", "A3", "A4", "A5"], 2):
    print(batch)                                 # ('A1', 'A2') → ('A3', 'A4') → ('A5',)
```

묶음을 정해진 크기의 **튜플**로 끊어 줍니다. 마지막 묶음은 남은 만큼만 들어갑니다. "외부 API에 한 번에 100건씩 보내기", "데이터베이스에 1,000행씩 넣기"가 이 함수 하나입니다. 파이썬 3.12에서 추가되어 그 전 코드에서는 슬라이싱으로 직접 구현한 것을 자주 보게 됩니다. 3.13부터는 `strict=True`를 주면 마지막 묶음이 모자랄 때 `ValueError`를 냅니다.

### groupby — 연속된 것끼리 묶기

```python
from itertools import groupby

actions = ["view", "view", "cart", "view", "buy", "buy"]
for action, group in groupby(actions):
    print(action, len(list(group)))
# view 2 / cart 1 / view 1 / buy 2
```

`groupby`는 이름 때문에 가장 많이 오해받는 함수입니다. 전체에서 같은 값을 모으는 것이 아니라 **연속해서 나오는 같은 값**만 묶습니다. 위에서 `view`가 두 번 나뉘어 나온 것이 그 때문입니다. 따라서 용도가 둘로 갈립니다.

- **연속 구간이 궁금할 때**: 그대로 씁니다. "같은 상태가 몇 번 연속되었는가", "연속 실패 횟수의 최댓값"이 여기에 해당합니다.
- **전체를 키별로 묶고 싶을 때**: 같은 키로 **먼저 정렬한 뒤** `groupby`에 넘깁니다. 정렬 없이 쓰면 같은 키가 여러 조각으로 흩어집니다. 정렬이 필요 없다면 `defaultdict(list)`가 더 단순합니다.

`groupby(orders, key=itemgetter(2))`처럼 `key`를 주면 그 함수의 결과가 같은 것끼리 묶습니다. 각 묶음(`group`)도 이터레이터이므로 다음 묶음으로 넘어가기 전에 `list(group)`으로 받아 두어야 합니다.

그 밖에 알아 두면 좋은 부품입니다.

| 함수 | 하는 일 | 예 → 결과 |
|---|---|---|
| `islice(it, n)` | 앞에서 n개만 (이터레이터용 슬라이싱) | `islice(range(100), 3)` → 0, 1, 2 |
| `accumulate(it)` | 누적 합 | `accumulate([1, 2, 3])` → 1, 3, 6 |
| `pairwise(it)` | 이웃한 두 항목씩 | `pairwise([1, 4, 9])` → (1, 4), (4, 9) |
| `combinations(it, r)` | 순서 없는 r개 조합 | `combinations("abc", 2)` → ab, ac, bc |
| `zip_longest(a, b)` | 긴 쪽에 맞추는 zip | 모자란 쪽은 `fillvalue`로 채움 |

▶ `examples/03_itertools.py`를 실행해 `groupby`가 정렬 전후에 어떻게 달라지는지 확인해 보세요.

## 실무에서는

- **직접 짜기 전에 표준 라이브러리를 떠올립니다.** 세기, 묶기, n개씩 끊기, 조합 만들기는 이미 있습니다. 직접 짠 코드는 경계 조건(빈 입력, 마지막 묶음)에서 틀리기 쉽습니다. 반대로 이 도구들이 무엇을 대신해 주는지 모르면 문제가 생겼을 때 대처할 수 없으므로, 지난 강의들에서 기본 패턴을 먼저 손으로 쓴 것입니다.
- **이터레이터를 두 번 쓰지 않습니다.** `itertools`의 결과를 변수에 담아 두 번 순회하면 두 번째는 비어 있습니다. 오류가 나지 않아 찾기 어렵습니다. 여러 번 쓸 것이면 `list()`로 확정합니다. 반대로 한 번 흘려보내면 되는 큰 데이터를 습관적으로 `list()`로 감싸면 메모리를 낭비합니다.
- **`defaultdict`와 `Counter`를 밖으로 내보낼 때는 `dict()`로 바꿉니다.** JSON으로 저장하거나 다른 모듈에 넘길 때 보통 딕셔너리로 바꿔 두면, 받는 쪽에서 조회만으로 키가 생기는 일이 없습니다.
- **스레드 사이의 작업 대기열은 `queue.Queue`를 씁니다.** `deque`의 `append`와 `popleft`는 단일 연산으로는 안전하지만, 기다리기·용량 제한 같은 기능은 없습니다. [threading](/courses/python/07-concurrency-parallelism/02-threading) 강의에서 다룹니다.
- **데이터가 수십만 행을 넘어가는 집계는 전용 도구의 영역입니다.** `Counter`와 `groupby`는 메모리에 올라온 수천~수십만 건의 데이터에 적합합니다. 그 이상의 표 형태 데이터는 [pandas](/courses/python/09-data-libraries/02-pandas)나 데이터베이스의 `GROUP BY`가 훨씬 빠릅니다.

## 정리

- `Counter`는 세고(`most_common`), 없는 키에 0을 돌려줍니다.
- `defaultdict(list/int/set)`는 없는 키의 기본값을 자동으로 만듭니다. 대괄호 조회만으로 키가 생긴다는 점을 주의합니다.
- `deque`는 양 끝 삽입·삭제가 빠르고, `maxlen`으로 최근 N개만 유지합니다.
- `namedtuple`은 이름으로 접근하는 불변 레코드입니다.
- `chain`은 잇고, `product`는 조합하고, `batched`는 n개씩 끊고, `groupby`는 **연속된** 같은 값을 묶습니다.
- `itertools`의 결과는 한 번만 순회할 수 있는 이터레이터입니다.

과제에서는 사용자 행동 로그를 `Counter`·`defaultdict`·`deque`·`groupby`로 분석하고, `batched`·`product`·`chain`·`namedtuple`로 주문 데이터를 가공합니다.

## 다음 강의 예고

이것으로 자료구조 모듈을 마칩니다. 지금까지는 코드를 위에서 아래로 한 번 쓰고 끝냈고, 같은 일을 다른 데이터에 하려면 코드를 복사해야 했습니다. 다음 모듈의 첫 강의 [함수](/courses/python/03-functions-modules/01-functions)에서는 코드 덩어리에 이름을 붙여 재사용하는 방법을 배웁니다. `key=len`이나 `defaultdict(list)`에서 "함수 자체를 넘긴다"고 했던 것의 의미도 그때 분명해집니다.
