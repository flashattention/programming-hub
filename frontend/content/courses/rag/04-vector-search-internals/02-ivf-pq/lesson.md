---
title: "IVF와 Product Quantization 직접 구현"
summary: "k-means로 공간을 나누는 IVF와 벡터를 여러 조각으로 압축하는 Product Quantization을 numpy로 직접 만듭니다. nlist·nprobe, PQ 코드북과 ADC 거리, IVF+PQ 결합, 리스코어링까지 구현하며 recall과 메모리의 거래를 계산합니다."
duration: 60
level: 고급
tags: [rag, ivf, product-quantization, kmeans, adc, vector-search, faiss]
requiresKey: false
objectives:
  - k-means의 학습·할당 과정과 IVF 역색인 구조를 설명하고 numpy로 구현할 수 있다
  - nlist와 nprobe가 recall·지연·메모리에 미치는 영향을 실험으로 측정할 수 있다
  - Product Quantization의 부분공간 분할·코드북·코드·ADC 거리 계산을 구현할 수 있다
  - IVF+PQ에서 잔차(residual)를 사용하는 이유와 리스코어링의 효과를 설명할 수 있다
  - 벡터 수·차원·PQ 파라미터로 메모리와 recall을 추정하고 튜닝 계획을 세울 수 있다
---

## 왜 필요한가요?

[앞 강의](/courses/rag/04-vector-search-internals/01-knn-and-ann)의 LSH는 원리를 보여 주기에는 좋지만 실제 서비스에서 쓰기에는 recall이 낮습니다. 수백만 벡터를 다루면서 recall을 0.9 이상 유지하려면 더 정교한 인덱스가 필요합니다. 그중 가장 널리 쓰이는 조합이 **IVF(Inverted File)** 와 **PQ(Product Quantization)** 입니다. FAISS의 `IndexIVFPQ` 가 대표적이고, 많은 벡터 DB가 내부적으로 비슷한 구조를 씁니다.

IVF는 공간을 클러스터로 나눠 **볼 곳을 줄입니다.** PQ는 벡터를 작은 코드로 압축해 **메모리와 거리 계산량을 줄입니다.** 둘을 합치면 수억 벡터도 단일 서버에서 다룰 수 있습니다. 대신 둘 다 근사이므로 recall 손실이 생깁니다. 어디서 손실이 생기고 어떻게 줄이는지 알아야 튜닝할 수 있습니다.

이 강의는 라이브러리를 호출하지 않고 numpy로 직접 만듭니다. 코드 100줄 안팎이면 IVF+PQ의 뼈대가 완성됩니다. 그다음 FAISS를 쓰면 "이 파라미터가 내부에서 무엇을 하는지" 보이게 됩니다.

## 핵심 개념 1: IVF — 클러스터로 후보를 줄인다

**IVF(Inverted File Index)** 는 먼저 전체 벡터를 k-means로 `nlist` 개의 클러스터로 나눕니다. 각 클러스터의 중심(centroid)을 저장하고, 벡터를 가장 가까운 클러스터의 **역리스트(inverted list)** 에 넣습니다.

```mermaid
flowchart LR
    X[벡터들] --> K[k-means<br/>nlist개 중심]
    K --> L0[리스트 0]
    K --> L1[리스트 1]
    K --> L2[리스트 2]
    Q[질의] --> C[가까운 중심 nprobe개]
    C --> L1
    L1 --> S[후보들만 정확 비교]
    S --> R[top-k]
```

검색할 때는 질의와 가장 가까운 중심 `nprobe` 개를 찾고, 그 리스트에 있는 벡터만 비교합니다. 전체 벡터의 1/nlist만 보는 셈입니다. nprobe를 늘리면 더 많은 클러스터를 보므로 recall이 오르고 지연이 늘어납니다.

```python
def ivf_search(query, centroids, lists, nprobe=4, k=10):
    order = np.argsort(np.linalg.norm(centroids - query, axis=1))[:nprobe]
    candidates = [i for c in order for i in lists[c]]
    scores = vectors[candidates] @ query
    top = np.argsort(-scores)[:k]
    return [candidates[i] for i in top]
```

IVF의 약점은 **클러스터 경계**입니다. 질의와 정답 벡터가 서로 다른 클러스터에 속하면, nprobe가 작을 때 정답을 영영 보지 못합니다. 클러스터 수가 많을수록 리스트는 작아져 빠르지만, 경계에서 놓칠 확률이 커집니다. `nlist` 와 `nprobe` 의 균형이 IVF 튜닝의 핵심입니다.

▶ 오른쪽 IDE의 `examples/01_kmeans_ivf.py` 를 실행해 보세요. 2차원과 8차원의 군집 데이터에서 k-means를 직접 학습하고, nprobe를 1·2·4·8로 늘리며 recall@10과 평균 후보 수를 잽니다. nprobe가 전체 클러스터 수에 가까워지면 브루트포스와 결과가 같아지는 것도 확인합니다.

### k-means를 구현할 때

k-means는 다음을 반복합니다.

1. 각 벡터를 가장 가까운 중심에 할당합니다.
2. 각 클러스터의 평균으로 중심을 갱신합니다.
3. 중심이 거의 움직이지 않으면 멈춥니다.

```python
for _ in range(iters):
    labels = assign(X, centroids)
    new = np.array([X[labels == j].mean(axis=0) if np.any(labels == j) else centroids[j]
                    for j in range(k)])
    if np.allclose(new, centroids):
        break
    centroids = new
```

실무에서 조심할 점이 있습니다.

- **초기화**: 무작위 샘플보다 **k-means++** 가 수렴이 빠르고 품질이 좋습니다. 첫 중심을 무작위로 고르고, 다음 중심은 기존 중심과의 거리 제곱에 비례해 뽑습니다.
- **빈 클러스터**: 할당된 벡터가 없는 중심이 생깁니다. 그대로 두면 낭비입니다. 가장 먼 점을 새 중심으로 옮기거나, 가장 큰 클러스터를 쪼갭니다.
- **학습 표본**: 전체 벡터로 학습하면 느립니다. 보통 수만~수십만 개를 무작위로 뽑아 학습합니다. 표본이 작으면 중심이 편향됩니다.
- **거리**: 정규화된 벡터면 내적/코사인, 아니면 L2를 씁니다. k-means는 L2를 최소화하므로, 코사인 검색이면 벡터를 정규화한 뒤 L2로 클러스터링해도 됩니다.

IVF는 **학습(training)** 이 필요한 인덱스입니다. 문서가 크게 바뀌면 중심을 다시 학습하거나 새 벡터를 가장 가까운 기존 중심에 추가합니다. 재학습 없이 계속 추가하면 클러스터가 불균형해집니다.

## 핵심 개념 2: PQ — 벡터를 코드로 압축한다

**Product Quantization(PQ)** 은 하나의 긴 벡터를 `m` 개의 부분벡터로 나누고, 각 부분벡터를 작은 코드북의 코드로 표현합니다.

예를 들어 128차원 벡터를 `m=8` 개로 나누면 각 부분벡터는 16차원입니다. 각 부분공간마다 `ksub=256` 개의 중심을 k-means로 학습합니다. 그러면 부분벡터 하나는 0~255 코드 하나로 표현됩니다. 전체 벡터는 8바이트가 됩니다. float32 128차원이 512바이트이므로 **1/64** 입니다.

```python
# 128차원 → 8개 부분공간 × 16차원
for j in range(m):
    sub = X[:, j*16:(j+1)*16]
    codebooks[j] = kmeans(sub, 256)       # (256, 16)
    codes[:, j] = assign(sub, codebooks[j])
```

```mermaid
flowchart LR
    V[128차원 벡터] --> S1[16차원 조각 1]
    V --> S2[16차원 조각 2]
    V --> S8[16차원 조각 8]
    S1 --> C1[코드북 1<br/>256개 중심]
    S2 --> C2[코드북 2]
    S8 --> C8[코드북 8]
    C1 --> B1[코드 1바이트]
    C2 --> B2[코드 1바이트]
    C8 --> B8[코드 1바이트]
```

### ADC: 비대칭 거리 계산

압축된 코드와 질의의 거리는 **ADC(Asymmetric Distance Computation)** 로 계산합니다. 질의는 압축하지 않고, 문서만 코드로 압축합니다.

1. 질의를 `m` 개 부분벡터로 나눕니다.
2. 각 부분공간에서 질의 부분벡터와 256개 중심의 거리를 미리 계산해 **룩업 테이블(lookup table)** 을 만듭니다.
3. 문서의 코드 `c_j` 에 대해 `table[j][c_j]` 를 더합니다.

```python
def adc(query, codes, codebooks):
    tables = []
    for j, cb in enumerate(codebooks):
        qj = query[j*subdim:(j+1)*subdim]
        tables.append(((cb - qj) ** 2).sum(axis=1))
    return sum(tables[j][codes[:, j]] for j in range(len(codebooks)))
```

룩업 테이블은 질의당 한 번만 만들면 됩니다. 문서 수가 많아도 거리 계산은 `m` 번의 배열 인덱싱과 덧셈입니다. 이것이 PQ가 빠른 이유입니다.

### PQ의 손실

PQ는 부분공간을 독립적으로 압축합니다. 부분벡터 간의 상관을 무시하므로 재구성 오차가 생깁니다. `m` 을 늘리면 부분공간이 작아져 오차가 줄지만, 코드 하나의 크기는 그대로 1바이트라 전체 코드가 커집니다. `ksub` 를 늘리면 표현력이 좋아지지만 코드 비트가 늘어납니다(256개면 8비트).

| 파라미터 | 늘리면 | 줄이면 |
|---|---|---|
| `m` (부분공간 수) | 정확도↑, 코드 크기↑, 학습 비용↑ | 압축률↑, 정확도↓ |
| `ksub` (중심 수) | 정확도↑, 코드 비트↑ | 압축률↑, 정확도↓ |
| 학습 표본 | 중심 품질↑ | 편향 위험 |

▶ `examples/02_pq.py` 를 실행해 보세요. 16차원 벡터를 `m=4`, `ksub=16` 으로 압축하고, 재구성 오차와 ADC 거리 순위를 원본 거리와 비교합니다. 코드가 몇 바이트인지, 원본 float32가 몇 바이트인지도 함께 계산합니다. `m` 을 2·4·8로 바꾸면 압축률과 오차가 어떻게 변하는지 봅니다.

## 핵심 개념 3: IVF+PQ와 잔차

IVF와 PQ를 합치면 **IVF+PQ** 입니다. 먼저 IVF로 후보 클러스터를 고르고, 그 안에서 PQ 코드로 거리를 계산합니다. 메모리와 계산량을 모두 줄입니다.

여기서 중요한 개선이 **잔차(residual)** 입니다. 벡터를 그대로 PQ로 압축하면, 공간 전체의 큰 구조를 표현하느라 코드가 낭비됩니다. 대신 벡터에서 가장 가까운 클러스터 중심을 뺀 **잔차**를 PQ로 압축합니다.

```text
잔차 = 벡터 - 가장 가까운 중심
```

잔차는 중심 주변의 작은 변동만 담으므로, 같은 코드 수로 더 정밀하게 표현할 수 있습니다. 검색할 때는 질의도 해당 클러스터 중심에 대해 잔차를 만들고, 잔차 코드와의 거리를 계산한 뒤 중심까지의 거리를 더합니다.

```python
residual = vectors - centroids[labels]
codebooks = train_pq(residual, m=8)
codes = encode_pq(residual, codebooks)

# 검색: 질의 잔차로 ADC → 중심 거리 + 잔차 거리
```

이 구조가 FAISS `IndexIVFPQ` 의 기본입니다. "IVF+PQ"라고 할 때 보통 잔차 PQ를 뜻합니다.

### 리스코어링

PQ 거리는 근사입니다. 정확한 순위를 되찾으려면 **리스코어링**을 합니다.

1. PQ로 후보를 넉넉히 뽑습니다(예: 100개).
2. 후보의 원본 float 벡터를 가져와 질의와 정확히 비교합니다.
3. 상위 k개를 최종 반환합니다.

원본 벡터를 모두 메모리에 둘 수 없으면 디스크나 별도 저장소에서 후보만 읽습니다. 이때 디스크 I/O가 지연을 좌우합니다. [DiskANN·양자화·필터 검색](/courses/rag/04-vector-search-internals/04-diskann-quantization-filtering)에서 이 구조를 더 다룹니다.

▶ `examples/03_ivfpq.py` 를 실행해 보세요. 같은 데이터에 IVF만, PQ만, IVF+PQ+리스코어링을 적용해 recall@10과 저장 바이트를 비교합니다. nprobe를 늘리면 recall이 오르지만 후보 수가 늘고, 리스코어링이 PQ의 순위 손실을 얼마나 회복하는지 확인합니다.

## 핵심 개념 4: 파라미터와 메모리 계산

IVF+PQ의 파라미터는 서로 얽혀 있습니다.

| 파라미터 | 의미 | 출발점 | 영향 |
|---|---|---|---|
| `nlist` | 클러스터 수 | `sqrt(n)` 근처 | 많으면 리스트 작아짐, 학습·경계 비용 |
| `nprobe` | 검색할 클러스터 수 | `nlist`의 1~10% | recall·지연 |
| `m` | PQ 부분공간 수 | 8~32 | 정확도·코드 크기 |
| `ksub` | 부분공간 중심 수 | 256(8비트) | 정확도·코드 비트 |
| 학습 표본 | k-means 학습 벡터 수 | 수만~수십만 | 중심 품질 |

메모리를 계산해 봅시다. 벡터 1억 개, 128차원, `m=16`, `ksub=256` 이면 코드는 벡터당 16바이트입니다. 1억×16 = 1.6GB입니다. 원본 float32는 1억×128×4 = 51.2GB입니다. 코드북은 `m × ksub × subdim × 4` = 16×256×8×4 = 131KB로 무시할 수 있습니다. IVF 역리스트의 ID·포인터도 추가됩니다.

```text
코드 바이트 = n × m
원본 바이트 = n × d × 4
압축률 = d × 4 / m
```

128차원, m=16이면 512/16 = 32배 압축입니다. m=8이면 64배입니다. 다만 코드에는 벡터 ID와 리스트 포인터가 함께 붙고, 리스코어링용 원본 벡터를 어딘가에 보관해야 하므로 실제 절감은 이론값보다 작습니다. 원본을 디스크에 두는지, 메모리에 두는지까지 포함해 총비용을 계산하세요.

> [!WARNING]
> `nlist` 를 너무 크게 잡으면 클러스터당 벡터가 적어져 학습이 불안정하고, 검색 시 nprobe를 늘려도 recall이 잘 오르지 않습니다. 또한 PQ 학습 표본이 `ksub` 보다 훨씬 많아야 빈 중심이 줄어듭니다. 중심 256개를 학습하는데 표본이 1,000개뿐이면 품질이 나쁩니다.

### 학습과 검색의 순서

IVF+PQ 인덱스를 만드는 순서는 다음과 같습니다. 먼저 표본으로 k-means를 학습해 `nlist` 개 중심을 얻습니다. 다음으로 모든 벡터를 가장 가까운 중심에 할당하고 잔차를 계산합니다. 그 잔차 표본으로 부분공간별 PQ 코드북을 학습합니다. 마지막으로 모든 벡터의 잔차를 코드로 인코딩해 역리스트에 저장합니다. 검색할 때는 질의를 중심에 할당하고, nprobe개 리스트의 코드와 ADC 거리를 계산한 뒤, 필요하면 원본 벡터로 리스코어링합니다. 이 순서를 이해하면 "학습 없이 추가"가 왜 품질을 떨어뜨리는지도 보입니다.

## 핵심 개념 5: 언제 IVF+PQ를 쓰고, 언제 쓰지 않는가

IVF+PQ는 **대규모·메모리 제약·약간의 recall 손실 허용** 상황에 맞습니다.

**쓰기 좋은 경우**

- 벡터가 수백만~수억 개다.
- 원본 float 벡터를 모두 메모리에 올릴 수 없다.
- recall 0.9 전후면 충분하고, 리랭킹으로 보완할 수 있다.
- 배치 색인·주기적 재학습이 가능하다.

**다른 선택이 나은 경우**

- 벡터가 수십만 개 이하다. HNSW나 정확 검색이 더 간단하고 recall이 높다.
- 갱신이 매우 잦다. IVF는 재학습·리스트 재분배가 필요하다.
- recall 0.99 이상이 필요하다. PQ 손실이 부담된다.
- 필터가 강하다. IVF 리스트가 필터로 비어 버릴 수 있다.

HNSW는 보통 IVF보다 recall이 높고 튜닝이 쉽지만 메모리를 많이 씁니다. IVF+PQ는 메모리를 크게 줄일 수 있지만 튜닝과 재학습이 필요합니다. [HNSW](/courses/rag/04-vector-search-internals/03-hnsw)에서 직접 비교합니다.

## 실무에서는

**학습 데이터를 대표성 있게 뽑습니다.** k-means와 PQ는 색인 분포를 배웁니다. 최신 문서만으로 학습하면 오래된 문서가 이상한 코드로 압축됩니다. 전체에서 무작위로, 또는 클러스터별로 고르게 표본을 뽑으세요.

**nprobe를 먼저 튜닝합니다.** nlist를 고정하고 nprobe를 1부터 늘리며 recall·후보 수·지연 곡선을 그립니다. 그다음 m을 조정합니다. 한 번에 여러 파라미터를 바꾸면 원인을 알 수 없습니다.

**PQ는 리스코어링과 함께 씁니다.** 압축 거리만으로 최종 순위를 내지 마세요. 후보 50~200개를 원본 벡터로 다시 정렬하면 품질이 크게 회복됩니다.

**재학습 주기를 정합니다.** 문서 분포가 바뀌면 중심과 코드북이 낡습니다. 월 1회, 또는 새 문서 비율이 일정 수준을 넘을 때 재학습합니다. 재학습 중에는 구 인덱스로 서비스하고, 새 인덱스를 별도로 만듭니다.

**평가는 실제 필터와 함께 합니다.** 테넌트·카테고리 필터가 걸리면 IVF 리스트가 비어 recall이 급락할 수 있습니다. 필터 포함 시나리오로 평가하세요.

## 정리

- IVF는 k-means로 공간을 nlist개 클러스터로 나누고, 질의와 가까운 nprobe개 리스트만 검색합니다. 경계에서 정답을 놓칠 수 있습니다.
- k-means는 할당·중심 갱신을 반복합니다. k-means++ 초기화, 빈 클러스터 처리, 대표성 있는 학습 표본이 중요합니다.
- PQ는 벡터를 m개 부분공간으로 나누고 각각을 코드북 코드로 압축합니다. ADC는 질의당 룩업 테이블을 만들어 거리를 빠르게 계산합니다.
- IVF+PQ는 클러스터 중심에 대한 잔차를 PQ로 압축해 정밀도를 높입니다. 리스코어링으로 순위 손실을 회복합니다.
- nlist·nprobe·m·ksub는 recall·지연·메모리를 서로 맞바꿉니다. 메모리 공식으로 규모를 추정하고, 한 번에 하나씩 튜닝합니다.
- 갱신이 잦거나 recall 0.99가 필요하면 HNSW·정확 검색이 나을 수 있습니다. 인덱스 선택은 데이터 규모와 운영 능력에 달려 있습니다.

실습 과제(`exercise.py`)에서는 k-means, PQ 학습·인코딩·디코딩, ADC 거리를 직접 구현합니다.

## 다음 강의 예고

다음 강의 [HNSW 직접 구현](/courses/rag/04-vector-search-internals/03-hnsw)에서는 그래프를 따라가는 검색을 만들고, M·efConstruction·efSearch를 튜닝합니다.

## 더 읽을거리

- Jégou et al., "Product Quantization for Nearest Neighbor Search" — PQ와 ADC의 원논문
- Johnson et al., "Billion-scale Similarity Search with GPUs" — FAISS의 IVF·PQ 구현
- FAISS 위키, "IndexIVFPQ"와 "Guidelines to choose an index" — 파라미터 선택 지침
- ann-benchmarks — IVF·PQ 계열의 recall·QPS 비교
