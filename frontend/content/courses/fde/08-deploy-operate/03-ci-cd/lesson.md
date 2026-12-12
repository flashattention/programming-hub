---
title: "CI/CD: 테스트에서 배포까지 자동화하기"
summary: "사람이 손으로 빌드하고 복사하던 배포를 재현 가능한 파이프라인으로 바꿉니다. GitHub Actions의 워크플로 구조, 테스트·빌드·스캔·배포 단계, 환경 분리와 승인, 불변 아티팩트, 롤링·블루/그린·카나리 배포와 롤백, 데이터베이스 마이그레이션까지 실무 순서로 정리합니다."
duration: 60
level: 중급
tags: [ci-cd, github-actions, deployment, rollback, devops]
requiresKey: false
objectives:
  - CI와 CD의 책임을 구분하고 파이프라인 단계를 설계할 수 있다
  - GitHub Actions 워크플로의 workflow·job·step·runner 구조를 읽고 작성할 수 있다
  - 환경 분리, 승인, 시크릿, OIDC를 이용해 배포 권한을 안전하게 구성할 수 있다
  - 동일 아티팩트 승격과 롤링·블루/그린·카나리 배포의 차이를 설명할 수 있다
  - 롤백 계획과 하위 호환 마이그레이션(expand-contract)을 설계할 수 있다
---

## 왜 필요한가요?

한빛물류 배포 당일을 떠올려 봅시다. 개발자가 노트북에서 이미지를 빌드하고, 압축해서 메신저로 보내고, 운영 담당자가 서버에 접속해 압축을 풀고, 서비스를 재시작합니다. 그러다 이런 일이 생깁니다.

- 누가 언제 어떤 커밋을 배포했는지 기록이 없습니다.
- 테스트는 개발자 노트북에서만 돌았고, 운영 서버에는 테스트 파일이 없습니다.
- 긴급 수정을 위해 서버에서 파일을 직접 고쳤는데, 다음 배포에서 그 수정이 사라졌습니다.
- 장애가 나서 이전 버전으로 돌아가려는데 이전 이미지가 남아 있지 않습니다.

**CI(Continuous Integration)** 는 코드가 합쳐질 때마다 자동으로 빌드·테스트해 문제를 일찍 찾는 것이고, **CD(Continuous Delivery/Deployment)** 는 검증된 결과물을 일관된 절차로 배포하는 것입니다. 핵심은 자동화 자체가 아니라 **재현성과 추적성**입니다. 같은 커밋이면 같은 결과물이 나오고, 지금 운영에 무엇이 떠 있는지 언제든 확인할 수 있어야 합니다.

> [!NOTE]
> 이 강의는 이론과 퀴즈로 구성됩니다. 실습 환경에는 GitHub과 외부 네트워크가 없으므로 워크플로 YAML은 읽고 이해하는 예시로 제시합니다. 실제 저장소에서 적용해 보세요.

## 핵심 개념 1: 파이프라인의 단계

좋은 파이프라인은 **빠른 실패**를 앞에 둡니다. 린트와 단위 테스트는 1~2분 안에 끝나고, 이미지 빌드·통합 테스트·배포는 뒤로 갑니다.

```mermaid
flowchart LR
    A[PR 생성] --> B[린트·포맷]
    B --> C[단위 테스트]
    C --> D[빌드]
    D --> E[통합 테스트]
    E --> F[이미지 빌드·스캔]
    F --> G[스테이징 배포]
    G --> H[스모크 테스트]
    H --> I{승인}
    I --> J[프로덕션 배포]
    J --> K[배포 검증]
```

각 단계의 책임은 다음과 같습니다.

| 단계 | 하는 일 | 실패하면 |
|---|---|---|
| 린트·타입 검사 | 스타일·타입 오류 | PR을 막고 빠르게 수정 |
| 단위 테스트 | 함수·모듈 수준 검증 | PR을 막음 |
| 빌드 | 이미지·패키지 생성 | 파이프라인 중단 |
| 통합·계약 테스트 | 외부 시스템과의 상호작용 검증 | 배포 중단 |
| 보안 스캔 | 취약점·비밀 노출 검사 | 기준에 따라 중단 또는 승인 필요 |
| 스테이징 배포 | 운영과 유사한 환경 검증 | 프로덕션 승격 금지 |
| 프로덕션 배포 | 승인된 아티팩트 배포 | 자동 롤백 |
| 배포 검증 | 헬스체크·스모크 테스트 | 롤백 또는 경보 |

중요한 원칙이 하나 있습니다. **빌드는 한 번, 배포는 여러 번**입니다. 스테이징용과 프로덕션용을 따로 빌드하면 "스테이징에서 검증한 것"과 "프로덕션에 배포한 것"이 달라집니다. 같은 이미지 다이제스트를 스테이징에서 검증하고 그대로 프로덕션으로 **승격(promote)** 합니다.

## 핵심 개념 2: GitHub Actions의 구조

GitHub Actions의 구성 단위는 다음과 같습니다.

- **workflow**: `.github/workflows/*.yml` 파일 하나. 트리거(`on`)와 job 목록을 가집니다.
- **job**: 같은 러너에서 실행되는 step 묶음. 기본적으로 job끼리 병렬 실행됩니다.
- **step**: 개별 명령(`run`) 또는 재사용 액션(`uses`)입니다.
- **runner**: job이 실행되는 가상 머신 또는 셀프 호스티드 서버입니다.
- **action**: 재사용 가능한 step 묶음입니다. Marketplace의 액션을 쓸 수 있습니다.

```yaml
name: ci

on:
  pull_request:
  push:
    branches: [main]

permissions:
  contents: read

concurrency:
  group: ci-${{ github.ref }}
  cancel-in-progress: true

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.14"
      - name: 의존성 설치
        run: pip install -r requirements.lock
      - name: 린트
        run: ruff check .
      - name: 테스트
        run: pytest -q

  build:
    needs: test
    runs-on: ubuntu-latest
    permissions:
      contents: read
      packages: write
      id-token: write
    steps:
      - uses: actions/checkout@v4
      - name: 이미지 빌드·푸시
        run: |
          IMAGE=ghcr.io/hanbit/orders
          TAG=${GITHUB_SHA::12}
          docker build -t "$IMAGE:$TAG" .
          docker push "$IMAGE:$TAG"
          echo "digest=$(docker inspect --format='{{index .RepoDigests 0}}' "$IMAGE:$TAG")" >> "$GITHUB_OUTPUT"
        id: image
      - name: 스캔
        run: trivy image --exit-code 1 --severity HIGH,CRITICAL "${{ steps.image.outputs.digest }}"
```

읽을 때 주의할 점이 있습니다.

- `permissions` 는 **최소 권한**으로 시작합니다. 기본 토큰 권한이 넓은 저장소 설정도 있으므로 명시합니다.
- `concurrency` 로 같은 브랜치의 이전 실행을 취소하면 러너 비용과 대기 시간을 줄입니다.
- `needs: test` 는 테스트가 성공해야 빌드한다는 뜻입니다.
- `${{ }}` 안에 사용자 입력을 직접 넣으면 **스크립트 인젝션** 위험이 있습니다. PR 제목·브랜치 이름 같은 값을 셸에 보간하지 말고 환경 변수로 전달합니다.

### 캐시와 매트릭스

의존성 설치가 매번 5분씩 걸리면 파이프라인은 금방 외면받습니다. 캐시를 사용하되, **잠금 파일 해시를 키**로 삼아 의존성이 바뀔 때만 새로 받습니다.

```yaml
      - uses: actions/cache@v4
        with:
          path: ~/.cache/pip
          key: pip-${{ runner.os }}-${{ hashFiles('requirements.lock') }}
          restore-keys: |
            pip-${{ runner.os }}-
```

여러 파이썬·Node 버전을 검증하려면 매트릭스를 씁니다.

```yaml
  test:
    strategy:
      fail-fast: false
      matrix:
        python: ["3.13", "3.14"]
    runs-on: ubuntu-latest
    steps:
      - uses: actions/setup-python@v5
        with:
          python-version: ${{ matrix.python }}
```

매트릭스는 조합이 늘어날수록 비용도 늘어납니다. 모든 조합을 매 PR마다 돌릴 필요는 없고, 핵심 버전은 PR에서, 나머지는 야간에 돌리는 식으로 조정합니다.

> [!TIP]
> 액션은 태그(`@v4`)보다 **커밋 SHA로 고정**하는 편이 공급망 공격에 안전합니다. 태그는 소유자가 다른 커밋으로 옮길 수 있습니다. Dependabot 등으로 SHA 갱신을 자동화합니다.

## 핵심 개념 3: 환경 분리와 승인

스테이징과 프로덕션은 **설정·비밀·권한**이 다릅니다. 코드에서 `if (env == "prod")` 같은 분기를 늘리면 실수하기 쉬우므로, 배포 환경의 설정은 환경별로 분리합니다.

GitHub Actions의 **environment** 를 쓰면 환경별 비밀, 보호 규칙, 승인자를 지정할 수 있습니다.

```yaml
  deploy-prod:
    needs: deploy-staging
    runs-on: ubuntu-latest
    environment:
      name: production
      url: https://orders.hanbit.example
    permissions:
      contents: read
      id-token: write
    steps:
      - name: 클라우드 자격 증명 획득 (OIDC)
        uses: aws-actions/configure-aws-credentials@v4
        with:
          role-to-assume: arn:aws:iam::123456789012:role/gha-deploy-orders
          aws-region: ap-northeast-2
      - name: 배포
        run: ./scripts/deploy.sh "${{ needs.build.outputs.digest }}"
```

- **environment protection rules**: 필수 리뷰어, 대기 시간, 배포 브랜치 제한을 설정합니다.
- **environment secrets**: 프로덕션 비밀은 프로덕션 environment에만 둡니다. 스테이징 job은 읽을 수 없습니다.
- **OIDC**: 클라우드의 장기 액세스 키를 GitHub Secrets에 저장하는 대신, 워크플로가 단기 자격 증명을 발급받습니다. 키 유출 위험이 줄어듭니다.
- **배포 브랜치 제한**: `main` 에서만 프로덕션 배포가 가능하게 합니다.

환경 분리는 **데이터 분리**까지 포함합니다. 스테이징이 프로덕션 DB를 바라보면 테스트가 실제 주문을 건드릴 수 있습니다. 반대로 스테이징 데이터가 너무 가짜면 통합 문제를 못 잡습니다. 개인정보를 마스킹한 현실적인 데이터셋을 준비하는 것이 좋습니다.

## 핵심 개념 4: 불변 아티팩트와 추적성

배포의 기본 단위는 **불변 아티팩트**입니다. 이미지 다이제스트, 패키지 파일, 정적 번들 등이 해당합니다. 파이프라인은 다음을 기록해야 합니다.

- 어떤 커밋(`GITHUB_SHA`)에서 만들어졌는가
- 어떤 빌드 설정·의존성 잠금 파일을 썼는가
- 어떤 테스트와 스캔을 통과했는가
- 어느 환경에 언제 배포됐는가
- 누가 승인했는가

이 기록이 있으면 장애 때 "언제부터 달라졌는지"를 빨리 찾고, 롤백 대상도 정확히 고를 수 있습니다.

```text
artifact: ghcr.io/hanbit/orders@sha256:9f2c...
commit:   4b1e7d2
tests:    unit ✓ integration ✓
scan:     HIGH 0, CRITICAL 0
staging:  2026-12-10T09:12Z ✓ smoke ✓
prod:     2026-12-10T10:03Z approved by kim
```

> [!IMPORTANT]
> 배포 스크립트에 `latest` 나 브랜치 이름을 넘기지 않습니다. 파이프라인이 만든 **다이제스트**를 다음 단계로 전달하고, 배포 직전에 서명·스캔 결과를 다시 확인합니다.

## 핵심 개념 5: 배포 전략과 롤백

배포는 "끄고 켜는" 일이 아니라 **위험을 줄이는 과정**입니다.

| 전략 | 방식 | 장점 | 단점 |
|---|---|---|---|
| 롤링(rolling) | 인스턴스를 순차 교체 | 추가 자원이 적음, 구현 쉬움 | 배포 중 구버전·신버전 공존 |
| 블루/그린 | 새 환경을 통째로 띄우고 트래픽 전환 | 즉시 롤백, 검증 쉬움 | 자원 2배, DB 공유 주의 |
| 카나리(canary) | 일부 트래픽만 신버전으로 | 실제 사용자 영향 최소화 | 관측·라우팅 복잡 |
| 피처 플래그 | 코드는 배포하고 기능은 스위치로 | 배포와 릴리스 분리 | 플래그 부채 관리 필요 |

```mermaid
sequenceDiagram
    participant LB as 로드밸런서
    participant B as 블루(구버전)
    participant G as 그린(신버전)
    Note over B: 현재 100% 트래픽
    G->>G: 새 버전 배포·스모크 테스트
    LB->>G: 10% 트래픽 (카나리)
    G-->>LB: 오류율·지연 정상
    LB->>G: 100% 전환
    Note over B: 문제 시 즉시 블루로 복귀
```

롤백은 **배포 전에 준비**합니다.

- 이전 이미지 다이제스트와 설정을 보관합니다.
- 롤백 명령을 런북에 적고, 실제로 한 번 연습합니다.
- 데이터베이스 변경은 롤백이 어려우므로 하위 호환으로 설계합니다.
- 자동 롤백 조건(오류율, 지연, 헬스체크 실패)을 정합니다.

### 데이터베이스 마이그레이션: expand-contract

구버전과 신버전이 동시에 도는 동안 스키마가 양쪽 모두와 호환되어야 합니다. 그래서 마이그레이션을 한 번에 바꾸지 않고 단계로 나눕니다.

1. **expand**: 새 컬럼·테이블을 추가하고, 코드가 둘 다 쓸 수 있게 합니다. (기존 컬럼은 그대로)
2. **migrate**: 백필로 데이터를 채우고, 신버전 코드가 새 구조를 사용합니다.
3. **contract**: 구버전이 완전히 사라진 뒤에야 기존 컬럼을 삭제합니다.

예를 들어 `customer_name` 을 `first_name`/`last_name` 으로 나눌 때, 첫 배포에서 두 컬럼을 추가하고 양쪽에 쓰며, 다음 배포에서 읽기를 새 컬럼으로 바꾸고, 마지막에 옛 컬럼을 지웁니다. 이 순서를 지키면 롤백해도 데이터가 깨지지 않습니다.

> [!CAUTION]
> 파괴적 마이그레이션(`DROP COLUMN`, 타입 변경)을 배포와 같은 단계에 넣지 않습니다. 롤백 시 구버전 코드가 없는 컬럼을 참조해 장애가 납니다.

## 실무에서는

**파이프라인도 코드로 리뷰합니다.** 워크플로 변경은 배포 권한을 바꾸는 일이므로, 애플리케이션 코드와 같은 수준으로 리뷰합니다. `pull_request_target` 은 포크 PR에 비밀을 노출할 수 있으므로 특히 조심합니다.

**비밀을 출력하지 않습니다.** `echo $TOKEN`, `set -x` 는 로그에 비밀을 남깁니다. 마스킹은 완벽하지 않으므로 처음부터 출력하지 않습니다.

**스테이징을 프로덕션처럼 만듭니다.** 네트워크 경로, 프록시, 인증서, 데이터 규모가 다르면 스테이징 통과가 프로덕션 성공을 보장하지 않습니다. 최소한 외부 연동과 인증 경로는 같게 유지합니다.

**배포 후 검증을 자동화합니다.** 헬스체크, 핵심 API 스모크 테스트, 오류율·지연 지표를 확인합니다. "배포 성공"은 프로세스가 떴다는 뜻이지, 사용자가 정상 이용한다는 뜻이 아닙니다.

**실패한 파이프라인을 방치하지 않습니다.** 주기적으로 실패하는 테스트는 신뢰를 잃고, 결국 무시됩니다. 불안정한 테스트(flaky)는 격리하거나 고칩니다.

**파이프라인의 효과를 측정합니다.** 배포 빈도, 변경 리드 타임(커밋부터 프로덕션까지), 변경 실패율, 복구 시간은 배포 성숙도를 보여 주는 대표 지표입니다. 숫자를 관리 지표로만 쓰면 왜곡되므로, "배포가 무서워서 큰 변경을 몰아서 하는가"를 판단하는 신호로 사용합니다. 작은 변경을 자주 배포할수록 실패해도 영향 범위가 작고 롤백도 쉽습니다.

**수동 단계를 줄이되, 위험한 단계는 남깁니다.** 태그 생성, 릴리스 노트, 배포 알림은 자동화하기 좋습니다. 반면 프로덕션 승인, 데이터 삭제, 고객 공지처럼 되돌리기 어려운 단계는 사람의 확인을 남깁니다. 자동화의 목표는 사람을 없애는 것이 아니라 사람이 판단할 시간을 만드는 것입니다.

**흔한 실수**를 정리합니다.

- PR마다 프로덕션 비밀을 노출합니다.
- `latest` 를 배포해 롤백 대상을 모릅니다.
- 테스트를 건너뛰는 `--no-verify` 습관이 파이프라인에도 생깁니다.
- 마이그레이션과 코드 배포를 동시에 해 롤백이 불가능합니다.
- 배포 성공만 확인하고 실제 기능은 확인하지 않습니다.
- 승인 없이 누구나 프로덕션에 배포할 수 있습니다.
- 액션을 SHA로 고정하지 않아 공급망 위험이 커집니다.

## 정리

- CI는 빌드·테스트로 문제를 일찍 찾고, CD는 검증된 아티팩트를 일관되게 배포합니다. 목표는 재현성과 추적성입니다.
- 파이프라인은 빠른 검사를 앞에 두고, 빌드는 한 번만 하며 같은 다이제스트를 환경 간 승격합니다.
- GitHub Actions는 workflow·job·step·runner로 구성되고, 최소 권한·캐시 키·매트릭스·동시성 설정이 중요합니다.
- 환경 분리, environment 승인, OIDC 단기 자격 증명으로 배포 권한을 통제합니다.
- 롤링·블루/그린·카나리·피처 플래그는 위험을 줄이는 도구이고, 롤백은 배포 전에 준비합니다.
- DB 변경은 expand-contract로 하위 호환을 유지합니다.

## 다음 강의 예고

다음 강의 [클라우드 기본](/courses/fde/08-deploy-operate/04-cloud-basics)에서는 파이프라인이 배포할 대상인 클라우드 인프라를 다룹니다. AWS·GCP·Azure의 지도, IAM, VPC, 관리형 서비스 선택과 비용 감각을 정리합니다.

## 더 읽을거리

- [GitHub Actions — Workflow syntax](https://docs.github.com/en/actions/reference/workflow-syntax-for-github-actions)
- [GitHub Actions — Security hardening](https://docs.github.com/en/actions/security-for-github-actions/security-guides/security-hardening-for-github-actions)
- [GitHub — OIDC in Actions](https://docs.github.com/en/actions/deployment/security-hardening-your-deployments/about-security-hardening-with-openid-connect)
- [Martin Fowler — BlueGreenDeployment](https://martinfowler.com/bliki/BlueGreenDeployment.html)
- [Martin Fowler — CanaryRelease](https://martinfowler.com/bliki/CanaryRelease.html)
