---
title: "모델링과 정규화: ER 모델에서 BCNF, 반정규화까지"
summary: "업무 세계를 엔티티·관계로 그리는 ER 모델과, 함수 종속성으로 테이블을 분해하는 정규화를 배웁니다. 1NF~BCNF, 갱신·삽입·삭제 이상, 무손실 분해, 반정규화와 스타 스키마, 스키마 진화까지 한빛물류의 주문·품목 데이터로 설명합니다."
duration: 60
level: 중급
tags: [database, modeling, er-model, normalization, functional-dependency, bcnf, denormalization]
requiresKey: false
objectives:
  - 업무 요구에서 엔티티·속성·관계·카디널리티를 찾아 ER 모델을 그릴 수 있다
  - 함수 종속성으로 후보 키와 정규형 위반을 판단할 수 있다
  - 1NF·2NF·3NF·BCNF의 차이와 갱신·삽입·삭제 이상을 설명할 수 있다
  - 무손실 분해와 의존성 보존을 고려해 테이블을 나눌 수 있다
  - 반정규화·스타 스키마·스키마 진화의 trade-off를 판단할 수 있다
---

## 왜 필요한가요?

한빛물류의 WMS는 주문 품목 리포트 한 장에 모든 정보를 담아 내려줍니다. 주문마다 화주 이름·등급·주소가 반복되고, 품목마다 주문 금액이 반복됩니다. 이 표는 읽기에는 편하지만, 화주 등급을 바꾸려면 수십 행을 고쳐야 하고, 한 행을 놓치면 같은 화주가 두 등급을 갖습니다. 새 화주를 등록하려면 주문이 없는데도 가짜 행을 만들어야 하고, 마지막 주문을 지우면 화주 정보까지 사라집니다.

이런 문제를 **갱신·삽입·삭제 이상**이라고 합니다. 정규화는 "한 가지 사실은 한 곳에" 저장하도록 테이블을 나눠 이상을 없앱니다. 반대로 분석 리포트는 조인이 많아지므로, 사실과 차원을 의도적으로 펼친 **스타 스키마**를 쓰기도 합니다. 모델링은 정규화냐 반정규화냐의 이분법이 아니라 **업무의 사실과 질의 패턴**을 함께 보는 일입니다.

## 핵심 개념 1: ER 모델

ER(Entity-Relationship) 모델은 업무 세계를 엔티티와 관계로 표현합니다.

- **엔티티**: 독립적으로 식별되는 대상. Customer, Order, Product, Warehouse.
- **속성**: 엔티티의 성질. Customer.name, Order.status.
- **관계**: 엔티티 사이의 연결. Customer—places—Order.
- **카디널리티**: 1:1, 1:N, M:N.
- **선택성(optionality)**: 관계가 필수인지 선택인지. 주문은 고객이 반드시 있어야 하나? 배송은 기사가 아직 없을 수 있다.
- **약한 엔티티**: 부모 없이 독립적으로 식별되지 않는 엔티티. OrderItem은 Order에 종속됩니다.
- **연관 엔티티**: M:N 관계를 표현하는 중간 엔티티. OrderItem이 Order와 Product를 잇습니다.

```mermaid
erDiagram
    CUSTOMERS ||--o{ ORDERS : "places"
    ORDERS ||--|{ ORDER_ITEMS : "contains"
    PRODUCTS ||--o{ ORDER_ITEMS : "ordered in"
    WAREHOUSES ||--o{ SHIPMENTS : "ships from"
    ORDERS ||--o{ SHIPMENTS : "fulfilled by"
    CUSTOMERS {
        bigint id PK
        text name
        text phone
        text region
    }
    ORDERS {
        bigint id PK
        bigint customer_id FK
        text status
        bigint total_cents
        timestamptz ordered_at
    }
    ORDER_ITEMS {
        bigint order_id PK
        bigint product_id PK
        int qty
        bigint price_cents
    }
    PRODUCTS {
        bigint id PK
        text name
        bigint price_cents
    }
    WAREHOUSES {
        bigint id PK
        text name
        text region
    }
    SHIPMENTS {
        bigint id PK
        bigint order_id FK
        bigint warehouse_id FK
        text status
    }
```

ER 모델은 **업무 사람과 대화하는 도구**입니다. 테이블·컬럼 이름보다 "고객이 주문을 여러 개 할 수 있나?", "주문 하나에 배송이 여러 건일 수 있나?", "기사 배정 전 배송을 표현해야 하나?"를 먼저 확인합니다. 카디널리티를 잘못 잡으면 조인·중복·NULL이 뒤에서 꼬입니다.

## 핵심 개념 2: ER에서 관계형 스키마로

- **1:1**: 한쪽에 외래 키를 두거나, 별도 테이블로 분리합니다. 업무상 정말 1:1인지 확인합니다.
- **1:N**: N쪽(자식)에 부모 키를 둡니다. Order가 Customer를 참조합니다.
- **M:N**: 중간 테이블을 만듭니다. OrderItem이 Order와 Product를 참조하고, 수량·단가 같은 관계 속성을 가집니다.
- **약한 엔티티**: 부모 키를 복합 기본 키에 포함합니다. OrderItem의 기본 키는 `(order_id, product_id)`입니다.
- **선택 관계**: 외래 키에 NULL을 허용합니다. 배송의 `driver_id`는 배차 전 NULL일 수 있습니다.

관계 속성(주문 품목의 수량·단가)을 자식 테이블에 두는 것이 중요합니다. 주문 총액만 저장하고 품목 단가를 잃으면 나중에 재계산·환불·감사가 어렵습니다.

## 핵심 개념 3: 함수 종속성과 후보 키

**함수 종속성(functional dependency)** `X → Y`는 "X가 정해지면 Y가 유일하게 정해진다"는 뜻입니다.

- `order_id → customer_id, status, ordered_at` — 주문 하나에 고객·상태·주문 시각은 하나.
- `customer_id → name, phone, region` — 고객 하나에 이름·전화·지역은 하나.
- `order_id, product_id → qty, price_cents` — 주문·상품 조합에 수량·단가가 하나.

**후보 키**는 모든 속성을 함수적으로 결정하는 최소 속성 집합입니다. `order_id`가 후보 키이고, `(order_id, product_id)`도 OrderItem의 후보 키입니다. 후보 키 중 하나를 기본 키로 고르고, 나머지는 `UNIQUE`로 보존합니다.

```text
OrderItem(order_id, product_id, qty, price_cents)
FD: (order_id, product_id) → qty, price_cents
```

함수 종속성을 찾으면 정규형 위반이 보입니다. `order_id, product_id`가 키인데 `product_name`이 `product_id`에만 의존하면, 키의 일부에만 의존하는 **부분 종속**입니다.

## 핵심 개념 4: 1NF~BCNF

| 정규형 | 조건 | 위반 예 |
|---|---|---|
| 1NF | 모든 값이 원자적 | 한 칸에 `"P-100,P-200"` |
| 2NF | 부분 종속 없음 | 복합 키 일부에만 의존하는 열 |
| 3NF | 이행 종속 없음 | 비키 열이 다른 비키 열에 의존 |
| BCNF | 모든 결정자가 후보 키 | 후보 키가 아닌 열이 다른 열을 결정 |

- **1NF**: 반복 그룹·배열을 별도 행/테이블로 분리합니다. JSON 배열을 한 칸에 넣는 것은 DB에 따라 허용되지만, 관계형 원칙에서는 별도 테이블이 기본입니다.
- **2NF**: 복합 키의 일부에만 의존하는 열을 분리합니다. OrderItem에 `product_name`을 두면 `product_id → product_name`이 부분 종속입니다.
- **3NF**: 비키 열을 거쳐 의존하는 열을 분리합니다. `customer_id → region → shipping_fee`라면 `region`을 별도 테이블로 두거나 `shipping_fee`를 고객/지역 테이블에 둡니다.
- **BCNF**: 모든 결정자가 후보 키여야 합니다. 3NF를 만족해도 BCNF를 위반하는 경우가 있습니다.

예를 들어 `Order(order_id, customer_id, customer_name, customer_region)`은 `order_id → customer_id`, `customer_id → customer_name, customer_region`입니다. `customer_id`가 후보 키가 아니므로 3NF/BCNF 위반입니다. 고객 정보를 `Customer`로 분리합니다.

> [!NOTE]
> 실무에서는 3NF를 기본으로 하고, BCNF까지 검토합니다. 4NF(다치 종속)와 5NF(조인 종속)는 더 전문적인 경우에 다룹니다. 정규형 이름을 외우는 것보다 **어떤 이상 현상을 막는지** 설명하는 것이 중요합니다.

## 핵심 개념 5: 분해와 무손실

정규화는 테이블을 나누는 **분해(decomposition)** 입니다. 좋은 분해는 두 조건을 만족합니다.

- **무손실 조인(lossless join)**: 나눈 테이블을 다시 조인하면 원래 정보가 복원됩니다. 공통 속성이 한쪽의 키여야 합니다.
- **의존성 보존(dependency preservation)**: 모든 함수 종속성을 나눈 테이블 안에서 검사할 수 있어야 합니다. BCNF는 의존성 보존을 포기할 수 있어 3NF를 선택하는 경우가 있습니다.

```text
R(order_id, customer_id, customer_name, customer_region)
→ Orders(order_id, customer_id)
→ Customers(customer_id, customer_name, customer_region)
공통 속성 customer_id 가 Customers 의 키이므로 무손실.
```

분해 후 데이터가 맞는지 확인하는 방법은 다음과 같습니다.

- 원본과 분해 후 조인 결과의 행 수·합계를 비교합니다.
- `EXCEPT`/`MINUS`로 양방향 차이를 확인합니다.
- 외래 키와 `NOT NULL`로 무결성을 보장합니다.
- 애플리케이션 코드의 조인 경로를 함께 바꿉니다.

## 핵심 개념 6: 반정규화와 스타 스키마

정규화된 스키마는 쓰기 정확성과 중복 제거를 얻지만, 읽기 조인이 많아집니다. 반정규화는 의도적으로 중복을 허용해 읽기를 빠르게 합니다.

- **분석용 스타 스키마**: 사실(fact)과 차원(dimension)으로 펼칩니다. `fact_shipments`에 측정값, `dim_customer`·`dim_warehouse`·`dim_date`에 설명을 둡니다.
- **물질화 뷰(materialized view)**: 자주 쓰는 집계를 저장하고 주기적으로 갱신합니다.
- **캐시·검색 인덱스**: 읽기 패턴에 맞춰 별도 저장소를 둡니다.
- **중복 열**: 조인을 줄이기 위해 이름·지역을 복사하지만, 갱신 일관성을 검증해야 합니다.

반정규화의 위험은 **갱신 이상의 재등장**입니다. 중복 열을 여러 곳에 두면 한 곳만 고쳐 불일치가 생깁니다. 반정규화를 한다면 원본과의 동기화·검증·재처리 절차를 함께 만듭니다.

## 핵심 개념 7: 스키마 진화

스키마는 한 번 만들고 끝나지 않습니다. 고객·제품·규제가 바뀝니다.

- **추가**: 새 열·새 테이블. 하위 호환을 위해 NULL 허용·기본값을 둡니다.
- **변경**: 타입·의미 변경. 소비자 코드와 데이터 이관이 필요합니다.
- **삭제**: 유예 기간·사용량 확인·백업 후 제거합니다.
- **확장-이관-축소**: 새 구조 추가 → 양쪽 쓰기 → 백필 → 읽기 전환 → 옛 구조 제거.
- **마이그레이션 파일**: 버전 관리, 리뷰, 스테이징 테스트, 롤백 계획.

운영 중인 큰 테이블에 잠금을 오래 잡는 변경은 피합니다. `CREATE INDEX CONCURRENTLY`, 작은 배치 백필, `lock_timeout` 같은 도구를 활용합니다.

## 핵심 개념 8: 후보 키 찾기

후보 키는 모든 속성을 함수적으로 결정하는 최소 집합입니다. 속성 집합의 **폐포(closure)** 를 구하면 확인할 수 있습니다.

```text
R(A, B, C, D)
FD: A → B, B → C, A, D → E? (예시)
A+ = A, B, C
(A, D)+ = A, B, C, D
→ (A, D) 가 후보 키
```

실무에서는 다음 순서로 찾습니다.

1. 각 속성을 결정하는 함수 종속성을 나열합니다.
2. 후보 키에 반드시 포함되어야 하는 속성(어떤 FD의 오른쪽에도 나오지 않는 속성)을 찾습니다.
3. 그 속성에 다른 속성을 더해 폐포가 전체 속성이 되는 최소 집합을 찾습니다.
4. 후보 키가 여러 개면 기본 키를 하나 고르고 나머지는 `UNIQUE`로 보존합니다.

후보 키를 잘못 잡으면 2NF/BCNF 판단도 틀립니다. 업무의 식별자(주문 번호, 고객 번호)와 DB의 대리 키를 구분하고, 자연 키에는 `UNIQUE`를 겁니다.

## 핵심 개념 9: 정규화 예

`OrderFlat`이 다음과 같다고 합시다.

```text
OrderFlat(order_id, customer_id, customer_name, customer_region,
          product_id, product_name, qty, price_cents)
```

- 후보 키: `(order_id, product_id)`
- `order_id → customer_id, customer_region`
- `customer_id → customer_name`
- `product_id → product_name`

위반과 분해는 다음과 같습니다.

| 문제 | 위반 | 분해 |
|---|---|---|
| customer_name이 customer_id에 의존 | 3NF/BCNF | Customers(customer_id, name, region) |
| product_name이 product_id에 의존 | 2NF/3NF | Products(product_id, name, price) |
| 주문-고객 관계 | 2NF | Orders(order_id, customer_id, …) |
| 주문-상품 수량·단가 | — | OrderItems(order_id, product_id, qty, price) |

분해 후에는 `Orders`, `Customers`, `Products`, `OrderItems`가 됩니다. 주문 금액을 저장한다면 `Orders.total_cents`를 두되, 품목 합계와 일치하는지 검증하는 규칙을 둡니다. 총액을 품목에서 계산할지 저장할지는 읽기 성능·감사 요구에 따라 결정합니다.

반정규화의 전형적인 예는 주문 목록 화면입니다. 주문마다 고객 이름을 보여 주려면 매번 Customers와 조인해야 합니다. 목록이 매우 크고 이름 변경이 드물다면 `Orders.customer_name_snapshot`을 두어 조회를 빠르게 할 수 있습니다. 대신 고객 이름이 바뀌었을 때 과거 주문의 이름을 그대로 보여 줄지, 최신 이름으로 갱신할지 업무 규칙을 정하고, 스냅샷과 원본의 차이를 모니터링합니다.

## 실무에서는

**ER 모델을 업무 사람과 검토합니다.** 카디널리티·선택성·관계 속성을 글로 적고, 실제 데이터로 확인합니다. "주문 하나에 배송이 여러 건" 같은 사실을 놓치면 나중에 조인·중복으로 고생합니다.

**정규화는 3NF/BCNF를 기본으로.** 갱신·삽입·삭제 이상을 찾고, 결정자별로 분해합니다. 분해 후 무손실·의존성 보존을 확인합니다.

**반정규화는 측정 후.** 조인 때문에 느리다면 먼저 인덱스·쿼리·통계를 개선합니다. 그래도 병목이면 읽기 패턴에 맞춰 반정규화하고, 원본과의 일관성 검증을 자동화합니다.

**스키마 변경은 뒤로 호환되게.** 새 코드와 옛 코드가 공존하는 기간을 견디도록 확장-이관-축소로 진행합니다. 백업·롤백·모니터링을 준비합니다.

모델링 검토 시에는 다음을 확인합니다.

| 항목 | 확인할 것 |
|---|---|
| 엔티티 | 업무에서 독립적으로 식별되는가? |
| 카디널리티 | 1:1·1:N·M:N을 실제 데이터로 확인했는가? |
| 관계 속성 | 수량·단가 같은 관계 속성이 자식에 있는가? |
| 키 | 후보 키·기본 키·대리 키·자연 키가 구분됐는가? |
| 정규형 | 1NF~BCNF 위반과 이상 현상을 설명할 수 있는가? |
| 분해 | 무손실 조인·의존성 보존을 확인했는가? |
| 반정규화 | 측정된 병목과 일관성 검증이 있는가? |
| 진화 | 확장-이관-축소·백업·롤백 계획이 있는가? |

**흔한 실수**를 정리합니다.

- 화주 이름을 외래 키로 쓰면서 이름 변경을 고려하지 않습니다.
- 주문 총액만 저장하고 품목 단가·수량을 잃습니다.
- M:N 관계를 한 테이블에 배열로 넣습니다.
- 정규화 없이 중복 열을 추가하고 동기화를 잊습니다.
- 큰 테이블에 한 번에 `ALTER TABLE`·백필을 실행합니다.
- 분해 후 조인 결과를 검증하지 않습니다.

## 정리

- ER 모델은 엔티티·속성·관계·카디널리티·선택성으로 업무를 표현하고, 관계형 스키마로 옮깁니다.
- 함수 종속성으로 후보 키와 정규형 위반을 판단합니다. 1NF는 원자성, 2NF는 부분 종속, 3NF는 이행 종속, BCNF는 결정자 조건입니다.
- 좋은 분해는 무손실 조인과 의존성 보존을 만족합니다. BCNF는 의존성 보존을 포기할 수 있어 3NF를 선택하기도 합니다.
- 반정규화·스타 스키마·물질화 뷰는 읽기 성능을 위해 중복을 허용하지만, 일관성 검증 비용이 듭니다.
- 스키마 진화는 확장-이관-축소, 버전 관리, 백업·롤백·모니터링과 함께 설계합니다. 모델은 문서·ER 그림·제약·테스트로 남겨 팀이 같은 사실을 공유하게 합니다.

## 다음 강의 예고

다음 모듈 [내부 구조](/courses/cs-db/02-internals/01-storage)에서는 페이지·버퍼 풀·힙 파일·행/열 저장, B+트리 인덱스, 쿼리 옵티마이저, 트랜잭션·MVCC·WAL로 이어지는 DBMS 내부를 다룹니다.

## 더 읽을거리

- [PostgreSQL — 데이터 모델링과 제약](https://www.postgresql.org/docs/current/ddl-constraints.html)
- [Use The Index, Luke — 정규화와 성능](https://use-the-index-luke.com/)
- [Wikipedia — Database normalization](https://en.wikipedia.org/wiki/Database_normalization)
