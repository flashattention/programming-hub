---
title: "FAISS와 hnswlib 실습"
summary: "벡터 검색 라이브러리의 대표 주자인 FAISS와 hnswlib를 실습합니다. 인덱스 팩토리 문자열을 읽고, 학습·추가·검색·저장의 순서를 익히며, ID 매핑과 삭제, 인덱스 선택 기준을 다룹니다. 라이브러리가 대신 해 주지 않는 운영 책임도 함께 확인합니다."
duration: 55
level: 중급
tags: [rag, faiss, hnswlib, index-factory, ann, persistence]
requiresKey: false
objectives:
  - FAISS 인덱스 팩토리 문자열을 읽고 데이터 규모에 맞는 인덱스를 고를 수 있다
  - 학습(train)·추가(add)·검색(search)·저장(write_index)의 순서와 이유를 설명할 수 있다
  - hnswlib의 space·M·ef_construction·ef를 설정하고 저장·로드할 수 있다
  - 외부 ID와 내부 벡터 순서를 매핑하고 삭제·갱신을 처리할 수 있다
  - 라이브러리와 벡터 DB의 책임 경계를 구분해 도입 여부를 판단할 수 있다
---

## 왜 필요한가요?

[벡터 DB 지형도](/courses/rag/05-vector-databases/01-landscape)에서 라이브러리 범주를 봤습니다. FAISS와 hnswlib는 이 범주의 대표 주자입니다. 둘 다 검색 성능이 뛰어나고, 많은 전용 벡터 DB가 내부적으로 같은 계열의 인덱스를 씁니다. 라이브러리를 직접 다뤄 보면 "DB가 무엇을 대신 해 주는가"가 선명해집니다.

FAISS는 Facebook(현 Meta)에서 시작한 벡터 검색 라이브러리입니다. 인덱스 종류가 매우 많고, 수십억 벡터를 다루는 연구·배치 파이프라인에서 널리 쓰입니다. hnswlib는 HNSW에 집중한 작은 라이브러리로, API가 단순하고 단일 프로세스 서비스에 넣기 쉽습니다.

둘 다 "벡터를 넣고 가까운 것을 찾는다"는 일을 합니다. 하지만 실제 코드를 쓰면 바로 벽에 부딪힙니다.

- `IndexFlatIP`와 `IndexFlatL2`는 무엇이 다른가?
- 왜 어떤 인덱스는 `train()`을 먼저 호출해야 하는가?
- `add()`만 하면 검색이 되는데, ID는 어디에 저장되는가?
- 인덱스를 파일로 저장했다가 다른 서버에서 읽으면 그대로 동작하는가?
- 문서를 삭제했을 때 인덱스에서 정말 사라지는가?

이 강의는 라이브러리 API의 개념을 하나씩 풀고, 같은 동작을 numpy로 축소 구현해 원리를 확인합니다. 실행 예제는 FAISS나 hnswlib를 설치하지 않아도 동작하도록 만들었습니다. 실제 API 코드는 본문에 그대로 적어 두므로, 라이브러리가 있는 환경에서는 같은 순서로 따라 할 수 있습니다.

## 핵심 개념 1: 인덱스 팩토리 — 문자열이 구조를 정한다

FAISS의 큰 특징은 **인덱스 팩토리(index factory)** 입니다. 인덱스의 구조와 파라미터를 짧은 문자열로 표현합니다.

```python
import faiss

flat = faiss.index_factory(384, "Flat", faiss.METRIC_INNER_PRODUCT)
ivf = faiss.index_factory(384, "IVF4096,Flat", faiss.METRIC_INNER_PRODUCT)
ivfpq = faiss.index_factory(384, "IVF4096,PQ48", faiss.METRIC_INNER_PRODUCT)
hnsw = faiss.index_factory(384, "HNSW32", faiss.METRIC_INNER_PRODUCT)
```

문자열은 대체로 **굵은 입자에서 가는 입자**로 읽습니다. `IVF4096,PQ48`은 "IVF로 4,096개 클러스터로 나누고, 각 벡터를 48바이트 코드로 압축한다"는 뜻입니다. `HNSW32`는 "HNSW 그래프를 M=32로 만든다"는 뜻입니다. `Flat`은 압축 없이 원본 벡터를 그대로 저장합니다.

| 팩토리 예 | 의미 | 학습 필요 | 메모리 | 특징 |
|---|---|---|---|---|
| `Flat` | 원본 벡터 브루트포스 | 아니요 | 높음 | 정확, 소규모·기준선 |
| `IVF4096,Flat` | 4,096개 리스트로 분할 | 예 | 높음 | 빠른 근사, nprobe 튜닝 |
| `IVF4096,PQ48` | IVF + 48바이트 압축 | 예 | 낮음 | 대규모, recall 손실 |
| `HNSW32` | HNSW 그래프 | 아니요 | 높음 | 높은 recall·낮은 지연 |

`Flat`은 이름 그대로 "평평한" 배열입니다. 모든 벡터와 질의를 비교하므로 정확하지만, 벡터가 많아지면 느려집니다. 기준선(baseline)으로 반드시 만들어 두어야 하는 인덱스입니다. 다른 인덱스의 recall을 `Flat`의 결과와 비교해야 하기 때문입니다.

**메트릭(metric)** 은 거리 함수입니다. `METRIC_INNER_PRODUCT`는 내적, `METRIC_L2`는 유클리드 거리입니다. 임베딩을 정규화했다면 내적이 코사인 유사도와 같아지므로 보통 내적을 씁니다. 정규화하지 않은 벡터에 내적을 쓰면 길이가 큰 벡터가 유리해집니다. [임베딩의 원리](/courses/rag/03-embeddings/01-embedding-principles)에서 본 것처럼 검색용 벡터는 정규화해 두는 것이 안전합니다.

> [!WARNING]
> 내적 인덱스의 `search()` 결과는 **거리가 아니라 유사도**입니다. 클수록 좋습니다. L2 인덱스는 작을수록 좋습니다. 두 결과를 같은 코드로 정렬하면 순위가 뒤집힙니다. 인덱스를 만들 때 메트릭을 변수로 남기고, 정렬 방향을 함께 관리하세요.

## 핵심 개념 2: train → add → search → save

FAISS 인덱스의 생명주기는 네 단계입니다.

```mermaid
flowchart LR
    T[학습 train<br/>양자화기·클러스터] --> A[추가 add<br/>벡터 + ID]
    A --> S[검색 search<br/>질의 top-k]
    S --> W[저장 write_index]
    W --> R[로드 read_index]
    R --> S
    A -.-> U[삭제 remove_ids]
    U --> S
```

**학습(train)** 은 모든 인덱스에 필요한 것이 아닙니다. `Flat`과 `HNSW`는 원본 벡터를 그대로 쓰므로 학습이 없습니다. `IVF`는 k-means로 클러스터 중심을 만들어야 하고, `PQ`는 서브벡터별 코드북을 만들어야 합니다. 그래서 `IVF*`와 `PQ` 인덱스는 `train()`을 먼저 호출합니다. 학습에는 보통 전체 데이터의 일부(수만~수십만 개)면 충분하지만, 데이터 분포를 대표해야 합니다.

```python
index = faiss.index_factory(384, "IVF4096,Flat", faiss.METRIC_INNER_PRODUCT)
index.train(xb_sample)        # 클러스터 중심 학습
index.add(xb)                 # 전체 벡터 추가
index.nprobe = 16             # 검색 시 몇 개 클러스터를 볼지
D, I = index.search(xq, 10)   # D: 점수/거리, I: 내부 ID
```

**추가(add)** 는 벡터를 인덱스에 넣습니다. 이때 FAISS는 기본적으로 **0부터 시작하는 순차 ID**를 부여합니다. 원본 문서 ID와 연결하려면 `add_with_ids`를 씁니다.

```python
ids = np.arange(1000, 2000, dtype=np.int64)
index.add_with_ids(xb, ids)
```

내부 ID와 외부 ID를 매핑하는 방식은 두 가지입니다. 하나는 `add_with_ids`로 외부 ID를 직접 넣는 것이고, 다른 하나는 순차 ID를 쓰고 별도 테이블(`id_map`)로 문서 ID를 찾는 것입니다. 후자는 인덱스를 재구축해도 매핑 테이블만 갱신하면 되므로 유연합니다. 어느 쪽이든 **벡터 순서와 문서 순서가 어긋나지 않게** 관리해야 합니다.

**검색(search)** 은 질의 벡터와 상위 k개를 반환합니다. 반환값은 `(D, I)` 두 배열입니다. `D`는 점수 또는 거리, `I`는 ID입니다. 결과가 k개보다 적으면 `-1`로 채워집니다. 이때 `-1`을 문서 ID로 착각해 원문을 찾으면 엉뚱한 결과가 나옵니다. 반드시 `I >= 0`인 항목만 사용하세요.

**저장(save)** 은 `faiss.write_index(index, "index.faiss")`와 `faiss.read_index(path)`로 합니다. 인덱스 파일에는 구조와 벡터가 들어 있지만, **원문 문서와 메타데이터는 들어 있지 않습니다.** 검색 결과의 ID로 원문을 찾으려면 별도 저장소가 필요합니다. 이것이 라이브러리와 DB의 가장 큰 차이 중 하나입니다.

▶ 오른쪽 IDE의 `examples/01_flat_index.py` 를 실행해 보세요. numpy로 FAISS의 `IndexFlatIP`와 같은 동작을 구현합니다. `train`이 없는 이유, `add` 후 ID가 어떻게 부여되는지, `search`가 왜 `(scores, ids)`를 돌려주는지 확인합니다. 실제 FAISS 코드와 나란히 읽으면 API가 낯설지 않게 됩니다.

## 핵심 개념 3: hnswlib — HNSW만 잘하는 작은 라이브러리

hnswlib는 HNSW 그래프를 직접 다루는 라이브러리입니다. FAISS보다 API가 작고, 파라미터 이름이 HNSW 논문과 거의 같습니다.

```python
import hnswlib

dim = 384
index = hnswlib.Index(space="cosine", dim=dim)
index.init_index(max_elements=100_000, ef_construction=200, M=16)
index.add_items(vectors, ids)       # ids 생략 시 0..n-1
index.set_ef(50)                    # 검색 예산
labels, distances = index.knn_query(query, k=10)
index.save_index("hnsw.bin")

loaded = hnswlib.Index(space="cosine", dim=dim)
loaded.load_index("hnsw.bin", max_elements=100_000)
loaded.set_ef(50)
```

`space`는 `l2`, `ip`, `cosine` 중 하나입니다. `cosine`은 내부적으로 벡터를 정규화하고 `1 - 코사인 유사도`를 거리로 돌려줍니다. 그래서 `knn_query`의 distance는 **작을수록 좋습니다.** FAISS 내적 인덱스와 반대이므로 주의해야 합니다.

`M`과 `ef_construction`은 인덱스를 만들 때 정해집니다. `M`은 노드당 이웃 수, `ef_construction`은 삽입 시 후보 수입니다. `ef`는 검색 시 후보 큐 크기이며, 인덱스를 다시 만들지 않고 `set_ef()`로 바꿀 수 있습니다. [HNSW 직접 구현](/courses/rag/04-vector-search-internals/03-hnsw)에서 본 것처럼 `ef`를 키우면 recall과 지연이 함께 늘어납니다.

| 항목 | FAISS `HNSW32` | hnswlib |
|---|---|---|
| 생성 | `index_factory(d, "HNSW32")` | `Index(space, dim)` + `init_index` |
| 이웃 수 | 팩토리 문자열 `32` | `M=16` |
| 구축 후보 | 인덱스별 설정 | `ef_construction` |
| 검색 예산 | `efSearch` 파라미터 | `set_ef(ef)` |
| 거리 방향 | 메트릭에 따라 다름 | `cosine`은 작을수록 좋음 |
| 저장 | `write_index` | `save_index` |
| 삭제 | `remove_ids` | `mark_deleted` |

hnswlib의 `mark_deleted(id)`는 노드를 실제로 지우지 않고 tombstone으로 표시합니다. 검색에서 제외되지만 그래프와 메모리는 남습니다. 삭제가 많아지면 재구성이 필요합니다. `update_point(id, vector)`로 벡터를 갱신할 수 있지만, 빈번한 갱신은 그래프 품질을 떨어뜨릴 수 있습니다.

## 핵심 개념 4: 저장과 ID 매핑 — 라이브러리가 해 주지 않는 일

라이브러리는 인덱스를 파일로 저장합니다. 하지만 운영에는 그 밖의 것이 필요합니다.

```text
[라이브러리가 하는 일]
- 벡터 인덱스 구조 생성
- 학습·추가·검색
- 인덱스 파일 저장/로드

[내가 해야 하는 일]
- 원문 문서와 메타데이터 저장
- 외부 문서 ID ↔ 내부 벡터 ID 매핑
- 동시 쓰기 제어와 잠금
- 삭제·갱신의 일관성
- 스냅샷·복제·장애 복구
- 인증·권한·테넌트 분리
- 인덱스 재구축과 롤링 배포
```

특히 **ID 매핑**은 자주 틀리는 부분입니다. 문서를 수정하면 기존 벡터를 지우고 새 벡터를 넣어야 합니다. 순차 ID를 쓰는 경우 삭제 후 `add`를 하면 새 ID가 붙고, 기존 ID 매핑이 어긋날 수 있습니다. `add_with_ids`를 쓰거나, 매핑 테이블을 트랜잭션처럼 관리해야 합니다.

**삭제**도 단순하지 않습니다. FAISS의 `remove_ids`는 인덱스 종류에 따라 지원 여부와 비용이 다릅니다. HNSW는 노드 삭제가 어렵기 때문에 tombstone을 씁니다. 삭제가 많으면 검색 후보가 죽은 노드로 차서 recall이 떨어집니다. 주기적으로 인덱스를 재구축하거나, 삭제 비율이 임계치를 넘으면 새 인덱스로 교체하는 전략이 필요합니다.

**저장 형식의 호환성**도 확인해야 합니다. FAISS 인덱스 파일은 라이브러리 버전·CPU/GPU에 따라 호환성이 다를 수 있습니다. 운영 환경과 같은 버전에서 만들고, 로드 테스트를 자동화하세요. hnswlib도 마찬가지로 `max_elements`를 로드 시 지정해야 하며, 처음보다 작게 잡으면 오류가 납니다.

▶ `examples/02_index_factory.py` 를 실행해 보세요. 데이터 규모·차원·recall 목표·메모리 예산을 입력으로 팩토리 후보와 예상 메모리를 출력합니다. 정답을 고르는 코드가 아니라, 후보를 좁히고 벤치마크할 대상을 정하는 코드입니다.

▶ `examples/03_persistence_and_ids.py` 를 실행해 보세요. 외부 ID로 벡터를 추가하고, 삭제한 뒤, 인덱스를 파일로 저장·로드합니다. 저장 파일에는 벡터와 ID만 있고 원문은 없다는 점, 로드 후에도 ID 매핑이 유지된다는 점을 확인합니다.

## 핵심 개념 5: 언제 라이브러리를 쓰고 언제 DB로 가는가

라이브러리는 다음 조건에서 좋은 선택입니다.

- 인덱스를 한 프로세스가 소유하고, 재구축이 배치로 끝난다.
- 검색이 읽기 전용이거나, 쓰기가 드물고 잠금으로 감당된다.
- 원문·메타데이터는 이미 다른 DB에 있고, 벡터 ID만 연결하면 된다.
- 비용을 최소화하고, 인덱스 구조를 세밀하게 튜닝하고 싶다.

반대로 다음 조건이면 전용 DB나 확장을 검토합니다.

- 여러 API 인스턴스가 같은 인덱스를 읽고 쓴다.
- 넣은 데이터가 즉시 검색에 보여야 한다.
- 메타데이터 필터·테넌트 격리·권한이 필요하다.
- 백업·복구·모니터링을 직접 만들 여력이 없다.

```mermaid
flowchart TB
    A[검색 요구] --> B{여러 프로세스가<br/>같은 인덱스를 쓰나?}
    B -->|아니요| C{쓰기·삭제가<br/>잦은가?}
    B -->|예| D[공유 저장소 또는 서버<br/>전용 DB·확장]
    C -->|드묾| E[라이브러리<br/>FAISS·hnswlib]
    C -->|잦음| F{필터·권한·백업이<br/>필요한가?}
    F -->|예| D
    F -->|아니요| G[라이브러리 + 직접<br/>잠금·재구축 파이프라인]
```

실무에서는 둘을 조합하기도 합니다. 벡터 검색은 FAISS로 하고, 원문·메타데이터·권한은 PostgreSQL에서 관리합니다. 검색 결과 ID로 SQL을 조회해 필터와 권한을 적용합니다. 이 구조는 단순하지만, 필터 선택도가 높으면 사후 필터 문제가 생깁니다. [벡터 DB 운영](/courses/rag/05-vector-databases/05-operating-vector-db)에서 이 조합의 운영 비용을 다룹니다.

## 실무에서는

**Flat 인덱스를 기준선으로 둡니다.** 어떤 인덱스를 도입하든, 같은 데이터에서 `Flat`의 top-k를 ground truth로 저장합니다. recall@k를 측정하지 않으면 "빠르다"는 말만 남습니다. [벤치마크와 튜닝](/courses/rag/04-vector-search-internals/05-benchmarking-tuning)의 방법을 그대로 씁니다.

**인덱스 파일과 원문 저장소를 함께 버전 관리합니다.** 임베딩 모델을 바꾸면 벡터 차원과 분포가 바뀝니다. 인덱스 버전, 임베딩 모델 이름, 청킹 버전, 생성 시각을 메타데이터로 남기세요. 인덱스만 롤백하면 원문과 어긋날 수 있습니다.

**삭제·갱신을 테스트합니다.** 추가만 테스트하면 운영에서 문제가 드러납니다. 같은 문서를 두 번 추가했을 때 중복되는지, 삭제 후 검색에서 사라지는지, 재구축 후에도 ID가 유지되는지 확인합니다. 가능하면 삭제 비율을 높여 recall 변화도 측정하세요.

**스레드와 프로세스 안전성을 확인합니다.** FAISS 검색은 여러 스레드에서 호출할 수 있지만, 인덱스에 쓰는 동안 검색하면 일관성이 깨질 수 있습니다. 라이브러리마다 보장이 다르므로 문서를 확인하고, 쓰기는 별도 인덱스에 하고 완성 후 교체하는 방식이 안전합니다.

**메모리를 과소평가하지 않습니다.** FAISS `Flat`은 벡터 원본을, HNSW는 링크까지 메모리에 둡니다. `mmap`이나 디스크 기반 인덱스를 쓰지 않는 한 RAM이 한계입니다. 100만×384 float32가 1.5GB이고, 링크·오버헤드가 더해집니다.

**GPU는 만능이 아닙니다.** FAISS GPU는 대규모 배치 검색에서 빠르지만, 인덱스를 GPU 메모리에 올려야 하고, 지원 인덱스가 제한됩니다. 질의가 소수씩 자주 오는 온라인 서비스에서는 CPU가 더 경제적일 수 있습니다.

## 정리

- FAISS는 인덱스 팩토리 문자열로 구조를 정합니다. `Flat`, `IVF`, `PQ`, `HNSW`의 조합을 읽을 수 있어야 합니다.
- `Flat`과 `HNSW`는 학습이 필요 없고, `IVF`와 `PQ`는 `train()`이 필요합니다. 학습 데이터는 분포를 대표해야 합니다.
- `search()`는 `(D, I)`를 반환합니다. 내적은 클수록, L2와 hnswlib cosine 거리는 작을수록 좋습니다. `-1` ID를 걸러야 합니다.
- 외부 문서 ID와 내부 벡터 ID의 매핑은 직접 관리해야 합니다. `add_with_ids` 또는 별도 매핑 테이블을 씁니다.
- 인덱스 파일에는 벡터와 구조만 들어 있습니다. 원문·메타데이터·권한·백업은 별도로 설계해야 합니다.
- 여러 프로세스가 같은 인덱스를 갱신하거나 필터·권한이 필요하면 전용 DB나 확장을 검토합니다.

실습 과제(`exercise.py`)에서는 numpy로 `IndexFlat`과 유사한 추가·검색·삭제를 구현하고, 데이터 규모에 맞는 팩토리 후보를 고릅니다.

## 다음 강의 예고

다음 강의 [Chroma·Qdrant·LanceDB 실습](/courses/rag/05-vector-databases/03-chroma-qdrant-lancedb)에서는 같은 과제를 세 가지 임베디드·서버형 DB로 풀어 봅니다. 컬렉션, 페이로드 필터, 하이브리드 질의가 라이브러리에서 어떻게 제품 기능으로 올라가는지 비교합니다.

## 더 읽을거리

- FAISS GitHub과 위키 — 인덱스 팩토리, GPU, 메모리 관리
- FAISS `IndexFlat`, `IndexIVFFlat`, `IndexHNSWFlat` API 문서
- hnswlib GitHub — `init_index`, `knn_query`, `mark_deleted`
- Malkov & Yashunin, HNSW 논문 — M·efConstruction·ef의 의미
- Ann-benchmarks — 인덱스별 recall·지연 비교
