# orders-api

## 빌드

- `pnpm install`
- `pnpm tsc --noEmit`

## 테스트

- 전체: `pnpm test`
- 단일: `pnpm vitest run src/orders/api.test.ts`
- 린트: `pnpm lint`

## 규칙

- 응답 필드 이름은 바꾸지 않는다. 모바일 앱이 의존한다.
- 금액은 정수 센트로 다룬다.
- `src/gen/` 은 생성 코드다. 직접 수정하지 않는다.
- `.env` 와 `secrets/` 는 읽거나 쓰지 않는다.

## 함정

- 통합 테스트는 `DATABASE_URL` 이 필요하다. 없으면 단위 테스트만 돈다.
- 같은 시각 주문의 정렬은 `id` 를 보조 키로 쓴다.
