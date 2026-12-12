# 계획: 주문 목록 페이지네이션

## 목표

`GET /orders` 가 주문을 한 번에 전부 돌려주지 않고 `limit` 과 `cursor` 로 나눠 돌려주게 한다.
파라미터 없이 부르는 기존 호출은 그대로 동작해야 한다(첫 50건과 `next_cursor` 를 받는다).

## 변경할 파일

- src/orders/repository.py — `find_by_customer()` 에 limit·cursor 조건 추가
- src/orders/schemas.py — `OrderListResponse` 에 `next_cursor` 필드 추가
- src/orders/api.py — `list_orders()` 에 쿼리 파라미터와 검증 추가
- tests/orders/test_list.py — 페이지네이션 테스트 추가

## 단계

1. 실패하는 테스트부터 쓴다. 주문 120건을 만들고 첫 페이지 50건, `next_cursor` 로 다음 페이지, 마지막 페이지의 `next_cursor` 가 null 인지 검증한다. `pytest tests/orders/test_list.py` 가 새 테스트에서 실패하는지 확인한다.
2. 저장소 계층에 limit·cursor 조회를 구현한다. `created_at`, `id` 를 커서로 쓴다. `pytest tests/orders/test_list.py -k repository` 로 저장소 테스트 통과를 확인한다.
3. 스키마와 핸들러를 연결한다. limit 기본값 50, 200 초과는 422 로 거절한다. `pytest tests/orders/test_list.py` 전체 통과를 확인한다.
4. 기존 호출 호환성을 확인한다. 파라미터 없는 요청의 응답에 `items` 가 그대로 있는지 보는 테스트를 추가하고 `pytest tests/orders` 를 실행한다.
5. 정리한다. `ruff check src` 가 깨끗한지 확인하고 단계별로 커밋한다.

## 범위 밖

- 정렬 기준 변경
- `GET /orders/{id}` 등 다른 엔드포인트
- 프런트엔드·모바일 앱 수정 (별도 티켓)

## 완료 기준

- `pytest tests/orders` 가 전부 통과한다
- `ruff check src` 에 경고가 없다
- 파라미터 없이 호출한 응답이 기존 필드(`items`)를 그대로 포함한다
- 실행한 명령과 출력을 최종 보고에 붙인다
