---
title: "함수와 컬렉션"
summary: "반복되는 일을 함수로 묶고, 주문 목록을 list·dict·set·tuple 에 담아 집계하는 법을 배웁니다. 컴프리헨션으로 고르고 바꾸고, sorted(key=...) 로 '금액 큰 순, 같으면 주문번호 순' 같은 업무 정렬을 하며, 셸의 sort | uniq -c 와 awk 배열 합계를 Python 몇 줄로 옮깁니다."
duration: 55
level: 입문
tags: [python, 함수, list, dict, set, tuple, 컴프리헨션, 정렬]
requiresKey: false
objectives:
  - 인자·기본값·반환값을 갖춘 함수를 정의하고, 가변 기본값 함정을 피할 수 있다
  - 데이터의 쓰임(순서·이름으로 찾기·중복 제거·고정된 묶음)에 맞춰 list·dict·set·tuple 을 고를 수 있다
  - dict 로 그룹별 건수와 합계를 구하고, Counter·defaultdict 로 같은 일을 짧게 쓸 수 있다
  - 리스트·딕셔너리·집합 컴프리헨션으로 데이터를 고르고 변환할 수 있다
  - sorted 의 key 와 튜플 키로 여러 기준 정렬을 하고, 문자열 숫자 정렬의 함정을 피할 수 있다
---

## 왜 필요한가요?

한빛물류 운영팀장은 매주 월요일 아침 엑셀을 엽니다. 지난주 주문 파일 다섯 개를 붙여 넣고, 중복 행을 지우고, 피벗 테이블로 화주별 금액을 내고, 금액 순으로 정렬해 상위 10건을 경영진 보고서에 옮깁니다. 매주 두 시간이 걸리고, 가끔 중복 행을 못 지워 숫자가 틀립니다.

FDE 가 이 일을 받으면 가장 먼저 하는 일은 **한 번 손으로 해 보고, 그 과정을 이름 붙은 단계로 쪼개는 것**입니다. "중복 제거", "화주별 합계", "금액 순 상위 N 건". 이 단계 하나하나가 **함수(function)** 가 되고, 주문 수백 건을 담는 그릇이 **컬렉션(collection)** 입니다.

이번 강의를 마치면 위 작업을 함수 몇 개로 만들 수 있습니다. 그리고 앞 모듈에서 셸로 하던 `sort | uniq -c | sort -rn` 이나 `awk '{sum[$4] += $7}'` 이 Python 에서 어떤 모양이 되는지 알게 됩니다. 셸보다 몇 줄 길어지지만, 조건이 늘어나도 읽을 수 있고 테스트할 수 있다는 것이 결정적인 차이입니다.

## 핵심 개념 1: 함수 — 이름 붙은 작업 단위

함수는 입력을 받아 일을 하고 결과를 돌려주는, 이름 붙은 코드 묶음입니다.

```python
def parse_amount(text: str) -> int:
    """'290,000원' 같은 금액 문자열을 정수(원)로 바꾼다."""
    return int(text.strip().replace(",", "").replace("원", "") or 0)

parse_amount("290,000원")    # 290000
```

- `def 이름(매개변수):` 로 시작하고 본문은 들여씁니다.
- `text: str`, `-> int` 는 **타입 힌트(type hint)** 입니다. "text 에는 문자열이, 결과로는 정수가 온다"는 메모입니다. 실행에 영향을 주지는 않지만 읽는 사람과 편집기에게 큰 도움이 됩니다. 4강에서 자세히 봅니다.
- 첫 줄의 따옴표 세 개 문자열은 **docstring** 입니다. 무엇을 하는 함수인지 한 문장으로 씁니다.
- `return` 이 결과를 돌려줍니다. **return 을 빼먹으면 함수는 `None` 을 돌려줍니다.** 오류가 나지 않고 나중에 엉뚱한 곳에서 `None` 때문에 터지므로 자주 하는 실수입니다.

### 인자를 넘기는 방법

```python
def shipping_fee(weight_kg: float, region: str = "서울", express: bool = False) -> int:
    ...

shipping_fee(3)                          # region, express 는 기본값
shipping_fee(3, "제주")                  # 위치 인자: 순서대로
shipping_fee(3, express=True)            # 키워드 인자: 이름으로
shipping_fee(region="제주", weight_kg=25)
```

`= "서울"` 처럼 **기본값(default)** 이 있는 매개변수는 생략할 수 있습니다. 호출할 때 `express=True` 처럼 이름을 붙이면 순서와 상관없이 넘길 수 있고, 무엇보다 **읽는 사람이 `True` 가 무슨 뜻인지 바로 압니다.** `shipping_fee(3, "제주", True)` 보다 `shipping_fee(3, "제주", express=True)` 가 낫습니다.

여러 값을 돌려줄 때는 쉼표로 나열합니다. 실제로는 **튜플(tuple)** 하나를 돌려주는 것이고, 받는 쪽에서 풀어 받습니다(언패킹).

```python
def split_order_id(order_id: str) -> tuple[str, int]:
    prefix, number = order_id.split("-")
    return prefix, int(number)

prefix, number = split_order_id("HB-3002")   # 'HB', 3002
```

### 가변 기본값의 함정

```python
def add_tag(tag, tags=[]):      # ← 함정
    tags.append(tag)
    return tags

add_tag("긴급")       # ['긴급']
add_tag("파손주의")    # ['긴급', '파손주의']  ← 앞 주문의 태그가 따라왔다
```

기본값 `[]` 은 함수를 호출할 때마다 새로 만들어지는 것이 아니라, **함수를 정의할 때 딱 한 번** 만들어져 계속 재사용됩니다. 그래서 앞 호출에서 넣은 값이 다음 호출에 남습니다. 리스트·딕셔너리 같은 바뀌는 값을 기본값으로 쓰고 싶으면 관용구를 씁니다.

```python
def add_tag(tag, tags=None):
    if tags is None:
        tags = []
    tags.append(tag)
    return tags
```

▶ 오른쪽 IDE의 `examples/01_functions.py` 를 실행해 보세요. 2번 구역에서 로그 한 줄이 `{'order': 'HB-3002', 'driver': 'D11', ...}` 딕셔너리가 되는 것을, 6번 구역에서 가변 기본값 때문에 태그가 다음 주문으로 새는 것을 확인하세요.

> [!TIP]
> **언제 함수로 만들까?** 같은 코드를 두 번째 복사해 붙이려는 순간입니다. 그리고 "이 부분에 이름을 붙일 수 있는가"가 기준입니다. `parse_log_line`, `total_by_shipper` 처럼 동사+목적어로 이름이 바로 떠오르면 함수로 뺄 때가 된 것입니다. 이름이 안 떠오르면 아직 덩어리를 잘못 자른 것일 수 있습니다.

## 핵심 개념 2: 네 가지 그릇 — list, dict, set, tuple

| 그릇 | 모양 | 잘하는 일 | 한빛물류 예 |
|---|---|---|---|
| `list` | `["HB-3001", "HB-3002"]` | 순서 유지, 인덱스로 접근, 추가 | 주문 목록, 로그 줄 |
| `dict` | `{"order_id": "HB-3001", "amount": 290000}` | **이름(키)으로 즉시 찾기** | 주문 한 건, 주문ID→주문 색인, 그룹별 합계 |
| `set` | `{"서울", "부산"}` | 중복 제거, 포함 검사, 집합 연산 | 오늘 배송한 지역, 이미 본 주문 ID |
| `tuple` | `("WH-ICN", "인천")` | 바뀌지 않는 고정 묶음, dict 의 키 | (지역, 상태) 조합, 함수의 여러 반환값 |

### list: 순서가 있는 모음

```python
ids = ["HB-3001", "HB-3002", "HB-3003"]
ids.append("HB-3004")      # 끝에 추가
ids[0], ids[-1]            # 첫 번째, 마지막
ids[:2]                    # 앞의 두 개 (슬라이싱)
len(ids)                   # 개수
"HB-3002" in ids           # 포함 여부 — 앞에서부터 하나씩 비교한다
```

### dict: 이름으로 찾기

현장 데이터 한 행은 거의 항상 dict 로 다룹니다. CSV 한 줄, JSON 객체 하나, API 응답 하나가 모두 dict 가 됩니다.

```python
order = {"order_id": "HB-3002", "shipper": "바다수산", "amount": 84000, "status": "FAILED"}
order["shipper"]                 # '바다수산'
order["reason"]                  # KeyError! 키가 없다
order.get("reason")              # None — 없으면 None
order.get("reason", "(미기재)")  # 없으면 기본값
order["reason"] = "수취거부"       # 추가·수정
for key, value in order.items():  # 키와 값을 함께 순회
    ...
```

외부에서 온 데이터에는 **필드가 빠져 있는 경우가 흔합니다.** 꼭 있어야 하는 필드는 `[]` 로 꺼내 없으면 바로 오류가 나게 하고, 없을 수도 있는 필드는 `.get()` 으로 꺼냅니다. 이 구분이 3강의 "입력 방어"의 출발점입니다.

dict 의 진짜 힘은 **색인(index)** 입니다. 주문 500건이 담긴 list 에서 HB-3420 을 찾으려면 앞에서부터 하나씩 비교해야 하지만, 주문 ID 를 키로 하는 dict 를 한 번 만들어 두면 한 번에 찾습니다.

```python
by_id = {o["order_id"]: o for o in orders}   # 색인 만들기 (컴프리헨션은 아래에서)
by_id["HB-3420"]                              # 즉시
```

### dict 로 세고 더하기

셸에서 `sort | uniq -c` 와 `awk '{sum[$1] += $2}'` 로 하던 그룹 집계는 dict 로 합니다.

```python
fail_count = {}
for o in orders:
    if o["status"] == "FAILED":
        fail_count[o["driver"]] = fail_count.get(o["driver"], 0) + 1
```

`.get(키, 0)` 이 "처음 보는 기사면 0 부터"를 처리합니다. 이 모양이 너무 흔해서 표준 라이브러리 `collections` 에 전용 도구가 있습니다.

```python
from collections import Counter, defaultdict

Counter(o["driver"] for o in orders if o["status"] == "FAILED").most_common(3)
# [('D11', 2), ('D03', 1)]   ← sort | uniq -c | sort -rn | head -3

total = defaultdict(int)              # 없는 키를 꺼내면 int() = 0 으로 시작
for o in orders:
    total[o["shipper"]] += o["amount"]

by_region = defaultdict(list)         # 없는 키는 빈 리스트로 시작
for o in orders:
    by_region[o["region"]].append(o["order_id"])
```

`from collections import Counter` 는 표준 라이브러리 모듈에서 이름을 가져오는 문장입니다. import 는 5강에서 자세히 다룹니다.

### set: 중복 없는 모음

```python
regions_today = {o["region"] for o in orders}
regions_today - regions_yesterday    # 차집합: 오늘만
regions_today & regions_yesterday    # 교집합: 둘 다
regions_today | regions_yesterday    # 합집합: 하나라도
```

set 은 **"이미 본 적 있는가"** 를 검사할 때 list 보다 훨씬 빠릅니다. list 의 `in` 은 원소 수만큼 비교하지만, set 과 dict 의 `in` 은 원소가 수만 개여도 거의 한 번에 끝납니다(해시 테이블). 중복 제거 루프에서 "본 주문 ID" 를 list 에 쌓으면 데이터가 커질수록 느려집니다.

단, set 에는 **순서가 없습니다.** 출력할 때마다 순서가 달라질 수 있으니 보고서에는 `sorted(regions)` 로 정렬해 내보냅니다. 순서를 지키며 중복을 없애야 하면 `list(dict.fromkeys(ids))` 를 씁니다(dict 는 넣은 순서를 기억합니다).

### tuple: 바뀌지 않는 묶음

튜플은 list 와 비슷하지만 만든 뒤에 바꿀 수 없습니다. 그래서 **dict 의 키**로 쓸 수 있습니다. "(지역, 상태) 조합별 건수"처럼 두 기준으로 묶을 때 유용합니다.

```python
Counter((o["region"], o["status"]) for o in orders)[("부산", "FAILED")]   # 2
```

> [!WARNING]
> **`=` 는 복사가 아닙니다.** `b = a` 는 같은 dict 에 이름을 하나 더 붙일 뿐입니다. `b["status"] = "RETURNED"` 를 하면 `a` 도 바뀝니다. 함수 안에서 인자로 받은 주문 dict 를 고치면 **호출한 쪽의 원본도 바뀝니다.** 원본을 지켜야 하면 `dict(a)` 나 `a.copy()` 로 새로 만들고, 리스트를 걸러낼 때는 원본을 지우는 대신 새 리스트를 만들어 돌려줍니다. 더 깊은 이야기는 [리스트와 튜플](/courses/python/02-data-structures/01-list-tuple) 의 '복사의 함정'에서 다룹니다.

▶ 오른쪽 IDE의 `examples/02_collections.py` 를 실행해 보세요. 3번 구역에서 `.get(키, 0)` 으로 센 결과와 `Counter` 결과가 같은 것을, 5번 구역에서 set 으로 중복을 없애면 순서가 사라지지만 `dict.fromkeys` 는 순서를 지키는 것을 확인하세요.

## 핵심 개념 3: 컴프리헨션 — 고르고 바꾸기를 한 줄로

"목록을 돌면서 조건에 맞는 것만 골라 새 목록을 만든다"는 일은 너무 흔해서 전용 문법이 있습니다.

```python
# for + if + append 네 줄
failed_ids = []
for o in orders:
    if o["status"] == "FAILED":
        failed_ids.append(o["order_id"])

# 리스트 컴프리헨션 한 줄
failed_ids = [o["order_id"] for o in orders if o["status"] == "FAILED"]
```

읽는 순서는 **"무엇을 담을지 → 어디서 꺼낼지 → 어떤 것만"** 입니다. 대괄호 대신 중괄호를 쓰면 dict 나 set 이 됩니다.

```python
amount_of = {o["order_id"]: o["amount"] for o in orders}   # dict 컴프리헨션
shippers = {o["shipper"] for o in orders}                 # set 컴프리헨션
```

괄호 없이 함수 안에 바로 쓰면 목록을 만들지 않고 하나씩 흘려보내는 **제너레이터 식**이 됩니다. 합계·최대·존재 여부를 구할 때 씁니다.

```python
sum(o["amount"] for o in orders)                         # 총 금액
any(o["status"] == "FAILED" for o in orders)             # 실패가 하나라도 있나
all(o["order_id"].startswith("HB-") for o in orders)     # 전부 형식이 맞나
max(orders, key=lambda o: o["amount"])                   # 가장 큰 주문 (dict 통째로)
```

> [!CAUTION]
> 컴프리헨션은 **짧을 때만** 씁니다. `for` 가 두 번 들어가거나, `if` 가 두 개 이상이거나, 한 줄이 화면을 넘어가면 평범한 for 문으로 풉니다. 한 줄로 쓴 것을 자랑하는 코드보다 다음 사람이 고칠 수 있는 코드가 고객 현장에서는 훨씬 가치 있습니다. 컴프리헨션을 더 다루고 싶다면 [컴프리헨션과 언패킹](/courses/python/02-data-structures/03-comprehensions) 을 보세요.

## 핵심 개념 4: 정렬 — sorted 와 key

```python
sorted(orders, key=lambda o: o["amount"])                 # 금액 오름차순
sorted(orders, key=lambda o: o["amount"], reverse=True)   # 내림차순
```

- `sorted(목록)` 은 **새 리스트**를 돌려주고 원본은 그대로 둡니다. `목록.sort()` 는 원본 자체를 정렬하고 `None` 을 돌려줍니다. `orders = orders.sort()` 라고 쓰면 orders 가 `None` 이 됩니다.
- `key=` 에는 "각 원소에서 무엇을 기준으로 비교할지"를 뽑아내는 함수를 넘깁니다.
- `lambda o: o["amount"]` 는 이름 없는 한 줄 함수입니다. `def by_amount(o): return o["amount"]` 를 줄여 쓴 것입니다.

### 여러 기준으로 정렬하기

"금액 큰 순, 금액이 같으면 주문번호 순"처럼 기준이 둘 이상이면 key 가 **튜플**을 돌려주게 합니다. 튜플은 첫 원소부터 차례로 비교되기 때문입니다. 방향이 서로 다를 때(금액은 내림차순, 주문번호는 오름차순) 숫자 쪽에 `-` 를 붙여 뒤집습니다.

```python
sorted(orders, key=lambda o: (-o["amount"], o["order_id"]))
```

같은 금액의 주문이 매번 다른 순서로 나오면 보고서를 받는 쪽은 "숫자가 바뀌었다"고 느낍니다. **동점 처리 기준을 항상 명시**하는 것이 좋은 습관입니다. 다행히 Python 의 정렬은 **안정 정렬(stable sort)** 이라 key 가 같은 원소는 원래 순서를 유지합니다.

### 문자열 숫자 정렬의 함정

```python
sorted(["HB-9998", "HB-3001", "HB-10002"])
# ['HB-10002', 'HB-3001', 'HB-9998']   ← 글자 순서
```

문자열은 글자 단위로 앞에서부터 비교하므로 `"1"` 로 시작하는 `HB-10002` 가 맨 앞에 옵니다. 주문번호가 네 자리에서 다섯 자리로 넘어가는 날, 이 정렬에 의존하던 보고서가 조용히 틀어집니다. 숫자 부분을 꺼내 정수로 비교합니다.

```python
sorted(ids, key=lambda s: int(s.split("-")[1]))
# ['HB-3001', 'HB-9998', 'HB-10002']
```

```mermaid
flowchart LR
    A["주문 list<br/>(dict 수백 개)"] --> B["dedupe<br/>중복 제거"]
    B --> C["필터<br/>CANCELLED 제외"]
    C --> D["그룹 집계<br/>dict / Counter"]
    D --> E["sorted(key=…)<br/>순위"]
    E --> F["f-string<br/>보고서"]
```

위 흐름의 각 상자가 함수 하나입니다. 이렇게 잘라 두면 "중복 제거가 제대로 됐나"를 상자 하나만 따로 떼어 검사할 수 있습니다. 6강에서 이 상자들에 테스트를 붙입니다.

▶ 오른쪽 IDE의 `examples/03_comprehension_sort.py` 를 실행해 보세요. 4번 구역에서 금액이 같은 HB-3001 과 HB-3008 이 주문번호 순으로 나오는 것을, 5번 구역에서 다섯 자리 주문번호가 맨 앞으로 튀어나오는 것을 확인하세요. 정렬을 더 깊게 보려면 [정렬·슬라이싱·검색](/courses/python/02-data-structures/04-sorting-slicing) 을 참고하세요.

## 실무에서는

**데이터의 "한 행"은 dict, "여러 행"은 dict 의 list 로 시작합니다.** CSV, JSON, API 응답, DB 조회 결과가 모두 이 모양으로 자연스럽게 들어옵니다. 처음부터 복잡한 구조를 설계하지 말고 이 모양으로 일단 돌아가게 만든 뒤, 필드가 늘어나고 실수가 잦아지면 4강의 dataclass 로 옮깁니다.

**색인을 먼저 만들고 찾습니다.** "주문마다 화주 정보를 찾아 붙이기"를 이중 for 문으로 짜면 주문 1만 건 × 화주 1천 곳 = 1천만 번 비교가 됩니다. 화주 ID → 화주 dict 를 한 번 만들어 두면 1만 번이면 끝납니다. 고객 데이터가 커지는 순간 차이가 납니다.

**중복은 "무엇이 같으면 같은 것인가"부터 정합니다.** 주문 ID 가 같으면 중복인가, 주문 ID 와 품목이 모두 같아야 중복인가? 같은 주문이 상태만 다르게 두 번 들어왔다면 처음 것을 남길까 마지막 것을 남길까? 코드보다 이 결정이 먼저이고, 이것도 고객에게 확인할 질문입니다. 결정은 함수 docstring 에 적어 둡니다.

**입력을 고치지 말고 새로 만들어 돌려줍니다.** 원본 주문 목록을 함수 안에서 지우거나 바꾸면, 같은 목록을 쓰는 다른 단계가 조용히 망가집니다. "받은 것은 건드리지 않고, 새 결과를 돌려준다"를 기본으로 삼으면 디버깅 시간이 크게 줄어듭니다.

**집계 결과는 다른 길로 검증합니다.** 화주별 합계를 모두 더한 값이 전체 합계와 같은지, 기사별 실패 건수의 합이 실패 줄 수와 같은지 한 줄로 확인합니다(`assert sum(total.values()) == grand_total`). 터미널 강의에서 배운 "숫자는 다른 길로 한 번 더"를 코드로 남기는 것입니다.

## 실습 과제

`exercise.py` 에는 운영팀장의 월요일 작업을 쪼갠 함수 여섯 개가 TODO 로 남아 있습니다.

1. `parse_kv` — 로그의 `키=값` 조각을 dict 로
2. `total_by_shipper` — 취소를 뺀 화주별 금액 합계
3. `failed_by_driver` — 기사별 실패 건수를 (기사, 건수) 튜플 목록으로, 많은 순·동점은 ID 순
4. `top_orders` — 금액 상위 n 건, 동점은 주문번호의 **숫자** 순
5. `dedupe` — 처음 나온 행만 남기는 중복 제거 (원본 보존, 순서 유지)
6. `new_regions` — 어제는 없던 오늘의 배송 지역

자가 채점은 샘플 데이터 외에 동점, 다섯 자리 주문번호, 빈 목록 같은 다른 입력으로도 검사합니다. 3번에서 1번 함수를 재사용하면 코드가 짧아집니다.

## 정리

- 함수는 `def 이름(매개변수):` 로 만들고 `return` 으로 결과를 돌려줍니다. return 이 없으면 `None` 입니다.
- 기본값과 키워드 인자로 호출을 읽기 쉽게 만듭니다. 가변 기본값(`=[]`)은 `=None` 관용구로 피합니다.
- list 는 순서, dict 는 이름으로 찾기, set 은 중복 제거와 빠른 포함 검사, tuple 은 고정된 묶음과 dict 키입니다.
- 그룹 집계는 `dict.get(k, 0) + 1`, `Counter`, `defaultdict` 로 합니다.
- 컴프리헨션은 "무엇을 → 어디서 → 어떤 것만"의 순서로 읽고, 짧을 때만 씁니다.
- `sorted(…, key=lambda o: (-o["amount"], o["order_id"]))` 처럼 튜플 key 로 여러 기준·방향을 정합니다. 숫자가 든 문자열은 숫자로 바꿔 비교합니다.
- `=` 는 복사가 아닙니다. 입력은 건드리지 말고 새 결과를 돌려줍니다.

## 다음 강의 예고

지금까지 데이터는 코드 안에 직접 적어 두었습니다. 현장의 데이터는 파일로 옵니다. 그것도 날짜 형식이 섞이고, 화주 이름이 `(주)대성상사` 와 `대성 상사` 로 흔들리고, 중간에 깨진 줄이 끼어 있는 파일로요. 다음 강의 [파일·JSON·CSV·예외](/courses/fde/03-python-fast-track/03-files-json-errors) 에서는 pathlib 으로 파일을 다루고, csv·json 모듈로 읽고 쓰고, try/except 로 지저분한 입력 한 줄 때문에 전체 작업이 죽지 않게 방어하는 법을 배웁니다.
