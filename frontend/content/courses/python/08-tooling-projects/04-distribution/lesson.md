---
title: "배포: wheel·sdist·PyPI·도커·재현 가능한 빌드"
summary: "sdist와 wheel의 차이, wheel 내부의 METADATA·WHEEL·RECORD 구조, PEP 440 버전과 파일 이름 규칙, 빌드 후 PyPI에 게시하는 절차, 도커 다단계 이미지에서 의존성을 재현하는 방법, 같은 입력으로 같은 산출물을 만드는 재현 가능한 빌드를 배웁니다."
duration: 60
level: 중급
tags: [python, distribution, wheel, sdist, pypi, docker, reproducible-build, packaging]
requiresKey: false
objectives:
  - sdist와 wheel의 역할 차이와 wheel 태그를 설명할 수 있다
  - wheel의 METADATA·WHEEL·RECORD 구조를 읽고 검증할 수 있다
  - PEP 440 버전과 정규화된 wheel 파일 이름을 만들 수 있다
  - 빌드·검사·게시·설치 확인으로 이어지는 배포 절차를 구성할 수 있다
  - 도커 이미지와 빌드 산출물을 재현 가능하게 만드는 방법을 설명할 수 있다
---

## 왜 필요한가요?

코드가 노트북에서만 돌아가면 제품이 아닙니다. 다른 사람의 환경에서 설치되고, 같은 버전이 언제든 다시 설치되고, 문제가 생겼을 때 어떤 코드가 배포되었는지 추적할 수 있어야 합니다. 배포는 "파일을 복사하는 일"이 아니라 **산출물의 내용과 출처를 보장하는 일**입니다.

파이썬 배포의 기본 단위는 **sdist(소스 배포판)**와 **wheel(바이너리 배포판)**입니다. wheel은 미리 빌드된 설치 단위이고, sdist는 소스와 빌드 설정을 담습니다. PyPI에 올리는 것만으로 끝나지 않습니다. 도커 이미지, 사내 패키지 인덱스, 오프라인 설치 파일 등 배포 경로마다 재현성과 검증 방법이 다릅니다.

이 강의는 wheel의 내부를 직접 만들어 보며 이해합니다. 파일 이름 규칙, 메타데이터, RECORD 해시를 알면 "설치가 안 되는 wheel", "entry point가 없는 wheel", "빌드할 때마다 해시가 달라지는 wheel"의 원인을 찾을 수 있습니다.

## 핵심 개념 1: sdist와 wheel

| 구분 | sdist | wheel |
|---|---|---|
| 확장자 | `.tar.gz` | `.whl` (zip) |
| 내용 | 소스, 빌드 설정, 테스트 등 | 설치할 파일과 메타데이터 |
| 설치 시 | 빌드 단계 필요 | 압축 해제 후 복사 |
| 플랫폼 | 대개 독립 | 파이썬·ABI·플랫폼 태그 |
| 용도 | 소스 보관, 소스에서 빌드 | 빠른 설치, 배포 |

wheel은 설치 시 빌드를 하지 않으므로 빠르고 예측 가능합니다. 대신 빌드 환경에서 만들어진 결과가 사용자 환경과 호환되어야 합니다. 순수 파이썬 wheel은 `py3-none-any` 태그로 어디서나 설치됩니다. C 확장이 있으면 `cp314-cp314-manylinux_2_17_x86_64`처럼 파이썬 버전·ABI·플랫폼을 명시합니다.

```bash
uv build
# dist/order_tools-0.3.1-py3-none-any.whl
# dist/order_tools-0.3.1.tar.gz
```

sdist는 소스 저장소의 모든 파일을 담지 않습니다. `MANIFEST.in` 또는 백엔드 설정으로 포함 파일을 정합니다. 테스트·문서·예제를 포함할지, 라이선스와 README는 반드시 포함할지 결정해야 합니다. wheel에는 런타임에 필요한 패키지 파일만 들어갑니다.

> [!NOTE]
> "wheel을 만들었는데 `tests`가 들어 있다"거나 "LICENSE가 빠졌다"는 문제는 빌드 설정에서 파일 선택이 잘못된 것입니다. `unzip -l dist/*.whl`로 내용을 확인하는 습관이 필요합니다.

## 핵심 개념 2: wheel의 내부 구조

wheel은 zip 파일입니다. 최소 구조는 다음과 같습니다.

```text
order_tools-0.3.1-py3-none-any.whl
├── order_tools/
│   ├── __init__.py
│   └── cli.py
└── order_tools-0.3.1.dist-info/
    ├── METADATA
    ├── WHEEL
    ├── RECORD
    └── entry_points.txt
```

| 파일 | 역할 |
|---|---|
| `METADATA` | 이름, 버전, 요약, requires-python, Requires-Dist |
| `WHEEL` | wheel 버전, generator, 루트 태그 |
| `RECORD` | 포함 파일의 경로·해시·크기, 자기 자신은 해시 생략 |
| `entry_points.txt` | 콘솔 스크립트·플러그인 엔트리 |
| `LICENSE` | 라이선스 전문(관례상 dist-info에 포함) |

`METADATA`는 이메일 헤더 형식입니다.

```text
Metadata-Version: 2.4
Name: order-tools
Version: 0.3.1
Summary: 주문 데이터 검증과 집계 도구
Requires-Python: >=3.12
Requires-Dist: pydantic>=2.8,<3
Requires-Dist: polars>=1.0,<3
```

`RECORD`는 CSV입니다.

```text
order_tools/__init__.py,sha256=...,123
order_tools/cli.py,sha256=...,456
order_tools-0.3.1.dist-info/METADATA,sha256=...,789
order_tools-0.3.1.dist-info/RECORD,,
```

설치 도구는 RECORD를 보고 파일 무결성을 확인하고 제거 목록을 만듭니다. RECORD가 없거나 해시가 맞지 않으면 설치가 거부될 수 있습니다. 직접 wheel을 만들 때는 모든 파일을 RECORD에 넣어야 합니다.

`entry_points.txt`는 `[project.scripts]`에서 생성됩니다.

```text
[console_scripts]
order-tools = order_tools.cli:main
```

entry point가 없으면 `order-tools` 명령이 만들어지지 않습니다. wheel을 설치한 뒤 `command not found`가 나오면 이 파일과 `[project.scripts]`를 확인합니다.

```mermaid
flowchart LR
    A["소스 트리"] --> B["빌드 백엔드"]
    B --> C["wheel<br/>패키지+dist-info"]
    B --> D["sdist<br/>소스+빌드 설정"]
    C --> E["twine check"]
    D --> E
    E --> F["PyPI / 사내 인덱스"]
    F --> G["설치·실행 확인"]
```

## 핵심 개념 3: 버전과 파일 이름

버전은 PEP 440을 따릅니다.

| 표기 | 의미 |
|---|---|
| `1.2.3` | 정식 릴리스 |
| `1.2.3a1` | 알파 |
| `1.2.3b2` | 베타 |
| `1.2.3rc1` | 릴리스 후보 |
| `1.2.3.post1` | 사후 릴리스 |
| `1.2.3.dev1` | 개발 버전 |
| `1.2.3+local.1` | 로컬 버전(공개 인덱스에 올리지 않음) |

wheel 파일 이름은 다음 형식을 따릅니다.

```text
{distribution}-{version}(-{build tag})?-{python tag}-{abi tag}-{platform tag}.whl
```

배포 이름은 정규화되어 하이픈이 밑줄로 바뀝니다. `Order-Tools`는 `order_tools`가 됩니다. 버전도 정규화됩니다. 파일 이름을 직접 만들 때는 `packaging.utils.canonicalize_name`과 `packaging.version.Version`을 사용합니다.

```python
from packaging.utils import canonicalize_name
from packaging.version import Version

name = canonicalize_name("Order.Tools")   # order-tools
filename_name = name.replace("-", "_")    # order_tools
version = str(Version("0.3.1"))           # 0.3.1
```

버전을 올리는 규칙은 팀마다 다르지만, **이미 게시한 버전은 덮어쓸 수 없다**는 점이 중요합니다. PyPI는 같은 이름·버전의 재업로드를 거부합니다. 실수로 잘못된 버전을 올렸다면 새 버전을 올리거나 yank(사용 중단 표시)합니다. yank는 삭제가 아니므로 기존 락파일은 계속 설치할 수 있습니다.

> [!WARNING]
> `0.1.0`을 여러 번 덮어쓰는 습관은 재현성을 깨뜨립니다. 개발 중에는 TestPyPI나 사내 인덱스를 쓰고, 공개 인덱스에는 확정된 버전만 올립니다.

## 핵심 개념 4: 빌드와 게시

배포 절차는 다음과 같습니다.

1. 테스트·린트·타입 검사를 통과시킵니다.
2. 버전을 확정하고 changelog를 갱신합니다.
3. `uv build`로 wheel과 sdist를 만듭니다.
4. `twine check dist/*`로 메타데이터와 README 렌더링을 검사합니다.
5. 깨끗한 가상환경에서 wheel을 설치해 smoke test를 합니다.
6. TestPyPI에 먼저 올려 설치를 확인합니다.
7. PyPI에 게시합니다.
8. 태그와 릴리스 노트를 남깁니다.

```bash
uv build
uvx twine check dist/*
uvx twine upload --repository testpypi dist/*
uvx twine upload dist/*
```

`uv publish`를 쓰는 팀도 있습니다. 도구가 달라도 **토큰을 저장소에 커밋하지 않는다**는 원칙은 같습니다. CI에서는 시크릿 변수나 신뢰된 게시(trusted publishing)를 사용합니다. 장기 토큰은 권한을 최소화하고 주기적으로 교체합니다.

게시 전에 wheel 내용을 확인합니다.

```bash
unzip -l dist/order_tools-0.3.1-py3-none-any.whl
python -m zipfile -l dist/order_tools-0.3.1-py3-none-any.whl
```

설치 확인은 **새 환경**에서 합니다. 현재 개발 환경에는 이미 패키지가 설치되어 있어 문제를 숨깁니다.

```bash
uv venv /tmp/smoke
uv pip install --python /tmp/smoke/bin/python dist/order_tools-0.3.1-py3-none-any.whl
/tmp/smoke/bin/order-tools --help
```

`--no-deps`로 설치하면 의존성 누락을 따로 확인할 수 있습니다. 다만 실제 사용 환경과 같은 의존성 조합도 함께 테스트해야 합니다.

```mermaid
flowchart TB
    A["테스트·린트 통과"] --> B["버전 확정"]
    B --> C["uv build"]
    C --> D["twine check"]
    D --> E["새 환경 설치"]
    E --> F{"smoke test 통과?"}
    F -->|"예"| G["TestPyPI"]
    G --> H["PyPI 게시"]
    F -->|"아니오"| I["산출물 수정·재빌드"]
```

## 핵심 개념 5: 도커 이미지

도커 이미지는 애플리케이션 배포에서 가장 흔한 형태입니다. 파이썬 이미지에서 중요한 것은 **빌드 의존성과 런타임 의존성을 분리**하고, **락파일을 그대로 사용**하는 것입니다.

```dockerfile
# syntax=docker/dockerfile:1
FROM python:3.14-slim AS builder
COPY --from=ghcr.io/astral-sh/uv:0.13 /uv /uvx /bin/
WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY . .
RUN uv sync --frozen --no-dev

FROM python:3.14-slim
RUN useradd --create-home app
WORKDIR /app
COPY --from=builder /app/.venv /app/.venv
COPY --from=builder /app/src /app/src
ENV PATH="/app/.venv/bin:$PATH" PYTHONDONTWRITEBYTECODE=1
USER app
CMD ["order-tools", "report"]
```

- `--no-dev`로 개발 의존성을 이미지에서 제외합니다.
- `--frozen`으로 락파일을 변경하지 않습니다.
- `pyproject.toml`과 `uv.lock`을 먼저 복사해 의존성 레이어를 캐시합니다.
- `--no-install-project`로 프로젝트 자체는 소스 복사 후 설치해 캐시 무효화를 줄입니다.
- 비루트 사용자로 실행합니다.
- `.dockerignore`에 `.venv`, `dist`, 테스트 캐시를 넣습니다.

이미지 태그는 `python:3.14-slim`처럼 움직이는 태그보다 digest를 고정하는 편이 재현성에 좋습니다. 보안 패치를 받으려면 주기적으로 digest를 갱신하는 절차를 둡니다.

> [!CAUTION]
> 도커 빌드 안에서 `pip install -r requirements.txt`를 실행하면 락파일과 다른 버전이 설치될 수 있습니다. 이미지 빌드도 `uv sync --frozen`처럼 고정된 입력을 사용합니다.

## 핵심 개념 6: 재현 가능한 빌드

재현 가능한 빌드는 **같은 입력으로 같은 바이트의 산출물**을 만드는 것입니다. wheel은 zip이므로 파일 순서와 타임스탬프에 따라 해시가 달라집니다. 빌드 환경의 파이썬 버전, 빌드 백엔드 버전, 파일 권한도 영향을 줍니다.

재현성을 높이는 방법은 다음과 같습니다.

- 파일을 이름순으로 정렬해 zip에 넣습니다.
- 고정된 타임스탬프를 사용합니다(`SOURCE_DATE_EPOCH`).
- 빌드 백엔드와 파이썬 버전을 고정합니다.
- 생성 파일의 순서를 결정적으로 만듭니다.
- 빌드 후 SHA-256을 기록하고 이전 산출물과 비교합니다.

```python
import hashlib
import zipfile
from pathlib import Path

def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()

def build_zip(target: Path, files: dict[str, str]) -> None:
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as zf:
        for name in sorted(files):
            info = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            zf.writestr(info, files[name])
```

두 번 빌드해 해시를 비교하면 결정성을 확인할 수 있습니다. 해시가 다르면 `zipinfo`로 타임스탬프·순서·권한을 비교합니다. 배포 파이프라인에서는 빌드 산출물의 해시를 릴리스 노트나 아티팩트 저장소에 기록합니다.

```mermaid
flowchart LR
    A["고정된 소스"] --> B["고정된 빌드 환경"]
    B --> C["정렬·고정 타임스탬프"]
    C --> D["wheel"]
    D --> E["SHA-256 기록"]
    D --> F["두 번째 빌드"]
    F --> G{"해시 동일?"}
    G -->|"예"| H["재현 가능"]
    G -->|"아니오"| I["원인 비교"]
```

완전한 재현성은 C 컴파일러·시스템 라이브러리·경로에 따라 어려울 수 있습니다. 목표는 "가능한 한 결정적으로, 차이가 나면 설명 가능하게"입니다.

## 실무에서는

**한 번 빌드하고 여러 번 배포합니다.** CI에서 만든 wheel을 검사한 뒤 그대로 PyPI·도커·사내 인덱스에 배포합니다. 배포 단계마다 다시 빌드하면 서로 다른 산출물이 생깁니다.

**산출물을 검사합니다.** wheel 내용, METADATA의 의존성, entry point, LICENSE 포함 여부를 자동 검사합니다. `twine check`는 메타데이터와 README를, `unzip -l`은 파일 구성을 확인합니다.

**버전과 태그를 연결합니다.** Git 태그 `v0.3.1`과 패키지 버전 `0.3.1`이 일치하는지 CI에서 검사합니다. 태그가 없으면 릴리스 노트와 산출물을 추적하기 어렵습니다.

**의존성 범위를 지킵니다.** 라이브러리는 넓은 범위를, 애플리케이션은 락파일을 씁니다. wheel의 `Requires-Dist`가 실제 런타임 의존성과 맞는지 확인합니다.

**이미지를 작게 유지합니다.** 테스트·개발 도구·캐시를 런타임 이미지에 넣지 않습니다. 단, 디버깅에 필요한 최소 도구는 팀 규칙에 따라 남깁니다.

**롤백을 준비합니다.** 이전 버전의 wheel과 이미지 digest를 보관합니다. PyPI 버전은 삭제 대신 yank하고, 도커는 이전 digest로 되돌립니다.

흔한 실수는 다음과 같습니다.

- wheel에 테스트·비밀 파일을 포함합니다.
- entry point를 선언했지만 모듈 경로가 틀립니다.
- 개발 환경에서만 설치해 의존성 누락을 놓칩니다.
- 같은 버전을 덮어쓰려 합니다.
- 도커에서 락파일을 무시하고 최신 버전을 설치합니다.
- 빌드마다 해시가 달라지는 것을 방치합니다.

## 정리

- sdist는 소스와 빌드 설정을, wheel은 설치할 파일과 메타데이터를 담습니다.
- wheel의 METADATA·WHEEL·RECORD·entry_points를 읽으면 설치 문제의 원인을 찾을 수 있습니다.
- PEP 440 버전과 정규화된 파일 이름을 지키고, 게시한 버전은 덮어쓰지 않습니다.
- 빌드 → 검사 → 새 환경 설치 → TestPyPI → PyPI 순서로 배포하고, 토큰은 저장소 밖에 둡니다.
- 도커와 빌드 파이프라인에서 락파일·타임스탬프·파일 순서를 고정해 재현성을 높입니다.

▶ 오른쪽 IDE의 `examples/01_wheel.py`를 실행해 보세요. wheel을 직접 만들고 내용을 확인합니다. `examples/02_metadata.py`는 메타데이터 파싱을, `examples/03_reproducible.py`는 두 번 빌드한 해시 비교를 보여 줍니다.

## 다음 강의 예고

다음 모듈 [핵심 라이브러리: 데이터](/courses/python/09-data-libraries/01-numpy)에서는 NumPy의 ndarray와 브로드캐스팅부터 시작해 pandas·Polars·DuckDB·Pydantic을 익히고, 마지막에 작은 데이터 파이프라인 프로젝트로 묶습니다.

## 더 읽을거리

- [Python Packaging — Binary distribution format](https://packaging.python.org/en/latest/specifications/binary-distribution-format/)
- [PEP 427 — The wheel binary package format](https://peps.python.org/pep-0427/)
- [PEP 440 — Version identification](https://peps.python.org/pep-0440/)
- [PyPI — Trusted publishing](https://docs.pypi.org/trusted-publishers/)
- [reproducible-builds.org](https://reproducible-builds.org/)
