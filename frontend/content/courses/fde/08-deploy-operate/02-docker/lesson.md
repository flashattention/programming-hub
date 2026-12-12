---
title: "Docker와 컨테이너: 이미지·레이어·배포 단위"
summary: "컨테이너가 가상 머신과 어떻게 다른지, 이미지와 레이어가 어떻게 만들어지고 캐시되는지 이해합니다. 좋은 Dockerfile 작성법, 실행 설정(포트·볼륨·환경 변수), compose, 그리고 고객망에 이미지를 안전하게 전달하는 방법까지 다룹니다."
duration: 60
level: 초급
tags: [docker, container, dockerfile, compose, registry, oci]
requiresKey: false
objectives:
  - 컨테이너와 가상 머신의 차이를 커널·격리·자원 관점에서 설명할 수 있다
  - 이미지 레이어와 빌드 캐시를 이해하고 Dockerfile 순서를 최적화할 수 있다
  - 멀티스테이지·비루트·비밀 분리를 적용한 Dockerfile 을 읽고 검토할 수 있다
  - 포트·볼륨·환경 변수·헬스체크를 목적에 맞게 설정할 수 있다
  - 태그와 다이제스트, save/load, 스캔·서명으로 이미지를 안전하게 전달하는 절차를 설명할 수 있다
---

## 왜 필요한가요?

한빛물류 프로젝트가 막바지에 이르렀습니다. 개발자 노트북에서는 모든 테스트가 통과합니다. 그런데 고객사 테스트 서버에 코드를 복사했더니 이런 오류가 납니다.

```text
ModuleNotFoundError: No module named 'pandas'
```

라이브러리를 설치했더니 이번에는 파이썬 버전이 맞지 않고, 겨우 실행했더니 한글 엑셀 파일의 날짜가 하루씩 밀립니다. 서버의 시간대가 UTC라서 생긴 문제입니다.

"내 컴퓨터에서는 되는데"는 농담이 아니라 **재현성 문제**입니다. 애플리케이션이 필요로 하는 운영체제 패키지, 파이썬 버전, 라이브러리, 로케일, 시간대, 환경 변수를 매번 손으로 맞추면 고객사마다 다른 장애가 생깁니다.

**컨테이너**는 이 환경을 하나의 **이미지**로 고정합니다. 이미지는 "이 애플리케이션을 실행하는 데 필요한 파일 시스템과 설정"을 담은 불변 묶음이고, 컨테이너는 그 이미지를 실행한 프로세스입니다. Docker는 이미지를 만들고 실행하고 옮기는 도구입니다.

> [!NOTE]
> 이 강의는 이론과 퀴즈로 구성됩니다. 실습 환경에는 Docker 데몬이 없으므로 명령과 Dockerfile은 **읽고 이해하는 코드**로 제시합니다. 실제 실행은 여러분의 노트북이나 고객 환경에서 해 보기를 권합니다.

## 핵심 개념 1: 컨테이너는 작은 가상 머신이 아니다

많이 하는 오해가 "컨테이너 = 가벼운 VM"입니다. 정확히는 **호스트 커널을 공유하는 격리된 프로세스**입니다.

리눅스 커널의 두 기능이 컨테이너를 만듭니다.

- **네임스페이스(namespace)**: 프로세스가 보는 세계를 분리합니다. PID, 네트워크, 마운트, 호스트명(UTS), IPC, 사용자, 시간 등이 있습니다. 컨테이너 안에서 PID 1로 보이는 프로세스도 호스트에서는 다른 PID를 가집니다.
- **cgroup(control group)**: CPU, 메모리, I/O 사용량을 제한하고 측정합니다. `--memory 512m` 같은 옵션이 여기에 해당합니다.

| 항목 | 가상 머신 | 컨테이너 |
|---|---|---|
| 커널 | 게스트 커널을 따로 부팅 | 호스트 커널 공유 |
| 부팅 시간 | 수십 초~분 | 밀리초~초 |
| 크기 | GB 단위 | MB~수백 MB |
| 격리 강도 | 하드웨어 가상화로 강함 | 커널 기능 기반, 설정에 의존 |
| 운영체제 | 게스트 OS 전체 관리 | 이미지의 사용자 공간만 관리 |

커널을 공유한다는 점은 장점이자 제약입니다. 리눅스 컨테이너는 리눅스 커널 위에서 돌아갑니다. 윈도우 컨테이너는 윈도우 커널이 필요하고, 맥에서 리눅스 컨테이너를 돌릴 때는 내부적으로 리눅스 VM을 사용합니다. 또한 컨테이너 안에서 커널 모듈을 로드하거나 시스템 시계를 바꾸는 작업은 할 수 없습니다.

컨테이너에는 기본적으로 **init 프로세스가 없습니다.** 애플리케이션이 PID 1이 되므로, 좀비 프로세스 정리와 시그널 전달을 직접 처리해야 합니다. 셸 스크립트를 `ENTRYPOINT` 로 두면 `SIGTERM` 이 애플리케이션에 전달되지 않아 종료가 10초씩 걸리는 일이 흔합니다. 이때는 `exec` 로 프로세스를 교체하거나 `tini` 같은 작은 init을 씁니다.

```dockerfile
# 나쁜 예: sh 가 PID 1 이 되어 SIGTERM 을 앱에 전달하지 못할 수 있음
ENTRYPOINT ["sh", "-c", "python -m app"]

# 좋은 예: exec form 으로 앱이 직접 PID 1 이 됨
ENTRYPOINT ["python", "-m", "app"]
```

## 핵심 개념 2: 이미지와 레이어

이미지는 **읽기 전용 레이어의 묶음**입니다. Dockerfile의 명령 하나가 보통 레이어 하나를 만듭니다. 레이어는 이전 레이어 위에 달라진 파일만 담는 tar 형태이고, 여러 이미지가 같은 레이어를 공유할 수 있습니다.

```mermaid
flowchart BT
    A["base: python:3.14-slim"] --> B["의존성 설치 레이어<br/>pip install"]
    B --> C["소스 코드 복사 레이어<br/>COPY app/"]
    C --> D["설정·메타데이터<br/>ENV, USER, CMD"]
    D --> E["컨테이너 실행 시<br/>쓰기 가능한 임시 레이어"]
```

- **레이어는 불변**입니다. 한 번 만들어진 레이어의 파일을 바꾸면 새 레이어가 추가됩니다. 같은 파일을 여러 번 수정하면 이전 내용도 이미지에 남습니다.
- **빌드 캐시**는 이전 레이어가 같으면 재사용합니다. 그래서 자주 바뀌는 소스 코드는 **뒤에**, 잘 안 바뀌는 의존성 설치는 **앞에** 둡니다.
- **태그(tag)** 는 사람이 붙이는 이름이고, **다이제스트(digest)** 는 이미지 내용의 해시입니다. `myapp:1.4.2` 태그가 나중에 다른 이미지를 가리킬 수 있으므로, 운영 배포는 다이제스트로 고정하는 편이 안전합니다.

```bash
docker build -t registry.example.com/hanbit/app:1.4.2 .
docker image inspect registry.example.com/hanbit/app:1.4.2 --format '{{index .RepoDigests 0}}'
# 예: registry.example.com/hanbit/app@sha256:...
```

> [!WARNING]
> `latest` 태그는 "최신"이 아니라 "마지막으로 push한 것"입니다. 어제 배포한 `latest`와 오늘의 `latest`가 다를 수 있어 롤백과 재현이 어려워집니다. 버전 태그와 다이제스트를 함께 씁니다.

### 빌드 컨텍스트와 .dockerignore

`docker build` 는 Dockerfile이 있는 디렉터리 전체를 **빌드 컨텍스트(build context)** 로 데몬에 보냅니다. `.git`, 가상환경, 데이터 파일, 비밀 파일이 포함되면 빌드가 느려지고 이미지에 새어 나갈 수 있습니다.

```text
# .dockerignore
.git
.venv
__pycache__
*.pyc
data/
.env
*.pem
tests/
```

`.dockerignore` 는 이미지 크기와 보안 모두에 영향을 줍니다. 특히 `.env`, SSH 키, 클라우드 자격 증명이 컨텍스트에 들어가지 않게 합니다.

## 핵심 개념 3: 좋은 Dockerfile

다음은 한빛물류의 주문 API를 위한 Dockerfile 예시입니다.

```dockerfile
# 1. 빌드 단계: 의존성과 빌드 도구를 여기에만 둡니다.
FROM python:3.14-slim AS builder

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /build
COPY requirements.lock .
RUN python -m venv /opt/venv \
    && /opt/venv/bin/pip install --require-hashes -r requirements.lock

# 2. 실행 단계: 런타임에 필요한 것만 복사합니다.
FROM python:3.14-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    TZ=Asia/Seoul \
    LANG=C.UTF-8

RUN groupadd --system app && useradd --system --gid app --home /app app
WORKDIR /app
COPY --from=builder /opt/venv /opt/venv
COPY --chown=app:app app/ ./app/

ENV PATH="/opt/venv/bin:$PATH"
USER app
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2)"

ENTRYPOINT ["python", "-m", "app"]
```

여기서 중요한 선택을 짚어 봅니다.

- **멀티스테이지 빌드**: 컴파일러·빌드 도구를 실행 이미지에서 제거해 크기와 공격 면을 줄입니다.
- **버전 고정**: `requirements.lock` 과 `--require-hashes` 로 의존성을 고정합니다. 베이스 이미지도 가능하면 다이제스트로 고정합니다.
- **비루트 사용자**: `USER app` 로 실행합니다. 컨테이너가 루트로 돌면 컨테이너 탈출 취약점이 있을 때 호스트에 미치는 영향이 커집니다.
- **환경 변수**: `PYTHONUNBUFFERED=1` 은 로그가 즉시 나오게 합니다. `TZ` 와 `LANG` 은 날짜·한글 처리 문제를 줄입니다. 단, 시간대 데이터가 이미지에 없으면 `tzdata` 패키지가 필요할 수 있습니다.
- **헬스체크**: 프로세스가 살아 있는 것과 요청을 처리할 수 있는 것은 다릅니다.
- **exec form**: 시그널이 애플리케이션에 직접 전달됩니다.

### 비밀은 레이어에 넣지 않는다

`ARG` 나 `ENV` 로 비밀을 넣으면 이미지 메타데이터와 레이어에 남습니다. `COPY .env` 도 마찬가지입니다. BuildKit의 secret 마운트를 사용하면 빌드 중에만 비밀을 쓸 수 있고 이미지에는 남지 않습니다.

```dockerfile
# BuildKit 사용 시
RUN --mount=type=secret,id=pypi_token \
    PIP_INDEX_URL="https://__token__:$(cat /run/secrets/pypi_token)@pypi.example/simple" \
    pip install -r requirements.lock
```

```bash
docker build --secret id=pypi_token,src="$HOME/.config/pypi-token" -t app:1.0 .
```

런타임 비밀은 이미지가 아니라 환경 변수 주입, 비밀 관리자, 오케스트레이터의 Secret 객체로 전달합니다.

## 핵심 개념 4: 실행 설정 — 포트, 볼륨, 환경 변수

이미지를 만들었다고 끝이 아닙니다. 실행할 때의 설정이 운영 동작을 결정합니다.

| 옵션 | 용도 | 주의 |
|---|---|---|
| `-p 8000:8000` | 호스트 포트 → 컨테이너 포트 | 호스트에서 `127.0.0.1:8000` 만 열려면 `-p 127.0.0.1:8000:8000` |
| `-v appdata:/data` | 이름 있는 볼륨 | 컨테이너를 지워도 데이터 유지 |
| `-v "$PWD/config:/config:ro"` | 호스트 디렉터리 마운트 | 권한(UID/GID)과 경로 차이 주의 |
| `--env-file .env` | 환경 변수 묶음 | 비밀은 파일 권한·비밀 관리자로 보호 |
| `--restart unless-stopped` | 재시작 정책 | 크래시 루프를 숨기지 않도록 로그 확인 |
| `--memory 512m --cpus 1.0` | 자원 제한 | OOM 종료 코드 137 |
| `--read-only` | 루트 파일 시스템 읽기 전용 | 쓰기 필요한 경로는 tmpfs/볼륨으로 |
| `--user 10001:10001` | 비루트 실행 | 이미지의 USER 와 일치시킴 |
| `--health-cmd` | 헬스체크 재정의 | 오케스트레이터가 상태를 판단 |

`-p 127.0.0.1:8000:8000` 은 **호스트의 루프백에만** 포트를 엽니다. 반대로 `-p 8000:8000` 은 모든 인터페이스에 열려 외부에서 접근할 수 있습니다. 컨테이너 안에서 `127.0.0.1` 은 컨테이너 자신을 가리키므로, 호스트에서 접근하려면 포트 게시가 필요합니다.

### compose로 여러 컨테이너 묶기

로컬 개발이나 소규모 배포에서는 Docker Compose로 API·DB·캐시를 함께 정의합니다.

```yaml
services:
  api:
    image: registry.example.com/hanbit/app:1.4.2
    ports:
      - "127.0.0.1:8000:8000"
    environment:
      DATABASE_URL: postgresql://app:${DB_PASSWORD}@db:5432/orders
      TZ: Asia/Seoul
    depends_on:
      db:
        condition: service_healthy
    healthcheck:
      test: ["CMD", "python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')"]
      interval: 30s
      timeout: 3s
      retries: 3
    restart: unless-stopped

  db:
    image: postgres:17
    environment:
      POSTGRES_DB: orders
      POSTGRES_USER: app
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    volumes:
      - pgdata:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U app -d orders"]
      interval: 5s
      timeout: 3s
      retries: 10

volumes:
  pgdata:
```

- `depends_on` 의 기본 동작은 "컨테이너 시작"만 기다립니다. **준비 완료**를 기다리려면 `condition: service_healthy` 와 헬스체크가 필요합니다.
- 같은 compose 네트워크 안에서는 서비스 이름(`db`)이 호스트명으로 해석됩니다.
- `${DB_PASSWORD}` 는 셸 환경 변수나 `.env` 에서 옵니다. `.env` 는 git에 올리지 않습니다.

## 핵심 개념 5: 이미지 전달과 공급망

이미지는 보통 **레지스트리(registry)** 를 통해 전달합니다.

```bash
docker login registry.example.com
docker build -t registry.example.com/hanbit/app:1.4.2 .
docker push registry.example.com/hanbit/app:1.4.2
docker pull registry.example.com/hanbit/app:1.4.2
```

고객망이 인터넷과 단절되어 있으면(에어갭) `docker save` 로 이미지를 파일로 만들어 반입합니다.

```bash
docker save registry.example.com/hanbit/app:1.4.2 -o hanbit-app-1.4.2.tar
sha256sum hanbit-app-1.4.2.tar > hanbit-app-1.4.2.tar.sha256
# 고객망에서
sha256sum -c hanbit-app-1.4.2.tar.sha256
docker load -i hanbit-app-1.4.2.tar
```

전달할 때는 다음을 함께 챙깁니다.

- **아키텍처**: 고객 서버가 `linux/amd64` 인지 `linux/arm64` 인지 확인합니다. `docker buildx build --platform linux/amd64,linux/arm64` 로 여러 아키텍처 이미지를 만들 수 있습니다.
- **다이제스트 고정**: 배포 매니페스트에 태그가 아니라 다이제스트를 적습니다.
- **무결성**: 전송 파일의 SHA-256 체크섬을 만들고 고객과 확인합니다.
- **스캔**: 이미지의 OS 패키지·언어 라이브러리 취약점을 스캔합니다(Trivy, Grype 등).
- **SBOM**: 이미지에 포함된 구성 요소 목록을 생성해 고객 보안 검토에 제출합니다.
- **서명**: cosign 같은 도구로 이미지에 서명하고, 배포 시 서명을 검증합니다.
- **재빌드 주기**: 베이스 이미지의 보안 패치를 반영해 정기적으로 다시 빌드합니다. 오래된 이미지는 취약점이 쌓입니다.

> [!IMPORTANT]
> 고객사 레지스트리에 push할 때는 고객이 요구하는 네이밍·태그 규칙, 취약점 기준, 서명 정책이 있는지 먼저 확인합니다. "이미지를 보냈다"와 "고객이 배포할 수 있다"는 다릅니다.

## 핵심 개념 6: 컨테이너가 안 뜰 때 보는 것

컨테이너 장애는 대부분 이미지·설정·권한·자원 문제입니다.

| 증상 | 흔한 원인 | 확인 |
|---|---|---|
| `Exited (137)` | 메모리 초과로 OOM kill | `--memory`, 애플리케이션 메모리 사용 |
| `Exited (1)` | 애플리케이션 예외 | `docker logs`, 환경 변수 |
| `Exited (126)` | 실행 권한 없음 | 파일 모드, `ENTRYPOINT` 경로 |
| `Exited (127)` | 명령·셸 없음 | 이미지에 해당 바이너리가 있는지 |
| 계속 재시작 | 크래시 루프, 헬스체크 실패 | `docker inspect`, 로그, 헬스체크 명령 |
| `connection refused` | 앱이 `127.0.0.1` 에만 바인딩 | 앱 설정을 `0.0.0.0` 으로 |
| 날짜가 하루 밀림 | 컨테이너 TZ가 UTC | `TZ`, tzdata |
| 한글 깨짐 | 로케일 없음 | `LANG=C.UTF-8`, 폰트 |
| 인증서 오류 | 사내 CA 없음 | 이미지의 CA 번들에 추가 |
| 이미지가 너무 큼 | 빌드 도구·캐시 포함 | 멀티스테이지, `.dockerignore` |

진단 명령은 다음과 같습니다.

```bash
docker ps -a
docker logs --tail 100 --timestamps app
docker inspect app --format '{{json .State}}'
docker exec -it app sh          # 이미지에 셸이 있을 때만
docker stats --no-stream
```

운영에서는 `docker exec` 로 직접 들어가 고치는 대신, 이미지를 다시 만들어 배포합니다. 컨테이너 안에서 수정한 내용은 다음 재시작 때 사라지고, 재현도 불가능합니다.

## 실무에서는

**Dockerfile 리뷰 체크리스트**를 팀 표준으로 만듭니다.

| 항목 | 확인 |
|---|---|
| 베이스 이미지 | 공식 이미지인가, 태그·다이제스트가 고정됐는가, 유지보수 중인가 |
| 사용자 | 비루트로 실행하는가, UID가 명시됐는가 |
| 비밀 | 이미지·레이어·ARG·ENV에 비밀이 없는가 |
| 크기 | 멀티스테이지, `.dockerignore`, 캐시 정리 |
| 재현성 | 의존성 잠금 파일, 빌드 인자, 베이스 이미지 버전 |
| 신호 | exec form, PID 1 처리, 종료 타임아웃 |
| 헬스 | 실제 의존성까지 확인하는 헬스체크인가 |
| 로그 | stdout/stderr로 쓰는가, 파일에만 쓰지 않는가 |
| 시간·로케일 | TZ·LANG·tzdata가 명시됐는가 |
| 취약점 | 스캔 결과와 예외 승인 기록이 있는가 |

**이미지 태그 규칙**을 정합니다. 예를 들어 `app:1.4.2`, `app:1.4.2-rc.1`, `app:git-<short sha>` 를 쓰고, `latest` 는 개발 편의용으로만 둡니다. 배포 기록에는 태그와 다이제스트를 함께 남깁니다.

**고객 환경 제약을 미리 확인합니다.** rootless Docker, 읽기 전용 루트 파일시스템, seccomp/AppArmor 프로파일, 사설 레지스트리, 프록시 경유 빌드, 제한된 CPU·메모리, 특정 커널 버전 등이 이미지 동작에 영향을 줍니다.

**흔한 실수**를 정리합니다.

- `COPY . .` 로 `.env`, `.git`, 데이터까지 이미지에 넣습니다.
- `latest` 만 사용해 롤백 대상을 특정하지 못합니다.
- 빌드 인자로 DB 비밀번호를 넣습니다.
- 애플리케이션이 파일 로그만 쓰게 해 `docker logs` 가 비어 있습니다.
- 헬스체크를 프로세스 생존 확인으로만 만듭니다.
- 컨테이너 안에서 패키지를 설치해 이미지를 수정합니다.
- 호스트 볼륨 권한(UID)을 맞추지 않아 쓰기 실패합니다.
- 이미지에 `tzdata` 가 없어 `TZ` 가 무시됩니다.

## 정리

- 컨테이너는 호스트 커널을 공유하는 격리된 프로세스이고, 네임스페이스와 cgroup이 그 기반입니다.
- 이미지는 불변 레이어의 묶음입니다. 자주 바뀌는 것을 뒤에 두어 캐시를 살리고, 태그가 아니라 다이제스트로 배포합니다.
- 좋은 Dockerfile은 멀티스테이지, 비루트, 버전 고정, 비밀 분리, exec form, 헬스체크를 갖춥니다.
- 포트 게시·볼륨·환경 변수·자원 제한이 운영 동작을 결정합니다. compose는 의존성 준비 상태까지 정의합니다.
- 이미지는 레지스트리 또는 save/load로 전달하고, 체크섬·아키텍처·스캔·SBOM·서명을 함께 챙깁니다.
- 장애는 종료 코드와 로그로 좁힙니다. 컨테이너 안에서 고치지 않고 이미지를 다시 만듭니다.

## 다음 강의 예고

다음 강의 [CI/CD](/courses/fde/08-deploy-operate/03-ci-cd)에서는 이 이미지를 사람 손이 아니라 파이프라인으로 빌드·테스트·배포합니다. GitHub Actions의 구조, 환경 분리와 승인, 롤백 전략을 다룹니다.

## 더 읽을거리

- [Docker — Dockerfile reference](https://docs.docker.com/reference/dockerfile/)
- [Docker — Build secrets](https://docs.docker.com/build/building/secrets/)
- [OCI Image Format Specification](https://github.com/opencontainers/image-spec)
- [Docker — Compose file reference](https://docs.docker.com/reference/compose-file/)
- [NIST SP 800-190 — Application Container Security Guide](https://csrc.nist.gov/pubs/sp/800/190/final)
