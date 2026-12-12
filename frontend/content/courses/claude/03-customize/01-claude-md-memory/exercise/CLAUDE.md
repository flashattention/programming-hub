# orders-api 안내 (모두 꼭 읽을 것!!!)

IMPORTANT!!! 이 프로젝트는 회사의 핵심 서비스입니다. 코드를 항상 깔끔하게, 좋은 코드로 작성하세요.
IMPORTANT: 변경 사항은 적절히 테스트하세요.

## 프로젝트 구조

```
src/
├── api/
│   ├── orders/
│   ├── payments/
│   └── schemas/
├── lib/
│   └── errors.ts
├── legacy/
└── web/
tests/
```

## 사용 기술

- TypeScript 5, Node 22
- Fastify, zod, Prisma, vitest
- eslint, prettier

## 명령어

- 설치: npm install
- 테스트: npm test (pnpm test 도 됨)
- 타입 검사는 알아서 잘 돌려 주세요
- 린트: pnpm lint

## 코딩 스타일

- 코드를 적절히 포맷하세요
- 파일을 잘 정리하세요
- 에러는 src/lib/errors.ts 헬퍼로 던지기 (문자열 throw 금지)
- 금액은 정수 센트(amount_cents)로만!!! 절대로 float 금지!!!

## API 작업할 때

- 요청 본문은 src/api/schemas/ 의 zod 스키마로 검증
- 새 엔드포인트는 openapi.yaml 에 추가 (안 하면 CI 실패)

## 릴리스 절차

1. main 브랜치를 최신으로 pull
2. pnpm changeset version 실행
3. CHANGELOG.md 검토
4. 버전 커밋
5. git tag v<버전>
6. git push --tags
7. #release 채널에 공지

## 기타

- 통합 테스트 돌릴 때 DATABASE_URL 필요 (.env.example 참고)
- src/legacy/ 는 오래된 코드
- 내 로컬 DB 는 localhost:5433 에 띄워 둠
- 나는 설명을 짧게 받는 걸 선호함
- Stripe 테스트 키: STRIPE_TEST_KEY=sk_test_EXAMPLEONLY
