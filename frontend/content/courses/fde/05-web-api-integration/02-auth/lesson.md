---
title: "인증과 인가: API 키, OAuth2, JWT, SSO"
summary: "고객 시스템과 연결할 때 반드시 마주치는 인증·인가를 정리합니다. API 키를 안전하게 보관·회전하는 법, OAuth2의 권한 부여 흐름과 스코프, JWT의 구조와 서명·만료·대상 검증, OIDC/SAML 기반 SSO와 서비스 계정의 최소 권한까지 실습 코드로 익힙니다."
duration: 60
level: 중급
tags: [auth, oauth2, jwt, api-key, oidc, saml, security]
requiresKey: false
objectives:
  - 인증(authentication)과 인가(authorization)를 구분하고 API 키의 위험을 설명할 수 있다
  - OAuth2의 authorization code + PKCE와 client credentials 흐름을 상황에 맞게 고를 수 있다
  - JWT의 헤더·페이로드·서명과 exp·aud·iss 검증을 코드로 확인할 수 있다
  - OIDC/SAML SSO와 서비스 계정의 역할·스코프·최소 권한을 설명할 수 있다
  - 토큰 저장·회전·폐기·로깅에서 흔한 보안 실수를 피할 수 있다
---

## 왜 필요한가요?

고객이 "주문 API를 붙여 주세요"라고 했습니다. 담당자가 API 키를 메신저로 보냈고, 개발자는 편하다는 이유로 프런트엔드 코드에 키를 넣었습니다. 며칠 뒤 키가 공개 저장소에 올라갔고, 고객 시스템에 알 수 없는 요청이 쏟아졌습니다. 또 다른 프로젝트에서는 JWT를 `decode`만 하고 서명을 검증하지 않아, 누구나 `sub`를 바꾼 토큰으로 관리자 API를 호출할 수 있었습니다.

인증(authentication)은 **누구인지** 확인하는 것이고, 인가(authorization)는 **무엇을 해도 되는지** 결정하는 것입니다. 둘을 섞으면 "로그인했으니 모든 API를 호출할 수 있다" 같은 구멍이 생깁니다. 이 강의는 API 키, OAuth2, JWT, SSO를 **검증 가능한 코드**와 함께 정리합니다.

## 핵심 개념 1: API 키

API 키는 가장 단순한 인증 수단입니다. 서버가 발급한 비밀 문자열을 요청 헤더에 넣습니다.

```http
GET /api/orders HTTP/1.1
Authorization: Bearer hb_live_7f3c2a1e...
```

- **헤더에 넣습니다.** URL 쿼리(`?api_key=...`)는 프록시·브라우저 기록·로그에 남기 쉽습니다.
- **서버에는 해시로 저장합니다.** 원문 키를 DB에 저장하면 유출 시 그대로 악용됩니다. 키 앞부분(prefix)만 식별용으로 남기고, 나머지는 SHA-256 같은 해시로 저장합니다.
- **한 번만 보여 줍니다.** 발급 직후 화면에 한 번 표시하고, 잊으면 재발급합니다.
- **회전과 폐기가 가능해야 합니다.** 키마다 이름·스코프·만료·마지막 사용 시각을 기록하고, 의심되면 즉시 폐기합니다.
- **권한을 최소화합니다.** 읽기 전용 키와 쓰기 키를 분리하고, 서비스별로 키를 나눕니다.

> [!WARNING]
> API 키를 프런트엔드 번들, 모바일 앱, 공개 저장소, 로그, 스크린샷에 넣지 않습니다. 브라우저에서 호출해야 한다면 백엔드 프록시를 두고, 키는 서버에만 둡니다. 키가 노출됐다고 생각되면 **회전이 아니라 폐기**가 먼저입니다.

▶ 오른쪽 IDE의 `examples/03_api_key_hash.py`를 실행해 보세요. 키를 발급하고 prefix와 SHA-256 해시만 저장한 뒤, `hmac.compare_digest`로 올바른 키와 틀린 키를 구분하는 과정을 볼 수 있습니다.

## 핵심 개념 2: OAuth2의 큰 그림

OAuth2는 비밀번호를 공유하지 않고 **제한된 권한의 토큰**을 발급하는 프레임워크입니다. 등장인물은 네 명입니다.

- **리소스 소유자**: 데이터의 주인(사용자).
- **클라이언트**: 우리 애플리케이션.
- **권한 서버**: 토큰을 발급하는 곳.
- **리소스 서버**: 실제 API.

### Authorization Code + PKCE

사용자가 브라우저에서 로그인하고, 우리 앱이 사용자 대신 API를 호출하는 흐름입니다.

```mermaid
sequenceDiagram
    participant U as 사용자
    participant C as 클라이언트
    participant A as 권한 서버
    participant R as 리소스 서버
    U->>C: 로그인 시작
    C->>A: /authorize + client_id, redirect_uri, scope, code_challenge
    A->>U: 로그인·동의 화면
    U->>A: 승인
    A->>C: redirect_uri?code=...
    C->>A: /token + code, code_verifier
    A-->>C: access_token, refresh_token, expires_in
    C->>R: Authorization: Bearer access_token
    R-->>C: 보호된 리소스
```

- **PKCE**(Proof Key for Code Exchange)는 공개 클라이언트(SPA·모바일)에서 코드 가로채기를 막습니다. `code_verifier`의 해시를 `code_challenge`로 보내고, 토큰 교환 때 원문을 보냅니다.
- `redirect_uri`는 사전 등록한 값과 정확히 일치해야 합니다. 와일드카드는 피합니다.
- `state` 파라미터로 CSRF를 방지합니다.

### Client Credentials

사용자 없이 서비스끼리 호출하는 흐름입니다. 배치·백엔드 통합에 씁니다.

```http
POST /oauth/token
Content-Type: application/x-www-form-urlencoded

grant_type=client_credentials&client_id=...&client_secret=...&scope=orders:read
```

응답의 `access_token`을 API에 Bearer로 보냅니다. `client_secret`은 서버의 비밀 저장소에 두고, 절대 브라우저에 노출하지 않습니다.

> [!NOTE]
> Implicit grant와 Resource Owner Password Credentials는 현대적인 공개 클라이언트에서 권장되지 않습니다. 사용자 로그인에는 Authorization Code + PKCE, 서비스 간에는 Client Credentials를 기본으로 검토합니다.

▶ 오른쪽 IDE의 `examples/02_oauth_client_credentials.py`를 실행해 보세요. MockTransport로 토큰 엔드포인트를 흉내 내어 client credentials 요청·응답을 확인하고, 받은 토큰을 Bearer로 보냈을 때와 보내지 않았을 때의 401 차이를 볼 수 있습니다.

## 핵심 개념 3: JWT의 구조와 검증

JWT는 `header.payload.signature` 세 부분을 base64url로 인코딩한 토큰입니다.

```text
eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.
eyJzdWIiOiJ1c2VyLTQyIiwiYXVkIjoiaGFuYml0LWFwaSIsImlzcyI6Imh0dHBzOi8vYXV0aC5leGFtcGxlIiwiZXhwIjoxNzgwMDAwMDAwfQ.
signature
```

- **헤더**: 알고리즘(`alg`)과 타입. `alg: none`을 허용하면 안 됩니다.
- **페이로드**: 클레임. `sub`(주체), `aud`(대상), `iss`(발급자), `exp`(만료), `iat`(발급 시각), `nbf`(이전 사용 불가), `jti`(토큰 ID), `scope` 등.
- **서명**: 헤더와 페이로드를 비밀 키로 서명한 값. 서명이 맞아야 내용을 신뢰할 수 있습니다.

검증 순서는 다음과 같습니다.

1. 허용된 알고리즘만 사용합니다. 토큰 헤더의 `alg`를 그대로 믿지 않습니다.
2. 서명을 검증합니다. 공개키(JWKS) 또는 대칭 키를 사용합니다.
3. `exp`·`nbf`를 확인합니다. 약간의 시계 오차(clock skew)를 허용할 수 있습니다.
4. `aud`가 우리 API인지, `iss`가 신뢰하는 발급자인지 확인합니다.
5. 필요한 스코프·역할이 있는지 확인합니다.

> [!CAUTION]
> JWT를 `base64`로 디코드해서 페이로드만 읽는 것은 **검증이 아닙니다.** 누구나 페이로드를 바꿀 수 있습니다. `jwt.decode(token, key, algorithms=[...], audience=..., issuer=...)`처럼 서명과 클레임을 함께 검증해야 합니다.

토큰은 **짧게** 발급하고, refresh token으로 갱신합니다. 로그아웃·권한 변경·비밀번호 변경 시 폐기(revocation) 정책을 둡니다. JWT는 기본적으로 상태가 없어서, 발급 후 즉시 무효화하려면 블록리스트나 짧은 만료를 함께 씁니다.

▶ 오른쪽 IDE의 `examples/01_jwt.py`를 실행해 보세요. 정상 토큰을 검증하고, 대상(aud)이 다른 토큰·만료된 토큰·서명을 변조한 토큰이 각각 어떤 예외로 거부되는지 확인할 수 있습니다.

### HS256, RS256, JWKS

JWT 서명 알고리즘은 크게 대칭 키와 공개키로 나뉩니다.

- **HS256**: 하나의 비밀 키로 서명과 검증을 모두 합니다. 구현이 간단하지만, 검증하는 모든 서비스가 같은 비밀을 알아야 하므로 유출 범위가 넓습니다. 단일 서비스·내부 테스트에 적합합니다.
- **RS256/ES256**: 개인 키로 서명하고 공개 키로 검증합니다. 권한 서버만 개인 키를 가지고, 리소스 서버는 공개 키(JWKS)만 받습니다. 여러 서비스가 토큰을 검증하는 환경에 적합합니다.
- **JWKS**: 공개 키를 JSON으로 제공하는 엔드포인트입니다. `kid`(키 ID)로 키를 고르고, 키가 회전해도 여러 키를 동시에 게시할 수 있습니다.

검증 코드는 토큰 헤더의 `alg`를 그대로 신뢰하지 말고, **서버가 허용한 알고리즘 목록**을 넘겨야 합니다. `alg: none`이나 예상 밖의 알고리즘으로 서명 검증을 우회하는 공격을 막기 위해서입니다.

## 핵심 개념 4: OIDC와 SAML, 기업 SSO

OIDC(OpenID Connect)는 OAuth2 위에 **사용자 신원**을 얹은 표준입니다. 로그인 후 `id_token`(JWT)과 `userinfo` 엔드포인트로 사용자 정보를 받습니다. 웹·모바일 로그인에서 널리 쓰입니다.

SAML 2.0은 기업 SSO에서 여전히 많이 쓰입니다. IdP(Identity Provider)가 서명한 XML assertion을 SP(Service Provider)가 검증합니다. OIDC보다 오래됐고 XML 서명·암호화 설정이 복잡하지만, 많은 엔터프라이즈 고객이 요구합니다.

SSO를 붙일 때 확인할 항목은 다음과 같습니다.

- **프로토콜**: OIDC인지 SAML인지, 지원 IdP 목록.
- **속성 매핑**: 이메일·이름·부서·역할이 어떤 클레임/속성으로 오는지.
- **계정 연결**: 기존 계정과 어떻게 연결할지(이메일 기준은 위험할 수 있음).
- **프로비저닝**: SCIM으로 사용자 생성·비활성화를 자동화할지.
- **로그아웃**: Single Logout 지원 여부.
- **보안**: 서명 검증, audience/recipient 제한, 재전송 방지, 시계 오차.

> [!IMPORTANT]
> SSO는 "로그인 버튼"이 아니라 **신원과 권한의 원천**입니다. IdP의 그룹·역할을 우리 서비스의 권한에 매핑하고, 퇴사·부서 이동 시 권한이 즉시 줄어드는지 확인해야 합니다.

## 핵심 개념 5: 서비스 계정과 최소 권한

서비스 계정은 사람이 아닌 애플리케이션·배치가 쓰는 계정입니다.

- 서비스별로 계정을 분리하고, 이름에 용도를 적습니다.
- 필요한 스코프만 부여합니다. 읽기 배치는 쓰기 권한이 필요 없습니다.
- 비밀은 환경 변수 파일이 아니라 **비밀 관리자**(Vault, AWS Secrets Manager, GCP Secret Manager 등)에 둡니다.
- 정기적으로 회전하고, 마지막 사용 시각과 실패한 인증을 모니터링합니다.
- 퇴사·프로젝트 종료 시 즉시 비활성화합니다.

인가 모델은 역할 기반(RBAC)과 속성 기반(ABAC)으로 나눌 수 있습니다. RBAC는 `admin`, `analyst`, `viewer`처럼 역할로 권한을 묶고, ABAC는 부서·지역·데이터 소유자 같은 속성으로 세밀하게 결정합니다. 멀티테넌트 서비스라면 **테넌트 경계**를 항상 확인해야 합니다. 같은 `order_id`라도 다른 고객의 주문에 접근하면 안 됩니다.

### 인가 모델: RBAC, ABAC, 테넌트 경계

인증이 끝났다고 접근이 허용되는 것은 아닙니다. 인가는 다음 질문에 답합니다.

- 이 사용자가 이 리소스에 이 행위를 할 수 있는가?
- 이 서비스 계정이 이 테이블의 이 범위를 읽을 수 있는가?
- 이 요청이 우리 테넌트의 데이터인가?

**RBAC(역할 기반 접근 제어)** 는 `admin`, `analyst`, `viewer`처럼 역할에 권한을 묶습니다. 구현이 쉽고 이해하기 쉽지만, "자기 부서 주문만" 같은 세밀한 조건은 역할만으로 표현하기 어렵습니다.

**ABAC(속성 기반 접근 제어)** 는 사용자·리소스·환경의 속성으로 결정합니다. 예를 들어 `order.region == user.region`이고 `user.department == "물류"`일 때만 허용합니다. 유연하지만 정책이 복잡해지고 테스트가 어려워집니다.

**테넌트 경계**는 멀티테넌트 서비스의 핵심입니다. 같은 `order_id`라도 고객사가 다르면 다른 데이터입니다. 모든 쿼리에 `tenant_id` 조건을 넣고, ORM·쿼리 빌더에서 자동으로 적용되게 하며, 교차 테넌트 접근을 테스트합니다. 관리자 도구도 예외가 아닙니다.

> [!CAUTION]
> 권한 검사를 UI에서만 하면 API를 직접 호출해 우회할 수 있습니다. 서버의 모든 엔드포인트에서 **리소스 소유권과 테넌트**를 확인하고, 목록 API에는 필터를 강제합니다.

## 실무에서는

**비밀을 코드와 로그에서 분리합니다.** `.env`는 로컬 개발용이고, 운영은 비밀 관리자·IAM 역할을 씁니다. 로그에 `Authorization` 헤더, 토큰, API 키를 남기지 않도록 마스킹합니다.

**토큰 수명과 갱신을 설계합니다.** access token은 짧게(분~시간), refresh token은 길게 두되 회전·폐기를 지원합니다. 갱신 실패 시 사용자를 로그아웃시키고, 무한 재시도를 막습니다.

**스코프를 실제 권한으로 검사합니다.** 토큰에 `orders:read`가 있어도 해당 주문이 그 사용자의 것인지 확인해야 합니다. 인증과 인가를 함께 봅니다.

**오류를 구분합니다.** 401은 인증 실패(토큰 없음·만료·서명 오류), 403은 인가 실패(권한 없음)입니다. 401에 403을 쓰면 클라이언트가 토큰 갱신을 하지 않아 장애가 길어집니다.

예를 들어 토큰이 만료됐으면 `401 Unauthorized`와 `WWW-Authenticate: Bearer error="invalid_token"`을, 로그인은 됐지만 남의 주문을 조회하려 하면 `403 Forbidden`을 돌려줍니다. 클라이언트는 401을 받으면 토큰 갱신을 시도하고, 403을 받으면 사용자에게 권한이 없다고 알립니다. 두 경우를 같은 코드로 처리하면 무한 갱신 루프나 잘못된 재로그인 화면이 생깁니다.

**감사 로그를 남깁니다.** 누가, 언제, 어떤 토큰/키로, 어떤 리소스에 접근했는지 기록합니다. 토큰 원문은 남기지 않고 `jti`·키 prefix·요청 ID를 남깁니다.

배포 전에는 다음을 점검합니다.

| 점검 | 확인할 것 |
|---|---|
| 비밀 저장 | 코드·이미지·로그에 키가 없는가? 비밀 관리자를 쓰는가? |
| 키 회전 | 폐기·재발급 절차와 담당자가 있는가? |
| 토큰 수명 | access token이 짧고 refresh 정책이 있는가? |
| 검증 | alg·서명·exp·aud·iss를 모두 확인하는가? |
| 인가 | 리소스 소유권·테넌트·스코프를 확인하는가? |
| 전송 | HTTPS만 허용하고, 토큰을 URL에 넣지 않는가? |
| 로그 | Authorization 헤더와 쿼리 키를 마스킹하는가? |
| 감사 | 인증 실패·권한 거부·키 사용 이력을 남기는가? |

**인증 흐름을 문서화합니다.** 어떤 클라이언트가 어떤 grant를 쓰고, 토큰 수명·스코프·갱신·폐기·키 회전이 어떻게 되는지 그림 한 장으로 정리합니다. 장애 때 "토큰이 왜 만료됐지"를 추적하려면 발급자·대상·클라이언트 ID·요청 ID가 로그에 남아 있어야 합니다.

**토큰을 어디에 저장할지도 설계입니다.** 브라우저에서는 `HttpOnly`·`Secure`·`SameSite` 쿠키가 XSS로 토큰을 읽히는 위험을 줄입니다. `localStorage`는 편하지만 XSS에 노출되기 쉽고, URL·로그에 남기지 않도록 주의합니다. 모바일은 OS의 키체인/키스토어를, 서버는 메모리나 비밀 관리자를 사용합니다. 저장 위치가 바뀌면 CSRF·CORS·로그아웃 설계도 함께 바뀝니다.

**흔한 실수**를 정리합니다.

- API 키를 프런트엔드·공개 저장소에 넣습니다.
- JWT를 서명 검증 없이 디코드만 합니다.
- `alg: none`을 허용합니다.
- `aud`·`iss`를 확인하지 않아 다른 서비스의 토큰을 받아들입니다.
- 토큰을 URL에 넣어 로그·Referer에 남깁니다.
- 서비스 계정에 관리자 권한을 줍니다.
- 401과 403을 혼용합니다.

## 정리

- 인증은 신원, 인가는 권한입니다. API 키는 단순하지만 노출·회전·최소 권한을 관리해야 합니다.
- OAuth2는 Authorization Code + PKCE(사용자)와 Client Credentials(서비스)를 기본으로 검토합니다.
- JWT는 헤더·페이로드·서명으로 구성되고, 알고리즘·서명·exp·aud·iss를 모두 검증해야 합니다.
- OIDC/SAML SSO는 신원과 권한의 원천이므로 속성 매핑·프로비저닝·로그아웃·테넌트 경계를 확인합니다.
- 비밀은 비밀 관리자에, 토큰은 짧게, 권한은 최소로, 로그에는 원문 없이 요청 ID와 메타데이터만 남깁니다. 모든 인증 트래픽은 HTTPS로 보호합니다.

## 다음 강의 예고

다음 강의 [FastAPI로 서비스 만들기](/courses/fde/05-web-api-integration/03-fastapi-service)에서는 이 인증 개념을 실제 API에 붙입니다. 라우팅, pydantic 검증, 의존성 주입, 오류 응답, TestClient 테스트로 주문 API를 만듭니다.

## 더 읽을거리

- [OAuth 2.0 Security Best Current Practice](https://datatracker.ietf.org/doc/html/draft-ietf-oauth-security-topics)
- [RFC 7519 — JSON Web Token](https://www.rfc-editor.org/rfc/rfc7519)
- [OpenID Connect Core](https://openid.net/specs/openid-connect-core-1_0.html)
