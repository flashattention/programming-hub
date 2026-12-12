---
title: "파이썬다운 설계: 패턴·클린 아키텍처·안티패턴"
summary: "디자인 패턴을 파이썬식으로 표현하는 법(함수·일급 객체·프로토콜), 전략·팩토리·어댑터·관찰자·템플릿 메서드의 실용적 형태, 도메인·애플리케이션·인프라 계층 분리와 의존성 역전, 하나님 객체·빈약한 모델·숨은 전역 상태 같은 안티패턴, 코드 리뷰 체크리스트를 다룹니다."
duration: 60
level: 중급
tags: [python, design-patterns, clean-architecture, dependency-inversion, anti-patterns, code-review]
requiresKey: false
objectives:
  - 전략·팩토리·어댑터·관찰자 패턴을 파이썬의 함수·프로토콜로 표현할 수 있다
  - 도메인·애플리케이션·인프라 계층을 분리하고 의존성을 역전할 수 있다
  - 하나님 객체·빈약한 모델·숨은 전역 상태 같은 안티패턴을 식별할 수 있다
  - 과잉 추상화와 적절한 추상화를 구분할 수 있다
  - 코드 리뷰 체크리스트로 설계 품질을 점검할 수 있다
---

## 왜 필요한가요?

디자인 패턴은 언어 독립적인 해법이지만, 파이썬에서는 표현이 달라집니다. 자바식 `Strategy` 인터페이스와 구현 클래스 여러 개보다 **함수를 인자로 넘기는 것**이 더 간단할 때가 많습니다. `Factory` 클래스보다 **레지스트리 딕셔너리**가 명확합니다. 패턴을 그대로 옮기면 코드가 불필요하게 무거워집니다.

동시에 설계 원칙은 여전히 중요합니다. 비즈니스 규칙이 프레임워크·DB·HTTP에 뒤엉키면 테스트가 어려워지고 변경이 느려집니다. 반대로 모든 것에 추상화를 넣으면 읽기 어려운 코드가 됩니다.

이 강의는 **파이썬다운 표현**으로 패턴을 가볍게 적용하고, **계층 분리와 의존성 역전**으로 테스트 가능한 구조를 만들며, 흔한 안티패턴을 피하는 기준을 다룹니다.

## 핵심 개념 1: 전략 패턴 = 일급 함수

전략 패턴은 알고리즘을 교체 가능하게 만듭니다. 파이썬에서는 함수가 일급 객체이므로 클래스 계층이 필요 없습니다.

```python
from collections.abc import Callable

PriceStrategy = Callable[[int], int]

def no_discount(amount: int) -> int:
    return amount

def percent_discount(rate: float) -> PriceStrategy:
    def apply(amount: int) -> int:
        return int(amount * (1 - rate))
    return apply

def final_price(amount: int, strategy: PriceStrategy) -> int:
    return strategy(amount)

print(final_price(10_000, no_discount))
print(final_price(10_000, percent_discount(0.1)))
```

- 함수 시그니처가 계약입니다.
- 상태가 필요하면 클로저·`functools.partial`·작은 클래스를 씁니다.
- 여러 메서드가 필요한 복잡한 전략은 `Protocol`로 표현합니다.

```python
from typing import Protocol

class Pricing(Protocol):
    def price(self, amount: int) -> int: ...
    def label(self) -> str: ...
```

## 핵심 개념 2: 팩토리 = 레지스트리

객체 생성 분기를 한곳에 모읍니다. 파이썬에서는 딕셔너리 레지스트리가 간결합니다.

```python
from collections.abc import Callable

Handler = Callable[[dict], str]
registry: dict[str, Handler] = {}

def register(kind: str):
    def decorator(fn: Handler) -> Handler:
        registry[kind] = fn
        return fn
    return decorator

@register("order")
def handle_order(event: dict) -> str:
    return f"주문 {event['id']}"

@register("refund")
def handle_refund(event: dict) -> str:
    return f"환불 {event['id']}"

def dispatch(event: dict) -> str:
    try:
        handler = registry[event["type"]]
    except KeyError:
        raise ValueError(f"알 수 없는 이벤트: {event['type']}") from None
    return handler(event)
```

- 등록과 사용이 분리됩니다.
- 새 타입 추가 시 기존 분기문을 수정하지 않습니다.
- 레지스트리는 테스트에서 초기화·격리해야 합니다.
- 복잡한 생성 로직·의존성 주입은 팩토리 함수·DI 컨테이너로 확장합니다.

## 핵심 개념 3: 어댑터와 의존성 역전

외부 라이브러리의 인터페이스를 도메인에 맞게 감쌉니다.

```python
from typing import Protocol

class Clock(Protocol):
    def now(self) -> str: ...

class PaymentGateway(Protocol):
    def charge(self, amount: int) -> str: ...

class OrderService:
    def __init__(self, clock: Clock, gateway: PaymentGateway):
        self._clock = clock
        self._gateway = gateway

    def place(self, order_id: str, amount: int) -> dict:
        tx = self._gateway.charge(amount)
        return {"id": order_id, "paid_at": self._clock.now(), "tx": tx}
```

- `OrderService`는 구체 구현을 모릅니다.
- 테스트에서는 `FakeClock`·`FakeGateway`를 주입합니다.
- 인프라 구현은 어댑터가 담당합니다.
- 의존성 방향이 도메인 → 추상에 머물고, 인프라가 도메인을 향합니다(의존성 역전).

```mermaid
flowchart TB
    A["도메인<br/>OrderService"] --> B["추상<br/>Clock·PaymentGateway"]
    C["인프라<br/>SystemClock·HttpGateway"] --> B
    D["테스트<br/>FakeClock·FakeGateway"] --> B
```

## 핵심 개념 4: 관찰자 = 콜백·이벤트

상태 변화를 여러 곳에 알립니다.

```python
from collections.abc import Callable

class OrderEvents:
    def __init__(self) -> None:
        self._subscribers: list[Callable[[str], None]] = []

    def subscribe(self, fn: Callable[[str], None]) -> None:
        self._subscribers.append(fn)

    def emit(self, order_id: str) -> None:
        for fn in list(self._subscribers):
            fn(order_id)
```

- 콜백 리스트가 가장 단순한 관찰자입니다.
- 구독 해제·예외 격리·비동기 전달을 설계합니다.
- 강한 참조가 객체 수명을 늘릴 수 있어 `weakref`를 고려합니다.
- 이벤트 버스·메시지 큐로 확장할 수 있습니다.

## 핵심 개념 5: 템플릿 메서드 = 함수 조합

알고리즘 골격을 고정하고 일부 단계를 교체합니다.

```python
def import_orders(fetch, parse, save) -> int:
    raw = fetch()
    rows = parse(raw)
    save(rows)
    return len(rows)
```

- 상속 기반 템플릿 메서드보다 함수 조합이 유연합니다.
- 단계별 함수를 테스트·교체하기 쉽습니다.
- 단계가 많아지면 파이프라인·커맨드 객체로 확장합니다.

## 핵심 개념 6: 계층 분리

- **도메인**: 엔티티·값 객체·비즈니스 규칙. 프레임워크를 모릅니다.
- **애플리케이션**: 유스케이스·오케스트레이션. 도메인과 인프라 추상에 의존합니다.
- **인프라**: DB·HTTP·메시지·설정. 추상 구현을 제공합니다.
- **표현**: API·CLI·UI. 입력 변환·검증·응답을 담당합니다.

```text
presentation → application → domain
                    ↑
                infrastructure
```

도메인이 인프라를 import하지 않게 합니다. 의존성은 생성자 주입·프로토콜로 뒤집습니다. 작은 서비스에서는 계층을 과도하게 나누지 않고, 변경 축이 생길 때 분리합니다.

## 핵심 개념 7: 안티패턴

### 하나님 객체

한 클래스가 주문·결제·알림·재고·로깅을 모두 담당합니다. 변경 이유가 많아지고 테스트가 어려워집니다. 책임을 나눕니다.

### 빈약한 도메인 모델

데이터만 있고 규칙은 서비스 곳곳에 흩어진 구조입니다. 검증·상태 전이를 값 객체·엔티티로 옮깁니다.

### 숨은 전역 상태

모듈 전역 캐시·설정·커넥션을 함수가 직접 참조합니다. 테스트 격리가 어려워집니다. 생성자 주입·명시적 컨텍스트로 바꿉니다.

### 과잉 추상화

구현이 하나뿐인 인터페이스·팩토리·레이어를 기계적으로 만듭니다. 읽기 비용만 늘어납니다. 변경 가능성이 확인될 때 추상화합니다.

### 예외 삼키기·매직 문자열

실패를 숨기거나 문자열 상수를 곳곳에 씁니다. 로깅·재던짐·Enum을 씁니다.

## 핵심 개념 8: 코드 리뷰 체크리스트

- 이름이 의도를 드러내는가?
- 함수가 한 가지 일을 하는가?
- 경계 입력·오류를 처리하는가?
- 숨은 전역 상태·부작용이 있는가?
- 테스트가 행동을 검증하는가?
- 추상화가 실제 변경 축을 반영하는가?
- 보안·성능·관측 가능성이 고려됐는가?
- 문서·타입·예외 계약이 일관적인가?

리뷰는 취향이 아니라 **위험과 계약**에 집중합니다. 스타일은 린터·포매터에 맡깁니다.

## 핵심 개념 9: 패턴 카탈로그(파이썬식)

| 패턴 | 파이썬식 표현 | 사용 시점 |
|---|---|---|
| 전략 | 콜러블·Protocol | 알고리즘 교체 |
| 팩토리 | 딕셔너리 레지스트리·함수 | 생성 분기 중앙화 |
| 어댑터 | 얇은 래퍼 클래스·함수 | 외부 API 격리 |
| 관찰자 | 콜백 리스트·이벤트 버스 | 상태 변화 알림 |
| 템플릿 메서드 | 함수 조합·파이프라인 | 단계 고정·일부 교체 |
| 데코레이터 | `functools.wraps`·클로저 | 횡단 관심사 |
| 커맨드 | `dataclass` + `__call__` | 작업 큐·실행 취소 |
| 상태 | `Enum` + 전이 함수 | 상태 머신 |
| 널 객체 | 기본 구현·`None` 대신 빈 객체 | 분기 제거 |
| 단일 책임 | 작은 함수·클래스 | 변경 이유 분리 |

패턴 이름을 코드에 강제하지 않습니다. **의도와 형태**가 중요합니다.

## 핵심 개념 10: 리팩터링 예

변경 전: 분기와 부수 효과가 뒤섞인 함수.

```python
def process(event):
    if event["type"] == "order":
        send_email(event["email"], "주문 접수")
        db.save(event)
        log("order", event["id"])
    elif event["type"] == "refund":
        send_email(event["email"], "환불 완료")
        db.save(event)
        log("refund", event["id"])
    else:
        raise ValueError("unknown")
```

변경 후: 핸들러 레지스트리 + 공통 파이프라인.

```python
def handle_order(event):
    return "주문 접수"

def handle_refund(event):
    return "환불 완료"

HANDLERS = {"order": handle_order, "refund": handle_refund}

def process(event, notifier, repo, logger):
    handler = HANDLERS.get(event["type"])
    if handler is None:
        raise ValueError("unknown")
    message = handler(event)
    notifier.send(event["email"], message)
    repo.save(event)
    logger(event["type"], event["id"])
```

- 분기 대신 레지스트리.
- 부수 효과를 인자로 주입.
- 핸들러는 메시지 계산에 집중.
- 테스트에서 Fake를 주입.

## 핵심 개념 11: 아키텍처 테스트

구조가 무너지지 않게 자동 검사할 수 있습니다.

- 도메인 모듈이 `fastapi`·`sqlalchemy`를 import하지 않는지 검사합니다.
- `import-linter`(파이썬 도구)로 계층 의존 규칙을 강제합니다.
- 패키지 경계를 테스트로 확인합니다.
- 공개 API(`__all__`)를 문서화합니다.

```python
# 개념: 도메인 모듈의 import를 검사
import ast
from pathlib import Path

FORBIDDEN = {"fastapi", "sqlalchemy", "httpx"}

def check_domain_imports(root: Path) -> list[str]:
    problems = []
    for path in root.rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name.split(".")[0] in FORBIDDEN:
                        problems.append(f"{path}: {alias.name}")
            elif isinstance(node, ast.ImportFrom) and node.module:
                if node.module.split(".")[0] in FORBIDDEN:
                    problems.append(f"{path}: {node.module}")
    return problems
```

작은 프로젝트에서는 과합니다. 팀이 커지고 계층이 많아질 때 도입합니다.

## 핵심 개념 12: 의사결정 기록

설계 결정은 코드만으로 드러나지 않습니다. ADR(Architecture Decision Record)을 남깁니다.

```text
# ADR-001: 결제 게이트웨이 추상화

## 상태
승인됨

## 맥락
카드·계좌이체·포인트 등 결제 수단이 늘어난다.

## 결정
PaymentGateway Protocol을 두고 인프라 어댑터가 구현한다.

## 결과
- 테스트에서 Fake 주입 가능
- 새 수단 추가 시 어댑터만 추가
- 추상화 비용: 간접 계층 1개
```

- 결정·대안·결과를 짧게 남깁니다.
- 나중에 왜 이 구조인지 설명할 수 있습니다.
- 되돌릴 조건도 적습니다.

## 실무에서는

**변경 축을 찾습니다.** 결제 수단·알림 채널·저장소처럼 실제로 교체되는 지점에 추상화를 둡니다.

**함수 우선.** 전략·팩토리·템플릿은 함수·딕셔너리·프로토콜로 가볍게 표현합니다.

**도메인을 보호합니다.** 프레임워크·DB 타입이 도메인에 새지 않게 어댑터를 둡니다.

**테스트 가능성을 지표로.** 의존성 주입이 잘 되어 있으면 테스트가 쉽습니다. 테스트가 어렵다면 설계를 의심합니다.

**과잉 추상화를 경계합니다.** 구현이 하나이고 변경 계획이 없으면 추상화를 미룹니다.

**흔한 실수**를 정리합니다.

- 패턴 이름을 붙이기 위해 클래스를 늘립니다.
- 모든 것에 인터페이스를 만듭니다.
- 도메인이 인프라를 직접 import합니다.
- 전역 상태로 테스트를 오염시킵니다.
- 리뷰에서 스타일만 지적합니다.
- 추상화 없이 분기문을 계속 추가합니다.

**패턴은 어휘로 씁니다.** "여기 전략을 쓰자"는 대화를 빠르게 만들지만, 코드에 `StrategyImplFactory`를 만들 필요는 없습니다. 형태가 단순하면 이름을 붙이지 않아도 됩니다. 중요한 것은 변경 비용과 테스트 가능성입니다.

## 정리

- 파이썬에서는 함수·딕셔너리·프로토콜로 전략·팩토리·템플릿을 가볍게 표현합니다. 클래스 계층은 계약이 복잡해질 때만 도입합니다.
- 어댑터와 의존성 역전으로 도메인을 인프라에서 분리합니다.
- 관찰자는 콜백·이벤트로, 계층은 도메인·애플리케이션·인프라·표현으로 나눕니다.
- 하나님 객체·빈약한 모델·숨은 전역·과잉 추상화를 경계합니다. 구조는 팀과 변경 빈도에 맞게 점진적으로 발전시킵니다.
- 리뷰는 위험·계약·테스트 가능성에 집중합니다. 좋은 설계는 코드를 짧게 만드는 것이 아니라 변경과 검증을 쉽게 만드는 것입니다.

## 다음 강의 예고

다음 강의 [캡스톤: 비동기 수집 → 파이프라인 → API](/courses/python/12-professional-trends/02-capstone)에서는 동시성·검증·저장·서빙·테스트를 한 프로젝트로 묶습니다.

## 더 읽을거리

- [Python — Data model](https://docs.python.org/3/reference/datamodel.html)
- [Martin Fowler — Patterns of Enterprise Application Architecture](https://martinfowler.com/books/eaa.html)
- [Robert C. Martin — Clean Architecture](https://www.oreilly.com/library/view/clean-architecture-a/9780134494272/)
- [Python — typing.Protocol](https://docs.python.org/3/library/typing.html#typing.Protocol)
