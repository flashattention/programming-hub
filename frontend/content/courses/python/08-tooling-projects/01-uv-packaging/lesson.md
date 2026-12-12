---
title: "uv와 패키징: pyproject.toml에서 재현 가능한 설치까지"
summary: "pyproject.toml의 구조와 PEP 508 의존성 표기, uv의 init·add·lock·sync·run 흐름, 락파일이 재현성을 보장하는 방식, 빌드 백엔드의 역할, PEP 723 인라인 스크립트 메타데이터를 배웁니다. 손으로 만든 가상 인덱스로 의존성 해석의 원리도 확인합니다."
duration: 60
level: 중급
tags: [python, uv, packaging, pyproject, lockfile, pep723, virtualenv, build-backend]
requiresKey: false
objectives:
  - pyproject.toml의 build-system·project·dependencies·scripts 항목을 읽고 작성할 수 있다
  - PEP 508 버전 지정자와 환경 마커를 해석해 의존성 충돌을 설명할 수 있다
  - uv init·add·lock·sync·run의 역할과 락파일의 재현성 보장 방식을 설명할 수 있다
  - 빌드 백엔드와 src 레이아웃을 골라 패키지 메타데이터를 구성할 수 있다
  - PEP 723 인라인 메타데이터를 읽고 단일 파일 스크립트의 의존성을 관리할 수 있다
---

## 왜 필요한가요?

파이썬 프로젝트의 첫 번째 사고는 코드가 아니라 **환경**에서 납니다. 노트북에서는 돌던 코드가 서버에서 `ModuleNotFoundError`로 죽고, 어제 설치한 라이브러리의 마이너 업데이트가 전이 의존성을 바꾸어 빌드를 깨뜨립니다. `requirements.txt`에 `pandas`만 적어 두면 어느 버전이 설치되었는지 알 수 없고, 같은 파일로 두 번 설치해도 결과가 달라질 수 있습니다.

이 문제를 해결하는 도구가 패키지 관리자와 **락파일(lockfile)**입니다. 최근 파이썬 생태계에서는 `uv`가 빠른 속도와 `pyproject.toml` 중심 워크플로로 널리 쓰입니다. `uv`는 의존성을 해석하고, 설치 후보를 락파일에 고정하며, 가상환경을 만들고, 스크립트를 즉시 실행합니다. 도구 이름을 외우는 것보다 중요한 것은 **무엇이 재현성을 만들고 무엇이 깨뜨리는지** 이해하는 것입니다.

이 강의는 네 가지 질문에 답합니다. 프로젝트 메타데이터는 어디에 어떤 형식으로 쓰는가. 의존성은 어떻게 해석되고 고정되는가. 패키지는 어떤 백엔드로 빌드되는가. 일회성 스크립트의 의존성은 어떻게 관리하는가.

## 핵심 개념 1: pyproject.toml의 구조

`pyproject.toml`은 프로젝트의 단일 설정 파일입니다. 빌드 도구, 메타데이터, 의존성, 도구별 설정을 한곳에 모읍니다. 최소 예시는 다음과 같습니다.

```toml
[build-system]
requires = ["hatchling>=1.27"]
build-backend = "hatchling.build"

[project]
name = "order-tools"
version = "0.3.1"
description = "주문 데이터 검증과 집계 도구"
readme = "README.md"
requires-python = ">=3.12"
license = "MIT"
authors = [{ name = "김하늘", email = "haneul@example.com" }]
dependencies = [
  "pydantic>=2.8,<3",
  "polars>=1.0,<3",
]

[project.optional-dependencies]
dev = ["pytest>=8", "ruff>=0.6", "mypy>=1.11"]
excel = ["openpyxl>=3.1"]

[project.scripts]
order-tools = "order_tools.cli:main"

[tool.ruff]
line-length = 100
```

핵심 표는 다음과 같습니다.

| 표 | 역할 | 자주 하는 실수 |
|---|---|---|
| `[build-system]` | 빌드 백엔드와 빌드 시 필요한 도구 | `requires`에 런타임 의존성을 넣음 |
| `[project]` | 이름·버전·설명·라이선스·파이썬 범위 | 이름에 대문자·밑줄을 섞음 |
| `[project.dependencies]` | 배포에 필요한 직접 의존성 | 개발 도구를 여기에 넣음 |
| `[project.optional-dependencies]` | 선택 기능·개발용 묶음 | 모든 선택 의존성을 기본으로 설치 |
| `[project.scripts]` | 콘솔 엔트리 포인트 | 함수 경로를 문자열로 잘못 적음 |
| `[tool.*]` | ruff·mypy·pytest 설정 | 도구마다 파일을 따로 둠 |

이름은 **정규화(normalization)**됩니다. `Order_Tools`와 `order-tools`는 같은 배포 이름으로 취급됩니다. wheel 파일 이름과 `import` 이름은 다를 수 있습니다. 배포 이름 `order-tools`의 패키지 폴더가 `order_tools`인 경우가 대표적입니다.

`requires-python`은 단순한 안내가 아니라 해석 조건입니다. `>=3.12`라고 적으면 3.11 환경에서는 설치 후보에서 제외됩니다. 라이브러리라면 지원 범위를 넓게, 애플리케이션이라면 실제 운영 버전에 맞게 좁게 잡습니다.

> [!NOTE]
> `version`을 손으로 올리는 대신 `dynamic = ["version"]`과 백엔드의 버전 소스(Git 태그, 파일)를 쓰는 팀도 많습니다. 다만 버전이 어디서 오는지 문서화하지 않으면 릴리스 때 혼란이 생깁니다.

## 핵심 개념 2: uv의 기본 흐름

`uv`는 프로젝트 단위로 동작합니다. 전형적인 순서는 다음과 같습니다.

```bash
uv init order-tools          # pyproject.toml과 기본 구조 생성
cd order-tools
uv add pydantic polars       # 의존성 추가 + lock 갱신 + 설치
uv add --dev pytest ruff     # 개발 의존성
uv lock                      # 해석 결과만 갱신
uv sync                      # 락파일에 맞춰 .venv 동기화
uv run python -m order_tools # 프로젝트 환경에서 실행
uv run pytest -q             # 도구도 프로젝트 환경에서 실행
uv tree                      # 의존성 트리 확인
```

각 명령의 책임을 구분하는 것이 중요합니다.

| 명령 | 하는 일 | 하지 않는 일 |
|---|---|---|
| `uv init` | `pyproject.toml`, `.python-version`, 기본 파일 생성 | 의존성 설치 |
| `uv add` | `pyproject.toml` 수정, 해석, 락 갱신, 설치 | 운영 배포 |
| `uv lock` | 해석 결과를 `uv.lock`에 기록 | `.venv` 변경 |
| `uv sync` | 락파일 기준으로 환경 구성 | 새로운 버전 탐색 |
| `uv run` | 필요하면 sync 후 명령 실행 | 전역 환경 오염 |
| `uv build` | wheel·sdist 생성 | PyPI 업로드 |

`uv run`은 편의 기능이지만 **암묵적 sync**를 한다는 점을 기억해야 합니다. CI에서는 `uv sync --frozen` 또는 `uv sync --locked`로 락파일이 바뀌지 않게 고정합니다. `--frozen`은 락파일을 갱신하지 않고 설치하고, `--locked`는 락파일이 최신이 아니면 실패합니다. 재현성이 중요한 파이프라인에서는 `--locked`가 더 엄격합니다.

```mermaid
flowchart LR
    A["pyproject.toml<br/>직접 의존성"] --> B["uv lock<br/>해석·충돌 검사"]
    B --> C["uv.lock<br/>정확한 버전·해시"]
    C --> D["uv sync --frozen"]
    D --> E[".venv"]
    E --> F["uv run<br/>테스트·CLI"]
    C --> G["uv export<br/>requirements.txt"]
```

가상환경은 프로젝트 루트의 `.venv`에 만들어집니다. 활성화(`source .venv/bin/activate`)는 필수가 아닙니다. `uv run`이 알아서 환경을 고르므로, 셸 상태에 의존하지 않는 실행이 가능합니다. 다만 IDE가 인터프리터를 찾도록 `.venv` 경로를 알려 주는 설정은 필요할 수 있습니다.

> [!TIP]
> `uv run --with httpx script.py`처럼 일회성 의존성을 붙일 수 있습니다. 프로젝트에 넣을 만큼 중요하지 않은 도구를 실험할 때 유용합니다. 반대로 자주 쓰는 도구라면 `uv add --dev`로 명시하는 편이 낫습니다.

## 핵심 개념 3: 의존성 해석과 락파일

의존성 표기는 PEP 508 형식을 따릅니다.

```toml
dependencies = [
  "pydantic>=2.8,<3",
  "polars~=1.20",
  "openpyxl>=3.1; sys_platform == 'win32'",
  "uvicorn[standard]>=0.30",
]
```

- `>=2.8,<3`은 하한과 상한을 함께 지정합니다.
- `~=1.20`은 호환 릴리스 범위를 뜻합니다. `~=1.20`은 `>=1.20,<2.0`과 같고, `~=1.20.3`은 `>=1.20.3,<1.21`과 같습니다.
- 세미콜론 뒤는 **환경 마커**입니다. 운영체제·파이썬 버전·아키텍처에 따라 설치 여부를 결정합니다.
- 대괄호는 **추가 의존성(extra)**입니다. `uvicorn[standard]`는 uvicorn의 선택 기능까지 함께 설치합니다.
- `==`는 정확히 고정합니다. 애플리케이션에서는 락파일이 이 역할을 하므로 `pyproject.toml`에 모든 전이 의존성을 `==`로 적을 필요는 없습니다.

해석기는 직접 의존성뿐 아니라 전이 의존성까지 만족하는 버전 조합을 찾습니다. 예를 들어 A가 `pydantic>=2.8`, B가 `pydantic<2.10`을 요구하면 `2.8` 이상 `2.10` 미만에서 후보를 고릅니다. 만족하는 조합이 없으면 해석은 실패합니다. 이때 상한을 무작정 풀기보다 **왜 두 패키지가 서로 다른 범위를 요구하는지** 확인해야 합니다.

락파일은 해석 결과를 기록합니다. `uv.lock`에는 패키지별 정확한 버전, 소스 URL, 아티팩트 해시, 의존성 관계, 플랫폼별 조건이 들어갑니다. 같은 락파일을 쓰면 네트워크 상태나 시간이 달라도 같은 버전을 설치합니다. 해시는 다운로드한 파일이 변조되지 않았는지도 확인합니다.

```mermaid
flowchart TB
    R["요구 사항<br/>pydantic>=2.8,<3"] --> S{"후보 버전 탐색"}
    S -->|"충돌 없음"| L["락파일 기록<br/>버전+해시"]
    S -->|"충돌"| C["해석 실패<br/>범위·마커 확인"]
    L --> I["설치"]
    I --> V{"해시 일치?"}
    V -->|"예"| OK["재현 가능"]
    V -->|"아니오"| E["설치 중단"]
```

주의할 점이 있습니다. 락파일은 **애플리케이션**에서는 커밋하는 것이 일반적이지만, 라이브러리에서는 논쟁이 있습니다. 라이브러리의 설치 조건은 `pyproject.toml`의 넓은 범위로 표현하고, 개발 환경의 재현성을 위해 락파일을 두는 방식이 흔합니다. 어느 쪽이든 팀 규칙을 정하고 CI에서 일관되게 적용해야 합니다.

`uv lock --upgrade`는 락파일을 갱신합니다. 전체를 한 번에 올리기보다 `uv lock --upgrade-package pydantic`처럼 패키지를 지정해 변경 범위를 좁히면 회귀 원인을 찾기 쉽습니다.

## 핵심 개념 4: 빌드 백엔드와 패키지 구조

`pyproject.toml`의 `[build-system]`은 "이 프로젝트를 wheel로 어떻게 만들 것인가"를 정합니다. 빌드 프런트엔드(`uv build`, `python -m build`)는 백엔드를 호출하고, 백엔드는 소스 트리에서 패키지 파일과 메타데이터를 모아 wheel을 만듭니다. 이 규약이 PEP 517/518입니다.

대표적인 백엔드는 다음과 같습니다.

| 백엔드 | 특징 | 잘 맞는 경우 |
|---|---|---|
| `setuptools.build_meta` | 오래된 생태계, 유연한 설정 | 기존 프로젝트, C 확장 |
| `hatchling.build` | 설정이 간결, 플러그인 | 일반 라이브러리·애플리케이션 |
| `flit_core.buildapi` | 모듈 docstring 기반 단순함 | 작은 순수 파이썬 패키지 |
| `uv_build` | uv 생태계와 통합 | uv 중심의 새 프로젝트 |
| `poetry.core.masonry.api` | Poetry 워크플로 | Poetry를 쓰는 팀 |

어떤 백엔드를 골라도 **소스 레이아웃**은 중요합니다. `src/` 아래에 패키지를 두는 구조를 권장합니다.

```text
order-tools/
├── pyproject.toml
├── uv.lock
├── README.md
├── src/
│   └── order_tools/
│       ├── __init__.py
│       ├── cli.py
│       └── pipeline.py
└── tests/
    └── test_pipeline.py
```

`src` 레이아웃의 장점은 다음과 같습니다.

- 테스트가 설치된 패키지가 아니라 **작업 디렉터리의 소스**를 우연히 import하는 문제를 줄입니다.
- `python -m pytest`를 프로젝트 루트에서 실행해도 패키지 경로가 명확합니다.
- wheel에 포함될 파일과 개발용 파일이 분리됩니다.

반대로 패키지를 루트에 두면(`order_tools/`), 현재 디렉터리가 `sys.path`에 들어가면서 설치 여부와 무관하게 import가 성공할 수 있습니다. "로컬에서는 되는데 wheel을 설치하면 깨지는" 문제의 원인이 됩니다.

빌드 결과는 `dist/`에 생깁니다.

```bash
uv build
# dist/order_tools-0.3.1-py3-none-any.whl
# dist/order_tools-0.3.1.tar.gz
```

wheel은 `py3-none-any`처럼 파이썬 버전·ABI·플랫폼 호환성을 이름에 담습니다. 순수 파이썬 패키지는 `py3-none-any`, C 확장이 있으면 `cp314-cp314-manylinux...` 같은 태그가 붙습니다. 태그를 이해하면 "왜 이 wheel이 내 환경에 설치되지 않는가"를 빠르게 판단할 수 있습니다.

## 핵심 개념 5: PEP 723 인라인 스크립트 메타데이터

모든 스크립트에 프로젝트를 만들 필요는 없습니다. PEP 723은 **단일 파일 안에 의존성 메타데이터를 적는** 표준을 정의합니다.

```python
# /// script
# requires-python = ">=3.12"
# dependencies = [
#   "httpx>=0.27",
#   "rich>=13",
# ]
# ///

import httpx
from rich import print

response = httpx.get("https://example.com")
print(response.status_code)
```

`uv run script.py`는 이 블록을 읽어 임시 환경을 만들고 의존성을 설치한 뒤 실행합니다. `uv add --script script.py httpx`는 블록을 갱신합니다. 블록은 일반 주석처럼 보이지만, 첫 줄 `# /// script`와 마지막 `# ///` 사이의 TOML을 파서가 읽습니다.

인라인 메타데이터의 장점은 다음과 같습니다.

- 데이터 분석·자동화 스크립트를 저장소에 단독으로 공유할 수 있습니다.
- "이 스크립트를 돌리려면 무엇을 설치해야 하나"를 파일 안에서 답합니다.
- CI·크론·노트북 밖 실행에서 환경 준비 단계를 줄입니다.

단점도 있습니다. 의존성 버전을 고정하지 않으면 실행 시점마다 다른 버전이 설치될 수 있습니다. 중요한 스크립트라면 상한을 두거나, 락파일을 함께 관리하는 편이 안전합니다.

> [!WARNING]
> PEP 723 블록은 **주석 안의 TOML**입니다. `#`를 빠뜨리거나 블록 구분자를 잘못 쓰면 도구가 메타데이터를 인식하지 못합니다. 또한 스크립트 본문에 같은 이름의 변수를 두어 메타데이터와 혼동하지 않도록 합니다.

## 핵심 개념 6: 가상환경과 실행 격리

가상환경은 프로젝트별 `site-packages`를 분리합니다. `uv sync`는 프로젝트 루트의 `.venv`를 사용하고, `uv run`은 그 안의 인터프리터로 명령을 실행합니다. 전역 설치와 섞이지 않게 하려면 다음을 지킵니다.

- `pip install`을 전역에서 습관적으로 쓰지 않습니다.
- 시스템 파이썬으로 스크립트를 실행하지 않습니다.
- CI에서 `python -m pip` 대신 `uv run`을 사용합니다.
- 도커 이미지에서도 프로젝트 환경을 명시적으로 만듭니다.
- `.venv`는 저장소에 커밋하지 않습니다.

`uv python pin 3.14`는 `.python-version`에 인터프리터 버전을 기록합니다. 팀원과 CI가 같은 마이너 버전을 쓰도록 맞추는 데 유용합니다. 다만 패치 버전까지 완전히 고정하려면 `uv python install`과 이미지 태그를 함께 관리해야 합니다.

> [!IMPORTANT]
> "uv가 알아서 해 준다"는 말은 재현성이 자동으로 보장된다는 뜻이 아닙니다. **락파일을 커밋하고, CI에서 `--locked`로 검증하고, 파이썬 버전을 고정**해야 같은 결과가 나옵니다.

## 실무에서는

**락파일을 코드처럼 리뷰합니다.** 의존성 버전이 바뀌면 변경 이유와 테스트 결과를 확인합니다. 자동 업데이트 도구를 쓰더라도 CI가 통과하지 않으면 병합하지 않습니다.

**상한을 전략적으로 둡니다.** 라이브러리는 호환 범위를 넓게, 애플리케이션은 주요 버전 상한을 두는 경우가 많습니다. 상한이 없으면 메이저 업데이트가 예고 없이 들어와 깨질 수 있습니다.

**개발 의존성과 런타임 의존성을 분리합니다.** pytest·ruff·mypy는 `[project.optional-dependencies].dev` 또는 dependency group에 둡니다. 운영 이미지에 테스트 도구를 넣지 않습니다.

**해석 실패를 두려워하지 않습니다.** 충돌은 설계 신호입니다. 두 패키지가 같은 라이브러리의 다른 메이저 버전을 요구하면, 한쪽을 업그레이드하거나 경계를 분리해야 합니다.

**CI 캐시를 설정합니다.** uv는 캐시를 잘 활용하지만, 캐시 키에 `uv.lock`과 파이썬 버전을 포함해야 잘못된 캐시를 피할 수 있습니다.

**오프라인·사설 인덱스를 고려합니다.** 폐쇄망에서는 패키지 미러와 인증서 설정이 필요합니다. `uv`의 인덱스 설정을 프로젝트에 문서화합니다.

흔한 실수는 다음과 같습니다.

- `requirements.txt`만 관리하고 락파일을 커밋하지 않습니다.
- `pyproject.toml`에 개발 도구를 런타임 의존성으로 넣습니다.
- `src` 레이아웃 없이 테스트해 설치 후 import 실패를 놓칩니다.
- PEP 723 블록에 버전 범위를 전혀 쓰지 않습니다.
- CI에서 `uv sync`만 실행해 락파일이 조용히 바뀌게 둡니다.
- 빌드 백엔드와 패키지 발견 설정이 맞지 않아 wheel에 모듈이 빠집니다.

## 정리

- `pyproject.toml`은 빌드·메타데이터·의존성·도구 설정을 모으는 표준 파일입니다.
- 의존성은 PEP 508 표기와 환경 마커로 표현하고, 해석기는 전이 의존성까지 만족하는 조합을 찾습니다.
- `uv.lock`은 정확한 버전과 해시를 기록해 설치를 재현합니다. 애플리케이션에서는 커밋하고 CI에서 `--locked`로 검증합니다.
- 빌드 백엔드는 wheel 생성 규칙을 제공하며, `src` 레이아웃은 설치 환경과 개발 환경의 차이를 드러냅니다.
- PEP 723 인라인 메타데이터로 단일 파일 스크립트도 의존성을 스스로 설명하게 만들 수 있습니다.

▶ 오른쪽 IDE의 `examples/01_pyproject.py`를 실행해 보세요. 이어서 `examples/02_pep723.py`와 `examples/03_resolution.py`로 메타데이터 파싱과 의존성 해석을 확인할 수 있습니다.

## 다음 강의 예고

다음 강의 [품질 도구](/courses/python/08-tooling-projects/02-quality-tools)에서는 ruff로 린트·포맷을 자동화하고, 타입 체커와 pre-commit, CI를 연결해 팀 전체의 코드 품질을 일정하게 유지하는 방법을 다룹니다.

## 더 읽을거리

- [Python Packaging Authority — pyproject.toml](https://packaging.python.org/en/latest/specifications/pyproject-toml/)
- [Python Packaging Authority — Dependency specifiers](https://packaging.python.org/en/latest/specifications/dependency-specifiers/)
- [PEP 723 — Inline script metadata](https://peps.python.org/pep-0723/)
- [PEP 517 — A build-system independent format](https://peps.python.org/pep-0517/)
- [uv documentation](https://docs.astral.sh/uv/)
