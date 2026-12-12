---
title: "관계형 모델과 SELECT"
summary: "테이블·행·열·키로 이루어진 관계형 데이터베이스의 기본 모델을 이해하고, SELECT·WHERE·ORDER BY·LIMIT 로 한빛물류 주문 데이터에 질문을 던집니다. 초보자가 가장 많이 틀리는 NULL 의 동작(비교·집계·NOT IN)을 직접 확인하고, 조용히 틀린 숫자를 내지 않는 쿼리 습관을 익힙니다."
duration: 50
level: 입문
tags: [sql, sqlite, select, where, "null", 관계형]
requiresKey: false
objectives:
  - 테이블·행·열·기본 키·외래 키가 무엇이고 왜 필요한지 한빛물류 테이블로 설명할 수 있다
  - SELECT·WHERE·ORDER BY·LIMIT/OFFSET 으로 조건에 맞는 행을 원하는 순서와 개수로 뽑을 수 있다
  - AND·OR 의 우선순위, IN·BETWEEN·LIKE 를 써서 업무 질문을 정확한 조건식으로 옮길 수 있다
  - NULL 이 비교·COUNT·NOT IN 에서 어떻게 동작하는지 설명하고 IS NULL·COALESCE 로 올바르게 다룰 수 있다
---

## 왜 필요한가요?

한빛물류 운영팀장이 묻습니다. "이번 주 부산으로 나간 주문 중에 큰 건이 뭐였죠? 그리고 파손주의 표시가 안 붙은 주문은 몇 건이에요?"

터미널 모듈에서는 CSV 파일을 `grep` 과 `awk` 로 잘라 이런 질문에 답했습니다. 파일이 하나이고 질문이 단순할 때는 그것이 가장 빠릅니다. 그런데 한빛물류의 실제 데이터는 파일 하나에 있지 않습니다. 15년 된 WMS(창고 관리 시스템)는 Oracle 데이터베이스에 주문·배송·재고를 수십 개의 **테이블(table)** 로 나눠 저장하고 있고, 고객사 IT 담당자는 FDE 에게 "읽기 전용 뷰 몇 개는 열어 드릴게요"라고 말합니다. 그 뷰에 질문하는 언어가 **SQL(Structured Query Language)** 입니다.

FDE 에게 SQL 은 선택이 아니라 기본기입니다. 이유는 세 가지입니다.

1. **고객 데이터의 대부분이 관계형 데이터베이스에 있습니다.** Oracle, SQL Server, MySQL, PostgreSQL 어느 것이든 SQL 로 읽습니다. 방언(dialect)이 조금씩 다를 뿐 핵심 문법은 같습니다.
2. **데이터를 옮기지 않고 질문할 수 있습니다.** 수백만 행을 내 노트북으로 내려받는 대신, 데이터베이스에게 "이 조건의 합계만 알려 줘"라고 시킵니다. 보안 심사도 훨씬 쉬워집니다.
3. **분석 도구와 LLM 에이전트도 결국 SQL 을 씁니다.** DuckDB, BigQuery, Snowflake 같은 분석 엔진도, "자연어로 묻고 SQL 로 답하는" 에이전트도 SQL 을 만들어 실행합니다. 그 SQL 이 맞는지 검토할 수 있어야 합니다.

이 모듈의 SQL 실습은 **SQLite** 로 합니다. 파일 하나(여기서는 메모리)로 동작하는 가벼운 데이터베이스이고, 문법은 PostgreSQL 과 거의 같습니다. 다른 점이 중요한 곳에서는 따로 짚습니다.

> [!NOTE]
> 오른쪽 IDE 에서 `.sql` 파일을 실행하면, 같은 폴더의 `setup.sql` 이 먼저 실행되어 한빛물류 테이블(warehouses, shippers, drivers, orders)이 준비됩니다. 그다음 파일 안의 문장이 하나씩 실행되고 결과가 표로 출력됩니다. 문장 끝의 `;` 이 문장을 나누는 기준입니다.

## 핵심 개념 1: 관계형 모델 — 테이블, 행, 열, 키

관계형 데이터베이스는 데이터를 **표** 로 저장합니다. 엑셀 시트와 비슷해 보이지만 규칙이 더 엄격합니다.

| 용어 | 뜻 | 한빛물류 예 |
|---|---|---|
| 테이블(table) | 같은 종류의 것들을 모은 표 | `orders` (주문), `shippers` (화주) |
| 행(row) | 하나의 대상 | 주문 HB-5001 한 건 |
| 열(column) | 대상의 속성. 열마다 타입이 정해져 있음 | `order_date`, `region`, `amount` |
| 기본 키(primary key, PK) | 행을 유일하게 가리키는 열 | `orders.order_id` |
| 외래 키(foreign key, FK) | 다른 테이블의 기본 키를 가리키는 열 | `orders.shipper_id` → `shippers.shipper_id` |

엑셀과 가장 크게 다른 점은 **"한 테이블에는 한 종류의 것만, 한 칸에는 값 하나만"** 이라는 규칙입니다. 주문 테이블에 화주의 이름·등급·주소를 매번 적지 않고, `shipper_id` 라는 번호만 적어 둡니다. 화주 정보는 `shippers` 테이블에 한 번만 있습니다. 화주가 상호를 바꾸면 `shippers` 의 한 행만 고치면 됩니다. 이렇게 테이블을 키로 잇는 구조가 "관계형"이라는 이름의 뜻입니다.

```mermaid
erDiagram
    SHIPPERS ||--o{ ORDERS : "주문한다"
    WAREHOUSES ||--o{ DRIVERS : "소속"
    SHIPPERS {
        int shipper_id PK
        text name
        text tier
        text region
    }
    ORDERS {
        text order_id PK
        int shipper_id FK
        text order_date
        text region
        int amount
        text status
        text promised_date
        text memo
    }
    WAREHOUSES {
        text warehouse_id PK
        text name
        text region
    }
    DRIVERS {
        text driver_id PK
        text warehouse_id FK
        text region
        text phone
    }
```

`||--o{` 는 "한 화주는 0개 이상의 주문을 가진다, 한 주문은 정확히 한 화주에 속한다"는 뜻입니다. 이런 그림을 **ER 다이어그램(Entity-Relationship diagram)** 이라 부르고, 고객사의 스키마를 처음 받았을 때 가장 먼저 그려 보는 지도입니다.

키는 그냥 관례가 아니라 데이터베이스가 **강제하는 규칙(제약, constraint)** 입니다. 기본 키가 같은 주문을 두 번 넣으려 하면 데이터베이스가 거부합니다. 외래 키가 걸려 있으면 존재하지 않는 화주 번호로 주문을 넣을 수도 없습니다. 엑셀에서는 복사·붙여넣기 한 번으로 중복 행이 생기지만, 데이터베이스는 그런 실수를 입구에서 막습니다. 이 차이가 레거시 엑셀 업무를 데이터베이스로 옮기는 가장 큰 이유입니다.

▶ 오른쪽 IDE의 `examples/01_first_select.sql` 을 실행해 보세요. 어떤 테이블이 있는지 목록을 보고, 테이블 전체·일부 열·계산한 열을 차례로 꺼내 봅니다.

## 핵심 개념 2: SELECT — 필요한 열을 꺼내기

모든 조회는 `SELECT … FROM …` 으로 시작합니다.

```sql
SELECT order_id, order_date, region, amount   -- 어떤 열을
FROM orders                                   -- 어느 테이블에서
LIMIT 5;                                      -- 몇 행만
```

- `SELECT *` 는 모든 열입니다. 처음 보는 테이블의 모양을 확인할 때만 쓰고, 보고서나 코드에 남기는 쿼리에는 열 이름을 적습니다. 고객이 열을 하나 추가하면 `*` 쿼리의 결과 모양이 바뀌어 뒤에 연결된 코드가 깨지기 때문입니다.
- 열 자리에는 **식(expression)** 도 쓸 수 있습니다. `amount * 10 / 11 AS supply_amount` 처럼 계산하고, `AS` 로 결과 열에 이름(별칭, alias)을 붙입니다.
- `DISTINCT` 는 중복을 없앤 값 목록입니다. `SELECT DISTINCT status FROM orders` 는 status 에 어떤 값들이 있는지 보여 줍니다. 처음 받은 데이터에서 "이 열에 어떤 값이 들어 있나"를 확인하는 가장 빠른 방법입니다.
- `COUNT(*)` 는 행의 개수입니다. 테이블을 처음 열면 `SELECT COUNT(*) FROM 테이블` 로 크기부터 봅니다. 수천만 행 테이블에 `SELECT *` 를 던지는 실수를 막아 줍니다.

> [!TIP]
> SQL 키워드는 대소문자를 가리지 않습니다(`select` = `SELECT`). 관례상 키워드는 대문자, 테이블·열 이름은 소문자로 써서 눈으로 구분합니다. 반면 **문자열 값은 대소문자를 가립니다.** `status = 'confirmed'` 는 `'CONFIRMED'` 와 다릅니다. 문자열은 작은따옴표 `'…'` 로 감쌉니다. 큰따옴표 `"…"` 는 표준 SQL 에서 열·테이블 이름을 감쌀 때 쓰는 것이라, 습관적으로 문자열에 큰따옴표를 쓰면 PostgreSQL 에서 "그런 열이 없다"는 오류가 납니다.

## 핵심 개념 3: WHERE — 행을 고르기

`WHERE` 는 조건이 참인 행만 남깁니다. 셸의 `grep` 이 줄을 고르듯, SQL 의 `WHERE` 는 행을 고릅니다.

| 쓰임 | 예 |
|---|---|
| 같다 / 다르다 | `region = '부산'`, `status <> 'CANCELLED'` (`!=` 도 대부분 됨) |
| 크기 비교 | `amount >= 500000` |
| 범위 (양 끝 포함) | `order_date BETWEEN '2026-04-14' AND '2026-04-15'` |
| 목록 중 하나 | `region IN ('제주', '대구')` |
| 패턴 | `memo LIKE '%경비실%'` (`%` 는 아무 글자 0개 이상, `_` 는 아무 글자 하나) |
| 조합 | `AND`, `OR`, `NOT`, 괄호 |

날짜가 `'2026-04-14'` 같은 **ISO 8601 문자열** 이면 글자 순서와 날짜 순서가 같아서 `BETWEEN` 과 `<`, `>` 가 그대로 동작합니다. 레거시 엑셀처럼 `'4/14/2026'` 형식이면 글자 비교가 엉망이 됩니다. 날짜를 ISO 형식으로 맞추는 것이 데이터 정리의 첫 단계인 이유입니다(이 모듈의 마지막 강의에서 다룹니다).

**가장 흔한 실수는 AND 와 OR 의 우선순위입니다.** 수학에서 곱셈이 덧셈보다 먼저이듯, SQL 에서는 `AND` 가 `OR` 보다 먼저 묶입니다.

```sql
-- 의도: (서울 또는 경기) 이면서 10만 원 이상
WHERE region = '서울' OR region = '경기' AND amount >= 100000
-- 실제 해석: 서울 전체  OR  (경기 이면서 10만 원 이상)
```

오류는 나지 않습니다. 결과가 조용히 더 많이 나올 뿐입니다. 이번 데이터에서는 괄호가 없으면 8건, 있으면 4건이 나옵니다. **`OR` 가 들어간 조건은 항상 괄호로 감싸거나, 같은 열에 대한 OR 는 `IN` 으로 바꿉니다.** `region IN ('서울', '경기') AND amount >= 100000` 은 오해의 여지가 없습니다.

## 핵심 개념 4: ORDER BY 와 LIMIT — 줄 세우고 자르기

관계형 데이터베이스에서 **테이블의 행에는 순서가 없습니다.** `ORDER BY` 없이 나온 결과의 순서는 우연이고, 데이터가 바뀌거나 데이터베이스가 바뀌면 달라집니다. 순서가 의미 있는 결과에는 반드시 `ORDER BY` 를 씁니다.

```sql
SELECT order_id, order_date, amount
FROM orders
ORDER BY order_date DESC, amount DESC   -- 날짜 최신순, 같은 날이면 금액 큰 순
LIMIT 6;
```

- `ASC` 는 오름차순(기본값), `DESC` 는 내림차순입니다. 방향은 열마다 따로 붙습니다. `ORDER BY a, b DESC` 는 a 오름차순, b 내림차순입니다.
- 동점이 있을 수 있으면 **두 번째 기준을 넣어 순서를 확정** 합니다. `ORDER BY amount DESC, order_id` 처럼요. 동점의 순서가 실행마다 바뀌면, 보고서의 "상위 5건"이 매번 달라지는 일이 생깁니다.
- `LIMIT n` 은 앞에서 n 행만, `OFFSET m` 은 앞의 m 행을 건너뜁니다. 금액 4~6위는 `LIMIT 3 OFFSET 3` 입니다. OFFSET 은 "몇 번째부터"가 아니라 "몇 개를 건너뛸지"입니다.

SQL 은 적는 순서와 실행되는 순서가 다릅니다. 이 순서를 알면 "왜 WHERE 에서 SELECT 의 별칭을 못 쓰지?" 같은 의문이 풀립니다.

```mermaid
flowchart LR
    A["FROM<br/>어느 테이블"] --> B["WHERE<br/>행 고르기"]
    B --> C["SELECT<br/>열 계산·별칭"]
    C --> D["ORDER BY<br/>정렬"]
    D --> E["LIMIT / OFFSET<br/>자르기"]
```

WHERE 는 SELECT 보다 먼저 실행되므로 `WHERE supply_amount > 100000` 처럼 SELECT 에서 만든 별칭을 쓸 수 없습니다(식을 다시 적어야 합니다). 반대로 ORDER BY 는 SELECT 뒤라서 별칭을 쓸 수 있습니다. 다음 강의에서 GROUP BY 와 HAVING 이 이 그림의 B 와 C 사이에 끼어듭니다.

`CASE` 식은 SELECT 안의 if 문입니다. 금액대 라벨처럼 값에 따라 다른 결과를 낼 때 씁니다.

```sql
SELECT order_id, amount,
       CASE WHEN amount >= 500000 THEN '대형'
            WHEN amount >= 100000 THEN '중형'
            ELSE '소형' END AS size_band
FROM orders;
```

▶ 오른쪽 IDE의 `examples/02_where_order_limit.sql` 을 실행해 보세요. Q6 에서 괄호 하나 때문에 건수가 달라지는 것을, Q8 에서 OFFSET 으로 순위 구간을 뽑는 것을 확인하세요.

## 핵심 개념 5: NULL — "모른다"는 값

`NULL` 은 **값이 없음, 또는 모름** 을 뜻하는 특별한 표시입니다. 0 도 아니고 빈 문자열 `''` 도 아닙니다. 한빛물류 데이터에서는 이렇습니다.

- `orders.memo` 가 NULL: 메모를 적지 않았다
- `orders.memo` 가 `''`: 누군가 메모 칸을 비운 채 저장했다 (레거시 화면에서 흔함)
- `orders.promised_date` 가 NULL: 납기를 약속하지 않았다
- `shippers.region` 이 NULL: 본사 지역을 모른다

NULL 이 까다로운 이유는 **NULL 과의 비교는 참도 거짓도 아닌 "모름(NULL)"** 이 되기 때문입니다. 이를 3값 논리(three-valued logic)라고 부릅니다. 그리고 WHERE 는 **참인 행만** 남깁니다. 모름은 참이 아니므로 버려집니다.

| 식 | 결과 | 설명 |
|---|---|---|
| `NULL = NULL` | NULL | 모르는 것끼리 같은지도 모른다 |
| `NULL <> '파손주의'` | NULL | 메모가 없는 행이 '파손주의가 아닌지' 모른다 |
| `1 + NULL` | NULL | 계산에 NULL 이 끼면 결과도 NULL |
| `memo IS NULL` | 참/거짓 | NULL 을 검사하는 유일한 올바른 방법 |

이 규칙이 실제로 만드는 사고는 이렇습니다. "파손주의가 아닌 주문 수"를 이렇게 셉니다.

```sql
SELECT COUNT(*) FROM orders WHERE memo <> '파손주의';   -- 5
```

40건 중 파손주의는 6건인데 결과는 5입니다. 메모가 NULL 인 29건이 통째로 빠졌기 때문입니다. 오류는 없습니다. 숫자만 틀립니다. 올바른 쿼리는 NULL 을 명시적으로 챙깁니다.

```sql
SELECT COUNT(*) FROM orders WHERE memo IS NULL OR memo <> '파손주의';   -- 34
```

NULL 은 다른 곳에서도 조용히 동작을 바꿉니다.

- **`= NULL` 은 아무것도 찾지 못합니다.** 항상 `IS NULL`, `IS NOT NULL` 을 씁니다.
- **`COUNT(*)` 는 행을, `COUNT(열)` 은 NULL 이 아닌 값을 셉니다.** `COUNT(*) - COUNT(promised_date)` 가 "납기 약속이 없는 주문 수"입니다. `SUM`, `AVG` 같은 집계도 NULL 을 건너뜁니다. 평균을 낼 때 NULL 을 0 으로 볼지 제외할지는 업무 판단이므로 고객에게 확인합니다.
- **`COALESCE(a, b)`** 는 a 가 NULL 이면 b 를 돌려줍니다. 보고서에서 `COALESCE(promised_date, '미정')` 처럼 사람이 읽을 표시로 바꿀 때 씁니다.
- **정렬에서 NULL 의 위치는 데이터베이스마다 다릅니다.** SQLite·MySQL 은 오름차순에서 NULL 이 맨 앞, PostgreSQL·Oracle 은 맨 뒤입니다. 위치가 중요하면 `ORDER BY region NULLS LAST` 처럼 적습니다.
- **`NOT IN` 의 목록에 NULL 이 하나라도 있으면 결과가 0행이 됩니다.** `x NOT IN (1, 2, NULL)` 은 "x 가 NULL 과 다른지 모른다"가 끼어 전체가 참이 될 수 없기 때문입니다. 하위 쿼리로 목록을 만들 때 특히 위험합니다. 하위 쿼리에 `WHERE … IS NOT NULL` 을 붙이거나, 다음 강의에서 배울 `NOT EXISTS` 나 `LEFT JOIN … IS NULL` 을 씁니다.

> [!WARNING]
> NULL 과 빈 문자열은 다른 값입니다. `memo IS NULL` 은 `''` 를 잡지 못하고, `memo = ''` 는 NULL 을 잡지 못합니다. 레거시 시스템에서 온 데이터라면 두 가지가 섞여 있다고 가정하고 `COALESCE(memo, '') = ''` 처럼 둘 다 잡는 조건을 씁니다. Oracle 은 한술 더 떠서 빈 문자열을 저장하면 NULL 로 바꿉니다. 한빛물류 WMS 가 Oracle 이니, 그쪽에서 뽑은 데이터와 엑셀에서 온 데이터의 "빈 값"이 서로 다르게 보일 수 있습니다.

▶ 오른쪽 IDE의 `examples/03_null_traps.sql` 을 실행해 보세요. 2번과 3번의 건수 차이, 4번의 `= NULL` 이 0건인 것, 9번의 `NOT IN` 이 0건이 되는 것을 직접 확인하세요.

## 실무에서는

**처음 받은 테이블은 세 가지 쿼리로 인사합니다.** `SELECT COUNT(*)` 로 크기를, `SELECT * … LIMIT 5` 로 모양을, `SELECT DISTINCT 열` 또는 `SELECT 열, COUNT(*) … GROUP BY 열` 로 값의 분포를 봅니다. status 에 문서에 없는 `'HOLD'` 같은 값이 있거나, region 에 `'부산 '`(끝 공백)이 섞여 있다는 사실을 이 단계에서 발견합니다.

**고객 운영 DB 에는 항상 LIMIT 를 붙이고 시작합니다.** 고객이 열어 준 것이 운영 중인 WMS 라면 무거운 쿼리 하나가 창고 업무를 느리게 만들 수 있습니다. 탐색 쿼리는 `LIMIT` 를 붙이고, 큰 테이블에는 날짜 조건을 먼저 겁니다. 가능하면 운영 DB 대신 복제본(replica)이나 야간 덤프에 붙여 달라고 요청합니다.

**숫자를 보고하기 전에 NULL 부터 의심합니다.** "파손주의가 아닌 주문 5건"처럼 이상하게 작은 숫자가 나오면, 조건에 쓴 열에 NULL 이 몇 개인지(`COUNT(*) - COUNT(열)`) 먼저 확인합니다. NULL 을 어떻게 셀지는 기술 문제가 아니라 업무 정의 문제이므로, "메모가 없는 주문도 '파손주의 아님'으로 셀까요?"라고 고객에게 물어 정의를 문서에 남깁니다.

**같은 질문을 다른 길로 검산합니다.** "파손주의 6건 + 파손주의 아님 34건 = 전체 40건"처럼 나눈 조각의 합이 전체와 맞는지 확인하는 습관이 틀린 보고를 막습니다.

**쿼리는 파일로 남깁니다.** 답한 숫자와 함께 그 숫자를 낸 SQL 을 저장소에 남겨 두면 다음 주에 같은 질문이 왔을 때 그대로 다시 돌릴 수 있고, 숫자가 의심받을 때 근거가 됩니다.

> [!TIP]
> 관계 모델의 이론적 배경(관계 대수, SELECT 의 논리적 실행 순서, NULL 3값 논리의 진리표)을 더 깊이 알고 싶다면 CS 코스의 [관계 모델과 SQL 핵심](/courses/cs-db/01-relational/02-relational-sql) 을 읽어 보세요.

## 실습 과제

`exercise.sql` 에는 운영팀장의 질문 다섯 개가 TODO 로 들어 있습니다. 부산행 확정 주문 목록, 서울·경기의 10만 원 이상 주문(괄호 주의), 파손주의 메모가 없는 확정 주문 수(NULL 주의), 4월 18일 주문의 납기일('미정' 표시), 확정 주문 금액 4~6위입니다. 각 TODO 의 `SELECT 'TODO n' AS todo;` 자리를 답 쿼리로 바꾸세요. 채점은 결과 표의 **열 이름** 으로 답을 찾으므로 과제에 적힌 열 이름과 순서를 지켜야 합니다. 틀리면 "취소 주문이 섞였다", "NULL 행을 빠뜨렸다"처럼 어디가 어긋났는지 알려 줍니다.

## 정리

- 관계형 데이터베이스는 데이터를 테이블(행 × 열)로 나눠 저장하고, 기본 키로 행을 식별하고, 외래 키로 테이블을 잇습니다. 키는 데이터베이스가 강제하는 제약입니다.
- `SELECT 열 FROM 테이블 WHERE 조건 ORDER BY 기준 LIMIT n OFFSET m` 이 조회의 뼈대입니다. 실행 순서는 FROM → WHERE → SELECT → ORDER BY → LIMIT 입니다.
- `AND` 는 `OR` 보다 먼저 묶입니다. OR 는 괄호로 감싸거나 `IN` 으로 바꿉니다.
- 행에는 순서가 없습니다. 순서가 필요하면 `ORDER BY` 를, 동점이 있으면 두 번째 기준을 적습니다.
- NULL 은 "모름"입니다. 비교 결과도 NULL 이 되어 WHERE 에서 빠집니다. `IS NULL`, `COALESCE`, `COUNT(*)` 와 `COUNT(열)` 의 차이, `NOT IN` 의 함정을 기억합니다.

## 다음 강의 예고

지금까지는 테이블 하나만 봤습니다. 그런데 "화주별 매출"이나 "배송 실패를 많이 낸 기사"를 알려면 주문·화주·배송·기사 테이블을 이어 붙여야 합니다. 다음 강의 [JOIN과 집계](/courses/fde/04-data-sql/02-joins-aggregation) 에서는 INNER/LEFT JOIN 으로 테이블을 잇고, GROUP BY·HAVING 으로 묶어 세고, 조인 때문에 금액이 두 배로 부풀어 오르는 "팬아웃" 함정을 피하는 법을 배웁니다.
