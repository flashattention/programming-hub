---
title: "품질 도구: ruff·타입 체커·pre-commit·CI"
summary: "린트와 포맷의 역할 차이, ruff의 규칙 선택과 per-file ignore, mypy·pyright 같은 타입 체커의 사용법, pre-commit 훅의 고정과 실행 단계, CI에서 품질 게이트를 구성하는 순서를 배웁니다. 작은 AST 린터를 직접 만들어 린트 규칙이 어떻게 동작하는지도 확인합니다."
duration: 55
level: 중급
tags: [python, ruff, lint, format, mypy, pyright, pre-commit, ci, ast]
requiresKey: false
objectives:
  - 린트·포맷·타입 검사의 책임 차이를 구분해 도구를 배치할 수 있다
  - pyproject.toml에 ruff 규칙 선택과 파일별 예외를 구성할 수 있다
  - 타입 체커의 점진적 도입 전략과 오류 억제 방법을 설명할 수 있다
  - pre-commit 훅을 버전 고정과 함께 구성하고 실행 단계를 나눌 수 있다
  - CI에서 린트·포맷·타입·테스트를 순서대로 실행하는 품질 게이트를 설계할 수 있다
---

## 왜 필요한가요?

코드 리뷰에서 "여백이 두 칸입니다", "import 순서가 맞지 않습니다" 같은 지적이 반복되면 정작 중요한 설계 논의에 쓸 시간이 줄어듭니다. 사람이 기계적으로 확인할 수 있는 것은 기계에 맡겨야 합니다. 린터와 포맷터는 스타일과 흔한 버그 패턴을 자동으로 잡고, 타입 체커는 실행 전에 잘못된 호출을 찾아냅니다.

품질 도구는 한 번 설정하면 끝나는 것이 아닙니다. 규칙이 너무 느슨하면 문제를 놓치고, 너무 엄격하면 예외 투성이가 됩니다. 팀에 맞는 규칙 집합을 고르고, 자동 수정 가능한 것은 자동으로 고치고, 판단이 필요한 것만 사람이 보게 만들어야 합니다.

이 강의는 도구를 나열하지 않고 **파이프라인**으로 묶습니다. 편집기에서 빠르게 피드백하고, 커밋 전에 형식을 맞추고, CI에서 전체를 다시 검증하는 구조를 만듭니다.

## 핵심 개념 1: 린트와 포맷은 다른 일을 합니다

**린터(linter)**는 코드의 의미·패턴을 검사합니다. 사용하지 않는 import, 정의되지 않은 이름, 위험한 예외 처리, 잘못된 비교문을 찾습니다. **포맷터(formatter)**는 줄바꿈·들여쓰기·따옴표 같은 표현을 일관되게 바꿉니다. 둘은 대체 관계가 아니라 보완 관계입니다.

| 도구 | 질문 | 자동 수정 | 대표 명령 |
|---|---|---|---|
| 린터 | 이 코드에 문제가 있는가 | 일부 규칙 | `ruff check` |
| 포맷터 | 코드 모양이 일정한가 | 거의 모두 | `ruff format` |
| 타입 체커 | 타입이 맞는가 | 없음 | `mypy`, `pyright` |
| 테스트 | 동작이 맞는가 | 없음 | `pytest` |

ruff는 린트와 포맷을 모두 제공합니다. `ruff check`는 규칙 위반을 보고하고, `ruff format`은 포맷을 적용합니다. 두 명령을 섞어 쓰면 "린트는 통과하는데 포맷은 실패"하는 상황이 생기므로 CI에서 둘 다 검사합니다.

```bash
ruff check .                 # 린트 위반 목록
ruff check --fix .           # 안전한 자동 수정 적용
ruff check --diff .          # 어떤 수정이 일어날지 미리 보기
ruff check --statistics .    # 규칙별 위반 수 요약
ruff format .                # 포맷 적용
ruff format --check .        # 포맷이 어긋나면 실패
```

자동 수정은 두 종류로 나뉩니다. 안전한 수정(safe fix)은 동작을 바꾸지 않는다고 보장되는 변경입니다. 안전하지 않은 수정(unsafe fix)은 의미가 달라질 수 있어 명시적으로 허용해야 합니다. `--fix`는 안전한 수정만 적용하고, unsafe 수정까지 적용하려면 `--unsafe-fixes`를 붙입니다.

> [!CAUTION]
> `--unsafe-fixes`를 습관적으로 쓰면 코드 의미가 조용히 바뀔 수 있습니다. 적용 전후 diff를 확인하고, 테스트가 통과하는지 반드시 확인합니다.

## 핵심 개념 2: ruff 설정

ruff 설정은 `pyproject.toml`의 `[tool.ruff]`에 모읍니다.

```toml
[tool.ruff]
line-length = 100
target-version = "py312"
exclude = ["build", "dist", ".venv", "migrations/versions"]

[tool.ruff.lint]
select = ["E", "F", "I", "B", "UP", "SIM", "RUF"]
ignore = ["E501"]  # 줄 길이는 포맷터가 다룹니다

[tool.ruff.lint.per-file-ignores]
"tests/*" = ["S101"]          # 테스트의 assert 허용
"**/migrations/*" = ["E501"]  # 자동 생성 파일 예외

[tool.ruff.format]
quote-style = "double"
indent-style = "space"
```

규칙 코드의 대표 계열은 다음과 같습니다.

| 코드 | 의미 | 예 |
|---|---|---|
| `E`/`W` | pycodestyle 스타일 | 공백, 들여쓰기 |
| `F` | pyflakes | 미사용 import, 미정의 이름 |
| `I` | isort | import 정렬 |
| `B` | bugbear | 가변 기본값, bare except |
| `UP` | pyupgrade | 오래된 문법을 최신 문법으로 |
| `SIM` | simplify | 불필요하게 복잡한 코드 |
| `S` | bandit 계열 보안 | `eval`, 하드코딩 비밀번호 |
| `RUF` | ruff 자체 규칙 | 모호한 유니코드, 잘못된 noqa |

`select`에 계열 코드만 쓰면 해당 계열 전체가 활성화됩니다. 처음부터 모든 규칙을 켜면 수천 건이 나와 도입을 포기하기 쉽습니다. **현재 위반 수를 측정하고, 자동 수정 가능한 규칙부터 단계적으로** 켭니다.

`per-file-ignores`는 파일 패턴별 예외입니다. 테스트에서 `assert`를 허용하거나, 자동 생성 마이그레이션의 줄 길이를 무시할 때 씁니다. 예외는 **좁게** 지정합니다. `"*"`에 규칙을 끄면 전체 프로젝트에서 그 규칙이 사라집니다.

개별 줄에서만 억제하려면 `noqa`를 씁니다.

```python
import legacy_sdk  # noqa: F401  # 플러그인 등록을 위한 부수 효과 import
```

`noqa`에는 가능한 한 규칙 코드와 이유를 적습니다. 코드 없는 `# noqa`는 모든 위반을 숨겨 나중에 문제를 놓치게 합니다. ruff는 사용되지 않는 `noqa`를 찾는 규칙도 제공합니다.

> [!TIP]
> `ruff check --select F401 --statistics`처럼 규칙을 좁혀 먼저 측정하면 도입 비용을 가늠할 수 있습니다. "위반 0건"이 되는 규칙부터 CI에 넣고, 나머지는 백로그로 관리합니다.

## 핵심 개념 3: 타입 체커

타입 체커는 애너테이션과 추론을 이용해 실행 전에 오류를 찾습니다. 대표 도구는 `mypy`와 `pyright`이고, 최근에는 `ty` 같은 새 도구도 등장했습니다. 도구마다 기본 엄격도와 지원 범위가 다르므로 하나를 주 도구로 정하고 CI에서 고정합니다.

```bash
mypy src
mypy --strict src
pyright
```

`--strict`는 강력하지만 기존 코드베이스에서는 오류가 많이 나옵니다. 점진적 도입 전략은 다음과 같습니다.

1. 새로 만드는 모듈부터 `strict`를 적용합니다.
2. 기존 모듈은 `disallow_untyped_defs` 같은 항목을 하나씩 켭니다.
3. 서드파티 스텁이 없으면 `ignore_missing_imports`를 모듈 단위로 제한합니다.
4. 오류를 억제할 때는 `# type: ignore[code]`처럼 **코드를 명시**합니다.
5. 억제 목록을 정기적으로 줄입니다.

```python
from typing import Any, reveal_type

def parse_amount(raw: Any) -> int:
    reveal_type(raw)  # 실행 전 타입 확인용(체커가 출력)
    if not isinstance(raw, int):
        raise TypeError("정수가 아닙니다")
    return raw
```

타입 체커는 **런타임 검증을 대체하지 않습니다.** 외부 JSON·환경 변수·HTTP 입력은 실행 시점에 검증해야 합니다. Pydantic 같은 라이브러리가 이 역할을 합니다. 타입 힌트는 개발자와 도구를 위한 계약이고, 검증은 경계에서 수행하는 방어선입니다.

| 도구 | 특징 | 선택 기준 |
|---|---|---|
| mypy | 오래된 생태계, 플러그인 풍부 | 기존 프로젝트, 세밀한 설정 |
| pyright | 빠른 검사, 편집기 통합 | VS Code 중심, 빠른 피드백 |
| ty | 새로운 고속 체커 | 실험적 도입, 속도 중시 |

도구를 두 개 동시에 CI에 넣으면 유지 비용이 커집니다. 편집기에서는 pyright, CI에서는 mypy처럼 역할을 나누는 팀도 있지만, **최종 판정 도구는 하나**로 정하는 편이 혼란이 적습니다.

## 핵심 개념 4: pre-commit

pre-commit은 커밋 직전에 훅을 실행합니다. 린트·포맷·비밀정보 검사처럼 빠른 검사를 커밋 단계로 당기면, CI에서 실패하는 왕복을 줄일 수 있습니다.

```yaml
repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.9.0
    hooks:
      - id: ruff
        args: [--fix]
      - id: ruff-format

  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v5.0.0
    hooks:
      - id: check-yaml
      - id: end-of-file-fixer
      - id: trailing-whitespace
```

핵심은 **`rev` 고정**입니다. `main`이나 `latest`를 쓰면 어느 날 훅이 바뀌어 갑자기 실패합니다. `pre-commit autoupdate`로 갱신하되, 갱신 커밋을 별도로 리뷰합니다.

```bash
pre-commit install                 # git hook 설치
pre-commit run --all-files         # 전체 파일 검사
pre-commit run ruff --all-files    # 특정 훅만
pre-commit run --hook-stage pre-push --all-files
pre-commit autoupdate              # rev 갱신
```

pre-commit은 파일을 스테이징 영역에서 임시로 복사해 검사합니다. 훅이 파일을 수정하면 커밋이 중단되고, 수정된 파일을 다시 스테이징해야 합니다. 이 동작을 모르면 "훅이 파일을 고쳤는데 커밋에 반영되지 않았다"고 오해합니다.

느린 검사는 단계를 나눕니다. 포맷·린트는 `pre-commit`, 타입 검사·테스트는 `pre-push`나 CI로 보냅니다. 모든 검사를 커밋마다 돌리면 개발 흐름이 끊깁니다.

> [!NOTE]
> pre-commit은 편의 도구이지 보안 경계가 아닙니다. `git commit --no-verify`로 우회할 수 있으므로, 최종 검증은 CI에서 다시 해야 합니다.

## 핵심 개념 5: CI 품질 게이트

CI에서는 같은 검사를 **우회 불가능하게** 다시 실행합니다. 순서는 빠르고 실패 가능성이 높은 것부터 둡니다.

```yaml
name: quality
on: [push, pull_request]
jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v5
      - run: uv sync --locked --dev
      - run: uv run ruff check .
      - run: uv run ruff format --check .
      - run: uv run mypy src
      - run: uv run pytest -q
```

`uv sync --locked`로 락파일 일치를 먼저 확인하면, 의존성 문제와 코드 문제를 분리할 수 있습니다. 린트와 포맷은 몇 초 안에 끝나므로 타입 검사·테스트보다 앞에 둡니다.

```mermaid
flowchart LR
    A["checkout"] --> B["uv sync --locked"]
    B --> C["ruff check"]
    C --> D["ruff format --check"]
    D --> E["mypy / pyright"]
    E --> F["pytest"]
    F --> G{"모두 통과?"}
    G -->|"예"| H["build·배포"]
    G -->|"아니오"| I["실패·수정"]
```

CI 비용을 줄이려면 캐시를 씁니다. uv 캐시 키에는 `uv.lock`과 파이썬 버전을 포함합니다. 테스트를 병렬로 나누면 피드백이 빨라지지만, 품질 게이트 자체는 순차로 두어 원인을 명확히 하는 편이 좋습니다.

커버리지 기준을 둘 때는 전체 비율보다 **변경된 코드의 커버리지**를 보는 도구가 유용합니다. 다만 커버리지는 테스트 품질을 보장하지 않습니다. 숫자를 채우기 위한 의미 없는 테스트를 경계해야 합니다.

### 검사별 실패 비용

품질 게이트를 설계할 때는 검사마다 "실패했을 때 얼마나 빨리 원인을 알 수 있는가"를 따집니다.

| 검사 | 주로 잡는 문제 | 실패 시 확인할 것 |
|---|---|---|
| 락 검증 | 환경 불일치 | `uv lock` 필요 여부 |
| 린트 | 미사용 코드, 위험 패턴 | 규칙 코드와 위치 |
| 포맷 | 표현 불일치 | `ruff format` 적용 |
| 타입 | 잘못된 호출·계약 위반 | 애너테이션과 스텁 |
| 테스트 | 동작 회귀 | 실패 케이스와 최근 변경 |

린트와 포맷은 실패 원인이 국소적이라 자동 수정으로 해결되는 경우가 많습니다. 타입 오류는 설계 문제를 드러내므로 한 번에 고치기 어려울 수 있습니다. 테스트 실패는 가장 늦게 발견되지만 가장 많은 정보를 줍니다. 이 순서를 지키면 사소한 문제로 테스트 시간을 낭비하지 않습니다.

### 도구 버전도 고정합니다

린트 규칙은 도구 버전에 따라 추가·변경됩니다. `ruff`를 최신 버전으로 고정하지 않으면 어느 날 새로운 규칙이 켜져 CI가 실패합니다. `pyproject.toml`의 개발 의존성에 상한을 두고, 락파일로 정확한 버전을 고정합니다. 업그레이드는 별도 PR로 진행하고, 새 규칙이 기존 코드에 미치는 영향을 확인한 뒤 병합합니다. 편집기 확장도 같은 버전을 쓰도록 팀 문서에 적어 두면 "내 편집기에서는 통과" 문제를 줄일 수 있습니다.

## 핵심 개념 6: 규칙 도입과 예외 관리

품질 도구 도입이 실패하는 가장 흔한 이유는 **한 번에 너무 많이 켜는 것**입니다. 다음 순서를 권합니다.

1. 포맷터를 먼저 적용하고 대규모 diff를 한 번에 정리합니다.
2. 자동 수정 가능한 린트 규칙(F, I, UP)을 켭니다.
3. 버그 위험이 큰 규칙(B, S)을 켜고 예외를 검토합니다.
4. 타입 체커를 새 모듈부터 적용합니다.
5. CI를 필수 체크로 지정합니다.

예외는 세 종류로 나눕니다.

- **영구 예외**: 자동 생성 파일, 서드파티 코드, 의도된 패턴.
- **일시 예외**: 리팩터링 전까지의 부채. 이슈 번호와 만료 조건을 적습니다.
- **잘못된 예외**: 귀찮아서 끈 규칙. 가능하면 규칙을 고치거나 코드를 고칩니다.

`# noqa`와 `# type: ignore`는 코드에 남는 기술 부채입니다. 개수를 세고 추세를 보면 품질 관리에 도움이 됩니다.

## 실무에서는

**편집기와 CI를 같은 설정으로 맞춥니다.** 편집기에서 통과한 코드가 CI에서 실패하면 신뢰가 떨어집니다. ruff 버전과 설정 파일을 저장소에 고정합니다.

**포맷 커밋과 로직 커밋을 분리합니다.** 포맷 변경이 로직 변경과 섞이면 리뷰가 어려워집니다. "format only" 커밋을 먼저 병합합니다.

**린트 규칙을 팀 언어로 문서화합니다.** 왜 `E501`을 끄고 포맷터에 맡기는지, 테스트에서 `assert`를 허용하는 이유를 적습니다.

**CI 실패 메시지를 읽기 쉽게 만듭니다.** `ruff check --output-format=github` 같은 형식을 쓰면 PR에 위치가 표시됩니다.

**생성 코드를 제외합니다.** 마이그레이션·프로토콜 버퍼·노트북 출력물은 규칙 적용 대상에서 빼되, 생성 자체를 검증합니다.

**보안 규칙을 별도로 검토합니다.** `eval`, `subprocess(shell=True)`, 하드코딩된 키는 린트로 일부 잡을 수 있지만, 비밀정보 스캔과 의존성 취약점 검사도 함께 봅니다.

흔한 실수는 다음과 같습니다.

- `ruff format`과 `ruff check` 중 하나만 CI에 넣습니다.
- `# noqa`를 코드 없이 붙여 모든 위반을 숨깁니다.
- pre-commit의 `rev`를 고정하지 않습니다.
- 타입 체커를 켜자마자 `# type: ignore` 수백 개로 덮습니다.
- 로컬 훅만 믿고 CI 검증을 생략합니다.
- 린트 예외가 늘어나는 추세를 관리하지 않습니다.

## 정리

- 린터는 패턴과 버그를, 포맷터는 표현을, 타입 체커는 타입 계약을 검사합니다.
- ruff는 `check`와 `format`을 분리해 실행하고, 규칙은 자동 수정 가능한 것부터 단계적으로 켭니다.
- 타입 검사는 점진적으로 도입하고, 억제에는 규칙 코드와 이유를 남깁니다.
- pre-commit은 빠른 검사를 커밋 단계로 당기고, `rev`를 고정하며, CI에서 다시 검증합니다.
- CI 게이트는 락 확인 → 린트 → 포맷 → 타입 → 테스트 순서로 구성합니다.

▶ 오른쪽 IDE의 `examples/01_ast_lint.py`를 실행해 보세요. AST로 미사용 import와 가변 기본값을 찾는 과정을 볼 수 있습니다. `examples/02_ruff_config.py`는 설정 해석을, `examples/03_precommit_gate.py`는 훅 설정 검증을 보여 줍니다.

## 다음 강의 예고

다음 강의 [프로젝트 구조·설정·CLI](/courses/python/08-tooling-projects/03-project-structure-cli)에서는 src 레이아웃을 실제 패키지로 구성하고, pydantic-settings로 환경 설정을 검증하며, argparse와 typer로 콘솔 엔트리 포인트를 만드는 방법을 다룹니다.

## 더 읽을거리

- [Ruff — Linter](https://docs.astral.sh/ruff/linter/)
- [Ruff — Formatter](https://docs.astral.sh/ruff/formatter/)
- [mypy documentation](https://mypy.readthedocs.io/)
- [pre-commit](https://pre-commit.com/)
- [Python — ast](https://docs.python.org/3/library/ast.html)
