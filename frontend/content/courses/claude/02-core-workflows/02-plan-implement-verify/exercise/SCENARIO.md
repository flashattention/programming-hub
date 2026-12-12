# 상황

주문 서비스 `shop-orders` 의 `GET /orders` 는 고객의 주문을 전부 한 번에 돌려줍니다.
주문이 수천 건인 기업 고객에서 응답이 느려지고 타임아웃이 나기 시작했습니다.
팀은 **커서 기반 페이지네이션**을 넣기로 했습니다.

Claude 와 탐색해서 알아낸 사실

- 핸들러: `src/orders/api.py` 의 `list_orders()`
- 조회: `src/orders/repository.py` 의 `find_by_customer()` — 지금은 `ORDER BY created_at DESC` 로 전부 조회
- 응답 스키마: `src/orders/schemas.py` 의 `OrderListResponse` — 지금은 `{"items": [...]}`
- 테스트: `tests/orders/test_list.py`, 실행은 `pytest tests/orders`
- 린트: `ruff check src`
- 모바일 앱이 이 API 를 쓰고 있어서 **기존 호출(파라미터 없음)은 계속 동작해야** 합니다.

팀에서 정한 것

- 쿼리 파라미터 `limit`(기본 50, 최대 200)과 `cursor` 를 추가한다.
- 응답에 `next_cursor` 를 추가한다. 마지막 페이지에서는 `null`.
- 정렬 기준이나 다른 엔드포인트(`GET /orders/{id}` 등)는 이번에 바꾸지 않는다.
- 프런트엔드 변경은 별도 티켓이다.

# 할 일

`PLAN.md` 를 완성하세요. 이 계획서를 Claude 에게 주고 "1단계부터 진행해 주세요"라고 말할 수 있어야 합니다.
`check.py` 는 문장이 아니라 구조를 검사합니다.

- 목표: 무엇이 달라지는지 한두 문장
- 변경할 파일: 경로 목록 (2개 이상)
- 단계: 번호 목록 3개 이상. **단계마다** 그 단계가 끝났는지 확인할 명령을 `백틱` 으로 적습니다
- 범위 밖: 이번에 하지 않는 것 (1개 이상)
- 완료 기준: 전체가 끝났다고 말할 수 있는 조건 (2개 이상, 실행할 명령 포함)
