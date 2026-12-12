---
title: "모듈·패키지·환경"
summary: "코드를 모듈과 패키지로 나누고, import 가 파일을 찾는 원리(sys.path)를 이해합니다. 가상환경이 왜 필요한지, uv 와 pyproject.toml 로 프로젝트·의존성·명령어를 선언하고 uv.lock 으로 정확한 버전을 고정하는 법을 배워, 고객 서버에서 '내 컴퓨터에서는 되는데요'가 나오지 않게 만듭니다."
duration: 50
level: 초급
tags: [python, import, 패키지, uv, pyproject, 가상환경, 의존성]
requiresKey: false
objectives:
  - 모듈·패키지·__init__.py·__main__.py 의 역할을 설명하고, 상대·절대 import 를 올바르게 쓸 수 있다
  - sys.path 와 import 탐색 순서를 이해해 ModuleNotFoundError 와 표준 라이브러리 가리기 문제를 진단할 수 있다
  - if __name__ == "__main__" 으로 import 와 직접 실행을 구분할 수 있다
  - 가상환경이 해결하는 문제를 설명하고, uv 로 프로젝트를 만들고 의존성을 추가·동기화할 수 있다
  - pyproject.toml 에 버전 범위·개발 의존성·명령어를 선언하고, 락파일이 무엇을 고정하는지 설명할 수 있다
---

## 왜 필요한가요?

한빛물류 프로젝트 3주 차. 노트북에서 잘 돌던 주문 정리 스크립트를 고객사 IT 담당자에게 넘겼더니 이런 답이 옵니다.

> "서버에서 돌려 보니 `ModuleNotFoundError: No module named 'pydantic'` 이 납니다. 그래서 pip 로 깔았더니 이번엔 다른 오류가 나네요. 어떤 버전을 깔아야 하나요? 그리고 서버의 다른 프로그램이 쓰는 패키지와 충돌하지는 않나요?"

FDE 의 코드는 **내 노트북이 아니라 고객 환경에서** 돌아야 합니다. 그리고 고객 환경은 내가 통제할 수 없습니다. 파이썬 버전도 다르고, 이미 깔린 패키지도 다르고, 보안 정책 때문에 인터넷이 막혀 있기도 합니다. 이때 필요한 것이 세 가지입니다.

1. **코드 구조**: 파일 하나에 다 넣지 않고, 모듈과 패키지로 나눠 import 로 연결하는 법
2. **격리된 환경**: 이 프로젝트만의 패키지 설치 공간(가상환경)
3. **의존성 선언과 고정**: "무엇이 몇 버전 필요한가"를 파일로 남겨, 누가 어디서 설치해도 같은 결과가 나오게 하는 것

Python 생태계에서 이 세 가지를 한 번에 다루는 현재의 표준 도구가 **uv** 와 **pyproject.toml** 입니다. 이번 강의는 import 의 원리부터 시작해 고객에게 넘길 수 있는 패키지를 만드는 데까지 갑니다.

## 핵심 개념 1: 모듈과 패키지

**모듈(module)** 은 `.py` 파일 하나입니다. `money.py` 파일이 있으면 `import money` 로 가져올 수 있습니다. **패키지(package)** 는 모듈을 모은 폴더이고, 보통 `__init__.py` 파일을 둡니다.

```text
hanbit_tools/            ← 패키지
├── __init__.py          ← 패키지를 import 할 때 실행된다. 공개할 이름을 모아 둔다
├── __main__.py          ← python -m hanbit_tools 로 실행할 때의 진입점
├── money.py             ← 모듈: 금액 처리
├── report.py            ← 모듈: 요약 보고서
└── cli.py               ← 모듈: 명령줄 진입점
```

가져오는 방법은 여러 모양이 있습니다.

```python
import hanbit_tools                          # hanbit_tools.parse_amount(...) 로 사용
from hanbit_tools.money import parse_amount  # parse_amount(...) 로 바로 사용
from hanbit_tools import money as m          # 별명 붙이기
```

### 패키지 안에서 형제 모듈 가져오기

`report.py` 가 같은 패키지의 `money.py` 를 쓰려면 어떻게 써야 할까요?

```python
# report.py
from money import parse_amount                  # ✗ 우연히만 동작
from .money import parse_amount                 # ✓ 상대 import: '나와 같은 패키지의 money'
from hanbit_tools.money import parse_amount     # ✓ 절대 import: 패키지 이름부터
```

첫 번째 줄은 `report.py` 가 있는 폴더에서 직접 실행하면 동작합니다. 그 폴더가 우연히 탐색 경로에 들어가기 때문입니다. 하지만 패키지로 설치하거나 다른 폴더에서 import 하는 순간 `ModuleNotFoundError: No module named 'money'` 가 납니다. "내 컴퓨터에서는 되는데" 의 대표적인 원인입니다. 패키지 안에서는 **점(`.`)으로 시작하는 상대 import** 나 **패키지 이름부터 쓰는 절대 import** 를 씁니다.

`__init__.py` 에서 자주 쓰는 함수를 가져와 두면, 사용자는 내부 파일 구조를 몰라도 `from hanbit_tools import parse_amount` 로 쓸 수 있습니다. 나중에 `money.py` 를 둘로 쪼개도 사용자 코드는 그대로입니다.

### import 는 한 번만 실행된다

모듈을 처음 import 하면 Python 은 그 파일을 **위에서부터 실행**하고, 결과 모듈 객체를 `sys.modules` 에 캐시합니다. 두 번째 import 는 캐시를 돌려줄 뿐 다시 실행하지 않습니다. 그래서 모듈의 맨 바깥(함수 밖)에 둔 코드는 import 하는 순간 한 번 실행됩니다. 이것이 다음 개념의 이유입니다.

### `if __name__ == "__main__":`

모든 모듈에는 `__name__` 이라는 변수가 있습니다. 직접 실행한 파일(`python cli.py`)이면 `"__main__"`, import 된 모듈이면 `"hanbit_tools.cli"` 같은 모듈 이름이 들어갑니다.

```python
# cli.py
def main() -> None:
    ...

if __name__ == "__main__":    # 직접 실행할 때만
    main()
```

이 줄이 없으면 다른 코드가 `from hanbit_tools.cli import main` 을 하는 순간 main 이 실행되어 버립니다. 테스트 코드가 import 했는데 갑자기 파일을 읽으려다 실패하거나, 사용법 오류로 프로그램이 끝나 버립니다. **실행할 일을 하는 코드는 함수 안에, 호출은 `__main__` 검사 안에** 두는 것이 Python 스크립트의 기본 모양입니다.

`python -m hanbit_tools` 처럼 패키지 이름으로 실행하면 패키지 안의 `__main__.py` 가 실행됩니다. 경로가 아니라 모듈 이름으로 실행하므로, 어느 폴더에서 실행해도 같은 방식으로 import 가 동작합니다.

▶ 오른쪽 IDE의 `examples/01_modules_import.py` 를 실행해 보세요. 2번 구역에서 두 번째 import 는 아무것도 출력하지 않는 것을, 4번과 5번 구역에서 같은 파일이 직접 실행될 때와 import 될 때 `__name__` 이 어떻게 다른지 확인하세요.

## 핵심 개념 2: import 는 어디서 찾는가 — sys.path

`import money` 를 만나면 Python 은 `sys.path` 라는 폴더 목록을 **앞에서부터** 차례로 뒤져 `money.py` 나 `money/` 패키지를 찾습니다. 처음 찾은 것을 씁니다.

```mermaid
flowchart TD
    I["import csv"] --> C{"sys.modules 에<br/>이미 있나?"}
    C -->|예| R["캐시된 모듈 반환"]
    C -->|아니오| P1["1. 실행한 스크립트의 폴더<br/>(또는 -m/-c 면 현재 폴더)"]
    P1 -->|없으면| P2["2. PYTHONPATH 환경 변수의 폴더들"]
    P2 -->|없으면| P3["3. 표준 라이브러리"]
    P3 -->|없으면| P4["4. site-packages<br/>(설치한 패키지)"]
    P4 -->|없으면| E["ModuleNotFoundError"]
```

이 순서에서 두 가지 현장 사고가 나옵니다.

**표준 라이브러리 가리기.** 실습하다가 파일 이름을 `csv.py`, `json.py`, `logging.py` 로 지으면, 스크립트 폴더가 표준 라이브러리보다 먼저 탐색되므로 **내 파일이 표준 모듈을 가립니다.** `AttributeError: module 'csv' has no attribute 'DictReader'` 가 나는데, 처음 보면 원인을 찾기 어렵습니다. Python 3.13 부터는 오류 메시지에 `consider renaming '…/csv.py' since it has the same name as the standard library module` 같은 힌트를 붙여 줍니다. 그래도 애초에 표준 모듈이나 설치한 패키지(`pydantic.py`, `httpx.py`)와 같은 이름의 파일은 만들지 않습니다.

**어느 파이썬인가.** `ModuleNotFoundError` 의 가장 흔한 원인은 "설치한 파이썬과 실행한 파이썬이 다르다"입니다. `pip install pydantic` 은 PATH 에서 처음 찾은 pip 의 파이썬에 설치했는데, 실행은 다른 파이썬으로 하는 경우입니다. 의심되면 `python -c "import sys; print(sys.executable)"` 로 지금 어느 파이썬인지부터 확인합니다.

> [!TIP]
> import 문제를 디버깅하는 세 줄: `print(sys.executable)` (어느 파이썬인가), `print(sys.path)` (어디서 찾는가), `print(모듈.__file__)` (실제로 어느 파일을 가져왔나). 대부분의 import 미스터리가 이 세 줄로 풀립니다. 더 깊은 내용은 [모듈과 패키지](/courses/python/03-functions-modules/05-modules-packages) 에서 다룹니다.

## 핵심 개념 3: 가상환경 — 프로젝트마다 따로

`pip install` 로 패키지를 설치하면 그 파이썬의 `site-packages` 폴더에 들어갑니다. 한 파이썬에 모든 프로젝트의 패키지를 설치하면 곧 문제가 생깁니다. 한빛물류 프로젝트는 pydantic 2 가 필요한데, 고객 서버의 오래된 모니터링 스크립트는 pydantic 1 에서만 돌아간다면? 둘 중 하나는 깨집니다.

**가상환경(virtual environment, venv)** 은 파이썬 실행 파일은 공유하되 **패키지 설치 공간만 프로젝트별로 따로** 두는 폴더입니다.

```text
.venv/
├── pyvenv.cfg          ← 어떤 파이썬을 바탕으로 만들었는가
├── bin/python          ← 이 환경의 파이썬 (실제로는 원본을 가리키는 링크)
└── lib/python3.14/site-packages/   ← 이 프로젝트의 패키지만 여기에
```

`source .venv/bin/activate` 로 "활성화"한다는 것은 대단한 일이 아니라, `.venv/bin` 을 PATH 맨 앞에 넣어 `python` 이라고 치면 이 환경의 파이썬이 실행되게 하는 것뿐입니다. 활성화하지 않고 `.venv/bin/python script.py` 처럼 경로를 직접 써도 똑같이 동작합니다. cron 이나 systemd 에서 돌릴 때는 오히려 이렇게 경로를 직접 쓰는 것이 안전합니다.

▶ 오른쪽 IDE의 `examples/02_venv.py` 를 실행해 보세요. 3번 구역에서 새로 만든 가상환경의 파이썬은 같은 3.14 인데도 바깥 환경에 설치된 httpx 를 찾지 못하는 것을 확인하세요. 그 "못 찾음"이 바로 격리입니다.

> [!WARNING]
> **고객 서버의 시스템 파이썬(`/usr/bin/python3`)에 `sudo pip install` 하지 마세요.** 운영체제 도구들이 그 파이썬에 의존하고 있어서, 패키지 버전을 바꾸면 OS 의 패키지 관리자나 다른 시스템 프로그램이 깨질 수 있습니다. 최근 리눅스 배포판은 이를 막으려고 시스템 파이썬에 대한 pip 설치를 아예 거부하기도 합니다(`externally-managed-environment` 오류). 항상 프로젝트 가상환경에 설치합니다.

## 핵심 개념 4: uv 와 pyproject.toml — 선언하고, 고정하고, 재현한다

**uv** 는 Rust 로 작성된 Python 프로젝트·패키지 관리자입니다. 예전에는 pyenv(파이썬 버전) + venv(가상환경) + pip(설치) + pip-tools(고정)를 따로 썼는데, uv 하나가 이 일을 모두 하고 훨씬 빠릅니다. 2026년 현재 새 Python 프로젝트의 사실상 기본 도구로 자리 잡았습니다(이 강의는 uv 0.13 기준으로 확인했습니다).

> [!NOTE]
> 오른쪽 IDE 의 샌드박스에는 uv 가 없습니다. 이 개념의 명령은 내 컴퓨터의 터미널에서 해 보세요. 설치는 공식 문서(docs.astral.sh/uv)의 안내를 따르고, `uv --version` 으로 확인합니다.

### 흐름 한눈에 보기

```bash
uv init --package hanbit-tools     # 프로젝트 뼈대: pyproject.toml, src/hanbit_tools/__init__.py, .python-version
cd hanbit-tools
uv add pydantic "httpx>=0.28,<1"   # pyproject.toml 에 의존성 추가 + uv.lock 갱신 + .venv 에 설치
uv add --dev pytest                # 개발 때만 쓰는 의존성 (dependency-groups 의 dev)
uv run hanbit-report data/orders.csv   # .venv 를 알아서 맞춘 뒤 그 안에서 실행
uv run pytest                      # 테스트도 같은 환경에서
uv lock                            # 락파일만 다시 계산
uv sync --locked                   # 락파일 그대로 .venv 를 맞춘다 (락이 pyproject 와 안 맞으면 실패)
```

`uv run` 은 실행하기 전에 `.venv` 가 `uv.lock` 과 일치하는지 확인하고, 다르면 맞춘 뒤 실행합니다. 그래서 "activate 를 깜빡했다"는 실수가 없습니다.

### pyproject.toml: 무엇이 필요한가를 선언

```toml
[project]
name = "hanbit-tools"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = [
    "pydantic>=2.10,<3",
    "httpx>=0.28,<1",
]

[dependency-groups]
dev = ["pytest>=8"]

[project.scripts]
hanbit-report = "hanbit_tools.cli:main"

[build-system]
requires = ["uv_build>=0.13,<0.14"]
build-backend = "uv_build"
```

| 항목 | 뜻 |
|---|---|
| `requires-python` | 이 프로젝트가 동작하는 파이썬 버전 범위. 고객 서버의 파이썬에 맞춘다 |
| `dependencies` | **실행에 필요한** 패키지와 허용 범위. 고객 서버에 설치된다 |
| `[dependency-groups] dev` | 개발할 때만 필요한 것(pytest, mypy, ruff). 운영 서버에는 설치하지 않는다 |
| `[project.scripts]` | 설치하면 생기는 명령어. `hanbit-report` 를 치면 `hanbit_tools.cli` 의 `main()` 이 실행된다 |
| `[build-system]` | 이 프로젝트를 설치 가능한 패키지(wheel)로 만드는 도구 |

버전 지정자는 이렇게 읽습니다.

| 지정자 | 허용 | 쓰임 |
|---|---|---|
| `>=2.10,<3` | 2.10 이상, 3 미만 | 가장 흔한 방식. 메이저 버전이 바뀌면 호환이 깨질 수 있으므로 막는다 |
| `~=2.10` | `>=2.10, <3` 과 같다 | 호환 릴리스 표기 |
| `==2.14.4` | 정확히 그 버전 | 라이브러리의 pyproject 에는 거의 쓰지 않는다 (락파일의 일) |
| (없음) | 아무 버전 | 피한다. 언젠가 호환되지 않는 새 버전이 설치된다 |

### uv.lock: 정확히 무엇을 설치했는가를 고정

pyproject 의 범위는 "무엇이 괜찮은가"입니다. 하지만 `pydantic>=2.10,<3` 이라도 오늘 설치하면 2.14.4, 석 달 뒤에 설치하면 2.15 가 깔릴 수 있습니다. 게다가 pydantic 이 끌고 오는 **간접 의존성**(pydantic-core, typing-extensions …)은 pyproject 에 아예 적혀 있지 않습니다.

**락파일(lock file)** `uv.lock` 은 간접 의존성까지 포함한 **모든 패키지의 정확한 버전과 파일 해시**를 기록합니다.

```toml
[[package]]
name = "httpx"
version = "0.29.0"
source = { registry = "https://pypi.org/simple" }
dependencies = [
    { name = "anyio" },
    { name = "certifi" },
    { name = "httpcore" },
    { name = "idna" },
]
wheels = [
    { url = "https://files.pythonhosted.org/…/httpx-0.29.0-py3-none-any.whl", hash = "sha256:6734dcf7…", … },
]
```

락파일을 Git 에 커밋해 두면, 동료의 노트북과 CI 와 고객 서버가 `uv sync --locked` 로 **바이트 단위까지 같은 패키지**를 설치합니다. 해시가 맞지 않는 파일은 설치를 거부하므로 공급망 공격(바꿔치기된 패키지)도 막아 줍니다.

```mermaid
flowchart LR
    PP["pyproject.toml<br/>범위: pydantic>=2.10,<3"] -->|uv lock| L["uv.lock<br/>정확히: pydantic 2.14.4<br/>pydantic-core 2.50.5 …<br/>+ 해시"]
    L -->|uv sync --locked| V1[".venv (내 노트북)"]
    L -->|uv sync --locked| V2[".venv (CI)"]
    L -->|uv sync --locked| V3[".venv (고객 서버)"]
```

pip 만 쓰는 환경에 넘겨야 하면 `uv export --format requirements.txt -o requirements.txt` 로 같은 고정 목록을 requirements 형식으로 내보낼 수 있습니다.

▶ 오른쪽 IDE의 `examples/03_dependencies.py` 를 실행해 보세요. 2번 구역에서 각 버전 지정자가 어떤 버전을 통과시키는지, 3번 구역에서 pyproject 에 적지 않은 간접 의존성들이 실제로 설치되어 있는 것을 확인하세요. uv 와 패키징을 더 깊게 보려면 [uv와 패키징](/courses/python/08-tooling-projects/01-uv-packaging) 을 참고하세요.

## 실무에서는

**고객 환경의 파이썬 버전부터 확인합니다.** 킥오프 때 IT 담당자에게 "서버 OS 와 파이썬 버전, 인터넷(PyPI) 접근 가능 여부"를 묻습니다. 고객 서버가 3.12 라면 내 노트북이 3.14 여도 `requires-python = ">=3.12"` 로 두고, 3.13 이후에만 있는 기능은 쓰지 않습니다. uv 는 `uv python install 3.12` 로 같은 버전을 내 컴퓨터에도 쉽게 깔아 줍니다.

**락파일은 커밋하고, 업데이트는 의도적으로 합니다.** 매번 최신 버전이 깔리게 두면 어느 날 갑자기 고객 서버에서만 깨집니다. 의존성 업데이트는 `uv lock --upgrade-package pydantic` 처럼 따로, 테스트를 돌린 뒤 별도 PR 로 올립니다. 2모듈의 "작은 PR" 원칙 그대로입니다.

**인터넷이 막힌 고객 서버(에어갭)를 대비합니다.** 금융·공공·제조 고객은 서버에서 PyPI 에 접속할 수 없는 경우가 많습니다. 이럴 때는 인터넷이 되는 곳에서 필요한 wheel 파일을 모두 받아 함께 전달하거나, 고객의 내부 패키지 미러를 쓰거나, Docker 이미지로 통째로 전달합니다. 처음부터 "설치에 인터넷이 필요한가"를 묻는 것이 일정을 지키는 길입니다. 이 주제는 [고객 환경에 배포하기](/courses/fde/08-deploy-operate/05-customer-environments) 에서 다룹니다.

**실행 의존성과 개발 의존성을 나눕니다.** pytest 나 mypy 가 운영 서버에 깔릴 이유는 없습니다. 운영에 설치되는 패키지가 적을수록 보안 심사에서 설명할 것도, 취약점이 나올 곳도 줄어듭니다.

**단발성 스크립트에는 인라인 메타데이터를 씁니다.** 프로젝트를 만들 정도가 아닌 일회성 데이터 정리 스크립트라면, 파일 맨 위에 의존성을 적는 PEP 723 형식(`# /// script` 블록)과 `uv run script.py` 조합이 편합니다. 스크립트 파일 하나만 넘겨도 받는 사람이 같은 의존성으로 실행할 수 있습니다.

## 실습 과제

이번 과제는 여러 파일로 이루어진 패키지입니다. 왼쪽 파일 목록의 `exercise/` 아래 파일들을 고칩니다. 채점(`check.py`)은 패키지를 **다른 폴더에서** import 해 보며 검사하므로, 우연히 동작하는 import 는 통과하지 못합니다.

1. `exercise/pyproject.toml` — 이름·버전·파이썬 요구, 의존성 범위, pytest 는 dev 그룹으로, `hanbit-report` 명령어
2. `exercise/src/hanbit_tools/__init__.py` — `summarize`, `parse_amount` 를 공개하고 `__version__` 을 pyproject 와 맞추기
3. `exercise/src/hanbit_tools/report.py` — 형제 모듈 import 고치기
4. `exercise/src/hanbit_tools/cli.py` — import 만으로 main 이 실행되지 않게
5. `exercise/src/hanbit_tools/__main__.py` — `python -m hanbit_tools data/orders.csv` 가 `총 6건 · 금액 2,483,000원 · 예외 2건` 을 출력하게

채점 메시지가 TODO 번호와 함께 무엇이 틀렸는지 알려 줍니다. TODO 1 부터 순서대로 검사합니다.

## 정리

- 모듈은 `.py` 파일, 패키지는 `__init__.py` 가 있는 폴더입니다. 패키지 안의 형제 모듈은 `from .money import ...` 로 가져옵니다.
- import 는 처음 한 번만 파일을 실행하고 `sys.modules` 에 캐시합니다. 실행할 코드는 함수에 넣고 `if __name__ == "__main__":` 안에서 부릅니다. `python -m 패키지` 는 `__main__.py` 를 실행합니다.
- import 는 `sys.path` 를 앞에서부터 찾습니다. 표준 라이브러리와 같은 이름의 파일을 만들지 말고, 문제가 생기면 `sys.executable`, `sys.path`, `모듈.__file__` 을 찍어 봅니다.
- 가상환경은 프로젝트별 패키지 설치 공간입니다. 시스템 파이썬에는 설치하지 않습니다.
- `pyproject.toml` 은 범위(무엇이 괜찮은가)를, `uv.lock` 은 간접 의존성까지 정확한 버전과 해시(무엇을 설치했는가)를 기록합니다. `uv add`, `uv run`, `uv sync --locked`.
- 고객 환경의 파이썬 버전과 인터넷 접근 여부를 먼저 확인하고, 실행·개발 의존성을 나눕니다.

## 다음 강의 예고

코드를 패키지로 잘 나눴으니, 이제 "제대로 동작한다"는 것을 증명할 차례입니다. 고객 서버에서 새벽 3시에 오류가 났을 때 무엇이 남아 있어야 원인을 찾을 수 있을까요? 다음 강의 [테스트·디버깅·로깅](/courses/fde/03-python-fast-track/06-testing-debugging) 에서는 pytest 로 테스트를 쓰고, 트레이스백을 아래에서 위로 읽고, print 대신 logging 으로 운영 기록을 남기고, 누가 읽어도 재현할 수 있는 버그 리포트를 쓰는 법을 배웁니다.
