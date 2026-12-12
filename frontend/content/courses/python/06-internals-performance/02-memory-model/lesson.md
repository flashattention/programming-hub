---
title: "메모리 모델: 참조 카운트·GC·복사·약한 참조"
summary: "객체의 정체성·타입·값, `is`와 `==`의 차이, 참조 카운트와 순환 GC, 가변성과 별칭(aliasing), 얕은 복사와 깊은 복사의 함정, `weakref`와 캐시, 인터닝과 `id` 재사용을 배웁니다. 메모리 누수와 예상 밖의 공유 상태를 진단하는 감각을 기릅니다."
duration: 60
level: 고급
tags: [python, memory, refcount, gc, copy, weakref, interning, aliasing]
requiresKey: false
objectives:
  - 객체의 정체성·타입·값과 is/==의 차이를 설명할 수 있다
  - 참조 카운트와 순환 GC가 객체 수명을 결정하는 방식을 설명할 수 있다
  - 가변성·별칭·함수 기본 인자 공유로 생기는 버그를 찾을 수 있다
  - 얕은 복사와 깊은 복사의 차이를 이해하고 적절히 사용할 수 있다
  - weakref로 캐시·관찰자에서 수명을 늘리지 않는 참조를 만들 수 있다
---

## 왜 필요한가요?

파이썬에서 변수는 값을 담는 상자가 아니라 **객체를 가리키는 이름**입니다. `a = b`는 값을 복사하지 않고 같은 객체를 가리킵니다. 이 사실을 놓치면 리스트를 복사했다고 믿고 원본을 바꾸거나, 함수 기본 인자로 둔 리스트가 호출 간에 공유되는 버그를 만듭니다.

메모리 관리는 CPython이 **참조 카운트**와 **순환 GC**로 자동 처리합니다. 하지만 순환 참조, 전역 캐시, 클로저, 콜백 등록이 객체를 붙잡아 누수를 만들 수 있습니다. `weakref`는 수명을 늘리지 않는 참조를 제공해 캐시·관찰자 패턴에서 유용합니다.

이 강의는 "파이썬은 자동으로 메모리를 관리한다"를 넘어, **언제 객체가 살아 있고 언제 공유되는지**를 정확히 이해하는 데 초점을 둡니다.

## 핵심 개념 1: 정체성·타입·값

모든 객체는 정체성(identity), 타입(type), 값(value)을 가집니다.

```python
a = [1, 2, 3]
b = a
c = [1, 2, 3]

print(a is b)        # True  — 같은 객체
print(a is c)        # False — 다른 객체
print(a == c)        # True  — 값이 같음
print(id(a), id(b), id(c))
print(type(a))
```

- `is`는 **정체성**을 비교합니다. `id()`가 같은지 봅니다.
- `==`는 **값**을 비교합니다. `__eq__`를 호출합니다.
- `None`·`True`·`False` 비교는 `is`를 씁니다(싱글턴).
- 작은 정수·짧은 문자열은 인터닝되어 `is`가 True일 수 있지만, 이는 구현 세부에 의존합니다. 값 비교에 `is`를 쓰지 않습니다.

> [!WARNING]
> `id()`는 객체가 살아 있는 동안만 고유합니다. 객체가 해제되면 같은 주소가 재사용될 수 있으므로, `id`를 장기 키로 저장하지 않습니다.

## 핵심 개념 2: 참조 카운트

CPython은 객체마다 참조 횟수를 셉니다. 참조가 0이 되면 즉시 해제합니다.

```python
import sys

value = []
print(sys.getrefcount(value))   # 인자 전달 때문에 실제보다 1 크게 보인다
alias = value
print(sys.getrefcount(value))   # 증가
del alias
print(sys.getrefcount(value))   # 감소
```

- 변수 대입, 컨테이너에 넣기, 인자 전달, 속성 저장이 참조를 늘립니다.
- `del`·재바인딩·컨테이너 제거가 참조를 줄입니다.
- 참조 카운트가 0이면 `__del__`이 호출되고 메모리가 해제됩니다.
- `sys.getrefcount`는 인자로 넘기면서 임시 참조가 생겨 실제보다 1 큽니다.
- 참조 카운트는 순환 참조를 해결하지 못합니다.

### __del__의 함정

`__del__`은 소멸 시점이 보장되지 않고, 순환 참조에서는 GC가 처리할 때 호출됩니다. 예외를 삼키거나 전역 상태에 의존하면 예측이 어려워집니다. 정리 작업은 컨텍스트 매니저·`weakref.finalize`·명시적 `close()`를 우선합니다.

## 핵심 개념 3: 순환 GC

```python
import gc

class Node:
    def __init__(self):
        self.peer = None

a = Node()
b = Node()
a.peer = b
b.peer = a
del a, b

print(gc.collect())   # 순환 참조를 수집
```

- 리스트·딕셔너리·클래스 인스턴스 등 컨테이너는 순환을 만들 수 있습니다.
- GC는 세대(generation)를 나눠 자주 검사합니다.
- `gc.get_threshold()`로 임계값을, `gc.set_threshold()`로 조정합니다.
- `gc.disable()`은 위험합니다. 순환이 쌓여 메모리가 증가할 수 있습니다.
- `gc.collect()`는 강제 수집입니다. 운영에서 남용하지 않습니다.
- `gc.get_objects()`·`gc.get_referrers()`로 참조 그래프를 조사할 수 있습니다.

```mermaid
flowchart LR
    A["객체 A"] -->|"peer"| B["객체 B"]
    B -->|"peer"| A
    A -. "외부 참조 없음" .-> C["순환 GC가 수집"]
    B -.-> C
```

## 핵심 개념 4: 가변성과 별칭

```python
def add_item(item, basket=[]):     # 나쁜 예
    basket.append(item)
    return basket

print(add_item("a"))   # ['a']
print(add_item("b"))   # ['a', 'b']  ← 공유된 기본 인자
```

- 기본 인자는 함수 정의 시 한 번 평가됩니다.
- 가변 기본값은 호출 간에 공유됩니다.
- `None`을 기본값으로 두고 함수 안에서 새로 만듭니다.

```python
def add_item(item, basket=None):
    if basket is None:
        basket = []
    basket.append(item)
    return basket
```

### 별칭 버그

```python
order = {"items": []}
same = order
same["items"].append("P-100")
print(order["items"])   # ['P-100'] — 같은 딕셔너리
```

- 컨테이너를 다른 변수에 대입하면 별칭이 생깁니다.
- 함수에 넘긴 리스트를 함수가 변경하면 호출자도 영향을 받습니다.
- API 설계에서 "입력을 변경하는가"를 문서화합니다.
- 방어적 복사가 필요한 경계인지 판단합니다.

## 핵심 개념 5: 얕은 복사와 깊은 복사

```python
import copy

original = [[1, 2], [3, 4]]
shallow = copy.copy(original)
deep = copy.deepcopy(original)

shallow[0].append(99)
print(original)   # [[1, 2, 99], [3, 4]] — 내부 리스트 공유
print(deep)       # [[1, 2], [3, 4]] — 독립
```

- **얕은 복사**는 최상위 컨테이너만 새로 만들고 내부 객체는 공유합니다.
- **깊은 복사**는 재귀적으로 복사합니다. 순환 참조는 memo로 처리합니다.
- `list(x)`·`dict(x)`·`x[:]`는 얕은 복사입니다.
- 깊은 복사는 비용이 큽니다. 큰 그래프·불변 객체에는 남용하지 않습니다.
- `copy.deepcopy`는 `__deepcopy__`·`__copy__`로 커스터마이즈할 수 있습니다.
- dataclass·불변 객체는 복사 대신 새 인스턴스를 만드는 편이 명확합니다.

```python
class Config:
    def __init__(self, data):
        self.data = data

    def __copy__(self):
        return Config(dict(self.data))
```

## 핵심 개념 6: weakref

약한 참조는 객체 수명을 늘리지 않습니다.

```python
import weakref

class Session:
    pass

session = Session()
ref = weakref.ref(session)
print(ref() is session)   # True
del session
print(ref())              # None

cache = weakref.WeakValueDictionary()
cache["s1"] = Session()
print("s1" in cache)
```

- `weakref.ref(obj)`는 약한 참조를 만듭니다. 대상이 사라지면 `None`을 반환합니다.
- `WeakValueDictionary`는 값이 사라지면 항목이 자동 제거됩니다.
- `WeakKeyDictionary`는 키 기준입니다.
- 캐시·관찰자·부모-자식 역참조에서 유용합니다.
- 모든 객체가 약하게 참조될 수 있는 것은 아닙니다. `__weakref__` 슬롯이 필요합니다.
- `weakref.finalize`로 소멸 시 정리 콜백을 등록할 수 있습니다.

```python
class Listener:
    def __init__(self, name):
        self.name = name

    def __del__(self):
        print("정리:", self.name)

ref = weakref.finalize(Listener("a"), lambda: print("finalize 호출"))
```

> [!TIP]
> "캐시가 무한히 커진다"면 `WeakValueDictionary`·`lru_cache(maxsize=...)`·명시적 만료를 검토합니다. 전역 딕셔너리에 객체를 계속 넣으면 수명이 늘어납니다.

## 핵심 개념 7: 인터닝과 id 재사용

```python
a = 256
b = 256
print(a is b)      # True (작은 정수 캐시)

x = "hello"
y = "hello"
print(x is y)      # True일 수 있음 (인터닝)

p = 1000
q = 1000
print(p is q)      # 구현에 따라 다름
```

- 작은 정수(-5~256)는 캐시됩니다.
- 짧은 문자열·식별자 모양 문자열은 인터닝될 수 있습니다.
- `is` 결과는 구현·버전·문맥에 의존합니다.
- 값 비교는 `==`, 싱글턴 비교만 `is`를 씁니다.

### 메모리 레이아웃과 __slots__

일반 객체는 `__dict__`에 속성을 저장합니다. `__slots__`는 고정 슬롯을 사용해 메모리를 줄입니다.

```python
class Point:
    __slots__ = ("x", "y")

    def __init__(self, x, y):
        self.x = x
        self.y = y
```

- 인스턴스마다 `__dict__`가 사라집니다.
- 정의되지 않은 속성은 추가할 수 없습니다.
- 상속·weakref·`cached_property`와의 상호작용을 확인합니다.
- 수백만 객체를 다룰 때 프로파일링 후 도입합니다.

## 핵심 개념 8: 객체 크기와 할당자

CPython은 작은 객체를 **pymalloc**으로 관리합니다. 512바이트 이하 할당은 아레나·풀에서 처리해 시스템 malloc 호출을 줄입니다.

```python
import sys

class WithDict:
    def __init__(self):
        self.x = 1
        self.y = 2

class WithSlots:
    __slots__ = ("x", "y")
    def __init__(self):
        self.x = 1
        self.y = 2

print(sys.getsizeof(WithDict()))    # __dict__ 포함
print(sys.getsizeof(WithSlots()))   # 슬롯만
print(sys.getsizeof([]), sys.getsizeof([1, 2, 3]))
```

- 모든 객체에는 참조 카운트·타입 포인터 등 헤더가 있습니다.
- 리스트는 원소 포인터 배열을 별도로 할당하고, 여유 공간을 두어 append를 빠르게 합니다.
- 딕셔너리는 해시 테이블로, 삽입에 따라 리사이즈됩니다.
- `sys.getsizeof`는 객체 자체 크기만 보여 주고, 참조하는 객체는 포함하지 않습니다.
- 깊은 크기는 `pympler.asizeof` 같은 도구가 필요합니다(별도 설치).

### 메모리 누수 진단

```python
import gc
import tracemalloc

tracemalloc.start()
# 의심 코드 실행
snapshot = tracemalloc.take_snapshot()
for stat in snapshot.statistics("lineno")[:10]:
    print(stat)
```

- `tracemalloc`으로 할당 위치를 봅니다.
- `gc.get_objects()`에서 타입별 개수를 세어 증가를 확인합니다.
- `gc.get_referrers(obj)`로 누가 객체를 붙잡고 있는지 봅니다.
- 전역 리스트·캐시·콜백·클로저를 우선 의심합니다.
- `__del__`이 있는 객체는 순환 수집을 지연시킬 수 있습니다.

```python
from collections import Counter

counts = Counter(type(obj).__name__ for obj in gc.get_objects())
print(counts.most_common(10))
```

### 불변 객체와 해시

- 불변 객체는 공유해도 안전합니다. `int`·`str`·`tuple`·`frozenset`이 대표적입니다.
- 불변 객체를 딕셔너리 키·집합 원소로 쓸 수 있습니다.
- 가변 객체를 키로 쓰고 내용을 바꾸면 해시가 깨집니다.
- `tuple`도 내부에 가변 객체를 담으면 값이 바뀔 수 있어 해시 계약이 깨질 수 있습니다.

### 복사 정책 설계

| 상황 | 선택 |
|---|---|
| 읽기 전용 공유 | 복사하지 않음 |
| 최상위만 분리 | 얕은 복사 |
| 완전 독립 | 깊은 복사 |
| 불변 값 | 새 인스턴스 생성 |
| 큰 그래프 | 공유 + 명시적 변환 |

API 문서에 "입력을 변경하지 않는다", "내부 상태를 반환하지 않는다"를 명시합니다.

### 참조 카운트 디버깅

`sys.getrefcount`는 임시 참조 때문에 정확한 값보다 1 크게 나옵니다. 추세를 볼 때 유용합니다.

```python
import sys

obj = object()
def show(label):
    print(label, sys.getrefcount(obj))

show("initial")
container = [obj]
show("in list")
del container
show("removed")
```

참조 카운트가 예상보다 높다면 전역 컨테이너·클로저·콜백·캐시를 확인합니다. 특히 디버거·프로파일러가 참조를 잡고 있을 수 있습니다.

### 클로저와 셀 객체

```python
def make_counter():
    count = 0
    def increment():
        nonlocal count
        count += 1
        return count
    return increment
```

- 바깥 함수의 변수는 **셀(cell)** 객체에 저장됩니다.
- 내부 함수가 셀을 참조하는 동안 값이 유지됩니다.
- 큰 객체를 클로저가 붙잡으면 함수가 살아 있는 동안 해제되지 않습니다.
- 콜백 등록 시 큰 컨텍스트를 통째로 캡처하지 않도록 주의합니다.

### 인터닝의 실제

```python
import sys

a = sys.intern("order-" + "8001")
b = sys.intern("order-" + "8001")
print(a is b)   # True
```

- `sys.intern`은 문자열을 명시적으로 인터닝합니다.
- 딕셔너리 키·식별자처럼 반복 비교되는 문자열에 유용합니다.
- 모든 문자열을 인터닝하면 메모리가 늘어날 수 있습니다.
- 인터닝은 값 비교 최적화이지 보안 경계가 아닙니다.

## 실무에서는

**경계에서 복사 정책을 정합니다.** 함수가 입력을 변경하는지, 내부 상태를 반환하는지 문서화합니다. 공개 API에서 내부 리스트를 그대로 반환하면 호출자가 변경할 수 있습니다.

**가변 기본 인자를 피합니다.** `None` 기본값 + 함수 내 생성이 표준입니다.

**캐시 수명을 관리합니다.** `lru_cache(maxsize=...)`, `WeakValueDictionary`, TTL 캐시를 씁니다. 무제한 전역 캐시는 누수입니다.

**순환 참조를 의식합니다.** 부모-자식 양방향 참조는 weakref로 한쪽을 끊습니다. `__del__`에 의존하지 않습니다.

**깊은 복사는 비용을 봅니다.** 큰 데이터 구조를 함수마다 deepcopy하면 성능이 급락합니다. 불변 데이터·공유·명시적 변환을 검토합니다.

**흔한 실수**를 정리합니다.

- `is`로 값을 비교합니다.
- 가변 기본 인자를 공유합니다.
- 얕은 복사를 깊은 복사로 착각합니다.
- 내부 컬렉션을 그대로 반환해 외부에서 변경하게 합니다.
- 전역 캐시를 무제한으로 키웁니다.
- `id`를 장기 식별자로 저장합니다.
- `gc.disable()`을 습관적으로 호출합니다.

## 정리

- 객체는 정체성·타입·값을 가지며, `is`는 정체성, `==`는 값을 비교합니다.
- CPython은 참조 카운트로 즉시 해제하고, 순환은 세대별 GC가 수집합니다.
- 가변성과 별칭은 공유 상태 버그의 주요 원인입니다.
- 얕은 복사는 내부를 공유하고, 깊은 복사는 재귀적으로 복사합니다.
- weakref는 수명을 늘리지 않는 참조로 캐시·관찰자에서 유용합니다.
- 인터닝·`id` 재사용·`__slots__`는 구현 세부를 이해하고 측정 후 활용합니다.

## 다음 강의 예고

다음 강의 [GIL과 free-threading](/courses/python/06-internals-performance/03-gil-free-threading)에서는 GIL이 막는 것과 막지 않는 것, PEP 703·779, 3.14t 빌드의 현황과 스레드 안전성 설계를 다룹니다.

## 더 읽을거리

- [Python — gc](https://docs.python.org/3/library/gc.html)
- [Python — copy](https://docs.python.org/3/library/copy.html)
- [Python — weakref](https://docs.python.org/3/library/weakref.html)
- [CPython — Memory Management](https://docs.python.org/3/c-api/memory.html)
- [PEP 703 — Making the GIL Optional](https://peps.python.org/pep-0703/)
