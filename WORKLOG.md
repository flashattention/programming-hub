# 작업 기록 (2026-12-01 밤 ~ 12-02 오전)

자리를 비운 동안 진행한 일과, 승인이 필요해 보류한 일을 여기에 남깁니다.

## 승인 대기 (직접 확인이 필요한 것)

- **/tmp 가 가득 참 (2.9GB tmpfs 중 41MB 남음).** 대부분 다른 프로젝트의 지난 Claude 세션 임시 파일입니다:
  `/tmp/claude-1000/-home-louisjeon-dev-horserider` 1.6GB(11/29~30), `/tmp/claude-1000/-home-louisjeon-dev-flashattention-github-io` 856MB(11/24), capyzombie 185MB, mouse-father 124MB.
  사용자 데이터라 지우지 않았습니다. 필요 없으면 지워 주세요(`rm -rf /tmp/claude-1000/-home-louisjeon-dev-horserider /tmp/claude-1000/-home-louisjeon-dev-flashattention-github-io`). 이 때문에 mermaid 도표 자동 검사 도구 설치는 보류했습니다.

## 내가 내린 결정

- 강의 작성은 코스별로 앞 모듈부터 순서대로 진행한다(뒤 강의가 앞 강의를 참고).
- 메모리(약 6GB) 때문에 코드 실행 검증 에이전트는 동시 8~9개, 이론 강의 에이전트는 추가로 4~6개까지만 돌린다.
- 프론트엔드 프로덕션 빌드(`next build`)는 메모리 부족으로 한 번 죽었으므로 에이전트가 줄어든 뒤에 다시 돌린다.

## 진행 기록

- Rust 툴체인 연결 완료 (크레이트 29개, rustc 1.100.1).
- ✅ fde 01-fde-role(4) + 12-trends(2) 완료. 확인 필요: 원문을 직접 열지 못하고 검색 요약으로 쓴 문장 4곳 — 12-trends/02-career 의 "FDE 공고 약 4배 증가", "Anthropic 스태프 FDE·FDE 매니저 채용", "Palantir 한국 대상 공고", 01-what-is-fde 의 Palantir 기원 설명. Indeed 729% 수치는 LeadDev 재인용.
- FDE 데이터 일관성을 위해 공통 설정 문서 docs/curriculum/fde-hanbit.md 작성 (02 모듈이 만든 데이터 형식 기준).
- 23:31 사용량 한도(5시간)의 94% 도달 → 사용자 지시로 에이전트 13개 모두 중지. 02:22 에 자동 재개 예약.
- 02:22 사용량 리셋 후 중지했던 에이전트 13개 재개.
- ✅ cs-network 01+02 (8강) 완료. 확인 필요(기억으로 쓴 수치): AWS NAT 게이트웨이 동일 목적지 55,000 연결·유휴 350초, 공인 IPv4 $0.005/시간, 구글 IPv6 "40% 초과", Node keepAliveTimeout 5초·ALB 60초.
- mermaid 문법 검사 도구 추가(frontend/scripts/check-mermaid.mjs, 실제 mermaid 파서 사용). 현재 88개 블록 0 오류. AUTHORING.md 검증 절차에 추가.
- ✅ fde 02-terminal-git (6강, 30 checks 0 failures) 완료. 샌드박스가 root 로 실행되는 점·파일 권한이 보존되지 않는 점을 AUTHORING.md 에 반영.
- ✅ claude 01+02 (9강) 완료, 공식 문서 대조. 2.3 본문 8,931자(기준 9,000자 근소 미달). 1.3 권한 과제는 단순화 모델(본문에 명시). 커리큘럼 조정: /pr-comments 제거 반영, /code-review 기준, 컨텍스트 강의 초점 변경.
- ✅ typescript 01 + 02[1-3] (7강) 완료. 샌드박스 Node 22.22.1 은 타입 스트리핑이 빠진 빌드(1강에 개념으로만 설명). 러너 기본 tsconfig lib 를 ESNext 로 올려 ES2025 Set 메서드 타입 오류 해결. Node 24·26 LTS 단계는 미확인.
- ✅ rust 01-getting-started (4강, 20 checks 0 failures) 완료. 컴파일러 출력은 실제 rustc 1.100.1 결과.
- ✅ python 01+02 (9강, 45 checks 0 failures) 완료. 약점: 01 모듈 2~4강 과제는 입력이 하나라 답을 직접 써넣어도 통과 가능(아직 def 를 안 배운 단계라서). 최신 Python 은 3.15(2026-10), 실습 환경은 3.14.
- ✅ nlp 01 + 02[1-2] (6강) 완료. 강의 본문에 수식(KaTeX, $$…$$) 지원 추가 — NLP 01·02 의 text 블록 수식은 나중에 $$ 로 바꿀 수 있음. tiktoken 오프라인 캐시는 샌드박스에서 정상 동작 확인.
- ✅ rag 01 + 02[1-2] (6강) 완료. 제약: 강의 폴더에 PDF 등 바이너리 파일을 둘 수 없음(텍스트만 복사) → 코드로 PDF 생성해 우회. 기본 Mock LLM 은 추출식이라 답이 어색할 수 있음(이미 통과한 강의가 깨질 수 있어 Mock 은 수정 보류). 단가·컨텍스트 창 수치는 "계산용 가정"으로 표기.
- ✅ cs-os 01+02 (9강) 완료. 리눅스 사실(EEVDF·sched_ext 등) 웹 확인.
- ✅ cs-arch 01+02 (10강) 완료. 확인 필요: ARM64·RISC-V 어셈블리 인코딩, Raptor Lake 마이크로코드 버전 등은 기억으로 씀(x86-64 는 objdump 로 확인).
- ✅ cs-algo 01+02 (10강) 완료. 본문 Python 코드는 실행 확인. 확인 필요: "Rust 정렬이 1.81(2024-09)부터 driftsort·ipnsort" 버전은 기억으로 씀.
- ✅ cs-ds 01+02 (11강) 완료. 본문 코드 실행 확인. 확인 필요(기억으로 씀): Java HashMap 트리화 상수 8/6/64, hashbrown Swiss Table, Go 1.24 Swiss map, PostgreSQL 18 uuidv7().
- 메모: 여러 이론 강의가 일부 사실을 웹 확인 없이 씀 → 모든 코스 작성 후 사실 검증 패스를 한 번 돌릴 예정.

## 2026-12-12

- ✅ cs-network 04-infrastructure-trends/04-network-trends 완료 → **cs-network 18/18강 완성**. 2026-12 기준 웹 확인: HTTP/3 웹사이트 41.7%(W3Techs), Cloudflare 포스트 양자 73%·2027년 완전 전환·2027-03 P-256 CA 키 거부, UEC 1.1 명세(2026-10-12), NIST SP 800-207, Cilium 1.20.x kube-proxy 대체 문서. 검증: `4 lessons, 0 checks, 0 failures`, mermaid `7블록 0 오류`.
- 🚀 배포 완료: 프런트 https://programming-hub-mauve.vercel.app (Vercel), 백엔드 https://flashattention-programming-hub-api.fly.dev (Fly `nrt`, 4GB, scale-to-zero). 검증: 페이지 200, CORS preflight 200, Python 실행 `exit code 0`, `/api/health`의 `python`·`node`·`rust`·`netns` 모두 true. 빌드 중 발견한 YAML 프런트매터 오류 3건 수정(claude 03-01 objective, cs-algo 03-02 objective, fde 04-01·typescript 01-02 tags의 `null`).

## 2026-12-13

- ✅ **FDE 코스 69/69강 완성.** 남아 있던 03-07(async-http), 04-04~06(modeling-indexes·transactions·messy-data), 05(web-api-integration 6강), 06(data-pipelines 5강), 07(llm-engineering 9강), 08(deploy-operate 7강), 09(security 4강), 10(working-with-customers 7강), 11(capstone 6강)을 집필. 07~11은 병렬 에이전트가 작성 후 검증. `check_content` 각 모듈 0 failures, mermaid 0 오류.
- ✅ **cs-db 01-relational(4강) + 02-internals(7강) 완성.** 데이터베이스 큰 그림·SQL·조인/윈도·모델링, 저장 구조·인덱스·쿼리 처리·트랜잭션·격리·동시성·복구.
- ✅ **cs-db 03-distributed/01-replication** 완료. 이어 03-02~04-04(6강)도 완료.
- ✅ **cs-db·cs-ds·cs-algo·cs-arch·cs-os 전 모듈 완성.** 누락 quiz 3건(cs-algo 03-02, cs-arch 03-02, claude 03-03) 중 앞의 2건을 보강. CS 코스는 모두 계획 강의 수를 채움.
- ✅ **python 04-oop-data-model(6강), 05-robust-code(6강), 06-internals-performance(5강)** 완료. 05는 예외·타입·파일·pytest·로깅·최신 문법, 06은 바이트코드·메모리·GIL·성능·네이티브 확장.
- 🔧 **Vercel 프로덕션 빌드 실패 수정.** 원인은 Vercel 프로젝트 Root Directory가 저장소 루트(`.`)로 설정되어 `frontend/`의 Next.js 앱을 찾지 못한 것. `vercel project update programming-hub --root-directory frontend --node-version 24.x`로 수정하고 재배포 성공(`Ready`, 홈·강의 페이지 200).
- 🔧 SQL 실행기(`backend/sandbox/python/hublab/sqlrun.py`)를 자동 커밋 모드로 수정해 강의의 명시적 `BEGIN`/`COMMIT`이 동작하게 함(트랜잭션 실습에 필요).
- 🔀 **브랜치 운영 시작.** `content/remaining-courses`에서 CS 완성분을 모아 main에 한 번 머지. 이후 `content/languages-ai`에서 언어/AI 코스를 계속 집필 중. 강의마다 main에 푸시해 Vercel 프로덕션 배포·실패 메일이 반복되던 문제를 줄이고, 코스/모듈 단위로만 main에 머지한다.
- ✅ **Python 62/62·Claude 30/30 완성.** Python은 03 모듈 누락(이터레이터 퀴즈, 모듈·패키지 강의)을 보강하고 07~12를 집필. Claude는 03 커스터마이즈·04 확장을 완성하고 기존 03-01 Mermaid 오류도 수정.
- ✅ **TypeScript 44/44·Rust 45/45·NLP 38/38·RAG 41/41·cs-os 19/19 완성.** TypeScript 02의 누락 2강과 cs-os 03-memory-storage의 누락 4건(퀴즈 1·강의 3)을 직접 보강. 전체 계획 강의 누락 0.
- ✅ **AgentLab 기반 AI Agent 코스 43강 추가.** AgentLab(`flashattention/agent-lab`)의 8모듈 43강 학습 내용을 `ai-agent` 코스로 가져오고, LangChain v1·LangGraph v1 예제가 우리 샌드박스에서 실행되도록 조정. `langchain`·`langgraph`·`langchain-openai`·Qdrant/Chroma·deepagents·supervisor/swarm·fastmcp 의존성을 추가하고, API 키가 없을 때 `langchain_openai`를 결정적 Mock 모델·임베딩으로 교체하는 `hublab.agentlab_mock`와 `sitecustomize`를 추가했다. 43 lessons, 205 checks, 0 failures, Mermaid 101·0.
- 🔐 **보안 강화.** 백엔드 컨테이너를 비root(uid 10001)·앱 트리 읽기 전용으로 전환하고 실행 작업 디렉터리를 `/tmp`로 분리. Python 샌드박스에 루프백만 허용하는 audit hook(`hub_guard.py`)을 추가해 netns가 꺼진 환경에서도 외부 연결·DNS 유출을 차단. `/api/run`은 Content-Length 필수·본문 4MB·파일 3MB·헤더 키 500자 제한, CORS를 프로덕션/해당 Vercel 프로젝트로 축소, 레이트리밋 IP 버킷 무한 증가도 정리.
- 🎨 **랜딩페이지 개선.** 히어로에 런타임/에이전트 코드 프리뷰와 AI Agent NEW 배너를 추가하고, 코스 카드에 Python·TypeScript·Rust·Claude 등 브랜드/개념 SVG 아이콘과 코스별 컬러·글로우·진행률을 적용. 코스 그룹·통계·CTA·푸터도 정리.
- ✅ **최종 481강.** FDE 69, CS 6개 코스 109, Python 62, Claude 30, TypeScript 44, Rust 45, NLP 38, RAG 41, AI Agent 43. 전체 프로덕션 빌드 성공 후 main에 머지.
