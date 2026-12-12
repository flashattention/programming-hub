---
title: "엔터프라이즈 접근 제어: SSO, RBAC, 행 수준 보안"
summary: "한빛물류 IT팀의 요구(직원 400명 SSO, 창고별 권한, 퇴사자 즉시 차단, 감사 로그 1년 보관)를 실제 설계로 바꿉니다. OIDC/SAML과 SCIM, RBAC와 ABAC, PostgreSQL 행 수준 보안, 감사 로그, 멀티테넌시 격리, 일시적 관리자 접근까지 다룹니다."
duration: 60
level: 중급
tags: [sso, oidc, saml, scim, rbac, abac, rls, audit-log, multi-tenancy]
requiresKey: false
objectives:
  - OIDC/SAML 로그인과 SCIM 프로비저닝의 역할을 구분하고 흐름을 설명할 수 있다
  - 한빛물류의 역할·권한 매트릭스를 RBAC로 설계하고 역할 팽창을 피할 수 있다
  - ABAC와 행 수준 보안으로 창고·테넌트 경계를 코드와 DB 양쪽에서 강제할 수 있다
  - 감사 로그에 남길 필드와 보존·접근 정책을 설계할 수 있다
  - 멀티테넌시 모델과 일시적 관리자 접근·비상 계정의 통제를 비교할 수 있다
---

## 왜 필요한가요?

한빛물류 프로젝트가 파일럿을 넘어 전사 배포로 갑니다. IT팀이 요구사항을 정리해 보냈습니다.

- 임직원 400명이 회사 계정으로 로그인해야 합니다. 새 비밀번호를 또 만들게 하지 마세요.
- 대전 창고 관리자는 대전 창고 데이터만, 부산 창고 관리자는 부산 데이터만 봐야 합니다.
- 화주 포털에 로그인한 화주는 자기 회사 배송만 조회할 수 있어야 합니다.
- 퇴사자가 남아 있으면 안 됩니다. 인사 시스템에서 비활성화되면 5분 안에 접근이 끊겨야 합니다.
- 누가 어떤 데이터를 조회했는지 1년간 감사 로그로 남겨야 합니다.
- 장애 대응을 위해 관리자 권한이 필요하지만, 상시 부여는 안 됩니다.

이 요구는 "로그인 기능" 하나로 해결되지 않습니다. **인증**(누구인가), **프로비저닝**(계정을 언제 만들고 지우는가), **인가**(무엇을 할 수 있는가), **데이터 격리**(어떤 행을 볼 수 있는가), **감사**(무엇을 했는가)가 함께 맞물려야 합니다. 하나라도 빠지면 구멍이 생깁니다. 예를 들어 SSO로 로그인만 붙이고 퇴사자 비활성화를 수동으로 하면, 퇴사자가 계속 들어올 수 있습니다. UI에서 창고 필터를 숨겨도 API를 직접 호출하면 우회됩니다.

이 강의는 엔터프라이즈 접근 제어를 **한빛물류의 권한 매트릭스와 SQL 정책**으로 구체화합니다. 인증 프로토콜의 세부는 [인증과 인가](/courses/fde/05-web-api-integration/02-auth)에서 이미 다루었으므로, 여기서는 조직·테넌트·데이터 수준의 설계에 집중합니다.

## 핵심 개념 1: IdP, SSO, SCIM의 역할 분담

기업 환경에는 이미 신원의 원천이 있습니다. 인사 시스템(HRIS)과 그 위의 IdP(Identity Provider, 예: Okta, Entra ID, Google Workspace)입니다. 우리 서비스는 SP(Service Provider)로서 그 신원을 받아 씁니다.

| 구성 요소 | 하는 일 | 표준 |
|---|---|---|
| IdP | 사용자 인증, MFA, 그룹·속성 제공 | OIDC, SAML 2.0 |
| SP(우리 서비스) | IdP의 assertion/token을 검증하고 세션 생성 | OIDC client, SAML SP |
| SCIM | 사용자·그룹 생성·수정·비활성화를 자동 동기화 | SCIM 2.0 (RFC 7643/7644) |
| HRIS | 입사·퇴사·부서 이동의 원천 | 벤더별 API |

**SSO는 로그인만 해결합니다.** 계정 생성과 삭제는 별개입니다. SSO만 붙이면 첫 로그인 시 계정을 자동 생성(JIT provisioning)할 수 있지만, 퇴사자 계정은 자동으로 사라지지 않습니다. 그래서 SCIM이 필요합니다.

```mermaid
sequenceDiagram
    participant H as 인사 시스템
    participant I as IdP
    participant S as 우리 서비스
    participant U as 사용자
    H->>I: 입사·부서 변경·퇴사 이벤트
    I->>S: SCIM POST/PATCH/DELETE
    S-->>I: 201/200/204
    U->>S: 로그인 시작
    S->>I: OIDC authorize (state, PKCE)
    I->>U: 인증·MFA
    I-->>S: code
    S->>I: token 요청
    I-->>S: id_token, access_token
    S->>S: 서명·iss·aud·exp 검증, 세션 생성
    S-->>U: 로그인 완료
```

설계할 때 정해야 하는 것들입니다.

- **프로토콜**: OIDC를 기본으로 하고, 고객 IdP가 SAML만 지원하면 SAML을 추가합니다. 둘 다 지원하면 유지 비용이 늘어납니다.
- **속성 매핑**: 이메일, 이름, 부서, 직무, 그룹을 어떤 클레임으로 받을지 정합니다. `email`을 계정 키로 쓸 때는 변경·재사용 가능성을 확인합니다. 가능하면 불변 ID(`sub`, `oid`)를 씁니다.
- **그룹 매핑**: IdP 그룹을 우리 역할에 매핑합니다. 예: `hanbit-ops-managers` → `ops_manager`.
- **JIT vs SCIM**: JIT만 쓰면 퇴사 처리가 약합니다. SCIM을 기본으로 하고 JIT는 보조로 씁니다.
- **로그아웃**: Single Logout 지원 여부, 세션 만료, 재인증 정책.
- **예외**: 외부 협력사·화주 사용자는 IdP에 없을 수 있습니다. 별도 초대·검증 흐름과 만료를 둡니다.

> [!WARNING]
> SSO를 붙였다고 "권한이 자동으로 맞는다"고 생각하면 안 됩니다. IdP 그룹이 잘못 매핑되면 전 직원이 관리자 역할을 받을 수도 있습니다. 그룹 매핑은 코드 리뷰와 테스트 대상입니다.

## 핵심 개념 2: RBAC로 역할을 설계합니다

RBAC(Role-Based Access Control)는 역할에 권한을 묶고, 사용자에게 역할을 부여합니다. 이해하기 쉽고 감사에 유리합니다. 문제는 **역할 팽창(role explosion)** 입니다. "대전 창고 관리자", "부산 창고 관리자", "야간 대전 창고 관리자"처럼 조합이 늘어나면 관리가 불가능해집니다.

해결책은 역할을 **직무(function)** 와 **범위(scope)** 로 분리하는 것입니다. 역할은 "무엇을 하는가"를 정하고, 범위는 "어디까지"를 정합니다.

### 한빛물류 역할·권한 매트릭스

| 역할 | 문의 조회 | 문의 응답 | 배송 상태 변경 | 리포트 | 감사 로그 | 사용자 관리 |
|---|---|---|---|---|---|---|
| `support_agent` | 자기 테넌트 | 자기 테넌트 | 아니오 | 아니오 | 아니오 | 아니오 |
| `warehouse_manager` | 자기 창고 | 자기 창고 | 자기 창고 | 자기 창고 | 아니오 | 아니오 |
| `ops_manager` | 전체 | 전체 | 조회만 | 전체 | 요약만 | 아니오 |
| `it_auditor` | 메타데이터만 | 아니오 | 아니오 | 아니오 | 읽기 | 아니오 |
| `tenant_user` | 자기 회사 | 자기 회사 | 아니오 | 자기 회사 | 아니오 | 아니오 |
| `platform_admin` | 전체 | 전체 | 전체 | 전체 | 전체 | 전체 |

표를 만들 때 지켜야 할 원칙이 있습니다.

- **기본은 거부**입니다. 권한을 명시적으로 부여하지 않으면 아무것도 못 합니다.
- **역할은 5~8개 이내**로 시작합니다. 역할이 20개를 넘으면 설계를 의심합니다.
- **직무 분리(separation of duties)**: 사용자 관리와 감사 로그 열람을 같은 역할에 주지 않습니다.
- **권한 이름은 행위 중심**으로 씁니다. `shipment:read`, `shipment:update_status`, `audit:read`.
- **범위는 데이터에 붙입니다.** `warehouse_id`, `tenant_id`를 역할이 아니라 데이터 속성으로 처리합니다.

역할 변경은 반드시 감사 대상입니다. "누가, 언제, 누구에게, 어떤 역할을, 왜" 부여했는지 남깁니다. 퇴사·부서 이동 시 역할 회수도 같은 절차로 처리합니다.

## 핵심 개념 3: ABAC로 범위를 표현합니다

RBAC만으로 "자기 창고", "자기 테넌트", "근무 중인 지역" 같은 조건을 표현하기 어렵습니다. ABAC(Attribute-Based Access Control)는 주체·리소스·환경의 속성으로 결정합니다.

- 주체 속성: `department=ops`, `warehouse=daejeon`, `clearance=internal`, `employment_status=active`
- 리소스 속성: `tenant_id=hb-0042`, `warehouse_id=daejeon-1`, `classification=confidential`
- 환경 속성: `time`, `ip_zone=corporate`, `device_trusted=true`

정책은 코드로 표현됩니다. 아래는 이해를 돕기 위한 단순화한 예시입니다. 실제로는 OPA(Open Policy Agent)의 Rego, Cedar, 또는 애플리케이션 미들웨어로 구현합니다.

```python
def can_read_shipment(user: dict, shipment: dict) -> bool:
    if user.get("status") != "active":
        return False
    if "shipment:read" not in user.get("permissions", set()):
        return False
    if user["role"] == "platform_admin":
        return True
    if user["role"] == "it_auditor":
        return False  # 감사 역할은 원문 데이터를 보지 않습니다
    if user["role"] == "tenant_user":
        return shipment["tenant_id"] == user["tenant_id"]
    # 내부 직원은 자기 창고 범위에서만
    return shipment["warehouse_id"] in user.get("warehouse_scope", set())
```

ABAC의 장점은 유연함이고, 단점은 **정책이 복잡해지고 테스트가 어려워진다**는 점입니다. 정책이 코드가 되면 단위 테스트·리뷰·버전 관리가 필요합니다. "누가 이 정책을 이해하고 승인했는가"를 추적할 수 있어야 합니다. 정책 엔진을 도입하면 감사에 유리하지만, 작은 프로젝트에서는 애플리케이션 코드와 DB 정책으로 충분할 수 있습니다.

> [!TIP]
> RBAC와 ABAC는 경쟁 관계가 아닙니다. 역할로 큰 틀을 정하고, 속성으로 범위를 좁히는 조합이 실무적입니다. "상담원 역할 + 자기 테넌트 범위"처럼 두 계층을 함께 씁니다.

## 핵심 개념 4: 행 수준 보안은 DB에서 강제합니다

애플리케이션 코드에서 `WHERE tenant_id = ?`를 빠뜨리는 실수는 언제든 일어납니다. 새 API를 추가하거나, 분석 도구가 직접 DB에 붙거나, 누군가 급하게 쿼리를 작성할 때 구멍이 생깁니다. **행 수준 보안(RLS, Row-Level Security)** 은 이 조건을 데이터베이스가 강제하게 합니다.

PostgreSQL에서는 정책을 테이블에 붙입니다.

```sql
ALTER TABLE shipment ENABLE ROW LEVEL SECURITY;
ALTER TABLE shipment FORCE ROW LEVEL SECURITY;

-- 테넌트 경계: 앱이 설정한 tenant_id와 행의 tenant_id가 같아야 합니다.
CREATE POLICY tenant_isolation ON shipment
  USING (tenant_id = current_setting('app.tenant_id', true)::uuid);

-- 내부 직원은 창고 범위를 추가로 확인합니다.
CREATE POLICY warehouse_scope ON shipment
  USING (
    current_setting('app.user_role', true) IN ('ops_manager', 'platform_admin')
    OR warehouse_id = ANY (
      string_to_array(current_setting('app.warehouse_ids', true), ',')::uuid[]
    )
  );
```

애플리케이션은 요청마다 세션 변수를 설정합니다.

```sql
BEGIN;
SET LOCAL app.tenant_id = '8f14e45f-ceea-467f-a1d0-3b0f0f9a1c2d';
SET LOCAL app.user_role = 'support_agent';
SELECT id, invoice_no, status FROM shipment WHERE invoice_no = 'HB-2026-004821';
COMMIT;
```

주의할 점이 있습니다.

- `SET LOCAL`은 트랜잭션 안에서만 유효합니다. 커넥션 풀을 쓴다면 요청마다 설정하고, 요청이 끝나면 초기화합니다. 설정이 새어 나가면 다른 테넌트의 데이터가 보입니다.
- 테이블 소유자나 `BYPASSRLS` 권한을 가진 역할은 정책을 우회합니다. 애플리케이션 계정에 그런 권한을 주지 않습니다.
- `FORCE ROW LEVEL SECURITY`를 켜서 테이블 소유자에게도 정책을 적용합니다.
- 정책이 없으면 기본적으로 모든 행이 보이지 않아야 합니다. `USING (true)` 같은 정책을 실수로 만들지 않습니다.
- 뷰·구체화 뷰·외부 테이블에도 같은 경계를 적용합니다. RLS를 켠 테이블을 그대로 노출하는 뷰는 위험합니다.

RLS는 강력하지만 만능이 아닙니다. 애플리케이션에서도 리소스 소유권을 확인하고, DB에서는 최후의 방어선으로 겁니다. **이중 방어**가 원칙입니다.

## 핵심 개념 5: 감사 로그를 설계합니다

감사 로그(audit log)는 "누가 무엇을 했는가"를 증명하는 기록입니다. 디버깅용 애플리케이션 로그와 목적이 다릅니다. 애플리케이션 로그는 회전·삭제되지만, 감사 로그는 **변조되지 않고 정해진 기간 보존**되어야 합니다.

### 남길 필드

| 필드 | 예시 | 이유 |
|---|---|---|
| event_id | UUID | 중복 제거·추적 |
| timestamp | 2026-12-12T09:31:22Z | 시간순 재구성 |
| actor | `user:kim@hanbit`, `service:billing-batch` | 주체 식별 |
| tenant / scope | `tenant=hb-0042`, `warehouse=daejeon-1` | 테넌트 경계 확인 |
| action | `shipment.read`, `role.grant` | 행위 |
| resource | `shipment:HB-2026-004821` | 대상 |
| result | `allow` / `deny` | 성공·실패 |
| reason | `policy=warehouse_scope` | 거부 사유 |
| source | IP, user agent, request_id | 경로 추적 |
| sensitivity | `pii`, `confidential` | 접근 등급 |

개인정보 자체는 감사 로그에 남기지 않습니다. 리소스 ID와 메타데이터만 남기고, 필요하면 별도 매핑으로 조회합니다. 로그에 이름·전화번호를 넣으면 감사 로그가 새로운 유출 지점이 됩니다.

### 보존과 무결성

- 보존 기간은 계약과 법령으로 정합니다. 예: 1년, 3년, 7년. 한빛물류는 1년을 요구했습니다.
- 삭제·수정 권한을 분리합니다. 애플리케이션은 append만 하고, 운영자도 임의로 지울 수 없게 합니다.
- 무결성 확인을 위해 해시 체인, WORM 저장소, 또는 외부 SIEM 전송을 사용합니다.
- 접근 자체를 감사합니다. "감사 로그를 누가 열람했는가"도 기록합니다.
- 시계를 동기화합니다(NTP). 시간대는 UTC로 통일하고 화면에서 변환합니다.
- 알림을 붙입니다. 권한 거부 급증, 야간 대량 조회, 관리자 역할 부여는 즉시 알립니다.

> [!IMPORTANT]
> 감사 로그는 "나중에 보려고 쌓는 것"이 아니라 **이상 행위를 실시간으로 감지하는 시스템**입니다. 기록만 하고 알림이 없으면 OWASP A09(로깅·알림 실패)에 해당합니다.

## 핵심 개념 6: 멀티테넌시와 격리 모델

한빛물류의 서비스를 다른 물류사에도 판매한다고 가정해 봅시다. 테넌트 격리 방식은 세 가지로 나뉩니다.

| 모델 | 구조 | 장점 | 단점 | 적합한 경우 |
|---|---|---|---|---|
| Silo | 고객별 DB·인프라 | 강한 격리, 규제 대응 | 비용·운영 부담 | 대기업, 민감 데이터 |
| Pool | 공유 DB, `tenant_id` 컬럼 | 효율적, 빠른 온보딩 | 격리 사고 시 영향 큼 | 중소 고객 다수 |
| Bridge | 공유 인프라, 고객별 스키마/DB | 중간 수준 격리 | 마이그레이션 복잡 | 성장 단계 |

어떤 모델이든 **모든 쿼리에 테넌트 조건**이 들어가야 합니다. Pool 모델에서는 RLS와 애플리케이션 필터를 모두 적용하고, 교차 테넌트 접근 테스트를 자동화합니다. 캐시 키, 파일 경로, 검색 인덱스, 큐 메시지에도 테넌트를 붙입니다. "DB는 격리했는데 S3 경로가 `uploads/invoice.pdf`로 공유된다" 같은 사고가 흔합니다.

노이지 네이버(noisy neighbor)도 고려합니다. 한 테넌트의 대량 작업이 다른 테넌트의 응답 시간을 망치지 않도록 큐 분리, 요청 제한, 리소스 쿼터를 둡니다. LLM 호출은 특히 비용과 지연이 크므로 테넌트별 예산·동시성 제한이 필요합니다.

## 핵심 개념 7: 일시적 관리자 접근과 비상 계정

"장애 대응을 위해 관리자 권한이 필요하다"는 요구는 정당합니다. 하지만 상시 관리자 계정은 가장 큰 위험입니다. 해법은 **일시적 접근(JIT, just-in-time)** 입니다.

- 요청 → 승인 → 제한된 시간(예: 60분) 동안 역할 부여 → 자동 회수.
- 승인자와 요청자를 분리합니다(자기 승인 금지).
- 부여·사용·회수 모두 감사 로그에 남깁니다.
- 사용 중에는 화면 녹화·세션 기록·추가 MFA를 요구할 수 있습니다.
- 긴급 시 승인을 건너뛰는 **break-glass** 계정은 따로 두고, 사용 시 즉시 경보를 울립니다. 비밀은 봉인된 저장소에 두고, 사용 후 회전합니다.

```mermaid
flowchart TD
    A[요청: 대전 창고 배치 오류] --> B{승인자 검토}
    B -- 승인 --> C[60분 관리자 역할 부여]
    B -- 거부 --> D[사유 기록·종료]
    C --> E[작업 수행·세션 기록]
    E --> F[자동 회수]
    F --> G[감사 로그·회고]
    C -.긴급.-> H[break-glass 사용]
    H --> I[즉시 경보·사후 승인]
    I --> G
```

비상 계정은 "아무도 모르는 뒷문"이 아니라 **알려진, 통제된, 기록되는 문**이어야 합니다. 비밀번호를 여러 명이 나눠 갖는 방식은 누가 사용했는지 알 수 없으므로 피합니다. 개인별 비상 계정 + 승인 기록이 낫습니다.

## 실무에서는

### SSO 출시 체크리스트

- [ ] IdP 메타데이터(issuer, client_id, 인증서)를 환경별로 분리했다
- [ ] `redirect_uri`를 정확히 등록하고 와일드카드를 쓰지 않았다
- [ ] `state`·PKCE·nonce를 검증한다
- [ ] id_token의 서명·iss·aud·exp를 검증한다
- [ ] 이메일이 아니라 불변 ID로 계정을 연결한다
- [ ] IdP 그룹 → 역할 매핑 표를 리뷰받았다
- [ ] SCIM 생성·수정·비활성화를 테스트했다
- [ ] 퇴사 이벤트 후 세션·토큰이 즉시 무효화되는지 확인했다
- [ ] MFA·세션 만료·재인증 정책을 합의했다
- [ ] 로그인 실패·권한 거부·역할 변경이 감사 로그에 남는다
- [ ] 지원 담당자의 계정 가장(impersonation)에 승인·기록이 있다
- [ ] IdP 장애 시 비상 로그인 절차가 문서화되어 있다

### 자주 놓치는 권한 상승 경로

| 경로 | 위험 | 통제 |
|---|---|---|
| CSV 내보내기 | 전체 테넌트 데이터 유출 | 내보내기 권한 분리, 행 수 제한, 워터마크 |
| BI 도구 직접 연결 | RLS 우회 | 전용 읽기 계정, 뷰 기반 접근 |
| 지원 담당자 가장 | 무단 열람 | 티켓 연결, 승인, 세션 기록 |
| API 토큰 | 장기 유효, 공유 | 짧은 만료, 스코프, 회전 |
| 테스트 환경 | 운영 데이터 복사 | 익명화, 접근 제한 |
| 알림·이메일 | 본문에 PII | 마스킹, 링크만 발송 |

### 설계 리뷰에서 받는 질문

- "창고 관리자가 다른 창고 ID를 URL에 넣으면 어떻게 됩니까?"
- "퇴사자가 발급받은 API 토큰은 언제 만료됩니까?"
- "감사 로그를 운영자가 삭제할 수 있습니까?"
- "화주 A가 화주 B의 송장 번호를 추측하면 어떻게 됩니까?"
- "관리자 권한은 누가 승인하고, 언제 회수됩니까?"

답은 코드와 테스트로 준비합니다. "권한 검사를 합니다"가 아니라 "API와 RLS 양쪽에서 tenant_id를 검사하고, 교차 테넌트 접근 테스트 12건이 CI에서 돌아갑니다"라고 말할 수 있어야 합니다.

## 정리

- SSO는 인증, SCIM은 계정 생애 주기, RBAC/ABAC는 권한, RLS는 행 격리, 감사 로그는 증명을 담당합니다. 다섯 가지가 함께 있어야 합니다.
- 역할은 직무와 범위로 분리하고, 기본 거부·직무 분리·행위 중심 이름을 지킵니다.
- ABAC 정책은 코드이므로 테스트·리뷰·버전 관리가 필요합니다.
- 행 수준 보안은 애플리케이션 필터의 실수를 막는 최후의 방어선입니다. 커넥션 풀의 세션 변수 초기화를 꼭 확인합니다.
- 감사 로그는 변조 방지·보존·알림까지 설계합니다. 개인정보 원문은 남기지 않습니다.
- 멀티테넌시는 DB뿐 아니라 캐시·파일·검색·큐까지 격리합니다.
- 관리자 권한은 JIT로, 비상 계정은 기록되는 방식으로 운영합니다.

## 다음 강의 예고

접근 제어를 갖추면 고객 보안팀의 **심사**가 기다립니다. [보안 심사 통과하기](/courses/fde/09-security-enterprise/04-security-review)에서는 보안 질문지 답변 전략, 위협 모델링(STRIDE), 아키텍처 리뷰 준비, 증적 수집, DPA·SCC·보안 부속서에서 엔지니어가 알아야 할 조항을 다룹니다.

## 더 읽을거리

- [RFC 7643 — SCIM Core Schema](https://www.rfc-editor.org/rfc/rfc7643)
- [RFC 7644 — SCIM Protocol](https://www.rfc-editor.org/rfc/rfc7644)
- [OpenID Connect Core 1.0](https://openid.net/specs/openid-connect-core-1_0.html)
- [PostgreSQL — Row Security Policies](https://www.postgresql.org/docs/current/ddl-rowsecurity.html)
- [NIST SP 800-162 — Guide to ABAC](https://csrc.nist.gov/pubs/sp/800/162/upd2/final)
- [OWASP Authorization Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html)
