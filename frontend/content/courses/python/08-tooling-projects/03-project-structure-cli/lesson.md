---
title: "프로젝트 구조·설정·CLI: src 레이아웃에서 콘솔 엔트리까지"
summary: "패키지 폴더와 배포 이름의 관계, src 레이아웃이 import 사고를 줄이는 이유, pydantic-settings로 환경 변수를 검증하는 방법, argparse와 typer로 하위 명령을 가진 CLI를 만들고 엔트리 포인트로 연결하는 방법을 배웁니다."
duration: 55
level: 중급
tags: [python, project-structure, src-layout, pydantic-settings, argparse, typer, cli, entry-points]
requiresKey: false
objectives:
  - src 레이아웃과 패키지·모듈 구조를 설계하고 배포 이름과 import 이름을 구분할 수 있다
  - pydantic-settings로 환경 변수 설정을 검증하고 중첩 설정을 구성할 수 있다
  - argparse의 하위 명령·타입·선택지로 재사용 가능한 CLI를 만들 수 있다
  - typer의 애너테이션 기반 CLI를 argparse와 비교해 선택할 수 있다
  - 설정 우선순위와 엔트리 포인트를 연결해 테스트 가능한 실행 구조를 만들 수 있다
---

## 왜 필요한가요?

처음에는 파일 하나로 시작합니다. `analyze.py`가 커지고, 공통 함수가 생기고, 테스트가 붙고, 배포해야 하는 순간 구조가 문제가 됩니다. 패키지 폴더 이름과 배포 이름이 달라 import가 꼬이고, 설정값이 코드 곳곳의 `os.getenv`에 흩어지고, CLI 옵션이 스크립트마다 제각각이 됩니다.

현업 프로젝트는 **구조·설정·진입점**을 분리합니다. 코드는 `src` 아래 패키지로 모으고, 설정은 경계에서 검증해 하나의 객체로 주입하며, CLI는 얇은 껍데기로 두고 핵심 로직을 함수로 테스트합니다. 이렇게 하면 라이브러리로도, CLI로도, 웹 서비스로도 같은 코드를 재사용할 수 있습니다.

이 강의는 "폴더를 예쁘게 만드는 법"이 아니라 **실행 환경과 코드의 경계를 설계하는 법**을 다룹니다. 마지막에는 설정 객체와 CLI 인자를 연결해, 테스트에서도 그대로 호출할 수 있는 구조를 만듭니다.

## 핵심 개념 1: 패키지 구조와 src 레이아웃

파이썬에서 import되는 단위는 **패키지 폴더**와 **모듈 파일**입니다. 배포 단위는 **distribution**이라고 부릅니다. 둘의 이름은 같을 수도, 다를 수도 있습니다.

```text
order-tools/                  # 저장소 루트
├── pyproject.toml            # 배포 이름: order-tools
├── src/
│   └── order_tools/          # import 이름: order_tools
│       ├── __init__.py
│       ├── __main__.py       # python -m order_tools
│       ├── cli.py
│       ├── config.py
│       └── pipeline.py
└── tests/
    ├── test_pipeline.py
    └── test_cli.py
```

`src` 레이아웃의 핵심은 **프로젝트 루트가 `sys.path`에 들어가도 패키지가 바로 보이지 않는다**는 점입니다. 테스트는 설치된 패키지(또는 명시적으로 추가한 `src`)를 import합니다. 패키지에 파일을 빠뜨린 채 배포하면 테스트 단계에서 바로 드러납니다.

| 구조 | 장점 | 단점 |
|---|---|---|
| 루트에 패키지 | 설정이 단순 | 작업 디렉터리 import로 패키징 누락을 숨김 |
| `src/` 레이아웃 | 설치 환경과 개발 환경 분리 | 도구 설정에 `src` 경로를 알려야 함 |
| 단일 모듈 | 작은 스크립트에 적합 | 규모가 커지면 분리 비용 |

패키지 `__init__.py`는 공개 API를 정의하는 곳입니다.

```python
# src/order_tools/__init__.py
from .pipeline import build_report, load_orders

__all__ = ["build_report", "load_orders"]
__version__ = "0.3.1"
```

`__all__`은 `from order_tools import *`의 대상을 정하고, 문서 도구와 타입 체커에도 의도를 알립니다. 모든 내부 모듈을 다시 export하면 순환 import와 무거운 초기화를 부를 수 있으므로, 공개할 것만 노출합니다.

`__main__.py`를 두면 `python -m order_tools`로 실행할 수 있습니다.

```python
# src/order_tools/__main__.py
from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
```

> [!TIP]
> `tests/`도 패키지로 만들지 여부를 정해야 합니다. `pytest`는 테스트 파일을 경로 기반으로 찾으므로 대개 `__init__.py`가 필요 없지만, 테스트끼리 helper를 공유하면 패키지화하거나 `conftest.py`를 씁니다.

## 핵심 개념 2: import 이름과 엔트리 포인트

코드 안에서는 **import 이름**을 씁니다.

```python
from order_tools.pipeline import build_report
```

반면 사용자는 **배포 이름**으로 설치합니다.

```bash
uv add order-tools
```

`pyproject.toml`의 `[project.scripts]`는 콘솔 명령과 파이썬 함수를 연결합니다.

```toml
[project.scripts]
order-tools = "order_tools.cli:main"
```

설치하면 `order-tools` 실행 파일이 생기고, 내부적으로 `order_tools.cli.main()`을 호출합니다. `main()`은 인자를 받지 않고 종료 코드를 반환하는 형태가 테스트하기 좋습니다.

```python
def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    ...
    return 0
```

`argv`를 주입할 수 있으면 테스트에서 `main(["report", "--region", "서울"])`처럼 호출할 수 있습니다. `sys.argv`를 직접 읽는 함수는 테스트가 어렵고, 다른 프로그램에서 재사용하기도 어렵습니다.

엔트리 포인트는 **얇게** 유지합니다. 인자 파싱, 설정 로드, 서비스 호출, 오류를 종료 코드로 변환하는 일만 합니다. 핵심 로직은 `pipeline.py` 같은 모듈의 순수 함수로 두어 CLI 없이도 테스트합니다.

```mermaid
flowchart LR
    A["order-tools 실행"] --> B["cli.main(argv)"]
    B --> C["parse_args"]
    B --> D["Settings 로드"]
    C --> E["Pipeline 함수"]
    D --> E
    E --> F["결과 출력"]
    E --> G["종료 코드"]
```

## 핵심 개념 3: 설정은 경계에서 검증합니다

설정은 환경마다 달라지는 값입니다. API 주소, 타임아웃, 데이터베이스 URL, 로그 수준이 대표적입니다. 이 값을 코드 깊숙한 곳에서 `os.getenv("TIMEOUT", "5")`로 읽으면 세 가지 문제가 생깁니다.

1. 타입이 문자열로 남아 비교·연산이 틀립니다.
2. 필수 값이 빠져도 실행 중간에야 실패합니다.
3. 테스트에서 환경 변수를 바꾸기 어렵습니다.

`pydantic-settings`는 환경 변수를 모델 필드로 매핑하고 검증합니다.

```python
from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class DatabaseSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="SHOP_DB_", extra="ignore")

    url: str = "sqlite:///./shop.db"
    pool_size: int = Field(default=5, ge=1, le=50)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="SHOP_",
        env_nested_delimiter="__",
        extra="ignore",
    )

    api_url: str = "http://127.0.0.1:8000"
    timeout: float = Field(default=5.0, gt=0)
    debug: bool = False
    token: SecretStr | None = None
    db: DatabaseSettings = Field(default_factory=DatabaseSettings)
```

환경 변수는 다음과 같이 매핑됩니다.

| 환경 변수 | 필드 |
|---|---|
| `SHOP_TIMEOUT=2.5` | `timeout` |
| `SHOP_DEBUG=true` | `debug` |
| `SHOP_DB__POOL_SIZE=10` | `db.pool_size` |
| `SHOP_TOKEN=...` | `token` (`SecretStr`) |

`SecretStr`는 로그·repr에서 값을 가립니다. 설정 객체를 그대로 출력해도 비밀번호가 노출되지 않습니다. 다만 `.get_secret_value()`로 명시적으로 꺼낸 값은 노출될 수 있으므로 사용 지점을 제한합니다.

설정 우선순위는 보통 **CLI 인자 > 환경 변수 > 설정 파일 > 코드 기본값**입니다. pydantic-settings는 생성자 인자가 환경 변수보다 우선합니다. 이 성질을 이용해 CLI에서 넘긴 값을 설정에 덮어쓸 수 있습니다.

```python
settings = Settings(timeout=args.timeout) if args.timeout else Settings()
```

설정 검증은 **프로그램 시작 시점**에 끝냅니다. 잘못된 설정으로 오래 실행하다가 첫 요청에서 실패하는 것보다, 시작하자마자 명확한 오류로 죽는 편이 낫습니다. `ValidationError`를 잡아 어떤 환경 변수가 잘못되었는지 로그에 남깁니다.

> [!WARNING]
> 환경 변수 이름에 접두사를 붙이지 않으면 `PATH`, `HOME`, `USER` 같은 일반 변수와 충돌할 수 있습니다. `SHOP_`처럼 서비스 접두사를 쓰고, 중첩 설정에는 구분자를 정합니다.

## 핵심 개념 4: argparse로 하위 명령 만들기

표준 라이브러리 `argparse`는 추가 의존성 없이 CLI를 만들 수 있습니다.

```python
import argparse


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="order-tools", description="주문 도구")
    parser.add_argument("--verbose", action="store_true", help="자세한 로그")
    sub = parser.add_subparsers(dest="command", required=True)

    add = sub.add_parser("add", help="주문 추가")
    add.add_argument("sku", help="상품 코드")
    add.add_argument("--qty", type=int, default=1, help="수량")
    add.add_argument("--currency", choices=["KRW", "USD"], default="KRW")

    report = sub.add_parser("report", help="매출 리포트")
    report.add_argument("--region", default="all")
    report.add_argument("--format", choices=["json", "csv"], default="json")
    return parser


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    return build_parser().parse_args(argv)
```

- `type=int`는 문자열을 정수로 변환하고, 실패하면 사용법 오류와 함께 종료 코드 2를 반환합니다.
- `choices`는 허용 값을 제한하고 자동 완성·도움말에 표시합니다.
- `required=True`인 하위 명령은 명령 없이 실행하면 오류를 냅니다.
- `dest="command"`로 어떤 하위 명령이 선택되었는지 알 수 있습니다.
- `argparse`는 `--help`를 자동으로 만들지만, 오류 메시지와 종료 코드를 세밀하게 제어하려면 `parser.error`와 예외 처리를 봐야 합니다.

`parse_args`를 분리하면 테스트가 쉬워집니다.

```python
args = parse_args(["add", "HB-1", "--qty", "3"])
assert args.command == "add"
assert args.qty == 3
```

`argparse`는 오류 시 `SystemExit`을 발생시킵니다. 라이브러리 코드에서 `SystemExit`를 잡아 삼키지 않도록 주의합니다. CLI 최상위에서만 종료를 담당합니다.

## 핵심 개념 5: typer로 선언적으로 만들기

`typer`는 타입 애너테이션으로 인자를 정의합니다. `argparse`보다 코드가 짧고, 도움말이 자동으로 풍부해집니다.

```python
from typing import Annotated

import typer

app = typer.Typer(help="주문 도구")


@app.command()
def add(
    sku: Annotated[str, typer.Argument(help="상품 코드")],
    qty: Annotated[int, typer.Option("--qty", min=1)] = 1,
    currency: Annotated[str, typer.Option(help="통화")] = "KRW",
) -> None:
    """주문을 추가합니다."""
    typer.echo(f"{sku} x {qty} ({currency})")


@app.command()
def report(region: str = "all") -> None:
    """매출 리포트를 출력합니다."""
    typer.echo(f"region={region}")


if __name__ == "__main__":
    app()
```

`typer`는 함수 시그니처와 docstring에서 CLI 메타데이터를 만듭니다. 하위 명령이 두 개 이상이면 그룹으로 동작하고, 하나뿐이면 단일 명령으로 축약됩니다. 이 동작을 모르면 "명령 이름이 인자로 해석된다"고 혼동할 수 있습니다.

| 기준 | argparse | typer |
|---|---|---|
| 의존성 | 표준 라이브러리 | 외부 패키지 |
| 정의 방식 | 명령형 | 애너테이션 |
| 도움말 | 기본 수준 | 풍부한 자동 생성 |
| 세밀한 제어 | 높음 | 대부분 충분 |
| 테스트 | `parse_args` | `CliRunner` |

작은 도구나 외부 의존성을 최소화해야 하는 환경에서는 `argparse`가 안전합니다. 사내 도구처럼 도움말·자동 완성·일관된 UX가 중요하면 `typer`가 생산적입니다. 어느 쪽이든 **핵심 로직은 CLI 밖에** 두어야 합니다.

## 핵심 개념 6: 설정과 CLI를 연결합니다

CLI 인자와 환경 설정을 연결하는 순서는 다음과 같습니다.

1. 파서로 인자를 읽습니다.
2. 환경 설정을 로드합니다.
3. CLI에서 명시된 값만 설정에 덮어씁니다.
4. 설정 객체를 서비스 함수에 인자로 넘깁니다.
5. 결과를 출력하고 종료 코드를 반환합니다.

```python
def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    base = load_settings()
    settings = base.model_copy(update={"timeout": args.timeout}) if args.timeout else base

    if args.command == "report":
        rows = build_report(settings, region=args.region)
        print(rows)
        return 0
    ...
```

설정을 전역 변수로 두지 않고 인자로 넘기면 테스트에서 가짜 설정을 쉽게 넣을 수 있습니다. `Settings`는 불변에 가깝게 다루고, 필요한 값만 `model_copy(update=...)`로 바꿉니다.

```mermaid
flowchart TB
    A["CLI 인자"] --> D["Settings"]
    B["환경 변수"] --> D
    C["기본값"] --> D
    D --> E["검증"]
    E -->|"성공"| F["서비스 함수"]
    E -->|"실패"| G["시작 실패<br/>명확한 로그"]
```

설정이 잘못되었을 때는 사용자에게 **무엇을 고쳐야 하는지** 알려 줍니다. 비밀 값은 로그에 남기지 않고, 어떤 환경 변수 이름이 문제인지 정도만 출력합니다.

## 실무에서는

**패키지 경계를 먼저 정합니다.** `src/order_tools` 안에 무엇이 공개 API인지 정하고, 내부 구현은 `_internal` 같은 폴더로 숨깁니다. 공개 API가 바뀌면 버전 규칙을 따릅니다.

**설정은 한 곳에서 읽습니다.** `config.py` 밖에서 `os.getenv`를 쓰지 않습니다. 설정 스키마를 한눈에 볼 수 있고, 새 환경 변수가 문서화됩니다.

**CLI는 얇게, 서비스는 두껍게.** CLI 테스트는 인자 매핑과 종료 코드만 확인하고, 비즈니스 규칙은 서비스 함수 테스트에서 검증합니다.

**종료 코드를 의미 있게 씁니다.** 성공 0, 사용법 오류 2, 예상된 실패 1처럼 규칙을 정합니다. CI·쉘 스크립트가 이 코드로 분기합니다.

**비밀 정보를 다룹니다.** `SecretStr`, 환경 변수, 비밀 관리 도구를 쓰고, `--token`처럼 명령줄에 비밀을 직접 넘기는 방식은 프로세스 목록에 노출될 수 있음을 문서화합니다.

**패키지 설치 후 동작을 확인합니다.** `uv build`로 wheel을 만들고, 깨끗한 환경에 설치해 `order-tools --help`와 import를 확인합니다. src 레이아웃은 이 검증을 습관으로 만들 때 효과가 있습니다.

흔한 실수는 다음과 같습니다.

- `src`를 `sys.path`에 넣는 코드를 패키지 안에 둡니다.
- 설정을 모듈 import 시점에 읽어 테스트가 환경에 묶입니다.
- CLI 함수 안에 비즈니스 로직을 모두 넣어 재사용이 어렵습니다.
- `sys.argv`를 직접 읽어 테스트가 어렵습니다.
- 환경 변수 접두사 없이 일반 이름을 씁니다.
- 도움말과 실제 동작이 다른 옵션을 둡니다.

## 정리

- `src` 레이아웃은 개발 환경과 설치 환경을 분리해 패키징 누락을 드러냅니다.
- 배포 이름과 import 이름은 다를 수 있으며, `[project.scripts]`가 콘솔 명령과 함수를 연결합니다.
- 설정은 pydantic-settings로 경계에서 검증하고, CLI 인자·환경 변수·기본값의 우선순위를 명시합니다.
- argparse는 표준 라이브러리로 세밀한 제어를, typer는 애너테이션으로 생산적인 CLI를 제공합니다.
- 핵심 로직은 CLI 밖의 함수로 두고, 설정 객체를 주입해 테스트 가능하게 만듭니다.

▶ 오른쪽 IDE의 `examples/01_src_layout.py`를 실행해 보세요. `examples/02_settings.py`는 환경 변수 검증을, `examples/03_cli.py`는 argparse와 typer를 나란히 보여 줍니다.

## 다음 강의 예고

다음 강의 [배포](/courses/python/08-tooling-projects/04-distribution)에서는 wheel과 sdist의 구조, PyPI 게시 절차, 도커 이미지에서 의존성을 재현하는 방법, 빌드 산출물의 재현성을 검증하는 방법을 다룹니다.

## 더 읽을거리

- [Python Packaging — src layout vs flat layout](https://packaging.python.org/en/latest/discussions/src-layout-vs-flat-layout/)
- [Pydantic Settings](https://docs.pydantic.dev/latest/concepts/pydantic_settings/)
- [Python — argparse](https://docs.python.org/3/library/argparse.html)
- [Typer documentation](https://typer.tiangolo.com/)
- [Python Packaging — Entry points](https://packaging.python.org/en/latest/specifications/entry-points/)
