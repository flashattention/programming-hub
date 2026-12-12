---
title: "트랜잭션과 Postgres 실무: ACID, 격리 수준, 업서트, 마이그레이션"
summary: "주문·재고·결제를 하나의 트랜잭션으로 묶는 이유와 방법을 익힙니다. BEGIN/COMMIT/ROLLBACK과 SAVEPOINT, 격리 수준별 이상 현상, MVCC와 재시도, ON CONFLICT 업서트와 멱등성 키, 확장-이관-축소 마이그레이션, 권한과 운영 체크리스트까지 한빛물류 주문 시나리오로 다룹니다."
duration: 60
level: 중급
tags: [sql, transaction, acid, isolation, upsert, idempotency, migration, postgresql]
requiresKey: false
objectives:
  - 트랜잭션 경계를 정하고 BEGIN·COMMIT·ROLLBACK·SAVEPOINT로 주문 생성을 원자적으로 처리할 수 있다
  - dirty read·non-repeatable read·phantom read·lost update를 격리 수준과 연결해 설명할 수 있다
  - ON CONFLICT 업서트와 멱등성 키로 재시도에도 중복 결제가 생기지 않게 만들 수 있다
  - 확장-이관-축소 순서로 안전한 스키마 마이그레이션을 설계할 수 있다
  - 긴 트랜잭션·락 대기·직렬화 실패를 운영에서 감지하고 줄일 수 있다
---

## 왜 필요한가요?

금요일 오후, 결제 서비스가 타임아웃을 냈습니다. 클라이언트는 자동으로 재시도했고, 두 번째 요청은 성공했습니다. 그런데 고객에게는 **결제가 두 번** 찍혔고, 재고는 **한 번만** 줄었습니다. 코드를 보니 주문 생성, 재고 차감, 결제 기록이 각각 따로 커밋되고 있었습니다. 첫 요청은 재고를 줄인 뒤 결제에서 실패했고, 재시도는 새 주문을 만들었습니다.

트랜잭션은 "이 묶음은 전부 되거나 전부 없던 일이 된다"는 약속입니다. 하지만 `BEGIN`을 감싸기만 하면 끝이 아닙니다. **어디까지를 한 트랜잭션으로 볼지**, 동시에 같은 재고를 건드리는 다른 주문을 어떻게 격리할지, 재시도가 와도 결제를 한 번만 만들려면 무엇이 필요한지, 운영 중인 테이블을 어떻게 안전하게 바꿀지를 함께 설계해야 합니다.

이 강의는 한빛물류의 주문·재고·결제 스키마로 그 네 가지를 익힙니다.

## 핵심 개념 1: 트랜잭션과 ACID

트랜잭션은 여러 SQL 문을 하나의 논리적 작업으로 묶습니다.

```sql
BEGIN;
INSERT INTO orders (...) VALUES (...);
INSERT INTO order_items (...) VALUES (...);
UPDATE inventory SET qty = qty - 2 WHERE ...;
INSERT INTO payments (...) VALUES (...);
COMMIT;
```

- `COMMIT`은 모든 변경을 확정합니다.
- `ROLLBACK`은 `BEGIN` 이후의 변경을 모두 취소합니다.
- DB 클라이언트는 보통 **자동 커밋(autocommit)** 이 켜져 있어, `BEGIN` 없이 실행한 문장은 즉시 커밋됩니다. 여러 문장을 묶으려면 명시적으로 트랜잭션을 시작해야 합니다.
- `SAVEPOINT`는 트랜잭션 안에 중간 지점을 만들고, `ROLLBACK TO savepoint`로 그 지점까지만 되돌립니다.

```mermaid
stateDiagram-v2
    [*] --> Active: BEGIN
    Active --> Active: INSERT / UPDATE / DELETE
    Active --> Active: SAVEPOINT
    Active --> Committed: COMMIT
    Active --> RolledBack: ROLLBACK
    Committed --> [*]
    RolledBack --> [*]
```

ACID는 트랜잭션의 네 가지 성질입니다.

- **Atomicity(원자성)**: 전부 반영되거나 전부 취소됩니다.
- **Consistency(일관성)**: 제약과 불변식이 유지됩니다. `CHECK(qty >= 0)`, 외래 키, `UNIQUE`가 여기에 기여합니다.
- **Isolation(격리성)**: 동시 트랜잭션이 서로의 중간 상태를 보지 않도록 합니다.
- **Durability(내구성)**: 커밋된 변경은 장애 후에도 남습니다. WAL과 fsync, 백업이 이를 뒷받침합니다.

> [!IMPORTANT]
> 트랜잭션은 **짧게** 유지합니다. 트랜잭션 안에서 외부 API를 호출하거나 이메일을 보내면, 그 시간 동안 락과 스냅샷이 유지되어 다른 요청이 기다립니다. 외부 부작용은 커밋 후에 처리하거나, 아웃박스(outbox) 패턴으로 분리합니다.

## 핵심 개념 2: 격리 수준과 이상 현상

동시에 실행되는 트랜잭션 사이에는 다음과 같은 이상 현상이 생길 수 있습니다.

| 이상 현상 | 설명 | 예 |
|---|---|---|
| Dirty read | 커밋되지 않은 값을 읽는다 | 아직 롤백될 주문을 다른 트랜잭션이 본다 |
| Non-repeatable read | 같은 행을 두 번 읽었는데 값이 바뀐다 | 재고를 읽고, 다시 읽으니 줄어 있다 |
| Phantom read | 같은 조건의 행 집합이 달라진다 | 주문 목록을 두 번 읽었는데 새 주문이 생겼다 |
| Lost update | 두 트랜잭션이 같은 값을 읽고 각자 덮어쓴다 | 재고 5를 둘 다 읽고 각자 4로 저장 |
| Write skew | 각자 읽은 값은 일관되지만 함께 쓰면 불변식이 깨진다 | 두 의사가 각자 당직을 서지 않기로 결정 |

SQL 표준의 격리 수준은 이상 현상을 어디까지 허용할지 정합니다.

| 수준 | Dirty read | Non-repeatable read | Phantom read | 비고 |
|---|---|---|---|---|
| Read Uncommitted | 허용 | 허용 | 허용 | 거의 쓰지 않음 |
| Read Committed | 방지 | 허용 | 허용 | PostgreSQL 기본값 |
| Repeatable Read | 방지 | 방지 | DB에 따라 다름 | 스냅샷 기반 |
| Serializable | 방지 | 방지 | 방지 | 가장 엄격, 재시도 필요 |

PostgreSQL은 **MVCC(Multiversion Concurrency Control)** 로 읽기와 쓰기의 충돌을 줄입니다. 읽기는 스냅샷을 보고, 쓰기는 새 버전을 만듭니다. 그래서 읽기가 쓰기를 막지 않습니다. 대신 같은 행을 동시에 갱신하면 나중 트랜잭션이 기다리거나 직렬화 실패(`could not serialize access`)로 롤백될 수 있습니다. 이때는 **재시도**가 필요합니다.

```text
ERROR: could not serialize access due to concurrent update
```

재시도는 지수 백오프로 제한 횟수만큼 하고, 모든 쓰기 작업을 트랜잭션 안에서 다시 실행합니다. 무한 재시도는 장애를 증폭시킵니다.

### Lost update를 막는 두 가지 방법

재고 5개를 두 주문이 동시에 읽고 각자 4로 저장하면, 하나의 판매가 사라집니다. 이를 **lost update**라고 합니다. 가장 단순한 방어는 조건부 `UPDATE`입니다.

```sql
UPDATE inventory
SET qty = qty - 1
WHERE warehouse_id = 'WH-ICN' AND product_id = 'P-200' AND qty >= 1;
```

애플리케이션은 이 문장이 **몇 행을 갱신했는지** 확인합니다. 0행이면 재고가 부족하거나 다른 트랜잭션이 먼저 가져간 것이므로 실패로 처리합니다. 읽고 계산해서 쓰는 대신, DB가 현재 값 기준으로 원자적으로 판단하게 하는 방식입니다.

여러 행을 읽고 복잡한 규칙을 적용해야 한다면 행을 잠그는 **비관적 잠금**을 씁니다. PostgreSQL의 `SELECT ... FOR UPDATE`는 트랜잭션이 끝날 때까지 해당 행의 갱신을 다른 트랜잭션이 기다리게 합니다.

```sql
BEGIN;
SELECT qty FROM inventory
WHERE warehouse_id = 'WH-ICN' AND product_id = 'P-200'
FOR UPDATE;
-- 이 시점부터 다른 트랜잭션은 같은 행을 갱신하려면 기다린다
UPDATE inventory SET qty = qty - 1 WHERE ...;
COMMIT;
```

잠금은 정확성을 주지만 대기와 데드락을 만듭니다. 항상 같은 순서로 행을 잠그고, 트랜잭션을 짧게 유지하며, 잠금 대기 타임아웃을 설정합니다. 낙관적 방법(버전 열이나 조건부 UPDATE)과 비관적 방법 중 무엇이 나은지는 충돌 빈도와 업무 규칙에 따라 다릅니다.

> [!WARNING]
> 격리 수준을 올리는 것만으로 중복 결제나 초과 판매가 사라지지 않습니다. **유니크 제약, 재고 조건, 멱등성 키** 같은 데이터 수준의 불변식을 함께 걸어야 합니다. Serializable은 강력하지만 처리량과 재시도 비용이 듭니다.

어떤 수준을 고를까요? 대부분의 웹 서비스는 PostgreSQL 기본값인 Read Committed에서 시작합니다. 단건 갱신은 조건부 UPDATE나 유니크 제약으로 보호하고, 여러 행의 불변식을 한 번에 지켜야 하는 업무(재고 배분, 좌석 배정, 정산)에서만 Serializable이나 명시적 잠금을 검토합니다. 격리 수준은 애플리케이션 전체에 한 번에 적용되는 경우가 많으므로, 업무별로 트랜잭션 격리를 지정할 수 있는지도 확인합니다.

## 핵심 개념 3: 업서트와 멱등성

재고를 "읽고, 없으면 넣고, 있으면 더한다"를 애플리케이션에서 두 단계로 하면 동시 요청에서 경쟁 조건이 생깁니다. DB의 원자적 업서트를 씁니다.

```sql
INSERT INTO inventory (warehouse_id, product_id, qty)
VALUES ('WH-ICN', 'P-100', 5)
ON CONFLICT (warehouse_id, product_id)
DO UPDATE SET qty = inventory.qty + EXCLUDED.qty;
```

- `ON CONFLICT (열)`은 충돌을 감지할 유니크 제약을 지정합니다.
- `DO UPDATE`는 기존 행을 갱신하고, `EXCLUDED`는 삽입하려던 값을 가리킵니다.
- `DO NOTHING`은 충돌 시 아무것도 하지 않습니다.

결제 재시도에는 **멱등성 키(idempotency key)** 를 씁니다. 같은 요청이 여러 번 와도 결과가 한 번만 만들어지도록, 클라이언트가 요청마다 고유 키를 보내고 DB에 `UNIQUE`로 저장합니다.

```sql
INSERT INTO payments (order_id, amount_cents, status, idempotency_key, created_at)
VALUES ('HB-8001', 42000, 'CAPTURED', 'pay-HB-8001', now())
ON CONFLICT (idempotency_key) DO NOTHING;
```

이렇게 하면 같은 키의 재시도는 새 결제를 만들지 않습니다. 다만 **"정확히 한 번"** 은 환상입니다. 네트워크는 응답을 잃을 수 있고, 클라이언트는 성공 여부를 모를 수 있습니다. 목표는 **"같은 요청을 여러 번 보내도 부작용이 한 번만"** 이라는 멱등성입니다.

> [!TIP]
> 멱등성 키는 요청 본문의 해시가 아니라 **클라이언트가 만든 고유 ID**로 두는 편이 안전합니다. 같은 본문이라도 다른 주문일 수 있기 때문입니다. 키의 보관 기간과 재사용 금지 정책도 정합니다.

멱등성은 결제에만 필요한 것이 아닙니다. 배송 상태를 바꾸는 웹훅, 재고를 보충하는 배치, 고객에게 메일을 보내는 작업도 재시도됩니다. "이 작업이 이미 처리됐는가"를 DB에 남기고, 같은 키의 재처리를 건너뛰는 구조를 공통으로 만들면 서비스마다 중복 방어 코드를 다시 짜지 않아도 됩니다.

## 핵심 개념 4: 확장-이관-축소 마이그레이션

운영 중인 큰 테이블에 `ALTER TABLE`로 열을 추가하거나 타입을 바꾸면 잠금이 길어질 수 있습니다. 안전한 순서는 **확장(expand) → 이관(migrate) → 축소(contract)** 입니다.

```mermaid
flowchart LR
    A["1. 새 구조 추가"] --> B["2. 양쪽에 쓰기"]
    B --> C["3. 기존 데이터 백필"]
    C --> D["4. 읽기를 새 구조로"]
    D --> E["5. 옛 구조 제거"]
```

예를 들어 `status`를 `status_v2`로 바꾼다면 다음처럼 진행합니다.

1. `status_v2` 열을 추가합니다. 기존 코드는 `status`를 계속 씁니다.
2. 새 코드는 두 열에 모두 씁니다. 기존 코드와 새 코드가 공존합니다.
3. 배치로 기존 행의 `status_v2`를 채웁니다. 큰 테이블은 작은 묶음으로 나눕니다.
4. 읽기를 `status_v2`로 전환합니다. 이전 버전과의 호환성을 확인합니다.
5. 충분히 검증한 뒤 `status`를 제거합니다.

```sql
ALTER TABLE orders ADD COLUMN status_v2 TEXT;

UPDATE orders
SET status_v2 = CASE status
    WHEN 'PENDING' THEN 'pending'
    WHEN 'PAID' THEN 'paid'
    WHEN 'SHIPPED' THEN 'shipped'
    WHEN 'CANCELLED' THEN 'cancelled'
END;
```

PostgreSQL에서는 `CREATE INDEX CONCURRENTLY`, `ALTER TABLE ... ADD COLUMN`의 짧은 잠금, `lock_timeout` 설정을 활용합니다. SQLite는 `ALTER TABLE`이 제한적이므로 새 테이블을 만들고 복사하는 방식이 흔합니다.

**권한**도 마이그레이션의 일부입니다. 애플리케이션 계정에는 필요한 테이블의 `SELECT`·`INSERT`·`UPDATE`만 주고, `DROP`·`ALTER`는 마이그레이션 전용 역할에 둡니다. PostgreSQL은 `GRANT`/`REVOKE`와 역할(role)로 이를 관리합니다. SQLite에는 세밀한 `GRANT`가 없으므로 파일 권한과 애플리케이션 계층에서 보완해야 합니다.

> [!CAUTION]
> 마이그레이션은 **뒤로 호환되는 순서**로 배포합니다. 새 코드를 배포하기 전에 스키마가 준비되어야 하고, 롤백 시 옛 코드가 새 스키마에서도 동작해야 합니다. 운영 DB에서 바로 시험하지 말고, 스테이징과 백업, 롤백 계획을 먼저 준비합니다.

## 핵심 개념 5: 운영에서 트랜잭션을 지키는 법

- **경계를 명확히**: 주문 생성, 재고 차감, 결제 기록은 하나의 트랜잭션으로 묶습니다. 반면 이메일 발송·외부 API 호출·파일 업로드는 커밋 후로 분리합니다.
- **짧게 유지**: 트랜잭션 안에서 긴 계산이나 네트워크 호출을 하지 않습니다. 필요하면 작업을 작은 트랜잭션으로 나눕니다.
- **제약을 활용**: `UNIQUE` 멱등성 키, `CHECK(qty >= 0)`, 외래 키로 잘못된 상태를 DB가 막게 합니다.
- **재시도 설계**: 직렬화 실패·데드락은 일시적일 수 있습니다. 지수 백오프와 최대 횟수, 멱등성 키를 함께 둡니다.
- **관측**: `pg_stat_activity`의 긴 트랜잭션, `pg_locks`의 대기, 데드락 로그, 느린 쿼리를 봅니다. 트랜잭션 시작 시각과 애플리케이션 요청 ID를 로그에 남깁니다.
- **타임아웃**: `statement_timeout`, `lock_timeout`, 커넥션 풀의 최대 수명을 설정해 무한 대기를 막습니다.
- **백업과 복구**: 트랜잭션 로그(WAL)와 백업이 있어야 내구성이 완성됩니다. 복제는 백업이 아닙니다.

직렬화 실패를 다루는 재시도는 다음처럼 **트랜잭션 전체**를 감싸야 합니다.

```python
for attempt in range(3):
    try:
        with conn.transaction():
            order = create_order(conn, payload)
            decrement_inventory(conn, order)
            record_payment(conn, order)
        break
    except SerializationFailure:
        if attempt == 2:
            raise
        time.sleep(0.05 * (2 ** attempt))
```

`create_order`만 다시 실행하면 재고·결제와 어긋납니다. 재시도는 같은 요청을 처음부터 다시 하는 것이므로, 외부 부작용이 있다면 멱등성 키로 중복을 막아야 합니다.

마이그레이션 전에는 다음 체크리스트를 씁니다.

1. 백업과 복구 절차를 확인했는가?
2. 스테이징에서 같은 데이터 크기로 실행했는가?
3. `lock_timeout`과 `statement_timeout`을 설정했는가?
4. 큰 테이블의 백필을 작은 묶음으로 나눴는가?
5. 새 코드와 옛 코드가 공존하는 동안 읽기·쓰기가 모두 맞는가?
6. 롤백 시 옛 코드가 새 스키마에서 동작하는가?
7. 배포 후 확인할 지표(오류율·지연·불일치 건수)를 정했는가?

이 체크리스트 없이 "일단 `ALTER TABLE`"을 실행하면, 짧은 테스트에서는 성공하지만 운영에서는 잠금 대기와 부분 배포로 장애가 납니다.

**흔한 실수**를 정리합니다.

- `BEGIN` 없이 여러 문장을 실행해 부분 커밋을 만듭니다.
- 트랜잭션 안에서 외부 API를 호출해 락을 오래 잡습니다.
- `SELECT` 후 `INSERT`로 업서트를 흉내 내 경쟁 조건을 만듭니다.
- 멱등성 키 없이 결제 재시도를 받습니다.
- 격리 수준만 올리고 유니크 제약을 두지 않습니다.
- 큰 테이블에 한 번에 `UPDATE`·`ALTER TABLE`을 실행합니다.

## 정리

- 트랜잭션은 여러 SQL을 원자적으로 묶고, `BEGIN`·`COMMIT`·`ROLLBACK`·`SAVEPOINT`로 경계를 제어합니다.
- ACID는 원자성·일관성·격리성·내구성의 약속이며, 격리 수준에 따라 이상 현상과 성능이 달라집니다.
- MVCC는 읽기와 쓰기의 충돌을 줄이지만, 직렬화 실패와 재시도, 유니크 제약 같은 데이터 수준의 보호가 필요합니다.
- 업서트와 멱등성 키로 재시도에도 중복 재고·결제가 생기지 않게 만듭니다.
- 마이그레이션은 확장-이관-축소 순서로, 뒤로 호환되게, 작은 묶음으로, 백업과 롤백 계획과 함께 진행합니다.

## 다음 강의 예고

다음 강의 [지저분한 데이터 다루기](/courses/fde/04-data-sql/06-messy-data)에서는 고객이 보낸 엑셀·CSV·덤프를 pandas·Polars·DuckDB로 읽어 인코딩·중복·결측·단위 불일치를 정리하고, 분석 가능한 표로 만드는 절차를 다룹니다.

## 더 읽을거리

- [PostgreSQL — 트랜잭션과 격리](https://www.postgresql.org/docs/current/transaction-iso.html)
- [PostgreSQL — INSERT ... ON CONFLICT](https://www.postgresql.org/docs/current/sql-insert.html)
- [PostgreSQL — Explicit Locking](https://www.postgresql.org/docs/current/explicit-locking.html)
