---
title: "Chroma·Qdrant·LanceDB 실습"
summary: "같은 문서 검색 과제를 Chroma, Qdrant, LanceDB 세 도구로 풀어 봅니다. 컬렉션과 포인트 모델, 페이로드 필터 문법, 업서트와 삭제, 하이브리드 질의를 비교하고, 필터가 검색 결과와 성능에 미치는 영향을 직접 측정합니다."
duration: 55
level: 중급
tags: [rag, chroma, qdrant, lancedb, payload-filter, hybrid-search, collection]
requiresKey: false
objectives:
  - 컬렉션·포인트·페이로드로 구성되는 벡터 DB 데이터 모델을 설명할 수 있다
  - Chroma·Qdrant·LanceDB의 필터 문법 차이를 같은 질의로 비교할 수 있다
  - 사전 필터와 사후 필터의 결과·성능 차이를 측정하고 선택할 수 있다
  - 업서트·삭제·컬렉션 재구성의 동작을 이해하고 중복 없는 갱신을 구현할 수 있다
  - dense와 어휘 점수를 RRF로 결합하는 하이브리드 질의를 구현할 수 있다
---

## 왜 필요한가요?

[FAISS와 hnswlib](/courses/rag/05-vector-databases/02-faiss-hnswlib)는 검색 엔진을 잘 제공하지만, 서비스가 되면 컬렉션·필터·업서트·삭제를 직접 만들어야 합니다. 이때 등장하는 것이 Chroma, Qdrant, LanceDB 같은 도구입니다. 셋 다 "벡터를 넣고 메타데이터로 거른 뒤 가까운 것을 찾는다"는 같은 일을 하지만, 데이터 모델과 질의 문법이 다릅니다.

현업에서 자주 생기는 문제는 다음과 같습니다.

- Chroma에서 `where={"year": {"$gte": 2025}}`로 걸었는데, 왜 결과가 비어 있는가?
- Qdrant의 `must`와 `should`는 각각 AND와 OR인가?
- LanceDB의 `where` 문자열에 벡터 컬럼을 쓰면 왜 안 되는가?
- 같은 문서를 두 번 넣었을 때 중복이 생기지 않게 하려면 `add`와 `upsert` 중 무엇을 써야 하는가?
- 벡터 검색 상위 10개를 뽑은 뒤 메타데이터로 거르면 왜 10개가 안 채워지는가?

이 질문은 모두 **데이터 모델과 질의 의미**를 이해하면 풀립니다. 도구마다 이름은 달라도 개념은 대응됩니다. 컬렉션은 테이블, 포인트는 행, 페이로드는 메타데이터 컬럼, 필터는 WHERE 절입니다. 이 대응을 잡아 두면 새 도구를 배울 때 문법만 확인하면 됩니다.

이 강의는 세 도구의 실제 API를 본문에 보여 주되, 실행 예제는 numpy로 만든 작은 컬렉션으로 같은 의미를 재현합니다. 설치나 서버 없이 필터·업서트·하이브리드의 동작을 확인하고, 실제 도구를 쓸 때 무엇을 확인해야 하는지 익히는 것이 목표입니다.

## 핵심 개념 1: 컬렉션·포인트·페이로드

세 도구의 데이터 모델은 거의 같습니다.

```mermaid
flowchart TB
    subgraph C["컬렉션(Collection) / 테이블(Table)"]
        P1["포인트 1<br/>id=doc-101<br/>vector=[0.02, ...]<br/>payload={tenant:A, year:2026, tag:[반품]}"]
        P2["포인트 2<br/>id=doc-102<br/>vector=[...]<br/>payload={tenant:B, year:2025, tag:[배송]}"]
        P3["포인트 3<br/>id=doc-103<br/>vector=[...]<br/>payload={tenant:A, year:2024, tag:[반품,교환]}"]
    end
    Q[질의 벡터 + 필터] --> C
    C --> R[상위 k개<br/>id + score + payload]
```

**컬렉션(collection)** 은 같은 차원과 거리 함수를 쓰는 벡터들의 묶음입니다. Chroma와 Qdrant는 컬렉션이라는 이름을 쓰고, LanceDB는 테이블이라고 부릅니다. 컬렉션을 만들 때 차원과 메트릭(cosine, L2, dot)을 정합니다. 이후 다른 차원의 벡터를 넣으면 오류가 납니다.

**포인트(point)** 또는 **레코드**는 ID, 벡터, 페이로드로 구성됩니다. ID는 문자열이나 정수입니다. Qdrant는 포인트 ID로 unsigned int 또는 UUID를 주로 쓰고, Chroma와 LanceDB는 문자열 ID를 자연스럽게 씁니다. ID는 업서트와 삭제의 기준이므로 안정적인 문서 ID를 쓰는 것이 좋습니다. 행 번호나 배열 인덱스를 ID로 쓰면 재색인 때 어긋납니다.

**페이로드(payload)** 는 메타데이터입니다. Chroma는 `metadatas`, Qdrant는 `payload`, LanceDB는 벡터가 아닌 일반 컬럼으로 표현합니다. 테넌트, 문서 종류, 작성일, 권한, 원문 URL 같은 값을 넣습니다. 페이로드는 검색 결과를 거르는 데도 쓰지만, 원문을 함께 저장하는 용도로도 씁니다. 다만 큰 원문을 페이로드에 넣으면 저장량과 응답 크기가 커집니다. 원문은 별도 저장소에 두고 ID로 조회하는 편이 나을 때가 많습니다.

세 도구의 API를 나란히 보면 대응이 보입니다.

```python
# Chroma
collection = client.get_or_create_collection("docs", metadata={"hnsw:space": "cosine"})
collection.upsert(ids=["doc-101"], embeddings=[vec], metadatas=[{"tenant": "A"}], documents=["반품은 7일 이내입니다."])
res = collection.query(query_embeddings=[q], n_results=5, where={"tenant": "A"})

# Qdrant
client.create_collection("docs", vectors_config=VectorParams(size=384, distance=Distance.COSINE))
client.upsert("docs", points=[PointStruct(id=101, vector=vec, payload={"tenant": "A"})])
res = client.query_points("docs", query=q, limit=5, query_filter=Filter(must=[FieldCondition(key="tenant", match=MatchValue(value="A"))]))

# LanceDB
table = db.create_table("docs", data=[{"id": "doc-101", "vector": vec, "tenant": "A", "text": "..."}])
res = table.search(q).where("tenant = 'A'").limit(5).to_list()
```

이름은 다르지만 "컬렉션 만들기 → 포인트 넣기 → 벡터와 필터로 질의하기"라는 흐름은 같습니다. 새 도구를 배울 때 이 세 단계를 먼저 찾으세요.

▶ 오른쪽 IDE의 `examples/01_collection_basics.py` 를 실행해 보세요. numpy로 만든 `MiniCollection`에 문서를 넣고, 같은 ID로 다시 넣었을 때 중복이 생기지 않는지, 메타데이터 필터가 결과를 어떻게 줄이는지 확인합니다. 실제 도구의 `upsert` 의미와 비교해 읽으면 좋습니다.

## 핵심 개념 2: 필터 문법 비교

필터는 도구마다 표현이 다르지만 의미는 대응됩니다.

| 의미 | Chroma | Qdrant | LanceDB |
|---|---|---|---|
| 같음 | `{"tenant": "A"}` | `must=[FieldCondition(key="tenant", match=MatchValue(value="A"))]` | `where("tenant = 'A'")` |
| 여러 값 중 하나 | `{"tenant": {"$in": ["A","B"]}}` | `MatchAny(any=["A","B"])` | `where("tenant IN ('A','B')")` |
| 범위 | `{"year": {"$gte": 2025}}` | `Range(gte=2025)` | `where("year >= 2025")` |
| AND | `{"$and": [...]}` | `must=[...]` | `where("... AND ...")` |
| OR | `{"$or": [...]}` | `should=[...]` | `where("... OR ...")` |
| NOT | `{"$not": ...}` 또는 부정 연산 | `must_not=[...]` | `where("NOT ...")` |
| 배열 포함 | `{"tag": {"$in": [...]}}` | `MatchAny` | `array_contains(tag, '반품')` |

Chroma의 필터는 JSON 딕셔너리입니다. 필드에 값을 직접 주면 같음이고, `$in`, `$gte`, `$and`, `$or` 같은 연산자를 씁니다. 버전에 따라 지원 연산자가 다르므로, 사용 중인 버전의 문서를 확인해야 합니다. Qdrant는 `Filter` 객체에 `must`(AND), `should`(OR), `must_not`(NOT)을 넣습니다. 조건은 `FieldCondition`, `Range`, `MatchAny` 등으로 표현합니다. LanceDB는 SQL에 가까운 `where` 문자열을 씁니다. 문자열 따옴표, 날짜 형식, 배열 함수 문법을 확인해야 합니다.

> [!WARNING]
> "필터를 지원한다"는 말만 믿으면 안 됩니다. 필터 필드에 인덱스가 있는지, 배열·범위·중첩 객체를 지원하는지, 필터 선택도가 높을 때 k개를 채우는지 확인해야 합니다. 특히 `where` 문자열은 오타가 런타임 오류로 이어지므로, 가능하면 타입이 있는 빌더를 쓰거나 테스트로 고정하세요.

필터는 **사전 필터**와 **사후 필터**로 나뉩니다. 사전 필터는 조건에 맞는 포인트 집합을 먼저 만들고 그 안에서 검색합니다. 사후 필터는 벡터 검색 상위 N개를 뽑은 뒤 조건을 적용합니다. 전자는 정확하지만 조건 집합이 크면 느리고, 후자는 빠르지만 조건에 맞는 문서가 적으면 결과가 비거나 recall이 떨어집니다.

```mermaid
flowchart LR
    Q[질의 + tenant=A] --> S[벡터 top-100 검색]
    S --> F[tenant=A 만 남김]
    F --> R1[3개만 남음<br/>k=10 미달]
    Q --> P[tenant=A 포인트 집합]
    P --> V[그 안에서 top-10]
    V --> R2[10개 채움<br/>집합이 크면 느림]
```

Qdrant는 필터를 그래프 탐색 중에 반영하는 **필터 인지 HNSW**를 제공하고, Chroma와 LanceDB도 필터를 질의 계획에 통합합니다. 하지만 내부 구현은 버전과 설정에 따라 다릅니다. 실제 데이터에서 선택도 1%, 10%, 50%로 나눠 결과 수와 지연을 재는 것이 가장 확실합니다.

## 핵심 개념 3: 업서트·삭제·재구성

문서는 한 번 넣고 끝나지 않습니다. 오탈자를 고치고, 정책이 바뀌고, 오래된 문서를 지웁니다. 이때 `add`와 `upsert`의 차이가 중요합니다.

- `add`: 같은 ID가 있으면 오류를 내거나 중복을 만들 수 있습니다. 데이터가 한 번만 들어온다고 보장될 때 씁니다.
- `upsert`: 같은 ID가 있으면 갱신하고, 없으면 삽입합니다. 재색인 파이프라인의 기본 연산입니다.
- `delete`: ID 또는 필터로 지웁니다. Qdrant는 `points_selector`, Chroma는 `delete(ids=...)`, LanceDB는 `delete("id = ...")`를 씁니다.

업서트를 쓸 때도 **벡터와 페이로드를 함께 갱신**해야 합니다. 벡터만 갱신하고 페이로드를 그대로 두면, 원문은 바뀌었는데 메타데이터는 옛날 값인 상태가 됩니다. 반대로 페이로드만 갱신하면 검색 결과가 새 원문과 어긋납니다. 가능하면 한 번의 업서트로 둘을 함께 보내세요.

삭제는 논리 삭제와 물리 삭제로 나뉩니다. HNSW 기반 시스템은 삭제를 tombstone으로 표시하고 검색에서 제외합니다. 시간이 지나면 tombstone이 쌓여 메모리와 검색 효율이 나빠집니다. Qdrant는 최적화(optimizer)가 세그먼트를 병합하고, Chroma와 LanceDB도 내부적으로 파일·세그먼트를 재구성합니다. 하지만 즉시 반영된다고 가정하지 말고, 삭제 후 검색 결과와 저장량을 확인하세요.

컬렉션을 **재구성**하는 방법도 필요합니다. 임베딩 모델을 바꾸면 차원이 달라지거나 분포가 바뀝니다. 기존 컬렉션에 새 벡터를 섞으면 검색이 망가집니다. 새 컬렉션을 만들어 전체를 재색인하고, 별칭(alias)이나 애플리케이션 설정을 바꿔 전환합니다. 전환 중에는 읽기 트래픽을 새 컬렉션으로 점진적으로 옮기고, 문제가 있으면 이전 컬렉션으로 되돌립니다.

▶ `examples/02_filter_semantics.py` 를 실행해 보세요. 같은 데이터에서 사후 필터와 사전 필터를 각각 적용해 결과 수와 recall을 비교합니다. 필터 선택도가 낮아질수록 사후 필터가 왜 불리해지는지 숫자로 확인합니다.

## 핵심 개념 4: 하이브리드 질의

RAG 질의는 의미 검색만으로 부족합니다. 주문 번호 `HB-2026-01`, 오류 코드 `E4021`, 제품명처럼 **정확히 일치해야 하는 토큰**은 dense 임베딩보다 어휘 검색이 강합니다. 반대로 "돈은 언제 돌려받나요?"처럼 표현이 다른 질의는 dense가 강합니다. 그래서 두 결과를 결합하는 **하이브리드 검색(hybrid search)** 이 필요합니다.

가장 단순한 결합은 점수를 정규화해 더하는 것입니다. 하지만 BM25 점수는 수십, 코사인은 0~1이라 스케일이 다릅니다. 정규화를 잘못하면 한쪽이 순위를 지배합니다. **RRF(Reciprocal Rank Fusion)** 는 점수 대신 순위를 씁니다.

$$
\mathrm{RRF}(d) = \sum_{r \in R} \frac{1}{k + \mathrm{rank}_r(d)}
$$

`k`는 보통 60을 쓰고, `rank`는 1부터 시작합니다. 여러 검색 결과에 모두 등장하는 문서가 높은 점수를 받습니다. 점수 스케일을 맞출 필요가 없어 구현이 단순하고, 이질적인 검색기를 합칠 때 안정적입니다.

```python
def rrf(rankings, k=60):
    scores = {}
    for ranking in rankings:
        for rank, doc_id in enumerate(ranking, start=1):
            scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + rank)
    return sorted(scores, key=scores.get, reverse=True)
```

Qdrant는 sparse vector와 dense vector를 함께 저장하고 `prefetch`로 두 질의를 실행한 뒤 `fusion=RRF`로 합칠 수 있습니다. LanceDB는 full-text search와 벡터 검색을 각각 실행해 RRF나 리랭커로 결합합니다. Chroma는 버전에 따라 full-text·하이브리드 지원이 다르므로, 사용 중인 버전의 기능을 확인해야 합니다. 지원이 부족하면 애플리케이션에서 두 검색을 호출해 RRF로 합치면 됩니다.

| 항목 | dense | 어휘(BM25) | 하이브리드 |
|---|---|---|---|
| 의미 유사 | 강함 | 약함 | 강함 |
| 정확 토큰 | 약함 | 강함 | 강함 |
| 한국어 조사 | 대체로 강함 | 토큰화에 의존 | 보완 |
| 구현 | 임베딩+ANN | 역색인 | 둘 다 |
| 비용 | 임베딩·ANN | 역색인 | 합산 |

▶ `examples/03_hybrid_rrf.py` 를 실행해 보세요. 정확한 주문 번호 질의와 의역 질의에서 dense와 어휘 검색의 순위가 어떻게 다른지 보고, RRF로 합친 순위를 확인합니다. 필터를 함께 걸어도 하이브리드가 동작하는지 봅니다.

## 핵심 개념 5: 세 도구의 성격과 선택

| 항목 | Chroma | Qdrant | LanceDB |
|---|---|---|---|
| 형태 | 임베디드/서버 | 서버(로컬 모드 포함) | 임베디드(파일 기반) |
| 데이터 모델 | 컬렉션·문서·메타데이터 | 컬렉션·포인트·페이로드 | 테이블·컬럼 |
| 필터 | JSON where | Filter(must/should/must_not) | SQL where |
| 하이브리드 | 버전별 차이 | sparse+dense, RRF | FTS+벡터, 리랭커 |
| 강점 | 빠른 시작, 파이썬 친화 | 필터·운영 기능, 성능 | 로컬 파일·버전 관리, 분석 |
| 주의 | 대규모·동시성 | 서버 운영·리소스 | 동시 쓰기·생태계 |

Chroma는 노트북과 소규모 서비스에서 시작하기 가장 쉽습니다. 컬렉션을 만들고 `add`/`query`를 호출하면 됩니다. 다만 여러 프로세스가 동시에 쓰는 운영이나 대규모 필터에서는 한계를 확인해야 합니다.

Qdrant는 필터와 운영 기능이 잘 갖춰진 전용 DB입니다. 로컬 모드로 시작할 수 있고, 서버로 옮길 때 API가 거의 같습니다. 페이로드 인덱스, 필터 인지 HNSW, 스냅샷, 샤딩을 제공합니다. 대신 서버 리소스와 운영 지식이 필요합니다.

LanceDB는 Lance 파일 형식을 쓰는 임베디드 벡터 DB입니다. 로컬 디렉터리나 오브젝트 스토리지에 테이블을 두고, SQL에 가까운 필터와 버전 관리를 제공합니다. 분석·배치·데스크톱 앱에 잘 맞습니다. 다만 다중 프로세스 동시 쓰기와 생태계 성숙도는 확인이 필요합니다.

선택은 기능 목록보다 **운영 형태**로 하는 편이 낫습니다. 노트북에서 시작해 서버로 키울 계획이면 Qdrant, 기존 파이썬 앱에 붙이고 데이터가 작으면 Chroma, 로컬 파일·분석 파이프라인이 중심이면 LanceDB가 출발점이 될 수 있습니다. 물론 실제 결정은 [벡터 DB 지형도](/courses/rag/05-vector-databases/01-landscape)에서처럼 요구사항 점수와 벤치마크로 내려야 합니다.

## 실무에서는

**필터 필드에 인덱스를 만듭니다.** 테넌트 ID, 문서 종류, 날짜처럼 자주 거르는 필드는 페이로드 인덱스나 컬럼 인덱스가 필요합니다. 인덱스가 없으면 필터가 전체 스캔이 되어 지연이 튑니다. Qdrant의 `create_payload_index`, LanceDB의 scalar index, Chroma의 메타데이터 인덱스 설정을 확인하세요.

**업서트를 멱등하게 만듭니다.** 같은 배치를 두 번 처리해도 결과가 같아야 합니다. 문서 ID를 안정적으로 만들고, `upsert`를 쓰고, 배치 재시도에 대비합니다. 파이프라인이 중간에 실패하면 어디까지 반영됐는지 추적할 수 있어야 합니다.

**삭제를 지연 처리하지 않습니다.** 삭제 요청이 검색에 반영되는 시간(전파 지연)을 측정합니다. 권한이 회수된 문서가 검색에 남아 있으면 보안 사고입니다. 필요하면 애플리케이션에서 한 번 더 권한을 확인합니다.

**하이브리드는 평가로 검증합니다.** dense만 쓸 때와 RRF를 쓸 때를 같은 질문 세트로 비교합니다. 정확 토큰 질의와 의역 질의를 나눠서 봐야 어느 쪽이 좋아졌는지 알 수 있습니다. [검색 평가](/courses/rag/08-evaluation-operations/01-retrieval-evaluation)의 recall@k·MRR을 사용하세요.

**컬렉션 이름에 버전을 넣습니다.** `docs_v3_202612`처럼 임베딩 모델·청킹·날짜를 담으면 재색인과 롤백이 쉬워집니다. 별칭(`docs_current`)을 두고 전환하면 애플리케이션 코드를 바꾸지 않아도 됩니다.

## 정리

- 세 도구의 데이터 모델은 컬렉션·포인트·페이로드로 대응됩니다. 컬렉션은 테이블, 포인트는 행, 페이로드는 메타데이터 컬럼입니다.
- 필터 문법은 JSON(Chroma), Filter 객체(Qdrant), SQL 문자열(LanceDB)로 다르지만 의미는 대응됩니다. 지원 연산자와 인덱스를 확인해야 합니다.
- 사전 필터는 정확하지만 느릴 수 있고, 사후 필터는 빠르지만 선택도가 높으면 결과가 빈다. 실제 분포로 측정합니다.
- `add`보다 `upsert`가 재색인에 안전합니다. 벡터와 페이로드를 함께 갱신하고, 삭제 전파 지연을 확인합니다.
- 하이브리드는 dense와 어휘 검색을 RRF로 합칩니다. 점수 스케일 문제를 피하고 정확 토큰과 의역 질의를 함께 처리합니다.
- 도구 선택은 기능 목록보다 운영 형태와 팀 역량으로 결정합니다. 컬렉션 버전과 별칭으로 전환·롤백을 준비합니다.

실습 과제(`exercise.py`)에서는 메타데이터 필터가 있는 `MiniCollection`과 RRF 결합 함수를 구현합니다.

## 다음 강의 예고

다음 강의 [Postgres와 pgvector](/courses/rag/05-vector-databases/04-postgres-pgvector)에서는 벡터 검색을 SQL과 결합합니다. 트랜잭션·조인·권한을 그대로 쓰면서 HNSW/IVFFlat 인덱스를 다루고, 하이브리드 쿼리를 SQL로 작성합니다.

## 더 읽을거리

- Chroma 문서 — 컬렉션, `where` 필터, 영속성 모드
- Qdrant 문서 — 페이로드, 필터, `query_points`, 하이브리드 질의
- LanceDB 문서 — 테이블, SQL 필터, full-text search, 버전 관리
- RRF 원논문(Cormack et al., 2009) — Reciprocal Rank Fusion
- Qdrant 블로그 — 필터 인지 HNSW와 페이로드 인덱스
