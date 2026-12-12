---
title: "고객 환경에 배포하기: SaaS·VPC·온프렘·에어갭"
summary: "같은 제품을 고객마다 다른 환경에 설치해야 하는 현실을 다룹니다. SaaS·전용 클라우드·고객 VPC·온프렘·에어갭의 trade-off, Kubernetes와 Helm의 최소 지식, 설치 패키징과 사전 점검, 업그레이드·롤백, 고객 보안·변경 관리까지 정리합니다."
duration: 65
level: 중급
tags: [deployment, kubernetes, helm, on-prem, air-gap, packaging]
requiresKey: false
objectives:
  - 고객 요구에 따라 SaaS·전용 VPC·온프렘·에어갭 배포 모델을 비교해 선택할 수 있다
  - Kubernetes의 핵심 오브젝트와 프로브·리소스 설정의 역할을 설명할 수 있다
  - Helm 차트의 구조와 values 재정의, 설치·업그레이드·롤백 절차를 읽을 수 있다
  - 오프라인 설치 번들과 사전 점검(preflight) 항목을 설계할 수 있다
  - 고객의 보안 검토·변경 관리·인수인계 요구에 맞춰 배포 계획을 만들 수 있다
---

## 왜 필요한가요?

한빛물류는 같은 제품을 세 가지 방식으로 요구합니다.

- 본사 파일럿 팀은 "빨리 써 보고 싶다"며 우리 SaaS를 원합니다.
- 보안이 민감한 계열사는 "우리 AWS 계정 안에 격리해서 넣어 달라"고 합니다.
- 물류센터 현장 시스템은 인터넷이 없는 폐쇄망에 설치해야 하고, 반입은 보안팀 승인을 거쳐야 합니다.

코드는 하나인데 **운영 방식은 세 가지**입니다. SaaS만 지원하면 큰 고객을 놓치고, 온프렘만 지원하면 업데이트와 지원 비용이 감당하기 어려워집니다. FDE는 이 사이에서 **고객이 원하는 통제 수준과 우리가 감당할 수 있는 운영 부담**을 맞추는 설계를 해야 합니다.

> [!NOTE]
> 이 강의는 이론과 퀴즈로 구성됩니다. 실습 환경에는 Kubernetes·Helm·클라우드 CLI가 없으므로 명령과 매니페스트는 읽기용 예시입니다. 실제 적용은 고객 환경이나 로컬 클러스터에서 확인하세요.

## 핵심 개념 1: 배포 모델의 스펙트럼

배포 모델은 "누가 인프라를 소유하고 누가 운영하는가"로 나뉩니다.

| 모델 | 인프라 소유 | 데이터 위치 | 업그레이드 | 운영 부담 | 적합한 고객 |
|---|---|---|---|---|---|
| SaaS(멀티테넌트) | 우리 | 우리 리전 | 우리가 수시로 | 낮음 | 빠른 도입, 중소 규모 |
| 전용 클라우드 | 우리(고객 전용 계정) | 우리 또는 고객 리전 | 우리가 통제 | 중간 | 격리·성능 보장 |
| 고객 VPC | 고객 | 고객 계정 | 고객과 협의 | 높음 | 규제·네트워크 통제 |
| 온프렘 | 고객 데이터센터 | 고객 시설 | 고객 일정 | 매우 높음 | 폐쇄망, 레거시 연동 |
| 에어갭 | 고객 폐쇄망 | 고객 시설 | 반입 절차 | 매우 높음 | 국방·공공·Critical |

선택 기준은 다음과 같습니다.

1. **데이터 통제**: 고객이 데이터를 외부로 내보낼 수 없는가.
2. **네트워크**: 인터넷 연결이 가능한가, 프록시·전용선이 있는가.
3. **규제**: 데이터 레지던시, 감사, 인증 요구가 있는가.
4. **업데이트 주기**: 고객이 우리 배포 주기를 따라갈 수 있는가.
5. **운영 역량**: 고객이 Kubernetes·DB를 운영할 인력이 있는가.
6. **경제성**: 고객 전용 환경의 비용을 누가 부담하는가.

```mermaid
flowchart TD
    A[고객 요구] --> B{데이터를 외부로<br/>내보낼 수 있나?}
    B -- 예 --> C{전용 격리가<br/>필요한가?}
    C -- 아니오 --> S[SaaS 멀티테넌트]
    C -- 예 --> D[전용 클라우드]
    B -- 아니오 --> E{인터넷 연결이<br/>가능한가?}
    E -- 예 --> F[고객 VPC]
    E -- 아니오 --> G{정기 반입이<br/>가능한가?}
    G -- 예 --> H[온프렘]
    G -- 아니오 --> I[에어갭]
```

> [!IMPORTANT]
> 배포 모델은 계약·가격·지원 범위와 직결됩니다. 기술적으로 가능하다는 이유만으로 온프렘을 약속하면, 이후 패치·장애 대응·업그레이드 비용이 예상보다 커집니다. 영업·법무·지원 조직과 함께 결정합니다.

## 핵심 개념 2: Kubernetes 최소한

고객 VPC나 온프렘에서 가장 흔히 만나는 실행 환경은 Kubernetes입니다. 전부 알 필요는 없지만, **우리 워크로드가 어떻게 배포되고 건강을 판단받는지**는 알아야 합니다.

| 오브젝트 | 역할 | FDE가 확인할 것 |
|---|---|---|
| Pod | 컨테이너 실행 단위 | 이미지, 환경 변수, 볼륨 |
| Deployment | Pod 복제본과 롤링 업데이트 관리 | replicas, 전략, 프로브 |
| Service | Pod 집합에 고정 주소 제공 | 포트, 타입(ClusterIP/LoadBalancer) |
| Ingress | HTTP 라우팅·TLS | 호스트, 인증서, 경로 |
| ConfigMap | 비밀이 아닌 설정 | 값의 출처, 재시작 필요 여부 |
| Secret | 비밀 값 | 생성 방식, 암호화, 회전 |
| PersistentVolumeClaim | 영속 저장소 요청 | 스토리지 클래스, 크기, 백업 |
| Namespace | 논리적 격리 | 권한, 쿼터, 네트워크 정책 |

```mermaid
flowchart LR
    I[Ingress<br/>api.hanbit.example] --> S[Service<br/>orders:80]
    S --> D[Deployment<br/>orders]
    D --> P1[Pod 1]
    D --> P2[Pod 2]
    P1 --> CM[ConfigMap]
    P2 --> CM
    P1 --> SEC[Secret]
    P1 --> PVC[(PVC)]
```

### 프로브와 리소스

Kubernetes는 프로브로 Pod의 상태를 판단합니다.

- **livenessProbe**: 실패하면 컨테이너를 재시작합니다. 일시적 의존성 장애로 재시작 루프가 나지 않게 신중히 설정합니다.
- **readinessProbe**: 실패하면 Service에서 트래픽을 제외합니다. 시작이 느린 앱은 `startupProbe` 로 초기화 시간을 확보합니다.
- **resources.requests/limits**: 스케줄링과 자원 제한의 기준입니다. requests가 없으면 노드가 과밀해지고, limits가 없으면 이웃 워크로드에 영향을 줍니다.

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: orders
spec:
  replicas: 2
  selector:
    matchLabels: {app: orders}
  template:
    metadata:
      labels: {app: orders}
    spec:
      containers:
        - name: api
          image: registry.example.com/hanbit/orders@sha256:9f2c...
          ports:
            - containerPort: 8000
          envFrom:
            - configMapRef: {name: orders-config}
            - secretRef: {name: orders-secrets}
          resources:
            requests: {cpu: "250m", memory: "256Mi"}
            limits: {cpu: "1", memory: "512Mi"}
          readinessProbe:
            httpGet: {path: /health/ready, port: 8000}
            initialDelaySeconds: 5
            periodSeconds: 10
          livenessProbe:
            httpGet: {path: /health/live, port: 8000}
            periodSeconds: 20
```

이미지는 태그가 아니라 다이제스트로 지정합니다. 그래야 고객 환경에서 "같은 버전"이 무엇인지 명확해집니다.

> [!WARNING]
> `latest` 이미지와 `imagePullPolicy: Always` 조합은 재시작할 때마다 다른 버전이 뜰 수 있습니다. 고객 환경에서는 반드시 불변 태그·다이제스트를 사용합니다.

## 핵심 개념 3: Helm 최소한

Helm은 Kubernetes 매니페스트를 **차트(chart)** 로 묶고, 고객별 값을 **values** 로 주입하는 도구입니다. 같은 차트를 고객마다 다른 도메인·레지스트리·자원 설정으로 설치할 수 있습니다.

```text
hanbit-orders/
  Chart.yaml          # 차트 이름·버전·appVersion
  values.yaml         # 기본값
  templates/
    deployment.yaml
    service.yaml
    ingress.yaml
    _helpers.tpl
  charts/             # 의존 차트(있다면)
```

```yaml
# values.yaml (일부)
image:
  repository: registry.example.com/hanbit/orders
  digest: sha256:9f2c...
replicaCount: 2
ingress:
  enabled: true
  host: orders.hanbit.example
  tlsSecret: orders-tls
resources:
  requests: {cpu: "250m", memory: "256Mi"}
  limits: {cpu: "1", memory: "512Mi"}
```

```bash
helm lint ./hanbit-orders
helm template hanbit-orders ./hanbit-orders -f customer-a.yaml   # 렌더링만 확인
helm upgrade --install hanbit-orders ./hanbit-orders \
  --namespace hanbit --create-namespace \
  -f customer-a.yaml --wait --timeout 10m
helm history hanbit-orders -n hanbit
helm rollback hanbit-orders 3 -n hanbit
```

- `helm template` 은 클러스터에 적용하지 않고 결과만 확인합니다. 고객 환경에 보내기 전에 렌더링 결과를 검토합니다.
- `--wait` 는 리소스가 준비될 때까지 기다립니다. 타임아웃을 고객 환경의 느린 이미지 풀 시간을 고려해 넉넉히 잡습니다.
- `helm rollback` 은 이전 리비전으로 되돌립니다. 단, **데이터베이스 마이그레이션은 되돌리지 않습니다.**
- `Chart.yaml` 의 `version`(차트 버전)과 `appVersion`(애플리케이션 버전)을 구분합니다.

Helm이 항상 정답은 아닙니다. 단일 환경만 지원하거나 템플릿 로직이 복잡해지면, Kustomize나 단순 매니페스트가 더 읽기 쉬울 수 있습니다. 고객이 Helm을 금지하는 경우도 있으므로, **렌더링된 최종 매니페스트**를 납품할 수 있어야 합니다.

## 핵심 개념 4: 설치 패키징과 사전 점검

고객 환경 설치는 "파일을 복사하고 실행"이 아닙니다. 실패를 줄이려면 **설치 번들**과 **사전 점검**을 만듭니다.

설치 번들에 들어갈 것:

- 컨테이너 이미지 tar 또는 레지스트리 주소·다이제스트 목록
- Helm 차트 또는 렌더링된 매니페스트
- 고객별 values 파일(비밀 제외)
- 설치·업그레이드 스크립트
- 데이터베이스 마이그레이션 파일
- 체크섬과 서명
- 설치 가이드·런북·롤백 절차
- 라이선스·SBOM·취약점 스캔 결과

사전 점검(preflight) 항목:

| 점검 | 확인 방법(예) | 실패 시 |
|---|---|---|
| Kubernetes 버전·권한 | `kubectl version`, `kubectl auth can-i` | 필요 권한 요청 |
| 노드 자원 | `kubectl describe nodes` | requests 조정 |
| 스토리지 클래스 | `kubectl get storageclass` | PVC 설정 변경 |
| 이미지 반입 | `crictl images` 또는 레지스트리 조회 | 이미지 로드 |
| DNS·인증서 | 테스트 조회, 인증서 만료 확인 | DNS·CA 등록 |
| 외부 연동 | 포트·프록시·방화벽 확인 | 네트워크 요청 |
| 시간대·로케일 | 노드·컨테이너 설정 | 이미지에 tzdata 포함 |
| 백업·복구 | 볼륨 스냅샷 정책 | 백업 구성 |

사전 점검은 스크립트로 만들어 **설치 전에 한 번에** 실행합니다. 결과를 로그로 남기면 고객과 함께 원인을 좁힐 수 있습니다. "설치 실패"가 아니라 "스토리지 클래스가 없어서 PVC가 Pending"처럼 구체적으로 말할 수 있어야 합니다.

## 핵심 개념 5: 업그레이드와 롤백

고객 환경에서 업그레이드는 우리가 결정할 수 없는 경우가 많습니다. 고객의 변경 관리 절차, 보안 검토, 유지보수 창에 맞춰야 합니다.

업그레이드 전에 확인할 것:

1. **호환성**: 애플리케이션 버전, DB 스키마, Kubernetes 버전, Helm 차트 버전의 조합.
2. **마이그레이션**: 하위 호환 순서(expand-contract), 예상 소요 시간, 롤백 가능 여부.
3. **백업**: 업그레이드 직전 백업과 복구 시험.
4. **다운타임**: 무중단이 가능한지, 점검 공지가 필요한지.
5. **검증**: 업그레이드 후 헬스체크·스모크 테스트·핵심 지표.
6. **롤백 트리거**: 어떤 조건이면 즉시 되돌릴지 미리 합의.

버전은 **지원 매트릭스**로 관리합니다. 예를 들어 "애플리케이션 2.x는 DB 스키마 5 이상, Kubernetes 1.30 이상을 지원"처럼 명시합니다. 고객이 오래된 Kubernetes를 쓰면 우리가 지원할 수 있는 범위를 계약에 적습니다.

> [!CAUTION]
> Helm 롤백은 Kubernetes 리소스만 되돌립니다. 데이터베이스 마이그레이션, 외부 시스템에 이미 전송된 데이터, 고객이 수정한 설정은 되돌아가지 않습니다. 업그레이드 런북에 "무엇이 롤백되지 않는지"를 명시합니다.

## 핵심 개념 6: 고객의 보안·변경 관리와 인수인계

고객 환경 배포에서 기술보다 시간이 오래 걸리는 것은 **사람과 절차**입니다.

- **보안 검토**: 아키텍처 다이어그램, 데이터 흐름, IAM 권한, 암호화, 취약점 스캔, SBOM, 침투 테스트 결과를 요구합니다.
- **변경 관리**: 변경 요청서(CAB), 유지보수 창, 롤백 계획, 이해관계자 승인.
- **접근 통제**: 우리 엔지니어가 고객 환경에 접근하는 방식(점프 호스트, VPN, 승인 기반 세션), 접근 로그.
- **데이터 처리**: 로그·백업·모니터링에 고객 데이터가 어디까지 가는지.
- **인수인계**: 고객 운영팀이 스스로 설치·재시작·백업·장애 1차 대응을 할 수 있는 문서와 교육.

인수인계 문서에는 다음을 포함합니다.

| 문서 | 내용 |
|---|---|
| 아키텍처 | 구성 요소, 데이터 흐름, 외부 의존성 |
| 설치·업그레이드 | 명령, 값, 사전 점검, 롤백 |
| 운영 런북 | 헬스체크, 로그 위치, 재시작, 백업·복구 |
| 장애 대응 | 연락처, 에스컬레이션, 알려진 문제 |
| 보안 | 비밀·인증서·권한·감사 로그 |
| 버전 | 현재 버전, 지원 매트릭스, 변경 이력 |

문서만 주고 끝내지 않습니다. 고객 운영팀과 **함께 한 번 설치하고, 한 번 롤백**해 봐야 실제로 인수인계된 것입니다.

## 실무에서는

**가장 단순한 모델부터 제안합니다.** SaaS로 충분한 고객에게 온프렘을 제안하면 우리 운영 비용만 늘어납니다. 반대로 규제 고객에게 SaaS만 고집하면 계약이 깨집니다. 요구를 표로 정리해 고객과 함께 결정합니다.

**환경별 차이를 코드로 관리합니다.** 고객별 values 파일, 환경 변수, 도메인, 레지스트리만 다르게 하고 나머지는 같은 차트를 씁니다. 고객별로 코드를 복사하면 업그레이드가 불가능해집니다.

**설치를 반복 가능하게 만듭니다.** 신규 고객 설치를 두 번째 엔지니어가 혼자 할 수 있는가가 기준입니다. 수동 단계가 있다면 스크립트나 문서로 남깁니다.

**고객 환경의 텔레메트리를 설계합니다.** 폐쇄망에서는 우리가 로그를 볼 수 없습니다. 고객이 수집·전송에 동의한 범위에서 메트릭·로그를 보내거나, 고객이 직접 볼 수 있는 대시보드를 제공합니다. 개인정보와 페이로드는 기본적으로 수집하지 않습니다.

**원격 지원이 막힌 환경을 대비합니다.** 고객이 화면 공유만 허용하는 경우, 우리는 고객과 함께 실행할 진단 스크립트와 결과 수집 절차를 준비해야 합니다. 로그·설정·버전·상태를 한 파일로 묶는 `support bundle` 명령을 만들되, 비밀 값은 자동으로 마스킹합니다. 고객이 파일을 검토한 뒤 전송할 수 있게 하면 보안 승인도 빨라집니다.

**흔한 실수**를 정리합니다.

- 고객 클러스터의 관리자 권한을 전제로 설치합니다.
- 이미지 레지스트리 접근을 확인하지 않고 배포합니다.
- PVC 스토리지 클래스·용량을 확인하지 않아 Pending이 됩니다.
- 인증서·DNS를 설치 당일에 만들려 합니다.
- Helm 롤백이 DB까지 되돌린다고 생각합니다.
- 고객별 코드 분기로 업그레이드 경로가 끊깁니다.
- 보안 검토 자료를 배포 직전에 준비합니다.

## 정리

- 배포 모델은 데이터 통제·네트워크·규제·업데이트 주기·운영 역량으로 고르고, 계약·지원 범위와 함께 결정합니다.
- Kubernetes에서는 Pod·Deployment·Service·Ingress·ConfigMap·Secret·PVC와 프로브·리소스 설정을 이해하면 충분합니다.
- Helm은 차트와 values로 고객별 차이를 관리하고, `template`·`--wait`·`rollback`을 활용합니다.
- 설치 번들과 사전 점검을 만들면 "설치 실패"를 구체적인 원인으로 바꿀 수 있습니다.
- 업그레이드는 호환성·마이그레이션·백업·검증·롤백 트리거를 문서화하고, 롤백되지 않는 것을 명시합니다.
- 인수인계는 문서와 함께 실제 설치·롤백 훈련으로 완성합니다.

## 다음 강의 예고

다음 강의 [관측 가능성](/courses/fde/08-deploy-operate/06-observability)에서는 배포한 서비스가 실제로 건강한지 판단하는 로그·메트릭·트레이스와 SLO·알림 설계를 코드로 다룹니다.

## 더 읽을거리

- [Kubernetes — Concepts](https://kubernetes.io/docs/concepts/)
- [Kubernetes — Configure Liveness, Readiness and Startup Probes](https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/)
- [Helm — Charts](https://helm.sh/docs/topics/charts/)
- [Helm — Using Helm](https://helm.sh/docs/intro/using_helm/)
- [CNCF — Software Supply Chain Best Practices](https://github.com/cncf/tag-security/blob/main/supply-chain-security/supply-chain-security-paper/CNCF_SSCP_v1.pdf)
