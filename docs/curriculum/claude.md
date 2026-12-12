# Claude 마스터 코스 — Claude Code 실무 활용

- **course slug**: `claude` · **언어/런타임**: Python(검증 스크립트·Agent SDK·MCP), bash, JSON/Markdown 설정 파일 · **IDE**: 있음
- **대상**: 개발 경험이 조금 있는 사람. Claude Code를 "가끔 쓰는 챗봇"이 아니라 개발 워크플로의 중심 도구로 쓰게 만든다.
- **설계 원칙**: 실무 사용 위주. 모든 사실은 **작성 시점의 공식 문서(code.claude.com/docs, platform.claude.com/docs)를 확인**해 쓴다. 기능·명령·설정 키는 기억에 의존하지 않는다. 샌드박스에서 Claude Code 자체를 실행할 수는 없으므로, 실습은 "설정 파일·훅 스크립트·스킬·MCP 서버·SDK 코드"를 작성하고 `check.py` 로 검증하는 형태다.
- **레슨 수**: 30

## 01-getting-started — 시작하기
- `01-claude-and-claude-code` Claude와 Claude Code — 모델 패밀리(현재 기준), Claude Code가 하는 일, 채팅과 에이전트의 차이, 사용 표면(CLI·IDE·데스크톱·웹·모바일)
- `02-install-first-session` 설치와 첫 세션 — 설치·인증·요금제, 첫 대화, 기본 명령과 단축키, /help
- `03-agent-loop-permissions` 에이전트 루프와 권한 — 도구(Read/Edit/Bash…)·권한 모드, 승인 흐름, 무엇을 맡기고 무엇을 확인할지
- `04-asking-well` 잘 요청하는 법 — 맥락·목표·검증 기준 주기, 파일/이미지/URL 참조, 나쁜 요청 고쳐 쓰기

## 02-core-workflows — 핵심 워크플로
- `01-explore-codebase` 코드베이스 탐색 — 낯선 리포 파악, 질문 패턴, 탐색을 서브에이전트에 맡기기
- `02-plan-implement-verify` 탐색 → 계획 → 구현 → 검증 — Plan 모드, 검증 가능한 목표, 작은 단계
- `03-tdd-debug-refactor` TDD·디버깅·리팩터링 — 테스트 먼저, 실패 재현, 대규모 리팩터링 전략
- `04-git-pr-review` Git·PR·코드 리뷰 — 커밋·PR 생성, 리뷰 명령, 리뷰 코멘트 반영
- `05-context-management` 컨텍스트 관리 — 컨텍스트 윈도우, /clear·/compact·resume, 긴 작업 운영법, 흔한 실패 패턴

## 03-customize — 프로젝트를 Claude에 맞추기
- `01-claude-md-memory` CLAUDE.md와 메모리 — 계층 구조, 무엇을 쓰고 무엇을 빼는가, 메모리 기능
- `02-settings-permissions` settings.json과 권한 규칙 — 설정 계층, allow/deny/ask 규칙, 환경 변수, 샌드박싱
- `03-skills-commands` Skills와 슬래시 커맨드 — SKILL.md 구조, 설명(description) 설계, 인자, 번들 스크립트
- `04-hooks` Hooks — 이벤트 종류, 입력 JSON·종료 코드, 포맷터·보호 파일·알림 훅 작성
- `05-personalize` 개인화 — 출력 스타일, 상태줄, 키 바인딩, 모델·effort 선택

## 04-extend — 확장하기
- `01-mcp` MCP — 서버 연결(stdio/HTTP), 스코프, 인증, 직접 MCP 서버 만들기
- `02-subagents` 서브에이전트 — 정의 파일, 도구 제한, 언제 위임하는가, 컨텍스트 격리
- `03-plugins` 플러그인과 마켓플레이스 — 플러그인 구조, 설치·배포, 팀 표준 패키징
- `04-parallel-work` 병렬 작업 — git worktree, 백그라운드 작업, 여러 세션·에이전트 조율
- `05-ide-browser` IDE·브라우저·데스크톱 통합 — VS Code/JetBrains, Chrome 연동, computer use

## 05-automation — 자동화
- `01-headless` 헤드리스 모드와 스크립팅 — `claude -p`, 출력 형식(json/stream-json), 파이프라인에 끼우기
- `02-github-actions-ci` GitHub Actions와 CI — PR 자동 리뷰, 이슈 → PR, 보안 설정
- `03-scheduled-cloud` 예약 작업과 클라우드 세션 — 반복 작업(/loop·schedule), 웹/클라우드 세션, 원격 제어
- `04-agent-sdk` Agent SDK — Claude Code를 라이브러리로, 커스텀 도구·권한·훅, 나만의 에이전트 만들기

## 06-claude-api — Claude API 실무
- `01-messages-api` Messages API — 요청/응답 구조, 스트리밍, 멀티모달, 토큰 계산
- `02-tool-use` 도구 사용 — 도구 정의, 루프 구현, 서버 도구(웹 검색·코드 실행 등), MCP 커넥터
- `03-caching-batch-cost` 캐싱·배치·비용 — 프롬프트 캐싱 설계, Batch API, 모델 선택과 비용 계산
- `04-thinking-structured-prompting` 사고·구조화 출력·프롬프트 — extended/adaptive thinking, 구조화 출력, Claude에 맞는 프롬프트 작성법

## 07-team-security-trends — 팀·보안·트렌드
- `01-security` 보안 — 권한 모델, 샌드박스, 프롬프트 인젝션, 비밀 보호, 감사
- `02-team-adoption` 팀 도입 — 관리형 설정, 비용·사용량 추적, 공용 CLAUDE.md·스킬·플러그인 운영, 온보딩
- `03-capstone-and-whats-next` 캡스톤과 최신 흐름 — 리포 하나를 "Claude-ready"로 만들기(CLAUDE.md+권한+훅+스킬+CI), 최근 추가 기능과 변화 따라잡는 법
