---
title: "Postgres와 pgvector"
summary: "벡터 검색을 기존 관계형 데이터베이스에 통합합니다. pgvector의 vector 타입과 거리 연산자, HNSW·IVFFlat 인덱스, SQL 필터·조인·권한, 트랜잭션 업서트, 하이브리드 쿼리를 다룹니다. 샌드박스에서는 SQLite로 같은 질의 구조를 실습합니다."
duration: 55
level: 중급
tags: [rag, postgresql, pgvector, sql, hnsw, ivfflat, hybrid-search]
requiresKey: false
objectives:
  - pgvector의 vector 타입과 코사인·내적·L2 거리 연산자를 구분해 사용할 수 있다
  - HNSW와 IVFFlat 인덱스의 DDL·파라미터·생성 시점을 상황에 맞게 선택할 수 있다
  - SQL WHERE·JOIN으로 권한과 메타데이터를 먼저 거른 뒤 벡터 검색을 수행할 수 있다
  - 트랜잭션 안에서 문서와 벡터를 업서트하고 삭제·재색인의 일관성을 유지할 수 있다
  - SQL 필터 결과와 벡터 결과를 RRF로 결합하는 하이브리드 질의를 작성할 수 있다
---

## 왜 필요한가요?

많은 조직에는 이미 PostgreSQL이 있습니다. 고객, 주문, 계약, 권한, 감사 로그가 모두 그 안에 있고, 백업·복제·모니터링·접근 제어도 그 체계로 돌아갑니다. RAG를 위해 별도 벡터 DB를 새로 도입하면 이 체계가 하나 더 늘어납니다. 데이터 동기화, 장애 대응, 권한 일관성이라는 부담이 따라옵니다.

**pgvector** 는 PostgreSQL에 벡터 타입과 인덱스를 추가하는 확장입니다. 문서 청크와 임베딩을 기존 테이블에 넣고, SQL로 필터·조인·정렬하면서 벡터 유사도까지 계산할 수 있습니다. "이 고객사의 계약 중 2026년 이후 문서에서 질문과 가까운 것"을 하나의 쿼리로 표현할 수 있다는 뜻입니다.

물론 한계도 있습니다. 벡터 검색의 튜닝 폭이 전용 DB보다 좁고, 대규모에서는 인덱스 메모리와 빌드 시간이 문제가 됩니다. 필터 선택도가 높으면 플래너가 인덱스를 포기하고 전체 스캔을 할 수도 있습니다. 그래서 pgvector를 쓴다는 것은 "SQL의 장점을 얻는 대신 벡터 특화 기능을 어느 정도 포기한다"는 선택입니다.

이 강의는 PostgreSQL 문법을 그대로 보여 주되, 실행 예제는 샌드박스의 SQLite로 같은 구조를 재현합니다. `vector(384)` 타입 대신 BLOB에 float32를 저장하고, `<=>` 연산자 대신 numpy로 코사인을 계산합니다. SQL 필터·조인·트랜잭션·RRF는 그대로 실습할 수 있습니다. 실제 PostgreSQL에서는 거리 계산 부분만 pgvector 연산자로 바꾸면 됩니다.

## 핵심 개념 1: vector 타입과 거리 연산자

pgvector를 쓰려면 확장을 설치하고 활성화합니다.

```sql
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE documents (
    id          text PRIMARY KEY,
    tenant      text NOT NULL,
    doc_type    text NOT NULL,
    created_at  date NOT NULL,
    content     text NOT NULL,
    embedding   vector(384) NOT NULL
);
```

`vector(384)`는 384차원 float32 벡터입니다. 차원을 고정하면 잘못된 차원의 입력을 데이터베이스가 거부합니다. 임베딩 모델을 바꿔 차원이 달라지면 컬럼 타입도 바꿔야 하므로, 모델 버전을 별도 컬럼이나 테이블로 관리하는 편이 좋습니다.

거리 연산자는 세 가지가 핵심입니다.

| 연산자 | 의미 | 값이 작을수록 | 인덱스 opclass |
|---|---|---|---|
| `<=>` | 코사인 거리 = 1 - 코사인 유사도 | 유사 | `vector_cosine_ops` |
| `<#>` | 음의 내적 | 유사 | `vector_ip_ops` |
| `<->` | 유클리드 거리 | 가까움 | `vector_l2_ops` |

```sql
-- 코사인 거리 기준 상위 10개
SELECT id, content, embedding <=> :query_vec AS distance
FROM documents
WHERE tenant = 'acme'
ORDER BY embedding <=> :query_vec
LIMIT 10;
```

`<=>`는 **거리**이므로 `ORDER BY ... ASC`가 유사도 높은 순서입니다. 내적을 유사도로 쓰려면 `<#>`가 음수를 반환한다는 점을 기억해야 합니다. `ORDER BY embedding <#> query`도 오름차순이지만, 값을 그대로 표시하면 음수입니다. 혼동을 줄이려면 코사인 거리로 통일하고, 정규화된 벡터를 쓰는 것이 좋습니다.

> [!WARNING]
> `ORDER BY`에 거리 식을 그대로 쓰고 `LIMIT`을 붙여야 인덱스를 탑니다. 벡터를 애플리케이션으로 가져와 정렬하면 인덱스가 무의미해지고, 전체 행을 전송하느라 지연과 메모리가 폭발합니다. 정렬과 제한은 SQL 안에서 끝내세요.

## 핵심 개념 2: HNSW와 IVFFlat

pgvector는 두 가지 ANN 인덱스를 제공합니다.

```sql
-- HNSW: 높은 recall, 메모리 사용 많음, 증분 삽입에 상대적으로 유연
CREATE INDEX documents_embedding_hnsw
ON documents USING hnsw (embedding vector_cosine_ops)
WITH (m = 16, ef_construction = 200);

-- IVFFlat: 학습 필요, 메모리 절약, 데이터가 많고 갱신이 적을 때
CREATE INDEX documents_embedding_ivf
ON documents USING ivfflat (embedding vector_cosine_ops)
WITH (lists = 100);
```

**HNSW**는 그래프 인덱스입니다. `m`은 노드당 이웃 수, `ef_construction`은 구축 시 후보 수입니다. 검색 시에는 세션 파라미터 `hnsw.ef_search`로 recall과 지연을 조정합니다. 기본값은 보통 40이며, `SET LOCAL hnsw.ef_search = 100;`처럼 트랜잭션 안에서 바꿀 수 있습니다. [HNSW 직접 구현](/courses/rag/04-vector-search-internals/03-hnsw)에서 본 파라미터와 같은 의미입니다.

**IVFFlat**은 벡터를 `lists`개의 클러스터로 나눕니다. 검색 시 `ivfflat.probes`개의 클러스터만 봅니다. 인덱스를 만들기 전에 데이터가 있어야 하며, 데이터가 늘면 재학습이 필요합니다. `lists`는 대략 행 수의 제곱근에서 시작한다고 알려져 있지만, 데이터 분포에 따라 다릅니다. 행이 적을 때 IVFFlat은 오히려 느릴 수 있습니다.

| 항목 | HNSW | IVFFlat |
|---|---|---|
| 구조 | 그래프 | 클러스터 리스트 |
| 학습 | 불필요 | 필요(데이터 존재 후) |
| 검색 튜닝 | `hnsw.ef_search` | `ivfflat.probes` |
| 메모리 | 상대적으로 많음 | 상대적으로 적음 |
| 삽입 | 비교적 유연 | 리스트 재분배·재학습 필요 |
| 적합 | recall 우선, 중대규모 | 메모리 제약, 대규모·배치 |

인덱스는 **데이터를 넣은 뒤** 만드는 것이 일반적입니다. 빈 테이블에 HNSW를 만들면 이후 삽입이 인덱스에 반영되지만, 대량 초기 적재는 인덱스 없이 넣고 한 번에 만드는 편이 빠릅니다. 운영 중 인덱스 생성은 테이블 잠금을 일으킬 수 있으므로 `CREATE INDEX CONCURRENTLY`를 검토합니다. 다만 동시 생성은 트랜잭션 밖에서 실행해야 하고, 실패 시 invalid 인덱스가 남을 수 있습니다.

```mermaid
flowchart LR
    A[문서 적재] --> B{초기 대량인가?}
    B -->|예| C[인덱스 없이 COPY]
    C --> D[CREATE INDEX<br/>HNSW 또는 IVFFlat]
    B -->|아니요| E[기존 인덱스에 INSERT]
    D --> F[ANALYZE]
    E --> F
    F --> G[질의 계획 확인]
```

## 핵심 개념 3: 필터·조인·권한을 SQL로 처리한다

pgvector의 가장 큰 장점은 **벡터 검색 전에 SQL로 후보를 줄일 수 있다**는 점입니다. 문서 테이블에 테넌트, 부서, 공개 범위를 두고 WHERE로 거릅니다. 권한은 별도 테이블과 조인해 처리할 수 있습니다.

```sql
SELECT d.id, d.content, d.embedding <=> :q AS distance
FROM documents d
JOIN document_acl a ON a.document_id = d.id
WHERE d.tenant = :tenant
  AND a.role = ANY(:roles)
  AND d.created_at >= :since
ORDER BY d.embedding <=> :q
LIMIT 10;
```

이 쿼리는 "내 역할이 접근할 수 있고, 특정 테넌트이며, 특정 날짜 이후인 문서"로 후보를 줄인 뒤 벡터 거리로 정렬합니다. 권한이 없는 문서가 결과에 섞일 가능성이 줄어듭니다. 애플리케이션에서 검색 후 권한을 거르는 방식보다 안전합니다.

하지만 필터가 **얼마나 많은 행을 남기는지**가 성능을 좌우합니다. 조건에 맞는 행이 전체의 80%면 인덱스가 유용하고, 0.1%면 플래너가 "인덱스로 10개 찾고 필터링"하는 것보다 "조건에 맞는 행을 찾아 정렬"하는 편이 낫다고 판단할 수 있습니다. 어느 쪽이든 결과는 맞지만, 후자는 전체 스캔에 가까워질 수 있습니다.

필터 선택도가 높은 질의가 많다면 다음을 검토합니다.

- **부분 인덱스(partial index)**: `WHERE tenant = 'acme'`처럼 고정 조건이면 그 조건만 담은 인덱스를 만듭니다.
- **복합 인덱스**: 필터 컬럼과 벡터를 함께 인덱싱하는 것은 pgvector에서 일반적이지 않지만, 필터 컬럼의 B-tree 인덱스로 후보를 줄일 수 있습니다.
- **파티셔닝**: 테넌트나 날짜로 테이블을 나누고, 각 파티션에 벡터 인덱스를 둡니다.
- **쿼리 분리**: 권한·필터로 ID 집합을 먼저 구하고, 그 ID로 벡터 검색을 하는 2단계 쿼리. ID가 많으면 `ANY(array)`가 비효율적일 수 있습니다.
- **iterative scan**: 최근 pgvector 버전은 필터로 결과가 부족할 때 인덱스 탐색을 이어 가는 기능을 제공합니다. 사용 중인 버전의 문서를 확인하세요.

> [!IMPORTANT]
> `EXPLAIN (ANALYZE, BUFFERS)`로 실제 계획을 확인하세요. "Index Scan using documents_embedding_hnsw"가 나오는지, Filter에서 몇 행이 버려지는지, 정렬이 메모리에서 끝나는지 봐야 합니다. 쿼리가 맞아도 계획이 나쁘면 느립니다.

## 핵심 개념 4: 트랜잭션 업서트와 재색인

문서와 벡터는 함께 갱신되어야 합니다. PostgreSQL에서는 같은 트랜잭션에 넣을 수 있습니다.

```sql
BEGIN;

INSERT INTO documents (id, tenant, doc_type, created_at, content, embedding)
VALUES (:id, :tenant, :doc_type, :created_at, :content, :embedding)
ON CONFLICT (id) DO UPDATE SET
    tenant = EXCLUDED.tenant,
    doc_type = EXCLUDED.doc_type,
    created_at = EXCLUDED.created_at,
    content = EXCLUDED.content,
    embedding = EXCLUDED.embedding;

COMMIT;
```

`ON CONFLICT`는 업서트를 한 문장으로 처리합니다. 애플리케이션에서 "있는지 조회 → 있으면 UPDATE → 없으면 INSERT"를 하면 동시성 문제와 왕복 지연이 생깁니다. 데이터베이스의 원자적 업서트를 쓰는 편이 안전합니다.

삭제도 트랜잭션으로 처리합니다. 문서 행을 지우면 ACL·청크·벡터가 함께 지워져야 합니다. 외래 키 `ON DELETE CASCADE`를 쓰거나, 삭제 작업을 하나의 트랜잭션으로 묶습니다. 검색 인덱스는 삭제 후에도 tombstone을 남길 수 있으므로, `VACUUM`·`REINDEX`·인덱스 재구성 주기를 정해야 합니다.

임베딩 모델을 바꾸면 **재색인**이 필요합니다. 기존 행의 `embedding`을 새 모델 벡터로 바꾸는 동안 검색이 중단되지 않게 하려면, 새 컬럼이나 새 테이블에 벡터를 채우고 준비가 끝나면 전환합니다.

```sql
ALTER TABLE documents ADD COLUMN embedding_v2 vector(768);
-- 배치로 embedding_v2 채우기
-- 검증 후:
ALTER TABLE documents RENAME COLUMN embedding TO embedding_old;
ALTER TABLE documents RENAME COLUMN embedding_v2 TO embedding;
-- 새 인덱스 생성, 이전 인덱스 삭제
```

전환 중에는 두 버전의 벡터가 섞이지 않도록 애플리케이션이 어떤 컬럼을 쓰는지 명확히 해야 합니다. [벡터 DB 운영](/courses/rag/05-vector-databases/05-operating-vector-db)에서 무중단 재색인을 더 자세히 다룹니다.

▶ 오른쪽 IDE의 `examples/01_sql_filter_and_rank.py` 를 실행해 보세요. SQLite에 문서·테넌트·연도·벡터를 넣고, WHERE로 후보를 줄인 뒤 numpy 코사인으로 정렬합니다. `EXPLAIN QUERY PLAN`으로 필터가 인덱스를 타는지도 확인합니다. 실제 pgvector에서는 마지막 정렬이 `ORDER BY embedding <=> :q`로 바뀝니다.

## 핵심 개념 5: SQL 하이브리드 검색

pgvector만으로는 정확 토큰 검색이 약합니다. PostgreSQL에는 전문 검색(Full Text Search)이 있고, `to_tsvector`·`tsquery`·`ts_rank`로 어휘 점수를 낼 수 있습니다. 한국어 형태소 분석은 기본 설정만으로 부족할 수 있으므로, 별도 확장이나 애플리케이션 토큰화를 검토해야 합니다.

가장 단순한 하이브리드는 두 결과를 각각 구해 RRF로 합치는 것입니다.

```sql
WITH vector_hits AS (
    SELECT id, ROW_NUMBER() OVER (ORDER BY embedding <=> :q) AS rank
    FROM documents
    WHERE tenant = :tenant
    ORDER BY embedding <=> :q
    LIMIT 50
),
text_hits AS (
    SELECT id, ROW_NUMBER() OVER (ORDER BY ts_rank(search_vector, query) DESC) AS rank
    FROM documents, websearch_to_tsquery('simple', :query_text) query
    WHERE tenant = :tenant AND search_vector @@ query
    ORDER BY ts_rank(search_vector, query) DESC
    LIMIT 50
)
SELECT id, SUM(1.0 / (60 + rank)) AS rrf_score
FROM (
    SELECT id, rank FROM vector_hits
    UNION ALL
    SELECT id, rank FROM text_hits
) hits
GROUP BY id
ORDER BY rrf_score DESC
LIMIT 10;
```

`ROW_NUMBER()`로 각 검색의 순위를 매기고, `1/(60+rank)`를 더합니다. 점수 스케일을 맞출 필요가 없어 [BM25와 하이브리드 검색](/courses/rag/06-retrieval-quality/01-bm25-hybrid)에서 본 RRF와 같은 원리입니다.

전문 검색 인덱스는 `GIN`을 씁니다.

```sql
ALTER TABLE documents ADD COLUMN search_vector tsvector
GENERATED ALWAYS AS (to_tsvector('simple', content)) STORED;
CREATE INDEX documents_search_gin ON documents USING gin (search_vector);
```

`simple` 설정은 형태소 분석 없이 소문자화·토큰 분리만 합니다. 한국어 조사·어미를 처리하려면 한국어 설정이나 외부 형태소 분석기를 써야 합니다. 정확한 제품명·코드에는 `pg_trgm`의 trigram 인덱스가 도움이 될 수 있습니다.

> [!TIP]
> 하이브리드 쿼리는 각 검색에 **같은 필터**를 먼저 적용해야 합니다. 벡터 결과와 텍스트 결과를 합친 뒤 권한을 거르면, 결과 수가 부족해지고 권한 없는 문서가 중간 단계에 노출될 수 있습니다.

▶ `examples/02_acl_join.py` 를 실행해 보세요. 문서 테이블과 ACL 테이블을 조인해 사용자가 접근 가능한 문서만 검색합니다. 검색 후 권한을 거르는 방식과 비교해, 왜 사전 조인이 안전한지 확인합니다.

▶ `examples/03_hybrid_sql.py` 를 실행해 보세요. SQL로 후보를 가져와 어휘 점수와 벡터 점수를 각각 계산하고, RRF로 합칩니다. 같은 필터를 두 검색에 모두 적용하는 구조를 확인합니다.

## 실무에서는

**인덱스와 파라미터를 데이터로 정합니다.** HNSW의 `m`, `ef_construction`, `hnsw.ef_search`와 IVFFlat의 `lists`, `ivfflat.probes`는 데이터·질의·recall 목표에 따라 다릅니다. 작은 표본으로 recall@10과 p95 지연을 재고, 곡선을 그려 결정하세요. 기본값을 그대로 쓰면 대규모에서 실망할 수 있습니다.

**연결 풀과 타임아웃을 설정합니다.** 벡터 검색은 행 수가 많으면 CPU를 오래 씁니다. `statement_timeout`, `idle_in_transaction_session_timeout`을 두고, 느린 질의를 로그로 남깁니다. 트랜잭션을 오래 열어 두면 인덱스 정리와 잠금에 영향을 줍니다.

**배치 적재와 인덱스 생성을 분리합니다.** 초기 적재는 인덱스 없이 `COPY`로 넣고, 완료 후 인덱스를 만듭니다. 인덱스가 있는 상태에서 대량 삽입하면 HNSW 갱신 비용이 커집니다. 적재 후 `ANALYZE`를 실행해 플래너 통계를 갱신하세요.

**권한을 검색 조건에 포함합니다.** ACL을 애플리케이션에서 나중에 거르면, 검색 결과 수가 줄고 권한 누락 위험이 생깁니다. SQL JOIN으로 먼저 제한하고, 필요하면 행 수준 보안(RLS)도 검토합니다. RLS는 정책을 중앙화하지만, 벡터 인덱스와의 상호작용을 테스트해야 합니다.

**백업과 복구를 훈련합니다.** pgvector 인덱스는 재생성할 수 있지만, 원본 벡터와 원문은 백업해야 합니다. 복구 후 인덱스를 다시 만들 시간을 포함해 RTO를 계산하세요. 큰 테이블은 인덱스 재생성에 몇 시간이 걸릴 수 있습니다.

**전용 DB와의 경계를 정합니다.** 데이터가 수천만 건을 넘고 벡터 검색이 제품의 핵심이면, pgvector의 인덱스 메모리·필터 성능이 한계에 닿을 수 있습니다. 그때는 [벡터 DB 지형도](/courses/rag/05-vector-databases/01-landscape)의 기준으로 전용 DB를 검토하되, 기존 SQL 데이터와의 조인 필요성을 함께 저울질하세요.

## 정리

- pgvector는 PostgreSQL에 `vector(n)` 타입과 `<=>`·`<#>`·`<->` 연산자를 추가합니다. 코사인 거리는 작을수록 유사합니다.
- HNSW는 그래프 인덱스로 recall이 좋고, IVFFlat은 클러스터 기반으로 메모리를 아낍니다. 인덱스는 데이터 적재 후 만드는 것이 일반적입니다.
- WHERE·JOIN으로 테넌트·권한·날짜를 먼저 거르면 안전하고 빠릅니다. 필터 선택도가 높으면 플래너가 인덱스를 포기할 수 있으므로 `EXPLAIN ANALYZE`로 확인합니다.
- 문서와 벡터는 같은 트랜잭션에서 `INSERT ... ON CONFLICT`로 업서트합니다. 삭제는 CASCADE나 명시적 트랜잭션으로 일관성을 지킵니다.
- 하이브리드는 벡터 결과와 전문 검색 결과를 각각 구해 RRF로 합칩니다. 두 검색에 같은 필터를 먼저 적용합니다.
- 임베딩 모델을 바꾸면 새 컬럼·새 인덱스로 재색인하고 전환합니다. 백업·복구·인덱스 재생성 시간을 미리 계산합니다.

실습 과제(`exercise.py`)에서는 SQLite에서 문서·ACL 테이블을 만들고, 필터·조인 후 벡터 순위를 내는 검색 함수를 구현합니다.

## 다음 강의 예고

다음 강의 [벡터 DB 운영](/courses/rag/05-vector-databases/05-operating-vector-db)에서는 인덱싱 파이프라인, 증분 업데이트·삭제, 멀티테넌시, 샤딩·복제, 비용 산정을 다룹니다. 검색 품질을 유지하면서 데이터와 트래픽이 늘어나는 상황을 설계합니다.

## 더 읽을거리

- pgvector GitHub — 타입, 연산자, HNSW·IVFFlat 파라미터
- PostgreSQL 문서 — `EXPLAIN`, `CREATE INDEX CONCURRENTLY`, 트랜잭션
- PostgreSQL 전문 검색 문서 — `tsvector`, `tsquery`, GIN
- pgvector 위키 — 인덱스 튜닝과 필터링 팁
- Cormack et al., Reciprocal Rank Fusion — RRF 원논문
