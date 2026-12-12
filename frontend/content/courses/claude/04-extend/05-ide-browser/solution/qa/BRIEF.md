# orders UI 브라우저 검증 브리프

## 환경

- 개발 서버: `pnpm dev`
- 주소: http://localhost:3000
- 계정: qa-user@example.test
- 뷰포트: 1280x800

## 시나리오 1: pending 필터

- 시작 URL: /orders
- 단계
  1. 상태 필터를 연다.
  2. pending 을 고른다.
  3. 적용을 누른다.
- 확인
  - `data-testid="order-row"` 가 2개다.
  - `data-testid="order-status"` 가 모두 pending 이다.
- 증거: 스크린샷을 reports/screens/ 에 남기고 콘솔 로그를 수집한다.

## 시나리오 2: 빈 상태

- 시작 URL: /orders?status=refunded
- 단계
  1. 페이지를 연다.
  2. 새로고침한다.
  3. 필터 값을 확인한다.
- 확인
  - `data-testid="empty-state"` 가 보인다.
  - 콘솔에 오류가 없다.
- 증거: 빈 상태 스크린샷과 콘솔 로그를 남긴다.

## 시나리오 3: 결제 버튼 비활성

- 시작 URL: /orders/A-1002
- 단계
  1. 주문 상세를 연다.
  2. 상태 배지를 확인한다.
  3. 결제 버튼을 찾는다.
- 확인
  - `data-testid="checkout-button"` 이 disabled 다.
  - `data-testid="order-status"` 가 pending 이다.
- 증거: 버튼 영역 스크린샷과 콘솔 로그를 남긴다.

## 공통 증거

- 스크린샷: reports/screens/ 아래에 시나리오 번호로 저장한다.
- 콘솔: 브라우저 콘솔의 오류·경고 전체를 텍스트로 저장한다.

## 금지

- 프로덕션 URL 을 열지 않는다.
- 실제 결제를 실행하지 않는다.
- 고객 PII 를 스크린샷에 남기지 않는다.
