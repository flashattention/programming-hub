---
title: "모듈과 패키지: import의 동작과 공개 API 설계"
summary: "파이썬의 import가 모듈을 찾고 캐시하는 과정, 모듈과 패키지의 차이, `__init__.py`와 재노출, 절대·상대 import, `__name__ == \"__main__\"` 가드, 순환 import와 지연 import, 공개 API(`__all__`), importlib로 동적 로딩하는 법을 다룹니다."
duration: 55
level: 초급
tags: [python, module, package, import, __init__, __all__, importlib, circular-import]
requiresKey: false
objectives:
  - 모듈과 패키지의 차이와 import 탐색·캐시 과정을 설명할 수 있다
  - __init__.py로 패키지 공개 API를 설계하고 재노출할 수 있다
  - 절대 import와 상대 import의 차이를 이해하고 상황에 맞게 사용할 수 있다
  - __name__ 가드와 순환 import·지연 import 패턴을 적용할 수 있다
  - importlib로 파일·이름에서 모듈을 동적으로 로드할 수 있다
---

## 왜 필요한가요?

코드가 커지면 파일을 나눕니다. `order.py`, `payment.py`, `db.py`처럼 역할별로 모듈을 만들고, 패키지로 묶고, 필요한 것만 import합니다. 이때 "왜 import가 안 되지?", "왜 같은 모듈이 두 번 로드되지?", "패키지에서 무엇을 공개해야 하지?" 같은 문제가 생깁니다.

파이썬의 import는 단순히 파일을 읽는 것이 아니라 **모듈을 찾고, 실행하고, 캐시하는 과정**입니다. 이 과정을 이해하면 순환 import, 실행 위치에 따른 경로 문제, 패키지 공개 API 설계를 훨씬 수월하게 다룰 수 있습니다.

이 강의는 `import` 문 뒤에서 일어나는 일과, 라이브러리·애플리케이션에서 모듈을 깔끔하게 구성하는 법을 다룹니다.

## 핵심 개념 1: 모듈과 패키지

- **모듈(module)**: `.py` 파일 하나. `import math`처럼 불러옵니다.
- **패키지(package)**: 모듈을 담은 디렉터리. `__init__.py`가 있으면 전통적인 패키지입니다.
- **네임스페이스 패키지**: `__init__.py` 없이도 디렉터리로 인식되는 패키지(3.3+).
- **서브모듈**: `import package.submodule`로 불러오는 하위 모듈.

```text
shop/
├── __init__.py
├── orders.py
├── payments.py
└── db/
    ├── __init__.py
    └── sqlite.py
```

```python
import shop.orders
from shop import payments
from shop.db.sqlite import connect
```

- `import shop.orders`는 `shop`과 `shop.orders`를 `sys.modules`에 등록합니다.
- `from shop import payments`는 `shop` 패키지를 먼저 import하고 `payments` 속성을 가져옵니다.
- `from shop.orders import create_order`는 함수·클래스 같은 객체를 직접 가져옵니다.

## 핵심 개념 2: import 탐색과 캐시

`import x`는 대략 다음 순서로 동작합니다.

1. `sys.modules`에 `x`가 있으면 재사용합니다.
2. `sys.path`의 각 경로에서 `x.py`·`x/__init__.py`를 찾습니다.
3. 찾은 모듈을 실행해 모듈 객체를 만듭니다.
4. `sys.modules`에 등록하고, import한 네임스페이스에 바인딩합니다.

```python
import sys

print("math" in sys.modules)
import math
print("math" in sys.modules)
print(math.__name__, math.__file__)
```

- 모듈은 **한 번만 실행**되고 캐시됩니다. 두 번 import해도 같은 객체입니다.
- `sys.path`에는 스크립트 디렉터리·PYTHONPATH·표준 라이브러리·site-packages가 들어갑니다.
- 실행 위치에 따라 `sys.path[0]`이 달라져 import가 실패할 수 있습니다.
- 패키지 안에서는 절대 import를 쓰면 실행 위치 영향을 덜 받습니다.

> [!WARNING]
> 파일 이름을 `random.py`, `json.py`처럼 표준 라이브러리와 같게 지으면, 같은 디렉터리 파일이 표준 모듈을 가려 심각한 버그가 생깁니다. `sys.path[0]`이 먼저 탐색되기 때문입니다.

## 핵심 개념 3: __init__.py와 공개 API

`__init__.py`는 패키지가 import될 때 실행됩니다. 공개 API를 정의하는 곳으로 씁니다.

```python
# shop/__init__.py
from .orders import create_order, Order
from .payments import pay

__all__ = ["create_order", "Order", "pay"]
```

```python
from shop import create_order, pay
```

- 재노출(re-export)로 사용자가 내부 구조를 몰라도 되게 합니다.
- `__all__`은 `from shop import *`와 문서화에 영향을 줍니다.
- `__init__.py`에 무거운 초기화를 넣으면 import가 느려집니다. 필요한 것만 노출합니다.
- 내부 구현 모듈은 `_internal` 같은 이름으로 숨기기도 합니다.
- 버전은 `__version__`으로 노출할 수 있습니다.

## 핵심 개념 4: 절대 import와 상대 import

```python
# 절대 import
from shop.orders import Order
from shop.db.sqlite import connect

# 상대 import (패키지 내부)
from .orders import Order
from ..db import sqlite
```

- 절대 import는 최상위 패키지부터 전체 경로를 씁니다. 명확하고 이동에 강합니다.
- 상대 import는 현재 패키지 기준입니다. 패키지 이름이 바뀌어도 내부 import가 유지됩니다.
- 상대 import는 패키지 안에서만 동작합니다. 스크립트로 직접 실행하면 실패할 수 있습니다.
- 공개 API·테스트에서는 절대 import, 패키지 내부 구현에서는 상대 import를 섞어 쓰는 팀도 많습니다.
- `__init__.py`에서 상대 import를 쓰면 순환 import 위험이 커집니다.

## 핵심 개념 5: __name__ 가드

```python
def main() -> None:
    print("실행")

if __name__ == "__main__":
    main()
```

- 모듈을 직접 실행하면 `__name__`은 `"__main__"`입니다.
- import되면 `__name__`은 모듈 이름입니다.
- 가드가 없으면 import만 해도 실행됩니다.
- 테스트·재사용을 위해 진입점을 `main()`으로 분리합니다.
- `python -m package.module`로 실행하면 패키지 컨텍스트가 유지됩니다.

## 핵심 개념 6: 순환 import와 지연 import

두 모듈이 서로를 import하면 순환 import가 됩니다.

```python
# a.py
from b import b_func

def a_func():
    return b_func()

# b.py
from a import a_func   # 순환

def b_func():
    return "b"
```

- import 중에는 모듈이 아직 완전히 초기화되지 않았을 수 있습니다.
- 함수 안에서 import하면 호출 시점까지 미룰 수 있습니다(지연 import).
- 공통 의존을 별도 모듈로 분리합니다.
- 타입 힌트만 필요하면 `if TYPE_CHECKING:`과 문자열 애너테이션을 씁니다.
- 순환 import는 설계 신호일 수 있습니다. 계층을 점검합니다.

```python
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from shop.orders import Order

def handle(order: "Order") -> None:
    ...
```

## 핵심 개념 7: 패키지 구조와 실행

```text
project/
├── pyproject.toml
├── src/
│   └── shop/
│       ├── __init__.py
│       ├── __main__.py
│       └── orders.py
└── tests/
```

- `src/` 레이아웃은 설치된 패키지와 개발 중 코드를 분리합니다.
- `python -m shop`은 `shop/__main__.py`를 실행합니다.
- `pyproject.toml`에 패키지·엔트리 포인트를 정의합니다.
- 테스트는 설치된 패키지 또는 `src`를 경로에 추가해 import합니다.
- 실행 스크립트와 라이브러리 코드를 분리합니다.

```python
# shop/__main__.py
from .orders import create_order

if __name__ == "__main__":
    print(create_order("HB-1"))
```

## 핵심 개념 8: importlib와 동적 로딩

파일 경로·이름으로 모듈을 동적으로 로드할 수 있습니다.

```python
import importlib
import importlib.util

math = importlib.import_module("math")
print(math.sqrt(9))

spec = importlib.util.spec_from_file_location("dynamic", "/tmp/dynamic.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
```

- `importlib.import_module(name)`은 문자열 이름으로 import합니다.
- `spec_from_file_location`은 파일 경로로 모듈을 만듭니다.
- 플러그인·설정 로더·테스트에서 유용합니다.
- 동적 로딩은 보안·캐시·의존성 추적을 어렵게 만듭니다. 신뢰된 경로만 로드합니다.
- `importlib.reload(module)`은 모듈을 다시 실행합니다. 상태가 초기화될 수 있습니다.

## 핵심 개념 9: 네임스페이스 패키지와 배포

`__init__.py`가 없는 디렉터리도 네임스페이스 패키지로 import될 수 있습니다.

```text
company/
├── auth/          # __init__.py 없음
│   └── login.py
└── billing/
    └── invoice.py
```

- 여러 배포판이 같은 최상위 네임스페이스를 공유할 때 유용합니다.
- 일반 패키지보다 규칙이 덜 명시적이므로, 애플리케이션에서는 `__init__.py`를 두는 편이 예측 가능합니다.
- 배포 패키지는 `pyproject.toml`의 패키지 발견 설정으로 포함 범위를 정합니다.
- editable 설치(`pip install -e .`·`uv pip install -e .`)는 소스 변경을 바로 반영합니다.
- 설치된 패키지와 소스 트리를 동시에 import하면 어느 쪽이 로드됐는지 `__file__`로 확인합니다.

```mermaid
flowchart LR
    A["import shop.orders"] --> B{"sys.modules에 있나?"}
    B -->|"예"| C["캐시된 모듈 반환"]
    B -->|"아니오"| D["sys.path 탐색"]
    D --> E["모듈 실행"]
    E --> F["sys.modules 등록"]
    F --> G["이름 바인딩"]
```

## 핵심 개념 10: import 성능과 지연 로딩

- 모듈 최상위 코드는 import 시 한 번 실행됩니다.
- 무거운 라이브러리·네트워크·DB 연결을 최상위에서 하면 시작 시간이 늘어납니다.
- 무거운 의존은 함수 내부에서 지연 import합니다.
- CLI는 자주 쓰는 경로만 먼저 import하고, 나머지는 서브커맨드에서 불러옵니다.
- `python -X importtime`으로 import 시간을 측정합니다.
- `sys.modules` 캐시를 활용하면 반복 import 비용은 거의 없습니다.

```python
def export_pdf(rows: list[dict]) -> bytes:
    import reportlab  # 무거운 의존은 필요할 때
    ...
```

## 핵심 개념 11: import 오류 디버깅

- `ModuleNotFoundError`: `sys.path`에 경로가 없거나 패키지가 설치되지 않음.
- `ImportError: cannot import name ...`: 이름 오타·순환 import·버전 차이.
- `AttributeError: module has no attribute ...`: 모듈은 로드됐지만 속성이 없음.
- 실행 위치·가상환경·PYTHONPATH를 확인합니다.
- `python -c "import sys; print(sys.path)"`로 탐색 경로를 봅니다.
- `python -m module`로 실행하면 패키지 컨텍스트가 유지됩니다.
- 같은 이름의 파일이 표준 모듈을 가리는지 확인합니다.

## 핵심 개념 12: 플러그인과 엔트리 포인트

패키지는 엔트리 포인트로 플러그인을 노출할 수 있습니다.

```toml
# pyproject.toml 개념 예시
# [project.entry-points."shop.plugins"]
# csv = "shop_csv.plugin:CsvPlugin"
```

- `importlib.metadata.entry_points()`로 등록된 플러그인을 찾습니다.
- 설치된 패키지가 자동으로 발견됩니다.
- 플러그인 이름·버전·호환성을 검증합니다.
- 신뢰할 수 없는 플러그인은 샌드박스·권한 분리를 검토합니다.

## 핵심 개념 13: 테스트와 모듈 상태

- 모듈은 전역 상태를 가질 수 있습니다. 테스트 간에 공유되면 오염됩니다.
- `importlib.reload`는 모듈을 다시 실행하지만, 기존 참조는 갱신되지 않을 수 있습니다.
- 테스트에서는 `monkeypatch`로 모듈 속성을 교체하고 자동 복원합니다.
- `sys.path`·`sys.modules`를 조작한 테스트는 `finally`에서 정리합니다.
- 패키지 설치 없이 테스트하려면 `src` 레이아웃과 경로 설정을 명확히 합니다.

### 패키지 설계 체크리스트

- [ ] 공개 API를 `__init__.py`에서 명시했는가?
- [ ] `__all__`과 문서가 일치하는가?
- [ ] 내부 모듈 이름에 `_` 접두어를 썼는가?
- [ ] 모듈 최상위에 부작용(네트워크·DB·파일 쓰기)이 없는가?
- [ ] 순환 import가 없는가?
- [ ] 표준 라이브러리와 이름이 겹치지 않는가?
- [ ] 실행 진입점이 `__main__.py`·스크립트로 분리됐는가?
- [ ] 테스트에서 `sys.path`·`sys.modules`를 정리하는가?

### import 초기화 순서

패키지를 import하면 `__init__.py`가 먼저 실행되고, 그 안의 import가 서브모듈을 로드합니다.

```python
# shop/__init__.py
from .orders import Order   # 여기서 orders.py 실행
from .payments import pay   # 이어서 payments.py 실행
```

- `__init__.py`가 서브모듈을 너무 많이 import하면 시작 비용이 커집니다.
- 서브모듈끼리 서로를 import하면 순환 위험이 생깁니다.
- 공개 API만 재노출하고, 나머지는 사용자가 직접 import하게 합니다.
- 지연 로딩이 필요하면 `__getattr__`을 모듈 수준에서 정의할 수 있습니다.

```python
# shop/__init__.py 개념: 지연 노출
def __getattr__(name: str):
    if name == "Order":
        from .orders import Order
        return Order
    raise AttributeError(name)
```

## 실무에서는

**공개 API를 좁게.** `__init__.py`에서 필요한 이름만 노출하고 `__all__`로 문서화합니다. 사용자는 내부 구조를 몰라도 됩니다.

**절대 import를 기본으로.** 실행 위치 영향을 줄이고 검색을 쉽게 합니다. 패키지 내부에서만 상대 import를 제한적으로.

**순환 import를 설계 신호로.** 공통 모듈 분리·지연 import·타입 전용 import로 해결합니다.

**import 부작용을 피합니다.** 모듈 import만으로 네트워크·DB·파일 쓰기를 하지 않습니다. 초기화는 명시적 함수로.

**표준 라이브러리 이름을 피합니다.** `random.py`·`json.py` 같은 파일명은 그림자 효과를 냅니다.

**흔한 실수**를 정리합니다.

- import만 해도 실행되는 코드를 모듈 최상위에 둡니다.
- `__init__.py`에서 무거운 작업을 합니다.
- 순환 import를 지연 import로만 덮고 구조는 그대로 둡니다.
- `from module import *`를 남용합니다.
- 실행 위치에 의존하는 상대 경로를 씁니다.
- 표준 모듈과 같은 이름의 파일을 만듭니다.

## 정리

- 모듈은 `.py` 파일, 패키지는 모듈을 담은 디렉터리입니다.
- import는 `sys.modules` 캐시와 `sys.path` 탐색으로 동작합니다.
- `__init__.py`와 `__all__`로 공개 API를 설계합니다.
- 절대 import를 기본으로 하고, 패키지 내부에서 상대 import를 씁니다.
- `__name__` 가드로 실행과 import를 분리합니다.
- 순환 import는 구조 분리·지연 import·타입 전용 import로 해결합니다.
- importlib로 파일·이름에서 동적으로 모듈을 로드할 수 있습니다. 동적 로딩은 강력하지만 보안·캐시·의존성 추적 비용을 함께 고려합니다.

## 다음 강의 예고

다음 모듈 [객체지향과 데이터 모델](/courses/python/04-oop-data-model/01-classes)에서는 클래스로 데이터와 행동을 묶는 법을 다룹니다.

## 더 읽을거리

- [Python — Modules](https://docs.python.org/3/tutorial/modules.html)
- [Python — import system](https://docs.python.org/3/reference/import.html)
- [Python — importlib](https://docs.python.org/3/library/importlib.html)
- [Python — __all__](https://docs.python.org/3/tutorial/modules.html#importing-from-a-package)
