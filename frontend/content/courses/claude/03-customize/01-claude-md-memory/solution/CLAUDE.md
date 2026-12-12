# 명령
- 설치: `pnpm install` (npm·yarn 은 쓰지 않음)
- 테스트 파일 하나: `pnpm vitest run path/to/file.test.ts`
- 전체 테스트: `pnpm test`
- 타입 검사: `pnpm tsc --noEmit`
- 린트: `pnpm lint`

# 규칙
- 결제 금액은 정수 센트(`amount_cents`)로만 다룬다. 부동소수점 금액 금지
- 에러는 `src/lib/errors.ts` 의 헬퍼로 던진다. 문자열을 그대로 throw 하지 않는다
- 릴리스는 `/release` 스킬을 쓴다

# 주의
- 통합 테스트는 `DATABASE_URL` 이 필요하다. 형식은 `.env.example` 참고
- `src/legacy/` 는 운영 중이라 지우지 않는다. 단, 그 콜백 스타일을 새 코드에서 따라 하지 않는다
