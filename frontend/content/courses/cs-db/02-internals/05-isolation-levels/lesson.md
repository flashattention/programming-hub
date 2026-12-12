---
title: "격리 수준과 이상 현상: Read Committed에서 Serializable까지"
summary: "동시 트랜잭션에서 생기는 dirty read·non-repeatable read·phantom read·lost update·write skew를 실제 타임라인으로 보고, Read Committed·Repeatable Read·Serializable의 보장과 비용을 비교합니다. MVCC 스냅샷, SELECT FOR UPDATE, 직렬화 실패 재시도, 격리 수준 선택 기준을 다룹니다."
duration: 55
level: 중급
tags: [database, isolation, mvcc, serializable, phantom-read, write-skew, locking]
requiresKey: false
objectives:
  - 다섯 가지 이상 현상을 타임라인으로 설명할 수 있다
  - Read Committed·Repeatable Read·Serializable의 보장 범위를 비교할 수 있다
  - PostgreSQL과 MySQL의 기본 격리·MVCC·락 차이를 설명할 수 있다
  - SELECT FOR UPDATE와 조건부 UPDATE의 쓰임을 구분할 수 있다
  - 직렬화 실패를 재시도하고, 업무에 맞는 격리 수준을 고를 수 있다
---

## 왜 필요한가요?

재고 1개가 남았는데 두 주문이 동시에 들어왔습니다. 두 트랜잭션이 각자 재고 1을 읽고, 각자 0으로 업데이트했습니다. 결과적으로 두 주문 모두 성공하고 재고는 0이 됩니다. 하나는 판매할 수 없었는데 말이죠. 이것이 **lost update**입니다.

또 다른 날, 회계 담당자가 A 계좌에서 B 계좌로 이체하는 동안 리포트가 A만 읽어 잔액이 줄어든 것을 봤습니다. 이체가 커밋되기 전의 중간 상태였습니다. 격리 수준이 낮으면 이런 **읽기 이상**이 생깁니다.

격리 수준은 동시성을 얼마나 허용할지 정합니다. 높이면 정확하지만 대기·재시도가 늘고, 낮추면 처리량은 오르지만 이상 현상이 생깁니다. 이 강의는 각 수준이 **무엇을 보장하고 무엇을 허용하는지** 실제 타임라인으로 익힙니다.

## 핵심 개념 1: 다섯 가지 이상 현상

| 이상 현상 | 정의 | 예 |
|---|---|---|
| Dirty read | 커밋되지 않은 값을 읽음 | 롤백될 주문을 다른 트랜잭션이 봄 |
| Non-repeatable read | 같은 행을 다시 읽었는데 값이 바뀜 | 재고를 읽고 다시 읽으니 줄어 있음 |
| Phantom read | 같은 조건의 행 집합이 달라짐 | 주문 목록을 두 번 읽었는데 새 주문이 생김 |
| Lost update | 두 트랜잭션이 같은 값을 읽고 각자 덮어씀 | 재고 1을 둘 다 0으로 씀 |
| Write skew | 각자 읽은 값은 맞지만 함께 쓰면 불변식이 깨짐 | 두 의사가 각자 당직을 서지 않기로 결정 |

```mermaid
sequenceDiagram
    participant T1 as 트랜잭션 1
    participant DB as 재고
    participant T2 as 트랜잭션 2
    T1->>DB: SELECT qty (1)
    T2->>DB: SELECT qty (1)
    T1->>DB: UPDATE qty = 0
    T2->>DB: UPDATE qty = 0
    Note over T1,T2: 둘 다 성공, 재고는 1개 팔린 것처럼 보이지만 2건 주문
```

> [!WARNING]
> Lost update는 "마지막 쓰기가 이긴다"는 특성 때문에 조용히 발생합니다. 격리 수준을 올리는 것뿐 아니라 **조건부 UPDATE**(`WHERE qty >= 1`)나 **유니크 제약**으로 막아야 합니다.

### 이상 현상 타임라인

- **Dirty read**: T1이 값을 바꾸고 아직 커밋하지 않았는데 T2가 읽습니다. T1이 롤백하면 T2는 존재하지 않는 값을 봤습니다.
- **Non-repeatable read**: T1이 행을 읽고, T2가 그 행을 갱신·커밋하고, T1이 다시 읽으면 값이 다릅니다.
- **Phantom read**: T1이 `WHERE status='PENDING'`으로 목록을 읽고, T2가 새 PENDING 행을 커밋하고, T1이 다시 읽으면 새 행이 나타납니다.
- **Lost update**: 두 트랜잭션이 같은 행을 읽고 각자 계산해 덮어씁니다.
- **Write skew**: T1이 "당직자가 2명 이상"을 확인하고 한 명을 빼고, T2도 같은 확인을 하고 다른 한 명을 뺍니다. 각자 확인 시점에는 규칙을 지켰지만 결과는 0명입니다.

각 현상은 격리 수준에 따라 허용되거나 방지됩니다. 중요한 것은 "내 업무에서 어떤 불변식이 깨질 수 있는가"를 먼저 찾는 것입니다.

## 핵심 개념 2: SQL 표준 격리 수준

| 수준 | Dirty read | Non-repeatable read | Phantom read |
|---|---|---|---|
| Read Uncommitted | 허용 | 허용 | 허용 |
| Read Committed | 방지 | 허용 | 허용 |
| Repeatable Read | 방지 | 방지 | DB에 따라 다름 |
| Serializable | 방지 | 방지 | 방지 |

표준은 최소 보장입니다. 실제 DB는 더 강하게 구현하거나, 추가 이상 현상(lost update, write skew)을 다르게 처리합니다.

- **PostgreSQL** 기본은 Read Committed. Repeatable Read는 트랜잭션 스냅샷을 사용하고, phantom read를 대부분 방지합니다. Serializable은 SSI(Serializable Snapshot Isolation)로 직렬화 충돌을 감지합니다.
- **MySQL InnoDB** 기본은 Repeatable Read. 일관된 스냅샷 읽기와 gap lock으로 phantom을 줄입니다. Serializable은 모든 SELECT를 공유 락으로 바꿉니다.
- **SQLite**는 기본적으로 직렬화 가능한 수준에 가깝게 동작하지만, 동시 쓰기 제한이 있습니다.

DB마다 "Repeatable Read"의 의미가 다르므로 문서를 확인해야 합니다.

## 핵심 개념 3: Read Committed

Read Committed는 **문장(statement) 단위 스냅샷**을 봅니다.

- 각 SELECT는 그 문장이 시작될 때 커밋된 데이터를 봅니다.
- 같은 트랜잭션에서 다시 SELECT하면, 그 사이 커밋된 변경이 보일 수 있습니다(non-repeatable read).
- 커밋되지 않은 값은 보지 않습니다(dirty read 방지).
- UPDATE는 현재 커밋된 행을 기준으로 하고, 충돌 시 기다리거나 조건을 재평가합니다.

대부분의 OLTP 웹 서비스가 이 수준에서 시작합니다. 단건 갱신은 조건부 UPDATE·유니크 제약·짧은 트랜잭션으로 보호합니다.

```sql
UPDATE inventory
SET qty = qty - 1
WHERE product_id = 'P-200' AND qty >= 1;
```

애플리케이션은 영향받은 행 수가 1인지 확인합니다. 0이면 재고 부족 또는 경합입니다.

## 핵심 개념 4: Repeatable Read와 스냅샷

Repeatable Read는 **트랜잭션 시작 시점의 스냅샷**을 봅니다.

- 트랜잭션 안에서 같은 행을 다시 읽어도 값이 같습니다.
- 다른 트랜잭션이 커밋한 변경은 트랜잭션이 끝날 때까지 보이지 않습니다.
- PostgreSQL은 스냅샷 기반으로 phantom도 대부분 방지합니다.
- MySQL InnoDB는 일관된 읽기 + gap lock으로 phantom을 줄입니다.

스냅샷은 **오래된 버전을 유지**합니다. 긴 트랜잭션이 열려 있으면 vacuum이 오래된 버전을 정리하지 못해 테이블 bloat가 커질 수 있습니다. PostgreSQL의 `idle_in_transaction_session_timeout`으로 유휴 트랜잭션을 정리합니다.

```sql
BEGIN ISOLATION LEVEL REPEATABLE READ;
SELECT SUM(amount) FROM orders WHERE ordered_at >= '2026-04-01';
-- 같은 트랜잭션 안에서 다시 읽어도 같은 합계
COMMIT;
```

> [!TIP]
> 리포트가 여러 테이블을 읽는 동안 일관된 시점이 필요하면 Repeatable Read/스냅샷을 씁니다. 반대로 짧은 OLTP 트랜잭션은 Read Committed로 충분한 경우가 많습니다.

### MVCC 내부

PostgreSQL의 MVCC는 행 버전에 `xmin`(생성 트랜잭션), `xmax`(삭제/갱신 트랜잭션)를 기록합니다. 스냅샷은 "어떤 트랜잭션까지 커밋됐는가"를 나타내는 범위입니다.

- 읽기는 스냅샷에 따라 보이는 버전을 고릅니다.
- UPDATE는 기존 행을 삭제 표시하고 새 버전을 만듭니다.
- VACUUM은 어떤 스냅샷에도 보이지 않는 오래된 버전을 정리합니다.
- 긴 트랜잭션이 있으면 오래된 버전을 정리할 수 없어 bloat가 커집니다.

MySQL InnoDB는 undo log와 read view로 유사한 스냅샷 읽기를 구현합니다. 세컨더리 인덱스에는 기본 키가 포함되고, 일관된 읽기를 위해 undo를 적용합니다. 엔진마다 세부 구현이 다르므로 "MVCC"라는 이름만으로 동일하게 가정하지 않습니다.

## 핵심 개념 5: Serializable

Serializable은 동시 실행 결과가 **어떤 직렬 순서**로 실행한 것과 같도록 보장합니다.

- **2PL(2단계 락)**: 읽기/쓰기 락을 잡고, 트랜잭션이 끝날 때까지 유지합니다. 대기·데드락이 늘어납니다.
- **SSI(Serializable Snapshot Isolation)**: 스냅샷 읽기 + 충돌 감지. PostgreSQL이 사용합니다. 충돌 시 `could not serialize access`로 롤백합니다.
- **재시도**: 직렬화 실패는 일시적이므로 애플리케이션이 트랜잭션 전체를 재시도해야 합니다.

```text
ERROR: could not serialize access due to read/write dependencies among transactions
```

Serializable은 write skew 같은 이상 현상을 막지만, 처리량과 재시도 비용이 듭니다. 재고 배분·좌석 배정·정산처럼 여러 행의 불변식이 중요한 업무에 제한적으로 사용합니다.

### Write skew 예

`on_call` 테이블에 의사 2명이 당직입니다. 규칙은 "최소 1명은 당직". 두 의사가 동시에 "내가 빠져도 다른 사람이 있겠지"라고 판단하고 각자 자신의 행을 `on_call=false`로 바꿉니다.

- 각 트랜잭션은 상대방의 행을 읽고 "1명 남는다"고 판단합니다.
- 각자 자신의 행만 갱신하므로 행 단위 락 충돌이 없습니다.
- 결과적으로 0명이 당직입니다.

Repeatable Read/스냅샷으로는 막기 어렵고, Serializable(SSI)이나 `SELECT ... FOR UPDATE`로 관련 행을 함께 잠가야 합니다. 또는 "최소 1명"을 별도 카운터 행으로 두고 조건부 UPDATE로 강제합니다.

## 핵심 개념 6: 명시적 락과 조건부 UPDATE

격리 수준만으로 부족할 때 명시적 락을 씁니다.

```sql
BEGIN;
SELECT qty FROM inventory
WHERE product_id = 'P-200'
FOR UPDATE;
-- 이 행은 트랜잭션이 끝날 때까지 다른 쓰기를 기다리게 함
UPDATE inventory SET qty = qty - 1 WHERE product_id = 'P-200';
COMMIT;
```

- `FOR UPDATE`: 행을 잠그고 최신 값을 읽습니다.
- `FOR SHARE`: 공유 락. 다른 트랜잭션의 쓰기를 막지만 읽기는 허용.
- `SKIP LOCKED`: 잠긴 행을 건너뜁니다. 작업 큐 처리에 유용.
- `NOWAIT`: 잠금을 기다리지 않고 즉시 실패.

명시적 락은 데드락·대기 시간을 늘립니다. 항상 같은 순서로 행을 잠그고, 트랜잭션을 짧게 유지합니다.

### MySQL의 gap lock

InnoDB의 Repeatable Read는 **next-key lock**(레코드 락 + gap lock)으로 범위 내 phantom 삽입을 막습니다.

- `WHERE id BETWEEN 10 AND 20 FOR UPDATE`는 그 범위의 gap도 잠급니다.
- 범위가 넓으면 동시 삽입이 막혀 처리량이 떨어집니다.
- 인덱스가 없으면 더 넓은 범위를 잠글 수 있습니다.
- `READ COMMITTED`에서는 gap lock이 줄어 동시성이 높아지지만 phantom이 허용됩니다.

PostgreSQL은 gap lock 대신 SSI·스냅샷으로 직렬화를 구현합니다. 같은 "Repeatable Read"라도 동작이 다릅니다.

### 표준의 한계와 제약의 보완

SQL 표준의 격리 수준 표는 모든 이상 현상을 정확히 분류하지 못합니다. Lost update와 write skew는 표에 명시되지 않은 경우가 많고, DB마다 구현이 다릅니다.

- **유니크 제약**: 중복 결제·중복 주문을 DB가 막습니다.
- **조건부 UPDATE**: 재고·좌석의 불변식을 원자적으로 확인합니다.
- **CHECK 제약**: 상태·범위를 강제합니다.
- **외래 키**: 참조 무결성을 지킵니다.
- **애플리케이션 재시도**: 직렬화 실패·데드락을 회복합니다.

격리 수준은 "동시에 무엇을 볼 수 있는가"를 정하고, 제약은 "어떤 상태가 유효한가"를 정합니다. 둘은 대체가 아니라 보완입니다.

### 스냅샷이 너무 오래되면

Repeatable Read/스냅샷 트랜잭션이 오래 열려 있으면:

- vacuum이 오래된 행 버전을 정리하지 못합니다.
- 테이블·인덱스 bloat가 커집니다.
- 복제·백업·복구 시간이 늘어납니다.
- PostgreSQL은 `idle_in_transaction_session_timeout`으로 유휴 트랜잭션을 종료할 수 있습니다.

리포트·배치는 스냅샷을 오래 잡지 않도록 청크로 나누고, 읽기 복제본을 사용합니다.

## 실무에서는

**업무별 격리 수준을 정합니다.** 대부분 Read Committed, 일관된 리포트는 Repeatable Read, 강한 불변식은 Serializable/명시적 락. 전역 설정만 바꾸지 말고 트랜잭션 단위로 지정할 수 있는지 확인합니다.

**제약과 조건부 UPDATE를 우선합니다.** 중복 결제는 유니크 멱등성 키, 재고는 `WHERE qty >= ?`, 좌석은 유니크 제약. 격리 수준은 마지막 보호층입니다.

**직렬화 실패를 재시도합니다.** 지수 백오프와 최대 횟수, 멱등성 키를 둡니다. 재시도는 트랜잭션 전체를 다시 실행해야 합니다.

**락 대기·데드락을 관측합니다.** `pg_locks`, `pg_stat_activity`, InnoDB `SHOW ENGINE INNODB STATUS`로 대기·데드락을 봅니다. 긴 트랜잭션과 유휴 트랜잭션을 줄입니다.

직렬화 실패 재시도는 다음처럼 트랜잭션 전체를 감쌉니다.

```python
for attempt in range(3):
    try:
        with conn.transaction(isolation="serializable"):
            transfer(conn, from_id, to_id, amount)
        break
    except SerializationFailure:
        if attempt == 2:
            raise
        time.sleep(0.05 * (2**attempt))
```

재시도 중 외부 부작용이 있으면 멱등성 키로 중복을 막습니다. 재시도는 같은 요청을 처음부터 다시 실행하는 것입니다.

운영 지표는 다음과 같습니다.

| 지표 | 의미 | 이상 신호 |
|---|---|---|
| 락 대기 시간 | 트랜잭션이 락을 기다린 시간 | 급증·데드락 |
| 활성/유휴 트랜잭션 | 열린 트랜잭션 수 | 유휴 in-transaction |
| 직렬화 실패율 | SSI 충돌 롤백 비율 | 높으면 경합 |
| 스냅샷 나이 | 가장 오래된 스냅샷 | vacuum 지연·bloat |
| 롤백 비율 | 전체 대비 롤백 | 경합·오류 |

업무별 선택 예시는 다음과 같습니다.

| 업무 | 권장 |
|---|---|
| 단건 주문·회원 조회 | Read Committed + 인덱스 |
| 재고 차감 | Read Committed + 조건부 UPDATE |
| 중복 결제 방지 | UNIQUE 멱등성 키 |
| 여러 테이블 리포트 | Repeatable Read/스냅샷, 읽기 복제본 |
| 좌석 배정·정산 | Serializable/명시적 락 + 재시도 |
| 작업 큐 | `FOR UPDATE SKIP LOCKED` |

**흔한 실수**를 정리합니다.

- 격리 수준만 올리고 유니크·조건부 UPDATE를 두지 않습니다.
- 직렬화 실패를 사용자 오류로 처리합니다.
- 긴 트랜잭션으로 스냅샷·락을 오래 유지합니다.
- SELECT 후 UPDATE로 lost update를 만듭니다.
- `SELECT FOR UPDATE`를 남용해 데드락을 만듭니다.
- DB별 Repeatable Read 차이를 무시합니다.

## 정리

- dirty read·non-repeatable read·phantom read·lost update·write skew는 서로 다른 동시성 문제입니다.
- Read Committed는 문장 스냅샷, Repeatable Read는 트랜잭션 스냅샷, Serializable은 직렬 순서를 보장합니다.
- PostgreSQL과 MySQL은 기본 격리·MVCC·락 구현이 다릅니다. 문서와 실제 동작을 확인합니다.
- 조건부 UPDATE·유니크 제약·명시적 락을 업무에 맞게 조합하고, 직렬화 실패는 재시도합니다.
- 긴 트랜잭션은 스냅샷·락·bloat를 늘립니다. 짧은 경계와 관측이 격리만큼 중요합니다. 격리 수준과 제약·조건부 UPDATE·재시도를 함께 설계해야 실제 불변식이 지켜집니다.

## 다음 강의 예고

다음 강의 [동시성 제어](/courses/cs-db/02-internals/06-concurrency-control)에서는 2PL, MVCC, 데드락, 낙관적 제어, PostgreSQL과 MySQL의 구현 차이를 더 깊이 다룹니다.

## 더 읽을거리

- [PostgreSQL — Transaction Isolation](https://www.postgresql.org/docs/current/transaction-iso.html)
- [MySQL — InnoDB Locking](https://dev.mysql.com/doc/refman/8.0/en/innodb-locking.html)
- [A Critique of ANSI SQL Isolation Levels](https://www.microsoft.com/en-us/research/wp-content/uploads/2016/02/tr-95-51.pdf)
