---
title: "CPython 내부: 바이트코드·평가 루프·적응형 인터프리터"
summary: "파이썬 소스가 코드 객체와 바이트코드로 컴파일되는 과정, `dis`로 바이트코드를 읽는 법, 스택 기반 평가 루프, 3.11+ 적응형 인터프리터의 전문화(specialization)와 3.13+ JIT의 위치를 배웁니다. 코드 객체·프레임·상수·지역 변수 슬롯을 직접 들여다봅니다."
duration: 60
level: 고급
tags: [python, cpython, bytecode, dis, interpreter, adaptive, jit, code-object]
requiresKey: false
objectives:
  - 소스가 코드 객체와 바이트코드로 컴파일되는 과정을 설명할 수 있다
  - dis로 함수의 바이트코드와 상수·지역 변수를 분석할 수 있다
  - 스택 기반 평가 루프가 바이트코드를 실행하는 방식을 설명할 수 있다
  - 적응형 인터프리터의 전문화와 JIT의 역할을 구분할 수 있다
  - 바이트코드 지식을 성능·디버깅에 활용할 수 있다
---

## 왜 필요한가요?

파이썬 코드를 실행하면 내부에서 무슨 일이 일어날까요? `python script.py`는 소스를 곧바로 한 줄씩 해석하지 않습니다. 먼저 **코드 객체(code object)** 와 **바이트코드(bytecode)** 로 컴파일하고, 평가 루프가 그 바이트코드를 실행합니다. 이 구조를 알면 성능 특성·디버깅 정보·`__pycache__`·프레임 객체가 왜 그렇게 동작하는지 이해할 수 있습니다.

최근 CPython은 큰 변화를 겪었습니다. 3.11의 적응형 인터프리터는 실행 중 타입 정보를 모아 바이트코드를 전문화하고, 3.13~3.14의 JIT는 자주 실행되는 코드를 기계어로 컴파일합니다. "파이썬은 느리다"는 말은 여전히 일부 맞지만, 내부에서 무엇을 최적화하는지 알면 코드를 더 잘 쓸 수 있습니다.

이 강의는 인터프리터 구현을 따라가는 대신, **도구로 관찰하고 성능 판단에 연결**하는 데 초점을 둡니다.

## 핵심 개념 1: 컴파일 파이프라인

```text
소스(.py)
  → 토큰화·파싱
  → AST(추상 구문 트리)
  → 심볼 테이블
  → 코드 객체 + 바이트코드
  → 평가 루프 실행
```

- **파서**가 소스를 AST로 만듭니다.
- **컴파일러**가 AST를 바이트코드로 바꾸고, 상수·이름·지역 변수 슬롯을 코드 객체에 담습니다.
- **평가 루프**가 바이트코드를 한 명령씩 실행합니다.
- 모듈은 처음 import될 때 컴파일되고, 결과가 `__pycache__/*.pyc`에 캐시됩니다.
- `compile()`·`exec()`·`eval()`로 런타임에 컴파일할 수 있습니다.

```python
source = "x + 1"
code = compile(source, "<expr>", "eval")
print(eval(code, {"x": 41}))
print(type(code).__name__)
```

### 코드 객체

```python
def add(a: int, b: int) -> int:
    return a + b

code = add.__code__
print(code.co_name)        # add
print(code.co_argcount)    # 2
print(code.co_varnames)    # ('a', 'b')
print(code.co_consts)      # (None,)
print(code.co_code[:10])   # 바이트코드 원시 바이트
print(code.co_filename)
print(code.co_firstlineno)
```

- 코드 객체는 **불변**입니다. 함수의 실행에 필요한 메타데이터를 담습니다.
- `co_consts`에는 리터럴·중첩 코드 객체가 들어갑니다.
- `co_varnames`에는 인자와 지역 변수 이름이 들어갑니다.
- `co_code`는 원시 바이트이므로 `dis`로 읽는 편이 좋습니다.
- 함수는 코드 객체 + 기본 인자 + 클로저 + 전역/지역 네임스페이스 참조로 구성됩니다.

## 핵심 개념 2: dis로 바이트코드 읽기

```python
import dis

def total(prices: list[int]) -> int:
    result = 0
    for price in prices:
        result += price
    return result

dis.dis(total)
```

출력은 대략 다음과 같습니다(버전에 따라 명령 이름이 다릅니다).

```text
  2           RESUME 0
  3           BUILD_LIST 0
              STORE_FAST 1 (result)
  4           LOAD_FAST 0 (prices)
              GET_ITER
        >>    FOR_ITER 8 (to 30)
              STORE_FAST 2 (price)
  5           LOAD_FAST 1 (result)
              LOAD_FAST 2 (price)
              BINARY_OP 13 (+=)
              STORE_FAST 1 (result)
              JUMP_BACKWARD 10 (to 12)
  6      >>   LOAD_FAST 1 (result)
              RETURN_VALUE
```

- `LOAD_FAST`·`STORE_FAST`는 지역 변수 슬롯 접근입니다. 전역/속성 접근보다 빠릅니다.
- `LOAD_GLOBAL`·`LOAD_ATTR`는 이름 조회·속성 조회 비용이 있습니다.
- `FOR_ITER`·`JUMP_BACKWARD`가 루프를 만듭니다.
- `BINARY_OP`는 산술·비교 연산을 수행합니다.
- `>>`는 점프 대상입니다.

### dis의 유용한 옵션

```python
dis.dis(total, show_caches=True)   # 인라인 캐시 표시
dis.dis(total, adaptive=True)      # 전문화된 명령 표시
for instr in dis.get_instructions(total):
    print(instr.offset, instr.opname, instr.argrepr)
```

- `show_caches`는 적응형 인터프리터가 쓰는 캐시 엔트리를 보여 줍니다.
- `adaptive=True`는 실행 후 전문화된 바이트코드를 보여 줍니다.
- `get_instructions`는 프로그램적으로 분석할 때 씁니다.

> [!TIP]
> 바이트코드를 외울 필요는 없습니다. "지역 변수 접근이 전역보다 싸다", "속성 조회는 이름 조회보다 비싸다" 같은 **비용 감각**을 얻는 것이 목적입니다.

## 핵심 개념 3: 스택 기반 평가 루프

CPython의 평가 루프는 **스택 머신**입니다. 명령은 값을 스택에 push/pop하며 동작합니다.

```python
x = 1 + 2 * 3
```

```text
LOAD_CONST 1
LOAD_CONST 2
LOAD_CONST 3
BINARY_OP *      # 2*3 → 6
BINARY_OP +      # 1+6 → 7
STORE_NAME x
```

- `LOAD_CONST`는 상수를 스택에 올립니다.
- `BINARY_OP`는 스택 위 두 값을 꺼내 계산하고 결과를 다시 올립니다.
- `STORE_*`는 결과를 이름·슬롯에 저장합니다.
- 함수 호출은 인자를 스택에 올린 뒤 `CALL`로 실행합니다.

평가 루프는 각 명령의 opcode를 읽고 해당 C 함수로 분기합니다. 이 분기 비용과 객체 생성·참조 카운트가 파이썬의 기본 오버헤드입니다. 그래서 **루프 안의 객체 생성·속성 조회·전역 조회를 줄이는 것**이 최적화의 기본이 됩니다.

```mermaid
flowchart LR
    A["바이트코드"] --> B["opcode 읽기"]
    B --> C["스택 push/pop"]
    C --> D["C 함수 실행"]
    D --> E{"다음 명령"}
    E --> B
```

## 핵심 개념 4: 적응형 인터프리터

3.11부터 CPython은 **적응형(adaptive) 인터프리터**입니다. 코드가 자주 실행되면 타입 피드백을 모아 명령을 **전문화(specialize)** 합니다.

- `LOAD_ATTR`가 특정 타입의 속성 접근으로 전문화됩니다.
- `BINARY_OP`가 정수 덧셈 등 구체 연산으로 바뀝니다.
- `LOAD_GLOBAL`이 모듈 전역·내장 이름에 맞춰 최적화됩니다.
- 타입이 바뀌면 **deoptimize**되어 일반 명령으로 돌아갑니다.
- 전문화 정보는 코드 객체에 캐시로 저장됩니다.

```python
import dis

def add(a, b):
    return a + b

for _ in range(10_000):
    add(1, 2)

dis.dis(add, adaptive=True)
```

- 워밍업 후 `BINARY_OP`가 정수 전용 명령으로 보일 수 있습니다.
- `adaptive=False`(기본)는 원래 명령을 보여 줍니다.
- 전문화는 **관찰 가능한 의미를 바꾸지 않습니다**. 성능만 개선합니다.
- 버전마다 명령 이름·캐시 구조가 다르므로 특정 출력에 의존하지 않습니다.

> [!NOTE]
> 적응형 인터프리터 덕분에 같은 코드도 워밍업 전후 성능이 다를 수 있습니다. 마이크로벤치마크는 충분히 워밍업한 뒤 측정합니다.

## 핵심 개념 5: JIT와 free-threading

- **JIT(Just-In-Time)**: 자주 실행되는 바이트코드를 기계어로 컴파일합니다. 3.13에 실험적으로 도입된 copy-and-patch JIT가 대표적입니다.
- **free-threading(3.13+, PEP 703)**: GIL 없는 빌드(`python3.14t`). 기존 C 확장 호환성·스레드 안전성 문제를 함께 검토해야 합니다.
- **specializing adaptive interpreter**: JIT가 아니어도 바이트코드 수준에서 최적화합니다.
- JIT는 기본 빌드에서 항상 켜져 있지 않을 수 있고, 버전·빌드 옵션에 따라 다릅니다.
- 성능 수치는 워크로드·빌드·플랫폼에 크게 의존합니다. 단정하지 말고 측정합니다.

## 핵심 개념 6: 바이트코드로 디버깅·성능 보기

### 프레임과 트레이스백

예외가 나면 트레이스백은 **프레임(frame)** 체인을 보여 줍니다. 각 프레임은 코드 객체, 지역 변수, 현재 명령 위치를 가집니다.

```python
import sys

def inner():
    return 1 / 0

try:
    inner()
except ZeroDivisionError:
    tb = sys.exc_info()[2]
    while tb:
        frame = tb.tb_frame
        print(frame.f_code.co_name, tb.tb_lineno)
        tb = tb.tb_next
```

- `tb_lineno`는 예외가 난 줄, `tb_frame`은 실행 중이던 프레임입니다.
- 디버거·프로파일러·APM이 이 정보를 활용합니다.
- `sys.settrace`·`sys.setprofile`로 실행을 관찰할 수 있지만 오버헤드가 큽니다.

### 성능에 연결하기

- 루프 안에서 `len()`·속성·전역을 반복 조회하면 바이트코드 수준에서 비용이 쌓입니다.
- 지역 변수에 저장하면 `LOAD_FAST`로 처리됩니다.
- 속성 접근은 `LOAD_ATTR`, 전역은 `LOAD_GLOBAL`입니다.
- 함수 호출은 프레임 생성 비용이 있습니다. 아주 작은 함수를 수백만 번 호출하면 인라인을 고려합니다.
- 다만 **가독성을 희생할 만큼**인지는 프로파일링으로 확인합니다.

## 핵심 개념 7: 코드 객체와 동적 실행

```python
import ast

tree = ast.parse("x * 2", mode="eval")
code = compile(tree, "<ast>", "eval")
print(eval(code, {"x": 21}))
```

- `ast.parse`로 구문 트리를 만들고 검사·변형할 수 있습니다.
- `compile`은 AST·소스를 코드 객체로 만듭니다.
- `exec`는 문장을, `eval`은 표현식을 실행합니다.
- 사용자 입력을 그대로 `eval`/`exec`하면 임의 코드 실행 취약점이 됩니다.
- 템플릿 엔진·DSL·플러그인 시스템은 AST를 검증한 뒤 제한된 환경에서 실행합니다.

```python
def make_adder(n: int):
    def add(x: int) -> int:
        return x + n
    return add

adder = make_adder(10)
print(adder.__code__.co_freevars)   # ('n',)
print(adder(5))
```

클로저는 `co_freevars`와 셀 객체로 외부 변수를 붙잡습니다. 이 구조를 알면 메모리 누수·직렬화 문제를 이해하기 쉽습니다.

### pyc 캐시와 import

모듈을 import하면 CPython은 소스의 수정 시각·크기와 `.pyc` 헤더를 비교해 캐시를 재사용합니다.

- `__pycache__/module.cpython-314.pyc`에 바이트코드가 저장됩니다.
- 캐시가 유효하면 파싱·컴파일을 건너뜁니다.
- `PYTHONDONTWRITEBYTECODE=1`로 캐시 생성을 막을 수 있습니다.
- `python -m compileall`로 미리 컴파일할 수 있습니다.
- `.pyc`는 이식 가능한 배포 형식이 아닙니다. 버전·플랫폼이 다르면 다시 컴파일됩니다.

### 함수 호출과 프레임 비용

함수를 호출할 때마다 프레임 객체가 만들어지고, 인자·지역 변수 슬롯이 준비됩니다.

- 아주 작은 함수를 수백만 번 호출하면 호출 오버헤드가 지배적일 수 있습니다.
- 루프 안에서 함수를 정의·생성하면 비용이 더 커집니다.
- `functools.partial`·지역 함수·리스트 컴프리헨션으로 호출 횟수를 줄일 수 있습니다.
- 다만 인라인화는 가독성을 해칩니다. 프로파일링에서 호출이 병목일 때만 고려합니다.

### opcode 통계로 보는 코드 습관

`dis`로 명령 빈도를 세면 코드 습관이 보입니다.

```python
import dis
from collections import Counter

def report(func):
    counts = Counter(instr.opname for instr in dis.get_instructions(func))
    for name, count in counts.most_common(5):
        print(f"{name:20} {count}")
```

- `LOAD_GLOBAL`이 많으면 전역 조회를 지역 변수로 옮길 후보입니다.
- `LOAD_ATTR`이 많으면 속성 접근을 줄이거나 `__slots__`·지역 변수를 검토합니다.
- `CALL`이 많으면 함수 호출 구조를 봅니다.
- `BINARY_OP`이 많으면 벡터화·내장 함수 집계를 검토합니다.

명령 수가 곧 시간은 아닙니다. 각 명령의 비용이 다르므로 프로파일러와 함께 봅니다.

### peephole과 컴파일러 최적화

CPython 컴파일러는 작은 최적화를 수행합니다.

- 상수 폴딩: `1 + 2`를 `3`으로 미리 계산합니다.
- 죽은 코드 제거: 도달 불가능한 분기를 정리합니다.
- `if False:` 블록 제거.
- 지역 변수 슬롯 할당.

하지만 루프 불변식 이동·자동 인라인·강한 벡터화는 하지 않습니다. 그런 최적화는 JIT·컴파일러·라이브러리(numpy)의 몫입니다.

### 관찰 도구

- `dis`: 바이트코드.
- `sys.settrace`·`sys.setprofile`: 실행 추적(큰 오버헤드).
- `sys._getframe`: 현재 프레임 접근(구현 의존).
- `gc.get_referrers`·`gc.get_referents`: 객체 참조 그래프.
- `tracemalloc`: 할당 추적.
- `perf`·`py-spy`: 네이티브·샘플링 프로파일링.

## 실무에서는

**바이트코드는 학습·디버깅 도구로.** 일상 코딩에서 바이트코드를 직접 쓰지 않습니다. 다만 "왜 이 코드가 느린가"를 볼 때 `dis`가 도움이 됩니다.

**지역 변수·내장 함수를 활용합니다.** 뜨거운 루프에서 전역·속성 조회를 지역 변수로 옮기면 `LOAD_FAST`가 됩니다. 가독성과 측정을 함께 고려합니다.

**워밍업 후 측정합니다.** 적응형 인터프리터·JIT 때문에 초기 실행과 안정 상태 성능이 다릅니다. 벤치마크는 충분히 반복합니다.

**버전별 출력에 의존하지 않습니다.** 바이트코드 명령·캐시 구조는 버전마다 바뀝니다. 테스트에 `dis` 출력을 고정하지 않습니다.

**동적 실행을 조심합니다.** `eval`·`exec`는 신뢰할 수 없는 입력에 쓰지 않습니다. AST 검증·샌드박스·권한 분리를 검토합니다.

**흔한 실수**를 정리합니다.

- 바이트코드 최적화를 위해 가독성을 크게 희생합니다.
- 특정 버전의 `dis` 출력을 테스트에 고정합니다.
- 워밍업 없이 마이크로벤치마크합니다.
- `eval`·`exec`에 사용자 입력을 넘깁니다.
- JIT·free-threading 성능을 모든 환경에 일반화합니다.
- 프레임·트레이스백 구조를 무시하고 예외를 문자열로만 처리합니다.

## 정리

- CPython은 소스를 AST·코드 객체·바이트코드로 컴파일하고 평가 루프에서 실행합니다.
- `dis`로 명령·상수·지역 변수·점프를 읽고 비용을 이해할 수 있습니다.
- 평가 루프는 스택 기반이며, 명령 분기·객체 생성·이름 조회가 주요 오버헤드입니다.
- 적응형 인터프리터는 타입 피드백으로 명령을 전문화하고, JIT는 자주 실행되는 코드를 기계어로 컴파일합니다.
- 바이트코드 지식은 성능·디버깅·동적 실행 이해에 쓰되, 버전 의존성을 경계합니다. 내부 구조를 알아도 측정과 가독성을 우선합니다. 도구는 목적이 아니라 수단입니다.

## 다음 강의 예고

다음 강의 [메모리 모델](/courses/python/06-internals-performance/02-memory-model)에서는 참조 카운트와 순환 GC, 가변성·별칭, 얕은/깊은 복사, `weakref`, 인터닝을 다룹니다.

## 더 읽을거리

- [Python — dis](https://docs.python.org/3/library/dis.html)
- [CPython — Design of CPython's Compiler](https://devguide.python.org/internals/compiler/)
- [CPython — Adaptive Interpreter](https://devguide.python.org/internals/interpreter/)
- [PEP 659 — Specializing Adaptive Interpreter](https://peps.python.org/pep-0659/)
- [PEP 703 — Making the GIL Optional](https://peps.python.org/pep-0703/)
