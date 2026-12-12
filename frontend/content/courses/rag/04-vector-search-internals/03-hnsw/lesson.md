---
title: "HNSW 직접 구현"
summary: "작은 세계 그래프(NSW)에서 출발해 계층 구조를 얹은 HNSW를 numpy로 구현합니다. 탐색·삽입·이웃 선택·가지치기를 직접 만들고, M·efConstruction·efSearch가 recall과 거리 계산 횟수에 미치는 영향을 측정합니다."
duration: 60
level: 고급
tags: [rag, hnsw, nsw, graph-index, ann, efsearch, efconstruction]
requiresKey: false
objectives:
  - NSW 그래프의 탐색 원리와 지역 최솟값 문제를 설명하고 탐색을 구현할 수 있다
  - HNSW의 계층 구조와 확률적 레벨 할당이 탐색을 어떻게 빠르게 하는지 설명할 수 있다
  - 삽입 시 이웃 선택·양방향 연결·가지치기를 구현하고 efConstruction의 역할을 설명할 수 있다
  - efSearch를 바꿔 recall과 거리 계산 횟수의 관계를 측정할 수 있다
  - M·efConstruction·efSearch·메모리·삭제 비용을 고려해 HNSW 파라미터를 튜닝할 수 있다
---

## 왜 필요한가요?

[IVF+PQ](/courses/rag/04-vector-search-internals/02-ivf-pq)는 메모리를 크게 줄이지만, 클러스터 경계에서 정답을 놓치고 재학습이 필요합니다. recall 0.95 이상을 안정적으로 유지하면서 갱신도 어느 정도 감당하려면 **그래프 인덱스**가 강력한 선택입니다. 그중 대표가 **HNSW(Hierarchical Navigable Small World)** 입니다. FAISS·Qdrant·Weaviate·Milvus·pgvector의 HNSW 인덱스가 모두 같은 계열입니다.

HNSW는 "가까운 이웃끼리 연결된 그래프를 따라가며 찾는다"는 단순한 아이디어에서 출발합니다. 문제는 그래프가 크면 시작점에서 정답까지 가는 경로가 길고, 중간에 갇히기 쉽다는 것입니다. HNSW는 **계층**을 두어 이 문제를 풉니다. 위층은 성긴 지름길, 아래층은 촘촘한 이웃 관계입니다. 위에서 빠르게 근처로 이동한 뒤 아래로 내려가며 정밀하게 찾습니다.

이 강의는 HNSW를 라이브러리 없이 만듭니다. 코드는 100줄 남짓이지만, M·efConstruction·efSearch가 어디에 쓰이는지 직접 보게 됩니다. 그다음 라이브러리를 쓰면 파라미터 이름이 낯설지 않습니다.

## 핵심 개념 1: NSW — 이웃 그래프를 따라간다

**NSW(Navigable Small World)** 그래프는 각 벡터를 노드로 두고, 가까운 이웃 몇 개를 양방향 링크로 연결합니다. 검색은 시작 노드에서 출발해, 현재 노드의 이웃 중 질의에 더 가까운 노드로 이동합니다. 더 가까운 이웃이 없으면 멈춥니다.

```python
def greedy_search(query, vectors, graph, entry):
    current = entry
    while True:
        neighbors = graph.get(current, [])
        if not neighbors:
            return current
        best = min(neighbors, key=lambda n: dist(query, vectors[n]))
        if dist(query, vectors[best]) >= dist(query, vectors[current]):
            return current
        current = best
```

이 탐색은 **탐욕적(greedy)** 입니다. 지역적으로 더 가까운 이웃만 봅니다. 그래서 **지역 최솟값(local minimum)** 에 빠질 수 있습니다. 질의 근처로 가는 경로가 현재 노드의 이웃에 없으면, 실제 정답이 더 가까워도 멈춥니다.

```mermaid
flowchart LR
    S[시작 노드] --> A[이웃 A]
    A --> B[이웃 B]
    B --> C[이웃 C]
    C -.->|더 가까운 이웃 없음| STOP[멈춤]
    T[실제 정답] -.->|다른 경로에 있음| X[놓침]
```

NSW는 이 문제를 줄이기 위해 **long-range link** 를 넣습니다. 가까운 이웃만 연결하면 그래프가 지역적으로 고립되므로, 먼 노드와도 일부 연결해 지름길을 만듭니다. 하지만 그래프가 커질수록 좋은 지름길을 유지하기 어렵고, 탐색 경로가 길어집니다.

▶ `examples/01_nsw.py` 를 실행해 보세요. 2차원 점 1,000개로 kNN 그래프를 만들고, 여러 시작점에서 탐욕 탐색을 합니다. 시작점이 나쁘면 정답을 놓치는 지역 최솟값을 확인하고, 정확 검색과 recall을 비교합니다.

## 핵심 개념 2: HNSW의 계층 구조

HNSW는 NSW 그래프를 **여러 층**으로 쌓습니다. 모든 노드가 0층(가장 촘촘한 층)에 있고, 일부 노드만 1층, 더 일부만 2층에 올라갑니다. 위층으로 갈수록 노드가 적어 성기고, 지름길 역할을 합니다.

```mermaid
flowchart TB
    subgraph L2["2층 (성김)"]
        A2((A)) --- D2((D))
    end
    subgraph L1["1층"]
        A1((A)) --- B1((B)) --- D1((D)) --- F1((F))
    end
    subgraph L0["0층 (모든 노드)"]
        A0((A)) --- B0((B)) --- C0((C)) --- D0((D)) --- E0((E)) --- F0((F))
    end
    L2 --> L1 --> L0
    Q[질의] --> L2
```

검색은 최상위 층의 진입점(entry point)에서 시작합니다. 각 층에서 탐욕적으로 가까운 노드로 이동한 뒤, 한 층 내려가 그 노드에서 다시 탐색합니다. 0층에 도착하면 `efSearch` 크기의 후보 큐를 두고 더 넓게 탐색합니다.

레벨은 확률적으로 정합니다. 보통 지수 분포를 써서, 레벨 `l` 을 가질 확률이 `exp(-l/mL)` 이 되게 합니다. `mL = 1/ln(M)` 이면 층마다 노드 수가 대략 `1/M` 로 줄어듭니다. M이 16이면 1층에는 약 6%, 2층에는 0.4%만 남습니다. 이 성긴 층이 먼 거리를 빠르게 줄여 줍니다.

```python
level = int(-math.log(rng.random()) * mL)
```

계층 덕분에 HNSW는 시작점에서 정답까지 **로그 시간**에 가까운 경로를 찾습니다. 0층에서만 탐욕 탐색하면 지역 최솟값에 빠지기 쉽지만, 위층에서 대략적인 위치를 잡고 내려오면 0층 탐색은 좁은 범위에서 시작합니다.

## 핵심 개념 3: 삽입 — 이웃 선택과 가지치기

HNSW에 노드를 추가하는 절차는 다음과 같습니다.

1. 새 노드의 레벨을 뽑습니다.
2. 최상위 층부터 새 노드의 레벨+1까지는 **탐욕 탐색**으로 진입점을 갱신합니다.
3. 새 노드의 레벨부터 0층까지 내려가며, 각 층에서 `efConstruction` 크기로 후보를 찾습니다.
4. 후보 중 가장 가까운 M개를 새 노드의 이웃으로 연결합니다.
5. 이웃 각각에도 새 노드를 양방향으로 연결하고, 이웃의 연결 목록이 M을 넘으면 먼 것부터 가지치기합니다.

```python
for layer in range(min(level, max_level), -1, -1):
    candidates = search_layer(query, vectors, graph[layer], [entry], efConstruction)
    neighbors = candidates[:M]
    graph[layer][node] = neighbors
    for nb in neighbors:
        graph[layer].setdefault(nb, []).append(node)
        prune(graph[layer], nb, M)          # 가장 먼 연결 제거
    entry = candidates[0] if candidates else entry
```

**이웃 선택 휴리스틱** 이 중요합니다. 단순히 가장 가까운 M개만 고르면, 이웃들이 서로 비슷한 방향에 몰려 그래프가 한쪽으로만 뻗을 수 있습니다. HNSW 논문은 "이미 고른 이웃과 너무 가까운 후보는 건너뛰는" 다양성 휴리스틱을 제안합니다. 그러면 여러 방향으로 연결되어 탐색 경로가 풍부해집니다.

**efConstruction** 은 삽입 시 후보를 얼마나 넓게 볼지 정합니다. 클수록 좋은 이웃을 찾지만 삽입이 느려집니다. 보통 100~500에서 시작합니다. 인덱스를 한 번 만들고 오래 쓰면 efConstruction을 높여 품질을 사는 것이 좋습니다.

> [!WARNING]
> 가지치기로 연결을 끊을 때 **양방향 일관성**이 깨질 수 있습니다. A의 목록에서 B를 지웠는데 B의 목록에는 A가 남는 경우입니다. 검색은 비대칭 링크로도 동작하지만, 품질과 삭제 정합성에 영향을 줍니다. 구현에서는 끊긴 링크의 반대편도 정리하거나, 주기적으로 그래프를 재구성하세요.

## 핵심 개념 4: 검색과 efSearch

0층 검색은 **후보 큐**를 사용합니다. 현재 가장 가까운 후보를 꺼내 이웃을 살피고, 지금까지 찾은 상위 `efSearch` 개보다 가까우면 후보에 넣습니다. 후보 큐가 비거나, 가장 가까운 후보가 상위 efSearch의 최악보다 멀면 멈춥니다.

```python
def search_layer(query, vectors, graph, entries, ef):
    visited = set(entries)
    candidates = [(dist(query, vectors[e]), e) for e in entries]  # 최소 힙
    best = [(-d, e) for d, e in candidates]                        # 최대 힙
    heapq.heapify(candidates); heapq.heapify(best)
    while candidates:
        d, node = heapq.heappop(candidates)
        if len(best) >= ef and d > -best[0][0]:
            break
        for nb in graph.get(node, []):
            if nb in visited:
                continue
            visited.add(nb)
            dn = dist(query, vectors[nb])
            if len(best) < ef or dn < -best[0][0]:
                heapq.heappush(candidates, (dn, nb))
                heapq.heappush(best, (-dn, nb))
                if len(best) > ef:
                    heapq.heappop(best)
    return [e for _, e in sorted((-d, e) for d, e in best)]
```

`efSearch` 는 **검색 예산**입니다. 크면 더 넓게 탐색해 recall이 오르고, 작으면 빠릅니다. 검색 시에만 바꿀 수 있으므로, 인덱스를 다시 만들지 않고 지연·recall을 조정할 수 있습니다. 보통 10~200에서 시작해 곡선을 그립니다.

▶ `examples/02_hnsw_layers.py` 를 실행해 보세요. 작은 HNSW를 직접 구축하고 efSearch를 10·20·50·100·200으로 바꾸며 recall@10과 거리 계산 횟수를 잽니다. 같은 데이터에서 NSW 단층 그래프와 비교하면 계층의 효과가 보입니다.

## 핵심 개념 5: 파라미터와 메모리

HNSW의 파라미터는 세 가지가 핵심입니다.

| 파라미터 | 의미 | 영향 | 출발점 |
|---|---|---|---|
| `M` | 각 노드의 이웃 수(상위 층) | recall↑, 메모리↑, 삽입↑ | 16~32 |
| `M0` | 0층 이웃 수 | 보통 2×M | 32~64 |
| `efConstruction` | 삽입 시 후보 수 | 그래프 품질↑, 구축 시간↑ | 100~500 |
| `efSearch` | 검색 시 후보 수 | recall↑, 지연↑ | 50~200 |

메모리는 대략 다음과 같습니다.

```text
노드당 링크 수 ≈ M0 + M × (평균 상위 층 수)
링크 바이트 ≈ 링크 수 × 4 (노드 ID)
벡터 바이트 = d × 4
```

100만 노드, M=16, M0=32, 평균 상위 층 0.1이면 링크가 약 3,360만 개, 134MB입니다. 여기에 벡터 1.5GB(384d float32)가 더해집니다. HNSW는 벡터와 링크를 모두 메모리에 두는 것이 일반적이라, IVF+PQ보다 메모리를 많이 씁니다.

**삭제와 갱신**은 HNSW의 약점입니다. 노드를 지우면 그 노드를 가리키는 링크를 정리해야 하고, 그래프가 끊기면 탐색 품질이 떨어집니다. 많은 구현이 삭제를 **tombstone** 으로 표시하고 검색에서 제외합니다. 재삽입·재구성이 필요해지면 인덱스를 새로 만드는 편이 빠를 수 있습니다. 갱신이 매우 잦은 서비스라면 IVF나 별도 샤딩을 검토하세요.

▶ `examples/03_parameters.py` 를 실행해 보세요. M을 8·16·32로, efConstruction을 50·100·200으로 바꾸며 인덱스를 만들고, efSearch별 recall과 거리 계산 횟수를 표로 출력합니다. M이 커질수록 같은 efSearch에서 recall이 오르지만 메모리와 구축 시간이 늘어나는 것을 확인합니다.

### 흔한 실수

- **efSearch를 M보다 작게 둔다.** 후보 큐가 너무 작아 이웃을 충분히 살피지 못합니다. 보통 efSearch ≥ M입니다.
- **efConstruction을 너무 낮춘다.** 그래프가 빈약해져 efSearch를 아무리 늘려도 recall이 오르지 않습니다.
- **M을 무작정 키운다.** 메모리와 삽입 비용이 커지고, 어느 지점부터 recall 이득이 포화됩니다.
- **정규화를 빼먹는다.** HNSW는 거리 함수(L2/내적)를 그대로 씁니다. 코사인 검색이면 벡터를 정규화해야 합니다.
- **삭제를 방치한다.** tombstone이 쌓이면 후보 큐가 죽은 노드로 차서 recall이 떨어집니다. 주기적으로 재구성하세요.

### 다른 인덱스와 비교

| | HNSW | IVF+PQ | LSH |
|---|---|---|---|
| recall | 높음 | 중간(리스코어링으로 보완) | 낮음 |
| 지연 | 낮음 | 낮음~중간 | 낮음 |
| 메모리 | 높음(벡터+링크) | 낮음(코드) | 중간(여러 테이블) |
| 구축 | 중간 | k-means 학습 필요 | 빠름 |
| 갱신 | 어려움(삭제 tombstone) | 재학습·리스트 재분배 | 쉬움 |
| 튜닝 | M·efConstruction·efSearch | nlist·nprobe·m | 비트·프로브 |
| 적합 | 수십만~수천만, 높은 recall | 수억, 메모리 제약 | 교육·특수 |

이 표의 recall·지연은 같은 데이터·하드웨어에서 측정한 값이 아니라 일반적인 경향입니다. 실제 순위는 데이터 분포, 필터, 동시성, 구현 라이브러리에 따라 달라집니다. 반드시 자기 데이터로 비교하세요.

HNSW가 항상 이기는 것은 아닙니다. 벡터가 수억 개이고 메모리가 부족하면 IVF+PQ나 DiskANN이 낫습니다. 갱신이 매우 잦으면 그래프 유지 비용이 커집니다. 반대로 수십만 개에서 recall 0.95 이상이 필요하면 HNSW가 구현·운영 모두 편한 경우가 많습니다.

## 실무에서는

**HNSW를 기본 후보로 두되 메모리를 계산합니다.** recall과 지연이 좋지만, 벡터+링크를 메모리에 올려야 합니다. 100만×384 float32면 1.5GB에 링크·오버헤드가 더해집니다. 노드 수와 M으로 미리 추정하세요.

**진입점과 상위 층을 점검합니다.** 진입점이 데이터의 한쪽에 치우치면 상위 층 탐색이 비효율적입니다. 레벨 분포와 층별 노드 수를 로그로 남기고, 상위 층이 지나치게 비지 않는지 확인하세요. M이 작으면 상위 층 노드가 너무 적어져 지름길이 사라질 수 있습니다.

**efSearch로 운영 중 튜닝합니다.** 인덱스를 다시 만들지 않고 recall·지연을 조정할 수 있는 유일한 파라미터입니다. 트래픽·SLA에 따라 동적으로 바꿀 수 있습니다.

**구축은 배치로, 서비스는 별도 인덱스로.** 삽입이 많은 시간대에 인덱스를 만들면 지연이 튑니다. 새 인덱스를 별도로 구축하고 전환하세요. [벤치마크와 튜닝](/courses/rag/04-vector-search-internals/05-benchmarking-tuning)에서 전환 절차를 다룹니다.

**필터와 함께 쓸 때를 조심합니다.** HNSW는 필터로 후보를 걸러도 그래프 탐색은 계속됩니다. 필터가 강하면 후보가 비어 recall이 떨어질 수 있습니다. Qdrant 같은 시스템은 필터 가능한 HNSW를 별도로 구현합니다. [DiskANN·양자화·필터 검색](/courses/rag/04-vector-search-internals/04-diskann-quantization-filtering)에서 다룹니다.

**평가는 정확 검색 ground truth로 합니다.** HNSW끼리 비교하면 같은 종류의 오류를 공유합니다. 파라미터 스윕마다 recall@k와 p95 지연, 인덱스 크기를 함께 기록하세요.

## 정리

- NSW는 이웃 그래프를 탐욕적으로 따라갑니다. 지역 최솟값에 빠질 수 있어 long-range link가 필요합니다.
- HNSW는 확률적 계층을 두어 위층에서 빠르게 이동하고 0층에서 정밀 탐색합니다. 레벨은 지수 분포로 뽑습니다.
- 삽입은 각 층에서 efConstruction 크기로 후보를 찾고, M개 이웃을 양방향 연결한 뒤 먼 링크를 가지치기합니다.
- 검색은 efSearch 크기의 후보 큐로 0층을 탐색합니다. efSearch가 클수록 recall과 지연이 함께 늘어납니다.
- M은 이웃 수, M0는 0층 이웃 수, efConstruction은 구축 품질, efSearch는 검색 예산입니다. 메모리와 삭제 비용을 함께 계산합니다.
- HNSW는 recall·지연이 좋지만 메모리를 많이 쓰고 삭제·갱신이 어렵습니다. 필터 검색과 대규모 디스크 기반은 별도 설계가 필요합니다.

실습 과제(`exercise.py`)에서는 층 탐색(`search_layer`), 탐욕 탐색, 이웃 연결·가지치기를 직접 구현합니다.

## 다음 강의 예고

다음 강의 [DiskANN·양자화·필터 검색](/courses/rag/04-vector-search-internals/04-diskann-quantization-filtering)에서는 디스크 기반 인덱스와 압축, 필터링 전략을 다룹니다.

## 더 읽을거리

- Malkov & Yashunin, "Efficient and Robust Approximate Nearest Neighbor Search Using Hierarchical Navigable Small World Graphs" — HNSW 원논문
- Malkov et al., "Approximate Nearest Neighbor Search Small World Graph" — NSW
- hnswlib GitHub — HNSW의 실용 구현과 파라미터 설명
- FAISS 위키, "HNSW" — 인덱스 팩토리와 메모리
