# FDE 코스 — Forward Deployed Engineer 되기

- **course slug**: `fde` · **언어/런타임**: bash, Python, SQL, (일부) TypeScript · **IDE**: 있음 (M10 고객 업무 모듈은 이론+퀴즈 중심)
- **대상**: 코딩 초보자. 이 코스 하나로 "고객 현장에서 문제를 정의하고, 데이터를 연결하고, LLM/에이전트 솔루션을 만들어 배포·운영·인수인계까지 하는" 현업 FDE 수준에 도달한다.
- **설계 원칙**: FDE = (엔지니어링 폭) × (고객 문제 해결력). 깊이는 전용 코스(Python, TypeScript, RAG, CS-네트워크/DB)로 링크하되, 이 코스만으로 끊김 없이 완주할 수 있게 필요한 최소치는 모두 여기서 가르친다.
- **관통 사례**: 가상 고객 "한빛물류"(중견 물류사, 레거시 WMS·엑셀·이메일 업무). 모듈마다 같은 고객의 문제를 조금씩 풀고 M11 캡스톤에서 통합한다.
- **레슨 수**: 68

## 01-fde-role — FDE라는 직업
- `01-what-is-fde` FDE란 무엇인가 — Palantir에서 시작된 역할, 2024~2026 AI 기업(OpenAI·Anthropic 등)의 FDE 붐, "제품과 고객 사이의 마지막 1마일", 하루 일과
- `02-fde-vs-others` FDE vs SWE vs 솔루션 아키텍트 vs 컨설턴트 — 책임·산출물·평가 기준 비교, Echo/Delta 모델, 조직 내 위치
- `03-skill-map` 역량 지도와 학습 로드맵 — 기술(코드·데이터·인프라·LLM) × 고객(디스커버리·스코핑·커뮤니케이션) 매트릭스, 이 코스의 구조
- `04-working-with-ai-tools` AI 코딩 도구와 함께 일하는 법 — Claude Code 등 에이전트를 활용한 학습·개발 방식, 검증 습관, 고객 데이터와 AI 도구 사용 규칙

## 02-terminal-git — 터미널과 Git
- `01-shell-basics` 셸 첫걸음 — 터미널·셸·명령 구조, 경로, ls/cd/cat/cp/mv/rm, 도움말 읽기
- `02-files-permissions` 파일 시스템과 권한 — 리눅스 디렉터리 구조, chmod/chown, 심볼릭 링크, 찾기(find)
- `03-text-pipelines` 텍스트 처리 파이프라인 — 파이프·리다이렉션, grep/sort/uniq/cut/sed/awk, jq 로 JSON 다루기, 로그에서 답 찾기
- `04-process-env-ssh` 프로세스·환경 변수·원격 접속 — ps/kill, 환경 변수와 .env, ssh·scp·키, cron, 스크립트 작성(set -euo pipefail)
- `05-git-basics` Git 기초 — 커밋 모델(스냅샷, DAG), add/commit/log/diff, 되돌리기(restore/reset/revert)
- `06-git-collaboration` Git 협업 — 브랜치·머지·리베이스, 충돌 해결, PR 흐름, 고객 리포에서의 예절(작은 PR, 커밋 메시지)

## 03-python-fast-track — Python 속성 과정
- `01-values-control` 값·타입·제어 흐름 — 변수, 숫자·문자열·불리언, if/for/while, f-string
- `02-functions-collections` 함수와 컬렉션 — 함수, list/dict/set/tuple, 컴프리헨션, 정렬
- `03-files-json-errors` 파일·JSON·CSV·예외 — pathlib, json/csv, try/except, 지저분한 입력 방어
- `04-classes-types` 클래스·dataclass·타입 힌트 — 도메인 모델링, dataclass, Optional, pydantic 맛보기
- `05-packages-uv` 모듈·패키지·환경 — import, uv·pyproject.toml, 가상환경, 의존성 고정
- `06-testing-debugging` 테스트·디버깅·로깅 — pytest, 트레이스백 읽기, logging, 재현 가능한 버그 리포트
- `07-async-http` 비동기와 HTTP 클라이언트 — httpx, asyncio 기초, 동시 요청, 타임아웃·재시도

## 04-data-sql — 데이터와 SQL
- `01-relational-select` 관계형 모델과 SELECT — 테이블·키, WHERE/ORDER BY/LIMIT, NULL 의 함정
- `02-joins-aggregation` JOIN과 집계 — INNER/LEFT, GROUP BY/HAVING, 중복·팬아웃 문제
- `03-window-cte` 윈도 함수와 CTE — ROW_NUMBER/LAG/누적합, WITH, 재귀 CTE, 실무 리포트 쿼리
- `04-modeling-indexes` 데이터 모델링과 인덱스 — 정규화, 스타 스키마, 인덱스와 EXPLAIN, 고객 스키마 읽는 법
- `05-transactions-postgres` 트랜잭션과 Postgres 실무 — ACID, 격리 수준, upsert, 마이그레이션, 권한
- `06-messy-data` 지저분한 데이터 다루기 — pandas/Polars/DuckDB, 엑셀·CSV 인코딩, 중복·결측·단위 불일치, 프로파일링

## 05-web-api-integration — 웹·API·시스템 통합
- `01-http-rest` HTTP와 REST 해부 — 메서드·상태 코드·헤더, curl, JSON API 설계 읽기, OpenAPI
- `02-auth` 인증과 인가 — API Key, OAuth2 흐름, JWT, SSO(SAML/OIDC) 큰 그림, 서비스 계정
- `03-fastapi-service` FastAPI로 서비스 만들기 — 라우팅, pydantic 검증, 의존성 주입, 에러 응답, 테스트
- `04-integrating-apis` 외부 API 통합 — 페이지네이션, 레이트 리밋, 재시도·백오프, 멱등성, 웹훅
- `05-legacy-integration` 레거시 시스템 연동 — SFTP·CSV 드롭, SOAP/XML, DB 직접 연결, 스크린 스크래핑/RPA, 변경 데이터 캡처(CDC)
- `06-typescript-ui` TypeScript와 데모 UI 최소한 — TS 기본, React 컴포넌트, API 호출, 고객 데모용 화면을 빠르게 만드는 법

## 06-data-pipelines-ontology — 데이터 파이프라인과 온톨로지
- `01-etl-elt` ETL/ELT와 파이프라인 설계 — 배치 vs 스트리밍, 증분 적재, 멱등 파이프라인, 백필
- `02-data-quality` 데이터 품질과 계약 — 스키마 검증(pydantic/pandera), 데이터 테스트, 스키마 진화, 격리(quarantine)
- `03-orchestration` 오케스트레이션 — DAG, Airflow/Dagster/Prefect 개념, 재시도·알림, 미니 DAG 실행기 직접 만들기
- `04-entity-resolution-ontology` 엔티티 해석과 온톨로지 — 레코드 매칭·중복 제거, 객체·링크·액션 모델(Palantir Ontology 스타일), 업무 언어로 데이터 모델링
- `05-unstructured-extraction` 비정형 데이터 추출 — PDF·이메일·스캔 문서, 파싱·OCR, LLM 구조화 추출과 검증 루프

## 07-llm-engineering — LLM 애플리케이션 엔지니어링
- `01-llm-fundamentals` LLM 동작 원리 — 토큰, 컨텍스트 윈도우, 샘플링, 모델 패밀리와 선택 기준(2026)
- `02-prompt-engineering` 프롬프트 엔지니어링 실무 — 역할·맥락·예시·출력 형식, 반복 개선, 프롬프트를 코드처럼 관리
- `03-structured-output-tools` 구조화 출력과 도구 호출 — JSON 스키마, tool use 한 바퀴, 오류 복구
- `04-rag-basics` RAG 기본 — 청킹·임베딩·검색·생성, 언제 RAG가 답인가 (→ RAG 코스)
- `05-agents-mcp` 에이전트와 MCP — 에이전트 루프, 워크플로 vs 에이전트, MCP 서버로 고객 시스템 연결
- `06-context-engineering` 컨텍스트 엔지니어링 — 컨텍스트 예산, 메모리, 압축, 서브에이전트, 긴 작업 설계
- `07-evals` 평가(Evals) — 골든셋, 코드 채점·LLM 채점, 회귀 테스트, 고객과 성공 지표 합의
- `08-cost-latency` 비용·지연·신뢰성 — 프롬프트 캐싱, 배치, 스트리밍, 모델 라우팅, 폴백
- `09-guardrails-security` 가드레일과 LLM 보안 — 프롬프트 인젝션, 데이터 유출, 권한 분리, 사람 승인(HITL)

## 08-deploy-operate — 배포와 운영
- `01-linux-network-practice` 서버와 네트워크 실전 — DNS·TLS·포트·방화벽·프록시, "고객망에서 안 돼요" 디버깅 (→ CS 네트워크)
- `02-docker` Docker와 컨테이너 — 이미지·레이어, Dockerfile 모범 사례, compose, 이미지 전달
- `03-ci-cd` CI/CD — GitHub Actions, 테스트·빌드·배포 파이프라인, 환경 분리, 릴리스·롤백
- `04-cloud-basics` 클라우드 기본 — AWS/GCP/Azure 지도, IAM, VPC, 관리형 서비스 고르기, 비용
- `05-customer-environments` 고객 환경에 배포하기 — SaaS vs 고객 VPC vs 온프렘 vs 에어갭, Kubernetes·Helm 최소한, 설치 패키징
- `06-observability` 관측 가능성 — 로그·메트릭·트레이스, OpenTelemetry, LLM 트레이싱, 대시보드·알림
- `07-incident-response` 장애 대응 — 온콜, 런북, 고객 커뮤니케이션, 포스트모템

## 09-security-enterprise — 보안과 엔터프라이즈 요구사항
- `01-security-basics` 보안 기본기 — 비밀 관리, 최소 권한, OWASP Top 10, 공급망
- `02-data-governance` 데이터 거버넌스와 컴플라이언스 — PII, 마스킹, SOC 2·ISO 27001·GDPR·개인정보보호법, 데이터 레지던시, AI 규제
- `03-enterprise-access` 엔터프라이즈 접근 제어 — SSO·SCIM, RBAC/ABAC, 행 수준 보안, 감사 로그, 멀티테넌시
- `04-security-review` 보안 심사 통과하기 — 보안 질문지, 아키텍처 리뷰, 위협 모델링, DPA·계약에서 엔지니어가 알아야 할 것

## 10-working-with-customers — 고객과 일하기 (이론+퀴즈)
- `01-discovery` 디스커버리 — 고객 인터뷰, 현장 관찰, 문제 뒤의 문제 찾기, 업무 흐름 지도
- `02-scoping` 스코핑과 성공 기준 — 문제 분해, POC/파일럿 설계, 측정 가능한 성공 지표, SOW
- `03-prototyping-demo` 빠른 프로토타이핑과 데모 — 가장 위험한 가정부터, 데모 스토리, 진짜 데이터로 보여 주기
- `04-stakeholders-communication` 이해관계자와 커뮤니케이션 — 챔피언·결정권자·반대자, 주간 보고, 나쁜 소식 전하기, 기대치 관리
- `05-field-to-product` 현장을 제품으로 — 일회성 해법 vs 일반화, 제품팀에 피드백 전달, 기술 부채 판단
- `06-delivery-handover` 딜리버리 관리와 인수인계 — 리스크 관리, 문서화, 교육, 운영 이관
- `07-value-expansion` 가치 측정과 확장 — ROI 계산, 도입 확산(land & expand), 레퍼런스 만들기

## 11-capstone — 캡스톤: 한빛물류 프로젝트
- `01-discovery-scope` 디스커버리와 스코프 문서 — 인터뷰 기록에서 문제 정의서·성공 지표 만들기
- `02-data-integration` 데이터 통합 — WMS 덤프·엑셀·이메일을 하나의 모델로 (파이프라인 + 품질 검사)
- `03-agent-solution` 업무 자동화 에이전트 — RAG + 도구 호출로 배송 문의·예외 처리 자동화
- `04-evals-deploy` 평가·가드레일·배포 패키징 — 골든셋, 회귀 평가, Docker 패키징, 런북
- `05-handover-retro` 인수인계와 회고 — 운영 문서, ROI 보고, 회고
- `06-interview-prep` FDE 면접 대비 — 분해(디컴포지션) 인터뷰, 케이스, 시스템 디자인, 행동 면접

## 12-trends — 최신 트렌드
- `01-agentic-fde` 에이전트 시대의 FDE — 에이전트 배포(agentic deployment), computer use, MCP 생태계, AI가 코드를 쓰는 시대의 FDE 가치
- `02-career` FDE 커리어 — 채용 시장(2026), 성장 경로(FDE → PM·창업·솔루션 리드), 포트폴리오 만들기
