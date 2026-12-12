---
title: "최신 문법: match·왈러스·t-string·지연 애너테이션"
summary: "구조적 패턴 매칭(`match`)과 가드·클래스·매핑 패턴, 왈러스 연산자(`:=`), PEP 695 `type` 문, 3.12~3.14의 f-string 개선·t-string(PEP 750)·지연 평가 애너테이션(PEP 649)·괄호 없는 except, `itertools.batched`·`Path.walk` 같은 표준 라이브러리 변화를 실전 예제로 익힙니다."
duration: 55
level: 중급
tags: [python, match, walrus, t-string, pep695, pep649, modern-syntax, python314]
requiresKey: false
objectives:
  - match 문으로 리터럴·캡처·클래스·매핑 패턴을 작성할 수 있다
  - 왈러스를 사용해 중복 계산과 중첩 조회를 줄일 수 있다
  - PEP 695 type 문과 3.12+ f-string 개선을 활용할 수 있다
  - t-string과 지연 평가 애너테이션의 용도를 설명할 수 있다
  - 최신 표준 라이브러리 변화(batched·Path.walk 등)를 상황에 맞게 쓸 수 있다
---

## 왜 필요한가요?

파이썬은 최근 몇 년간 문법과 표준 라이브러리를 빠르게 개선했습니다. `match` 문, 왈러스 연산자, PEP 695 제네릭, t-string, 지연 평가 애너테이션은 코드를 더 읽기 쉽고 안전하게 만듭니다. 반면 오래된 관용구를 그대로 쓰면 의도가 덜 드러나고, 버전별 차이를 모른 채 코드를 작성하게 됩니다.

이 강의는 **지금 바로 쓸 수 있는 최신 문법**을 실제 문제에 적용합니다. 특히 `match`는 단순한 switch가 아니라 구조를 분해하는 도구이고, 왈러스는 중복 조회를 줄이며, t-string은 안전한 문자열 조합의 가능성을 엽니다. 각 기능이 **어떤 문제를 해결하는지** 중심으로 정리합니다.

## 핵심 개념 1: structural pattern matching

```python
def describe(event: dict) -> str:
    match event:
        case {"type": "order", "status": "paid", "amount": amount} if amount > 0:
            return f"결제 완료: {amount}"
        case {"type": "order", "status": status}:
            return f"주문 상태: {status}"
        case {"type": "refund"}:
            return "환불"
        case _:
            return "알 수 없음"
```

- `match`는 값의 **구조**를 검사합니다.
- `case {"key": value}`는 매핑 패턴으로, 키 존재와 값을 동시에 바인딩합니다.
- `case [first, *rest]`는 시퀀스 패턴입니다.
- `if` 가드로 추가 조건을 붙입니다.
- `_`는 와일드카드로, 어떤 값과도 매칭되며 바인딩하지 않습니다.
- 위에서 아래로 첫 매칭만 실행합니다.

### 클래스 패턴

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class Paid:
    transaction_id: str
    amount: int

@dataclass(frozen=True)
class Pending:
    retry_count: int

def status_text(state: Paid | Pending) -> str:
    match state:
        case Paid(amount=amount) if amount > 0:
            return f"결제됨 {amount}"
        case Paid():
            return "결제 금액 오류"
        case Pending(retry_count=n):
            return f"대기 {n}회"
```

- `ClassName(...)` 패턴은 `__match_args__` 또는 키워드로 속성을 분해합니다.
- dataclass는 필드 순서로 `__match_args__`를 제공합니다.
- 타입별 분기와 값 추출을 한곳에서 표현할 수 있습니다.

### OR 패턴과 캡처 주의

```python
match value:
    case 0 | 1:
        print("0 또는 1")
    case int() as n if n < 0:
        print("음수", n)
    case str() as s:
        print("문자열", s)
```

- `|`는 OR 패턴입니다.
- `as`로 매칭된 전체 값을 바인딩합니다.
- 하나의 패턴 안에서 같은 이름을 두 번 캡처할 수 없습니다.
- 캡처 이름은 기존 변수를 덮어쓸 수 있으므로, 상수 비교는 `case Color.RED:`처럼 점이 있는 이름을 씁니다.

> [!TIP]
> `match`는 "값이 무엇인가"보다 "**어떤 모양인가**"를 다룰 때 빛납니다. 단순한 값 비교라면 `if/elif`가 더 읽기 쉬울 수 있습니다.

## 핵심 개념 2: 왈러스 연산자

`:=`는 표현식 안에서 값을 바인딩합니다.

```python
import re

line = "order=HB-8001 status=paid"
if m := re.search(r"order=(\S+)", line):
    print(m.group(1))

values = [y for x in range(10) if (y := x * x) > 20]
print(values)
```

- 조건·컴프리헨션·while 문에서 중복 계산을 줄입니다.
- `while chunk := f.read(1024):`처럼 읽기 루프를 간결하게 만듭니다.
- 바인딩 범위는 현재 스코프입니다. 컴프리헨션 안에서 바인딩한 이름은 밖으로 새지 않습니다(구현 세부).
- 가독성을 위해 괄호를 쓰는 편이 좋습니다.

```python
while (line := f.readline()):
    process(line)
```

## 핵심 개념 3: PEP 695 type 문

```python
type OrderId = str
type Matrix[T] = list[list[T]]
type Handler = Callable[[str], None]
```

- `type` 문은 타입 별칭을 명시적으로 선언합니다.
- 제네릭 별칭도 만들 수 있습니다.
- 런타임에는 별칭이지만, 검사기와 문서화에 유용합니다.
- 기존 `TypeAlias`보다 간결하고 스코프가 명확합니다.
- 값 별칭과 타입 별칭을 구분해 의도를 드러냅니다. 타입 별칭은 런타임 검증이 아니라 정적 검사·문서화를 위한 도구입니다.

## 핵심 개념 4: f-string과 t-string

### f-string 개선(3.12+)

```python
name = "한빛"
print(f"{name:>10}")
print(f"{'quoted'}")
print(f"{1 + 2 = }")
```

- 3.12부터 같은 따옴표 중첩·백슬래시 사용 제한이 완화됐습니다.
- `=`를 붙이면 식과 결과를 함께 출력합니다(디버깅에 유용).
- 포맷 스펙은 그대로 지원됩니다.

### t-string(3.14)

```python
name = "한빛"
template = t"안녕하세요, {name}님"
print(template.strings)        # ('안녕하세요, ', '님')
print(template.values)         # ('한빛',)
print(template.interpolations[0].expression)  # name
```

- t-string은 즉시 문자열이 아니라 `Template` 객체를 만듭니다.
- 보간된 값과 원본 식을 분리해 검사·이스케이프·로깅에 활용할 수 있습니다.
- HTML·SQL·로그처럼 **문자열 조합 전에 검증**이 필요한 곳에 적합합니다.
- 표준 라이브러리의 `string.templatelib`에서 제공됩니다.

> [!WARNING]
> t-string은 아직 생태계 지원이 제한적입니다. 라이브러리·프레임워크가 Template을 이해하는지 확인한 뒤 도입합니다. 일반 문자열이 필요한 곳에는 `str(template)`을 씁니다.

## 핵심 개념 5: 지연 평가 애너테이션

파이썬 3.14부터 애너테이션은 기본적으로 **지연 평가**됩니다(PEP 649). `from __future__ import annotations` 없이도 순환 참조·정의 전 참조가 쉬워집니다.

```python
class Node:
    def __init__(self, next: Node | None = None):  # 정의 중 self 참조
        self.next = next
```

- 애너테이션은 필요할 때 평가됩니다.
- `typing.get_type_hints()`로 명시적으로 해석할 수 있습니다.
- 프레임워크가 애너테이션을 즉시 읽는 경우 동작 차이를 확인합니다.
- 기존 `from __future__ import annotations`와의 상호작용을 문서에서 확인합니다.

### 괄호 없는 except(3.14)

```python
try:
    parse()
except ValueError, TypeError:
    handle()
```

여러 예외를 괄호 없이 나열할 수 있게 됐습니다. 기존 `except (ValueError, TypeError):`도 계속 동작합니다. 팀 스타일을 통일합니다.

## 핵심 개념 6: 표준 라이브러리 변화

```python
from itertools import batched

for chunk in batched([1, 2, 3, 4, 5], 2):
    print(chunk)   # (1, 2), (3, 4), (5,)

from pathlib import Path

for root, dirs, files in Path(".").walk():
    ...
```

- `itertools.batched(iterable, n)`: 고정 크기 청크를 만듭니다. 마지막 청크는 작을 수 있습니다.
- `Path.walk()`(3.12+): 하향식 디렉터리 순회를 제공합니다.
- `tomllib`(3.11+): TOML 읽기.
- `typing.Self`·`override`: 상속 관계의 타입을 정확히 표현합니다.
- `copy.replace()`(3.13+): dataclass·namedtuple 등의 일부 필드를 바꾼 복사본을 만듭니다.

```python
from dataclasses import dataclass, replace

@dataclass(frozen=True)
class Point:
    x: int
    y: int

p = Point(1, 2)
print(replace(p, x=10))
```

## 핵심 개념 7: 도입 전략

- **런타임 버전을 확인합니다.** `sys.version_info`·`pyproject.toml`의 `requires-python`.
- **팀 합의를 거칩니다.** 새 문법은 읽는 사람의 학습 비용이 있습니다.
- **린터·포매터 설정을 맞춥니다.** ruff·black이 최신 문법을 지원하는지 확인합니다.
- **점진적으로 도입합니다.** 새 코드부터 적용하고, 기존 코드는 기회가 있을 때 정리합니다.
- **하위 호환을 확인합니다.** 라이브러리라면 지원 버전 범위를 명시합니다.

## 핵심 개념 8: match를 쓰지 말아야 할 때

```mermaid
flowchart TB
    A["분기할 값"] --> B{"구조를 분해해야 하나?"}
    B -->|"예"| C["match"]
    B -->|"아니오"| D{"단순 값 비교인가?"}
    D -->|"예"| E["if/elif 또는 dict 매핑"]
    D -->|"아니오"| F["다형성·전략 객체 검토"]
```

`match`는 강력하지만 모든 분기에 적합하지는 않습니다.

- 단순한 값 비교는 `if/elif`가 더 짧고 익숙합니다.
- 분기마다 같은 변수를 캡처만 하고 아무 구조 분해도 하지 않으면 `if`가 낫습니다.
- 분기 로직이 커지면 각 타입의 메서드(다형성)로 옮기는 편이 낫습니다.
- 성능이 중요한 hot path에서 `match`가 항상 빠른 것은 아닙니다. 대개 가독성 이유로 선택합니다.
- 패턴이 지나치게 많아지면 데이터 모델을 단순화하거나 전략 객체로 분리할 신호입니다.

### Self와 override

```python
from typing import Self, override

class Builder:
    def set_name(self, name: str) -> Self:
        self.name = name
        return self

class OrderBuilder(Builder):
    @override
    def set_name(self, name: str) -> Self:
        return super().set_name(name)
```

- `Self`는 "이 메서드를 호출한 클래스의 타입"을 표현합니다. 상속에서 반환 타입이 서브클래스로 유지됩니다.
- `@override`는 부모 메서드를 오버라이드한다는 의도를 검사기에 알립니다. 부모에 해당 메서드가 없으면 경고합니다.
- 메서드 이름 오타·시그니처 불일치를 조기에 잡습니다.

### Unpack과 가변 인자 타입

```python
from typing import Unpack, TypedDict

class Options(TypedDict):
    retries: int
    timeout: float

def connect(**options: Unpack[Options]) -> None:
    ...
```

`Unpack[TypedDict]`은 키워드 인자의 이름과 타입을 정적으로 검사합니다. `**kwargs: Any`보다 계약이 분명합니다.

### 마이그레이션 예

변경 전:

```python
def handle(event):
    if event.get("type") == "order":
        if event.get("status") == "paid":
            return "paid"
        return "order"
    if event.get("type") == "refund":
        return "refund"
    return "unknown"
```

변경 후:

```python
def handle(event: dict) -> str:
    match event:
        case {"type": "order", "status": "paid"}:
            return "paid"
        case {"type": "order"}:
            return "order"
        case {"type": "refund"}:
            return "refund"
        case _:
            return "unknown"
```

구조가 한눈에 보이고, 키 존재·값을 동시에 검사합니다. 다만 팀이 `match`에 익숙하지 않다면 리뷰 비용을 고려합니다.

### 버전별 기능 요약

| 버전 | 기능 |
|---|---|
| 3.10 | `match`, `X | Y` 타입 합집합 |
| 3.11 | `ExceptionGroup`·`except*`, `tomllib` |
| 3.12 | PEP 695 제네릭, f-string 개선, `itertools.batched` |
| 3.13 | `copy.replace`, 실험적 free-threading·JIT |
| 3.14 | t-string, 지연 평가 애너테이션, 괄호 없는 except |

버전별 기능은 지원 범위와 팀 환경을 확인한 뒤 도입합니다. 특히 라이브러리를 배포한다면 `requires-python`에 최소 버전을 명시합니다.

## 실무에서는

**match는 구조 분해에.** 이벤트·상태·메시지처럼 모양이 다양한 데이터를 다룰 때 `if/elif`보다 의도가 드러납니다. 단순 값 비교에는 `if`가 낫습니다.

**왈러스는 중복 제거에.** 정규식 매칭·파일 읽기·중첩 조회에서 같은 계산을 두 번 하지 않게 합니다. 과도하게 쓰면 가독성이 떨어집니다.

**type 문으로 도메인 타입을.** `OrderId`·`AmountCents` 같은 별칭으로 의미를 드러냅니다. 런타임 검증은 별도로 둡니다.

**t-string은 검증 경계에.** HTML·SQL·로그를 조합하기 전에 값을 검사하려는 라이브러리·프레임워크에서 유용합니다. 일반 문자열 처리에는 f-string이 간단합니다. 예를 들어 t-string의 `interpolations`를 순회하며 허용 타입·이스케이프 규칙을 적용한 뒤 최종 문자열을 만들 수 있습니다.

**버전 기능은 CI 매트릭스로.** 지원하는 최소·최대 버전에서 테스트합니다. 3.13의 실험적 free-threading·JIT는 기본 빌드에서 성능 특성이 다를 수 있으므로, 도입 전에 실제 워크로드로 측정합니다.

**흔한 실수**를 정리합니다.

- `match`를 모든 분기에 억지로 씁니다.
- 캡처 이름이 기존 변수를 덮어쓰는 것을 놓칩니다.
- 왈러스를 남용해 식이 복잡해집니다.
- t-string을 일반 문자열처럼 다룹니다.
- 지연 애너테이션과 프레임워크의 즉시 평가 가정이 충돌합니다.
- 지원 버전을 확인하지 않고 새 문법을 씁니다.

## 정리

- `match`는 리터럴·캡처·클래스·매핑·시퀀스 패턴과 가드로 구조를 분해합니다.
- 왈러스는 표현식 안에서 바인딩해 중복 계산을 줄입니다.
- PEP 695 `type` 문은 타입 별칭을 명확하게 선언합니다.
- f-string은 3.12+에서 개선됐고, t-string은 보간 전 검증을 가능하게 합니다.
- 3.14의 지연 평가 애너테이션과 괄호 없는 except, `batched`·`Path.walk` 같은 변화를 상황에 맞게 도입합니다. 새 문법은 가독성·도구 지원·지원 버전을 함께 보고 채택합니다.

## 다음 강의 예고

다음 모듈 [내부 동작과 성능](/courses/python/06-internals-performance/01-object-model-memory)에서는 객체 모델과 메모리, 바이트코드, GIL, 동시성·병렬성의 내부 동작을 다룹니다.

## 더 읽을거리

- [PEP 634 — Structural Pattern Matching](https://peps.python.org/pep-0634/)
- [PEP 572 — Assignment Expressions](https://peps.python.org/pep-0572/)
- [PEP 695 — Type Parameter Syntax](https://peps.python.org/pep-0695/)
- [PEP 750 — Template Strings](https://peps.python.org/pep-0750/)
- [PEP 649 — Deferred Evaluation of Annotations](https://peps.python.org/pep-0649/)
