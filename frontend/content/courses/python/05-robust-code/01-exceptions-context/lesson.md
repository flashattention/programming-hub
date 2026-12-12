---
title: "예외와 컨텍스트 매니저: 실패를 설계하는 법"
summary: "예외 계층과 사용자 정의 예외, raise from으로 원인을 보존하는 예외 연쇄, ExceptionGroup과 except*로 여러 실패를 다루는 법, with 문과 contextlib(contextmanager·suppress·ExitStack)으로 자원을 안전하게 정리하는 법을 배웁니다. 계좌 이체·파일 처리 예제로 실패 경로를 설계합니다."
duration: 60
level: 중급
tags: [python, exception, context-manager, contextlib, exception-group, raise-from]
requiresKey: false
objectives:
  - 예외 계층을 설계하고 사용자 정의 예외에 필요한 정보를 담을 수 있다
  - raise from과 __cause__로 예외 연쇄를 보존할 수 있다
  - ExceptionGroup과 except*로 여러 실패를 함께 처리할 수 있다
  - with 문과 contextlib으로 자원 정리를 자동화할 수 있다
  - try/except/else/finally의 실행 순서를 정확히 설명할 수 있다
---

## 왜 필요한가요?

코드는 정상 경로보다 **실패 경로**에서 더 자주 무너집니다. 파일이 없고, 네트워크가 끊기고, 잔액이 부족하고, 외부 API가 500을 돌려줍니다. 실패를 어떻게 표현하고, 어떤 정보를 남기고, 자원을 어떻게 정리하느냐가 운영 품질을 결정합니다.

파이썬에서 실패는 예외로 표현합니다. 하지만 `except Exception: pass`로 삼키면 원인을 잃고, `raise ValueError("실패")`만 던지면 호출자는 무엇이 잘못됐는지 알 수 없습니다. 컨텍스트 매니저 없이 파일·락·트랜잭션을 열면 예외가 났을 때 정리가 누락됩니다.

이 강의는 예외를 **정보를 가진 계약**으로 설계하고, `with`와 `contextlib`으로 정리를 자동화하며, 여러 실패를 `ExceptionGroup`으로 묶어 다루는 방법을 다룹니다.

## 핵심 개념 1: 예외 계층과 사용자 정의 예외

파이썬 예외는 계층입니다. `BaseException` 아래 `Exception`이 있고, 대부분의 애플리케이션 예외는 `Exception`을 상속합니다.

```text
BaseException
├── SystemExit
├── KeyboardInterrupt
├── GeneratorExit
└── Exception
    ├── ValueError
    ├── TypeError
    ├── OSError
    │   ├── FileNotFoundError
    │   └── PermissionError
    └── RuntimeError
```

- `except Exception`은 `SystemExit`·`KeyboardInterrupt`를 잡지 않습니다. 프로세스 종료 신호를 삼키지 않기 위한 설계입니다.
- `except BaseException`은 정말 특별한 경우(로깅 후 재던짐)에만 씁니다.
- 내장 예외로 의미를 표현할 수 있으면 그대로 씁니다. `ValueError`, `TypeError`, `KeyError`, `OSError`가 대표적입니다.

도메인 규칙은 사용자 정의 예외로 표현합니다.

```python
class PaymentError(Exception):
    """결제 도메인의 기본 예외"""

class InsufficientFunds(PaymentError):
    def __init__(self, balance: int, amount: int):
        self.balance = balance
        self.amount = amount
        super().__init__(f"잔액 부족: 잔액 {balance}, 요청 {amount}")

class PaymentDeclined(PaymentError):
    def __init__(self, reason: str, code: str):
        self.reason = reason
        self.code = code
        super().__init__(f"결제 거절({code}): {reason}")
```

- 공통 부모(`PaymentError`)를 두면 호출자가 도메인 예외만 묶어 잡을 수 있습니다.
- 필요한 데이터(잔액·금액·코드)를 속성으로 담습니다. 문자열만 던지면 호출자가 파싱해야 합니다.
- 메시지는 사람이 읽기 좋게, 코드는 기계가 분기하기 좋게 분리합니다.
- 예외 클래스에 `__str__`을 복잡하게 구현하기보다 `super().__init__(message)`를 씁니다.

> [!TIP]
> 예외 이름은 "무엇이 잘못됐는지"를 드러냅니다. `Error`, `Exception`만 붙인 `PaymentException2`보다 `InsufficientFunds`, `PaymentDeclined`가 낫습니다.

## 핵심 개념 2: raise from과 예외 연쇄

낮은 수준의 예외를 높은 수준의 의미로 바꿀 때 원인을 보존해야 합니다.

```python
import json

class ConfigError(Exception):
    pass

def load_config(path: str) -> dict:
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError as e:
        raise ConfigError(f"설정 파일이 없습니다: {path}") from e
    except json.JSONDecodeError as e:
        raise ConfigError(f"설정 파일 형식이 잘못됐습니다: {path}") from e
```

- `raise ... from e`는 `__cause__`를 설정해 "이 예외는 저 예외 때문에 발생했다"를 보존합니다.
- 트레이스백에 "The above exception was the direct cause..."가 표시됩니다.
- `raise ... from None`은 원인을 숨깁니다. 내부 구현을 감추고 사용자 친화적 메시지만 보여줄 때 제한적으로 씁니다.
- `except` 블록 안에서 그냥 `raise`하면 현재 예외를 그대로 재던집니다. 새 예외를 던지면 `__context__`에 암묵적 연쇄가 남습니다.

```python
try:
    load_config("missing.json")
except ConfigError as e:
    print(type(e.__cause__).__name__)   # FileNotFoundError
```

> [!WARNING]
> `except Exception as e: raise RuntimeError("실패")`처럼 원인을 버리면 디버깅이 불가능해집니다. 최소한 `from e`를 붙이거나 메시지에 원인을 포함합니다.

## 핵심 개념 3: try/except/else/finally

```python
def parse_order(raw: str) -> dict:
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        raise ValueError("주문 JSON이 올바르지 않습니다") from e
    else:
        # 예외가 없을 때만 실행
        if "id" not in data:
            raise ValueError("id가 없습니다")
        return data
    finally:
        # 성공·실패와 무관하게 항상 실행
        cleanup()
```

- `else`는 try 블록에서 예외가 나지 않았을 때만 실행됩니다. 성공 후 처리를 `try` 안에 두면 그 처리의 예외까지 같은 `except`에 잡히는 실수를 막습니다.
- `finally`는 `return`·`break`·예외와 무관하게 실행됩니다. 자원 정리에 씁니다.
- `finally`에서 `return`하면 예외가 삼켜질 수 있어 피합니다.
- `except`는 구체적인 예외부터 위에 둡니다. `except Exception`을 먼저 두면 뒤의 절이 도달 불가능해집니다.

```mermaid
flowchart TB
    A["try 블록 실행"] --> B{"예외 발생?"}
    B -->|"예외"| C["매칭되는 except"]
    B -->|"없음"| D["else 블록"]
    C --> E["finally 블록"]
    D --> E
    E --> F["다음 코드"]
```

`else`와 `finally`의 위치를 그림으로 기억하면 실행 순서를 헷갈리지 않습니다. 예외가 잡히지 않아도 `finally`는 실행된 뒤 예외가 전파됩니다.

### 예외를 삼키지 않기

```python
try:
    send_notification(order)
except NotificationError:
    logger.exception("알림 실패: 주문 %s", order["id"])
    # 알림 실패는 주문 처리를 막지 않는다는 정책이면 계속 진행
```

삼키는 경우에도 **로그와 정책**이 있어야 합니다. 아무 기록 없이 `pass`하면 장애를 놓칩니다.

## 핵심 개념 4: ExceptionGroup과 except*

여러 작업을 동시에 처리하다 보면 실패가 여러 개 생깁니다. 파이썬 3.11+의 `ExceptionGroup`은 여러 예외를 하나로 묶습니다.

```python
errors = []
for order_id in order_ids:
    try:
        process(order_id)
    except Exception as e:
        errors.append(e)

if errors:
    raise ExceptionGroup("주문 처리 실패", errors)
```

`except*`는 그룹 안의 예외를 타입별로 나눠 처리합니다.

```python
try:
    raise ExceptionGroup("batch", [ValueError("bad id"), TypeError("bad type")])
except* ValueError as eg:
    print("값 오류", len(eg.exceptions))
except* TypeError as eg:
    print("타입 오류", len(eg.exceptions))
```

- `except*`는 그룹을 평탄화해 매칭되는 예외만 처리하고, 나머지는 다시 묶어 전파합니다.
- 일반 `except`로 `ExceptionGroup`을 잡으면 전체를 한 덩어리로 처리합니다.
- `ExceptionGroup`은 `Exception`을 상속하고, `BaseExceptionGroup`은 `BaseException`을 상속합니다.
- `eg.exceptions`로 개별 예외를 순회합니다.
- 중첩 그룹은 `split()`·`subgroup()`으로 나눌 수 있습니다.

> [!NOTE]
> `except*`는 같은 try 문에서 여러 개를 쓸 수 있지만, `except`와 섞을 수는 없습니다. 그룹 처리는 "부분 실패를 모아 보고"하는 배치 작업에 잘 맞습니다.

## 핵심 개념 5: with 문과 컨텍스트 매니저

`with`는 진입 시 `__enter__`, 종료 시 `__exit__`를 호출합니다. 예외가 나도 `__exit__`가 실행되어 자원을 정리합니다.

```python
with open("orders.json", encoding="utf-8") as f:
    data = json.load(f)
```

직접 구현할 수도 있습니다.

```python
class Timer:
    def __enter__(self):
        import time
        self.start = time.perf_counter()
        return self

    def __exit__(self, exc_type, exc, tb):
        import time
        self.elapsed = time.perf_counter() - self.start
        return False   # 예외를 삼키지 않음
```

- `__exit__`의 반환값이 True면 예외를 삼킵니다. 명시적인 경우가 아니면 False를 반환합니다.
- `__enter__`의 반환값이 `as` 변수에 바인딩됩니다.
- `__exit__`는 예외 타입·예외 객체·트레이스백을 받습니다.
- 여러 컨텍스트를 한 `with`에 콤마로 나열할 수 있습니다.

## 핵심 개념 6: contextlib

`contextlib`는 컨텍스트 매니저 작성을 단순화합니다.

### @contextmanager

```python
from contextlib import contextmanager

@contextmanager
def transaction(conn):
    conn.execute("BEGIN")
    try:
        yield conn
    except Exception:
        conn.execute("ROLLBACK")
        raise
    else:
        conn.execute("COMMIT")
```

- `yield` 앞은 진입, 뒤는 종료입니다.
- `try/except/else`로 커밋·롤백을 표현합니다.
- `yield` 뒤에서 예외를 다시 던지지 않으면 삼킨 것이 됩니다. 반드시 `raise`합니다.
- `finally`로 항상 실행할 정리를 넣을 수 있습니다.

### suppress

```python
from contextlib import suppress

with suppress(FileNotFoundError):
    os.remove("temp.json")
```

특정 예외만 무시합니다. `try/except/pass`보다 의도가 분명합니다.

### ExitStack

동적으로 여러 자원을 열 때 유용합니다.

```python
from contextlib import ExitStack

with ExitStack() as stack:
    files = [stack.enter_context(open(p, encoding="utf-8")) for p in paths]
    # 블록을 벗어나면 역순으로 모두 닫힌다
```

- `enter_context`로 컨텍스트 매니저를 등록합니다.
- 블록 종료 시 역순으로 `__exit__`가 호출됩니다.
- 중간에 예외가 나도 이미 연 자원은 정리됩니다.
- `callback`·`push`로 임의 정리 함수를 등록할 수 있습니다.

## 핵심 개념 7: 실패 정책 설계

예외를 설계할 때 다음을 정합니다.

1. **복구 가능한가?** 재시도·폴백이 가능하면 호출자가 잡을 수 있는 예외로 둡니다.
2. **누가 책임지는가?** 프로그래머 오류(`TypeError`, `ValueError`)와 운영 실패(네트워크·외부 API)를 구분합니다.
3. **어떤 정보가 필요한가?** ID·코드·잔액·경로를 예외에 담습니다.
4. **어디서 로깅하는가?** 경계(진입점)에서 한 번 로깅하고, 내부에서는 전파합니다. 모든 계층에서 로깅하면 로그가 중복됩니다.
5. **사용자에게 무엇을 보여주는가?** 내부 예외 메시지를 그대로 노출하지 않습니다. 코드와 사용자 메시지를 분리합니다.

```python
class AppError(Exception):
    code = "internal_error"
    user_message = "처리 중 문제가 발생했습니다"

class OrderNotFound(AppError):
    code = "order_not_found"
    user_message = "주문을 찾을 수 없습니다"
```

API 경계에서 `code`·`user_message`를 응답으로 변환하고, 내부 상세는 로그에만 남깁니다.

## 실무에서는

**도메인 예외 계층을 만듭니다.** 공통 부모로 묶어 호출자가 도메인 실패만 잡게 합니다. 인프라 예외(`OSError`, `httpx.TransportError`)와 분리합니다.

**원인을 보존합니다.** 저수준 예외를 고수준으로 바꿀 때 `raise ... from e`를 씁니다. 로그에 스택과 원인이 함께 남습니다.

**자원은 with로.** 파일·락·DB 세션·트랜잭션은 컨텍스트 매니저로 엽니다. 수동 `close()`는 예외 경로에서 누락되기 쉽습니다.

**부분 실패를 모읍니다.** 배치·병렬 작업은 `ExceptionGroup`으로 실패를 모아 한 번에 보고합니다. 첫 실패에서 전체를 중단할지, 나머지를 계속할지 정책을 정합니다.

**경계에서 로깅합니다.** 내부 함수는 예외를 전파하고, API·워커 진입점에서 컨텍스트(주문 ID, 요청 ID)와 함께 로깅합니다.

**민감 정보를 예외에 담지 않습니다.** 비밀번호·토큰·카드 번호가 예외 메시지나 `args`에 들어가면 로그·에러 트래커로 유출됩니다. 필요한 식별자만 남기고 원문은 마스킹합니다.

**흔한 실수**를 정리합니다.

- `except Exception: pass`로 예외를 삼킵니다.
- 원인 예외를 버리고 새 예외만 던집니다.
- `finally`에서 `return`해 예외를 숨깁니다.
- `__exit__`에서 True를 반환해 의도치 않게 예외를 삼킵니다.
- `@contextmanager`에서 `yield` 뒤 예외를 재던지지 않습니다.
- 사용자 응답에 내부 예외 메시지를 그대로 노출합니다.
- 모든 계층에서 로깅해 같은 오류를 여러 번 기록합니다.

## 정리

- 예외는 계층으로 설계하고, 도메인 정보를 속성으로 담습니다.
- `raise ... from e`로 원인을 보존하고, `from None`은 의도적으로 숨길 때만 씁니다.
- `else`는 성공 후 처리, `finally`는 항상 실행할 정리에 씁니다.
- `ExceptionGroup`과 `except*`로 여러 실패를 모아 처리합니다.
- `with`와 `contextlib`(contextmanager·suppress·ExitStack)으로 자원 정리를 자동화합니다.
- 경계에서 한 번 로깅하고, 사용자 메시지와 내부 상세를 분리합니다.

## 다음 강의 예고

다음 강의 [타입 힌트](/courses/python/05-robust-code/02-type-hints)에서는 제네릭·Protocol·TypedDict·Literal·overload와 PEP 695 문법, mypy·pyright로 정적 검사를 도입하는 법을 다룹니다.

## 더 읽을거리

- [Python — Errors and Exceptions](https://docs.python.org/3/tutorial/errors.html)
- [Python — contextlib](https://docs.python.org/3/library/contextlib.html)
- [PEP 654 — Exception Groups and except*](https://peps.python.org/pep-0654/)
- [Python — Built-in Exceptions](https://docs.python.org/3/library/exceptions.html)
