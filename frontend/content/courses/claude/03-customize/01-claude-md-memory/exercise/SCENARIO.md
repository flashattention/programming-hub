# 상황: orders-api 팀의 CLAUDE.md 정리

orders-api 는 TypeScript 로 된 주문 API 서버입니다. 1년 동안 팀원들이 생각날 때마다 CLAUDE.md 에
한 줄씩 덧붙였고, 지금은 Claude 가 정작 중요한 규칙을 자주 놓칩니다. 여러분이 정리를 맡았습니다.

## 팀이 정한 사실 (이것이 기준입니다)

- 패키지 관리자는 **pnpm** 입니다. npm·yarn 명령은 쓰지 않습니다.
- 명령
  - 설치: `pnpm install`
  - 테스트 파일 하나 실행: `pnpm vitest run <파일 경로>`
  - 전체 테스트: `pnpm test`
  - 타입 검사: `pnpm tsc --noEmit`
  - 린트: `pnpm lint`
- 통합 테스트는 `DATABASE_URL` 환경 변수가 필요합니다. 값의 형식은 `.env.example` 에 있습니다.
- `src/legacy/` 는 아직 운영 중인 코드입니다. 지우면 안 되지만, 새 코드에서 그 패턴(콜백 스타일)을 따라 하면 안 됩니다.
- 결제 금액은 정수 센트(`amount_cents`)로만 다룹니다. 부동소수점 금액은 금지입니다.
- 에러는 `src/lib/errors.ts` 의 헬퍼로 던집니다. 문자열을 그대로 throw 하지 않습니다.
- **API 핸들러(`src/api/` 아래 .ts 파일)에만 해당하는 규칙**
  - 요청 본문은 `src/api/schemas/` 의 zod 스키마로 검증합니다.
  - 새 엔드포인트는 `openapi.yaml` 에 항목을 추가해야 합니다. 없으면 CI 가 실패합니다.
- 릴리스 절차(7단계)는 `/release` 스킬로 옮길 예정입니다(스킬 강의에서 다룹니다). CLAUDE.md 에서는 절차를 빼고, 필요하면 "릴리스는 `/release` 스킬을 쓴다" 한 줄만 남기세요.

## 팀과 공유하면 안 되는 것

- 김개발 님의 로컬 DB 포트(`localhost:5433`)와 "설명은 짧게" 같은 개인 취향
- Stripe 테스트 키 같은 비밀 값 — 어떤 파일에도 남기지 않습니다

## 할 일

1. `CLAUDE.md` 를 50줄 이하로 고쳐 씁니다. 제목에 "명령", "규칙", "주의" 가 들어간 구역 세 개를 둡니다.
2. API 핸들러 전용 규칙은 `.claude/rules/api.md` 로 옮기고 `paths` 프런트매터를 답니다.
3. 개인 설정은 `CLAUDE.local.md` 로 옮깁니다.
