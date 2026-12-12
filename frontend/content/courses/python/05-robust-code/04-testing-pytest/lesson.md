---
title: "pytest 테스트: 계약을 자동으로 지키기"
summary: "pytest의 기본 구조와 assert, fixture로 준비·정리를 공유하고, parametrize로 경계값을 표로 만들며, monkeypatch·tmp_path·unittest.mock으로 외부 의존성을 대체하는 법을 배웁니다. 테스트 피라미드, 커버리지의 한계, 재현 가능한 버그 테스트, CI 통합까지 다룹니다."
duration: 60
level: 중급
tags: [python, pytest, testing, fixture, parametrize, monkeypatch, mock, coverage]
requiresKey: false
objectives:
  - pytest 테스트 파일과 assert 기반 검증을 작성할 수 있다
  - fixture로 준비·정리 코드를 공유하고 스코프를 조절할 수 있다
  - parametrize로 경계값과 예외 케이스를 표로 만들 수 있다
  - monkeypatch·tmp_path·mock으로 시간·파일·외부 호출을 대체할 수 있다
  - 테스트 피라미드와 커버리지의 한계를 설명하고 CI에 통합할 수 있다
---

## 왜 필요한가요?

테스트는 "내가 지금 고친 코드가 다른 것을 망가뜨리지 않았는가"를 자동으로 확인하는 장치입니다. 테스트가 없으면 배포할 때마다 수동 점검에 의존하고, 리팩터링이 두려워집니다. 반대로 잘못된 테스트는 구현 세부에 묶여 변경을 방해하고, 통과해도 버그를 잡지 못합니다.

pytest는 파이썬에서 가장 널리 쓰이는 테스트 프레임워크입니다. `assert` 하나로 검증하고, fixture로 준비·정리를 공유하며, parametrize로 입력 조합을 표처럼 나열합니다. `tmp_path`·`monkeypatch`·`mock`으로 파일·시간·네트워크를 대체해 **결정적이고 빠른** 테스트를 만듭니다.

이 강의는 도구 사용법과 함께 **무엇을 테스트할 것인가**라는 설계 관점을 다룹니다. 커버리지 100%가 품질을 보장하지 않는다는 점, 버그를 재현하는 테스트를 먼저 쓰는 습관, 외부 의존성을 경계에서 분리하는 구조가 핵심입니다.

## 핵심 개념 1: pytest 기본

```python
# test_order.py
from order import Order

def test_total_cents():
    order = Order("HB-1")
    order.add_item("P-100", qty=2, price_cents=8500)
    assert order.total_cents() == 17000

def test_quantity_must_be_positive():
    import pytest
    with pytest.raises(ValueError, match="수량"):
        Order("HB-1").add_item("P-100", qty=0, price_cents=8500)
```

- 파일 이름은 `test_*.py` 또는 `*_test.py`, 함수는 `test_`로 시작합니다.
- `assert`가 실패하면 pytest가 좌항·우항 값을 보여 줍니다. `assert x == y`처럼 단순하게 씁니다.
- `pytest.raises`로 예외 타입과 메시지를 검증합니다.
- 테스트는 서로 독립적이어야 하며, 실행 순서에 의존하면 안 됩니다.
- `python -m pytest -q`로 실행합니다.

### assert를 풍부하게

```python
assert response.status_code == 200
assert "order_id" in payload
assert payload["amount"] == 1000, payload
```

메시지를 붙이면 실패 시 맥락이 남습니다. 다만 pytest가 이미 상세 값을 보여 주므로 과도한 메시지는 피합니다.

### 테스트 이름

`test_total_cents`보다 `test_quantities_are_multiplied_and_summed`처럼 **행동과 조건**을 드러내는 이름이 낫습니다. 실패 목록만 보고도 무엇이 깨졌는지 알 수 있어야 합니다.

## 핵심 개념 2: fixture

fixture는 테스트가 필요로 하는 준비물을 제공하고, 끝나면 정리합니다.

```python
import pytest

@pytest.fixture
def order():
    o = Order("HB-1")
    o.add_item("P-100", qty=2, price_cents=8500)
    return o

def test_total(order):
    assert order.total_cents() == 17000

def test_item_count(order):
    assert len(order) == 1
```

- fixture 함수 이름을 테스트 인자로 받으면 pytest가 주입합니다.
- `yield` 앞은 준비, 뒤는 정리입니다.
- 기본 스코프는 함수(function)로, 테스트마다 새로 만듭니다.
- `scope="module"`·`"session"`은 비용이 큰 준비물을 공유할 때 씁니다. 상태가 테스트 간에 새지 않도록 주의합니다.

### conftest.py와 tmp_path

공통 fixture는 `conftest.py`에 두면 같은 디렉터리 하위 테스트가 공유합니다.

```python
@pytest.fixture
def sample_orders(tmp_path):
    path = tmp_path / "orders.json"
    path.write_text('[{"id": "HB-1", "amount": 1000}]', encoding="utf-8")
    return path
```

`tmp_path`는 테스트마다 고유한 임시 디렉터리를 제공하고 자동 정리합니다. 파일 시스템을 쓰는 테스트는 실제 프로젝트 디렉터리 대신 `tmp_path`를 씁니다.

### fixture 합성

fixture가 다른 fixture를 인자로 받을 수 있습니다.

```python
@pytest.fixture
def db(tmp_path):
    return connect(tmp_path / "test.db")

@pytest.fixture
def repo(db):
    return OrderRepository(db)
```

준비물을 작은 단위로 조합하면 재사용과 가독성이 좋아집니다.

## 핵심 개념 3: parametrize

같은 로직을 여러 입력으로 검증할 때 표로 나열합니다.

```python
import pytest

@pytest.mark.parametrize(
    ("amount", "expected"),
    [
        (0, 0),
        (1, 100),
        (1000, 100000),
        (-1, None),
    ],
)
def test_fee(amount, expected):
    if expected is None:
        with pytest.raises(ValueError):
            calculate_fee(amount)
    else:
        assert calculate_fee(amount) == expected
```

- 각 튜플이 하나의 테스트 케이스가 됩니다.
- 실패 시 어떤 입력이 실패했는지 보여 줍니다.
- 경계값(0, 1, 최대, 음수)을 빠뜨리지 않게 합니다.
- `pytest.param(..., marks=pytest.mark.skip)`으로 개별 케이스를 표시할 수 있습니다.
- `ids=`로 케이스 이름을 사람이 읽기 좋게 붙입니다.

> [!TIP]
> 버그를 발견하면 **실패하는 테스트를 먼저** 추가하고, 그다음 코드를 고칩니다. 테스트가 실제로 버그를 잡는지 확인하지 않으면 통과하는 가짜 테스트를 만들 수 있습니다.

## 핵심 개념 4: monkeypatch와 tmp_path

### monkeypatch

환경 변수·모듈 속성·함수를 테스트 중에 교체하고 자동 복원합니다.

```python
def test_uses_api_base(monkeypatch):
    monkeypatch.setenv("API_BASE", "https://test.example")
    assert build_url("/orders") == "https://test.example/orders"

def test_clock(monkeypatch):
    monkeypatch.setattr("app.time.time", lambda: 1000.0)
    assert expires_at() == 1000.0 + 3600
```

- `setenv`·`delenv`로 환경 변수를 다룹니다.
- `setattr`로 모듈·클래스 속성을 바꿉니다.
- 테스트가 끝나면 원래 값으로 복원됩니다.
- 전역 상태를 바꾸므로 테스트를 독립적으로 유지합니다.

### tmp_path

파일을 만드는 테스트는 `tmp_path`를 씁니다.

```python
def test_atomic_write(tmp_path):
    path = tmp_path / "state.json"
    atomic_write_json(path, {"ok": True})
    assert path.exists()
    assert json.loads(path.read_text(encoding="utf-8")) == {"ok": True}
```

실제 사용자 디렉터리·프로젝트 파일을 건드리지 않아 안전하고 병렬 실행에도 충돌하지 않습니다.

### 시간·난수·UUID

- 시간은 `monkeypatch.setattr`로 고정하거나 `freezegun` 같은 라이브러리를 씁니다.
- 난수는 시드를 고정합니다.
- UUID는 팩토리로 주입하거나 고정값을 반환하게 합니다.
- `datetime.now()`를 직접 호출하는 코드는 테스트가 어려우므로 `clock` 의존성을 주입합니다.

## 핵심 개념 5: mock

외부 HTTP·결제·이메일 같은 호출을 실제로 보내지 않도록 대체합니다.

```python
from unittest.mock import Mock, patch

def test_sends_notification():
    notifier = Mock()
    service = OrderService(notifier=notifier)
    service.place("HB-1")
    notifier.send.assert_called_once_with("주문 HB-1 접수")
```

- `Mock`은 호출 기록·반환값을 제어합니다.
- `assert_called_once_with`로 인자를 검증합니다.
- `patch`는 컨텍스트·데코레이터로 대상을 교체합니다.
- `side_effect`로 예외·여러 반환값을 흉내 냅니다.
- 실제 외부 API의 계약(경로·헤더·상태 코드)은 별도 통합 테스트나 `responses`·`respx`로 확인합니다.

> [!WARNING]
> mock을 과하게 쓰면 "구현을 그대로 복사한 테스트"가 됩니다. 내부 함수 호출을 하나하나 검증하기보다 **입력과 결과, 외부로 나가는 계약**을 검증합니다.

## 핵심 개념 6: 테스트 설계

### 테스트 피라미드

- **단위 테스트**: 함수·클래스 단위, 빠르고 많습니다.
- **통합 테스트**: DB·파일·HTTP 경계를 함께 확인합니다.
- **E2E 테스트**: 실제 사용자 흐름, 느리고 적습니다.

단위 테스트만 많으면 경계에서 깨지고, E2E만 많으면 느리고 원인을 찾기 어렵습니다.

### 무엇을 테스트할까

- 정상 경로와 경계값(0, 1, 최대, 빈 값).
- 오류 경로(잘못된 입력, 외부 실패, 타임아웃).
- 상태 전이(주문 생성 → 결제 → 취소).
- 불변식(합계 = 항목 합, 잔액 음수 불가).
- 회귀(과거 버그 재현).

### 커버리지의 한계

커버리지는 "실행된 줄"을 보여 줄 뿐 "검증했는지"는 알려 주지 않습니다.

```python
def test_add():
    add(1, 2)   # 실행만 하고 assert가 없어도 커버리지는 오른다
```

커버리지는 **낮은 커버리지를 찾는 지표**로 쓰고, 100%를 목표로 삼지 않습니다. 분기 커버리지·뮤테이션 테스트가 더 강한 신호를 줄 수 있습니다.

## 핵심 개념 7: CI와 실행 전략

```bash
python -m pytest -q
python -m pytest -q --maxfail=1
python -m pytest -q -k "order and not slow"
python -m pytest -q -m "not integration"
python -m pytest --cov=app --cov-report=term-missing
```

- 로컬에서는 빠른 단위 테스트를 자주, CI에서는 전체를 돌립니다.
- `-k`로 이름 필터, `-m`으로 마커 필터를 씁니다.
- `pytest.ini`·`pyproject.toml`에 마커·경로·옵션을 설정합니다.
- 실패 시 출력·임시 파일·로그를 아티팩트로 남깁니다.
- 테스트는 병렬(`pytest-xdist`)로 돌릴 수 있지만, 공유 상태가 없어야 합니다.

```toml
# pyproject.toml 개념 예시
# [tool.pytest.ini_options]
# testpaths = ["tests"]
# addopts = "-q"
# markers = ["integration: 외부 의존성 테스트"]
```

### 테스트 더블의 종류

- **Stub**: 정해진 값을 돌려주는 대역. "이 입력이면 이 값"을 고정합니다.
- **Mock**: 호출 여부·인자를 검증하는 대역.
- **Fake**: 실제처럼 동작하지만 단순한 구현(인메모리 저장소).
- **Spy**: 실제 호출을 기록하면서 원래 동작을 유지.
- **Dummy**: 자리만 채우는 객체.

목적에 따라 고릅니다. 저장소는 Fake, 외부 결제는 Stub/Mock, 시간은 고정 함수가 적합합니다.

### pytest 설정과 플러그인

- `pytest-cov`: 커버리지 측정.
- `pytest-xdist`: 테스트 병렬 실행.
- `pytest-asyncio`: async 테스트.
- `pytest-mock`: `mocker` fixture.
- `freezegun`: 시간 고정.
- `hypothesis`: 속성 기반 테스트로 입력 공간을 탐색.
- `respx`·`responses`: HTTP 호출 대체.

플러그인은 편리하지만 의존성을 늘립니다. 팀 표준에 필요한 것만 추가합니다.

### 비동기 테스트

```python
import pytest

@pytest.mark.asyncio
async def test_fetch():
    result = await fetch_orders()
    assert result == []
```

`pytest-asyncio`를 쓰면 async 테스트를 직접 작성할 수 있습니다. 이벤트 루프·타임아웃·동시성 제한도 테스트합니다.

### 속성 기반 테스트

예시 입력 몇 개 대신 **성질**을 검증합니다.

```python
from hypothesis import given, strategies as st

@given(st.lists(st.integers()))
def test_reverse_twice_is_identity(xs):
    assert list(reversed(list(reversed(xs)))) == xs
```

경계를 사람이 놓쳐도 도구가 다양한 입력을 탐색합니다. 실패하면 최소 반례를 줄여 줍니다.

### 테스트 피라미드

```mermaid
flowchart TB
    E["E2E 테스트<br/>적고 느림"] --> I["통합 테스트<br/>경계 검증"]
    I --> U["단위 테스트<br/>많고 빠름"]
```

아래로 갈수록 많고 빠르며, 위로 갈수록 적고 실제에 가깝습니다. 단위 테스트만으로는 경계 버그를, E2E만으로는 원인 파악을 놓칩니다.

## 실무에서는

**버그마다 회귀 테스트를 남깁니다.** 재현 테스트가 실패하는 것을 확인한 뒤 고칩니다. 나중에 같은 버그가 돌아오면 테스트가 막습니다.

**경계에서 mock합니다.** DB·HTTP·시계·UUID를 주입 가능하게 설계하면 테스트가 쉬워집니다. 코드 깊숙이 `datetime.now()`를 호출하면 테스트가 어려워집니다.

**fixture를 작게 유지합니다.** 거대한 fixture는 무엇을 준비하는지 알기 어렵고 테스트 간 결합을 만듭니다. 필요한 것만 조합합니다.

**테스트도 리팩터링합니다.** 중복·매직 넘버·불명확한 이름을 정리합니다. 테스트가 구현 세부에 묶이면 변경할 때마다 깨집니다.

**느린 테스트를 분리합니다.** 외부 의존성 테스트는 마커로 표시해 로컬 빠른 루프에서 제외하고, CI에서 모두 돌립니다.

**흔한 실수**를 정리합니다.

- 테스트 간 상태를 공유해 순서에 의존합니다.
- `assert` 없이 실행만 합니다.
- 실제 외부 API·프로덕션 DB를 테스트에서 호출합니다.
- 시간·난수를 고정하지 않아 간헐적으로 실패합니다.
- 구현 세부를 과도하게 mock합니다.
- 커버리지 숫자만 좇습니다.
- 실패를 재현하지 않고 코드부터 고칩니다.

**실행 시간을 관리합니다.** 전체 테스트가 10분을 넘으면 개발자가 돌리지 않게 됩니다. 빠른 단위 테스트와 느린 통합 테스트를 마커로 나누고, 로컬에서는 빠른 것만, CI에서는 전체를 돌립니다. 간헐적 실패(flaky) 테스트는 원인을 찾아 고치거나 격리하고, 재시도로 덮지 않습니다.

## 정리

- pytest는 `assert`와 `test_` 함수로 계약을 검증하고, 실패 시 상세 값을 보여 줍니다.
- fixture로 준비·정리를 공유하고, `tmp_path`로 파일 테스트를 격리합니다.
- `parametrize`로 경계값·예외 케이스를 표로 만들고, `monkeypatch`·mock으로 외부 의존성을 대체합니다.
- 테스트 피라미드와 회귀 테스트를 중심으로 무엇을 검증할지 설계합니다.
- 커버리지는 보조 지표이며, CI에서 전체 테스트를 돌려 계약을 지킵니다. 테스트는 살아 있는 문서이자 리팩터링의 안전망입니다.

## 다음 강의 예고

다음 강의 [로깅·디버깅·프로파일링](/courses/python/05-robust-code/05-logging-debugging-profiling)에서는 `logging` 계층과 핸들러, `breakpoint`·pdb, cProfile·tracemalloc·timeit으로 병목을 찾는 법을 다룹니다.

## 더 읽을거리

- [pytest 문서](https://docs.pytest.org/)
- [pytest — fixture](https://docs.pytest.org/en/stable/how-to/fixtures.html)
- [pytest — parametrize](https://docs.pytest.org/en/stable/how-to/parametrize.html)
- [Python — unittest.mock](https://docs.python.org/3/library/unittest.mock.html)
- [Martin Fowler — Test Pyramid](https://martinfowler.com/articles/practical-test-pyramid.html)
