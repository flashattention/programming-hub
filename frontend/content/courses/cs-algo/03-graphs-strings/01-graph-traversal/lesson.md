---
title: "그래프 탐색: BFS·DFS, 위상 정렬, 사이클 탐지, 강한 연결 요소"
summary: "그래프를 빠짐없이 한 번씩 방문하는 두 가지 방법인 BFS와 DFS를 정확성의 근거와 함께 익힙니다. BFS가 간선 수 기준 최단 경로를 주는 이유, DFS의 방문 시작·종료 시각이 드러내는 구조를 이해하고, 이를 바탕으로 빌드 의존성 순서를 정하는 위상 정렬, 순환 의존을 찾는 사이클 탐지, 서로 오갈 수 있는 정점 묶음인 강한 연결 요소를 구합니다."
duration: 50
level: 중급
tags: [algorithm, graph, bfs, dfs, topological-sort, cycle-detection, scc]
requiresKey: false
objectives:
  - BFS가 가중치 없는 그래프에서 최단 경로를 주는 이유를 큐의 불변식으로 설명할 수 있다
  - DFS의 시작·종료 시각과 간선 분류로 방향 그래프의 사이클 존재를 판정할 수 있다
  - 칸 알고리즘과 DFS 종료 순서로 위상 정렬을 구현하고, 사이클이 있을 때의 동작을 설명할 수 있다
  - 코사라주 알고리즘으로 강한 연결 요소를 구하고 축약 그래프가 DAG임을 설명할 수 있다
  - 문제 상황(최소 단계, 의존 순서, 순환 탐지, 상호 도달)을 보고 알맞은 탐색을 고를 수 있다
---

## 왜 필요한가요?

모노레포의 빌드 시스템을 맡았다고 해 봅시다. 패키지가 120개이고, 각 패키지는 다른 패키지 몇 개에 의존합니다. "어떤 순서로 빌드해야 모든 패키지가 자기 의존성보다 나중에 빌드되는가?" 이것이 첫 번째 질문입니다. 어느 날 누군가 `auth`가 `billing`을 가져다 쓰게 바꿨는데, `billing`은 이미 `auth`를 쓰고 있었습니다. 빌드가 멈추고 "순환 의존(circular dependency)"이라는 오류가 납니다. 두 번째 질문은 "순환이 어디에 있는지, 그리고 서로 얽혀 함께 배포해야만 하는 패키지 묶음이 무엇인지"입니다.

세 번째 장면은 사내 메신저의 "몇 단계 건너 아는 사이인가" 기능입니다. 사람 사이의 연결에 거리 가중치가 없으니, 간선 수가 가장 적은 경로를 찾으면 됩니다.

이 세 질문은 모두 **그래프 탐색(graph traversal)**, 즉 정점을 빠짐없이 한 번씩 방문하는 방법으로 풀립니다. 탐색 방법은 크게 둘입니다. 가까운 곳부터 넓게 퍼지는 **너비 우선 탐색(BFS, Breadth-First Search)** 과 한 갈래를 끝까지 파고드는 **깊이 우선 탐색(DFS, Depth-First Search)** 입니다. 그래프를 인접 리스트로 저장하는 방법과 기본 순회는 [그래프 표현과 순회](/courses/cs-ds/03-graphs-advanced/01-graph-representations)에서 다뤘습니다. 이 강의는 그 위에서 **각 탐색이 무엇을 보장하는지** 와, 그 보장을 이용한 알고리즘에 집중합니다.

이 강의에서 정점 수는 V, 간선 수는 E로 씁니다. 인접 리스트에서 BFS와 DFS는 모두 정점을 한 번, 간선을 한 번(무방향이면 두 번)씩 보므로 O(V + E)입니다.

## 핵심 개념 1: BFS — 층별로 퍼지는 탐색과 최단 경로

BFS는 시작점에서 거리 0인 정점, 거리 1인 정점들, 거리 2인 정점들 순으로 **층(layer)** 을 넓혀 갑니다. 이 순서를 만드는 장치가 선입선출 큐입니다.

```python
from collections import deque

def bfs(graph, start):
    dist = {start: 0}
    parent = {start: None}
    q = deque([start])
    while q:
        u = q.popleft()
        for v in graph[u]:
            if v not in dist:            # 처음 발견하는 순간 거리를 확정한다
                dist[v] = dist[u] + 1
                parent[v] = u
                q.append(v)
    return dist, parent

def path_to(parent, target):
    path = []
    while target is not None:
        path.append(target)
        target = parent[target]
    return path[::-1]

follows = {                              # 사내 메신저의 '아는 사이' (무방향)
    "지민": ["서연", "도윤"], "서연": ["지민", "하준", "예린"], "도윤": ["지민", "예린"],
    "하준": ["서연", "민호"], "예린": ["서연", "도윤", "민호"], "민호": ["하준", "예린", "수아"],
    "수아": ["민호"],
}
dist, parent = bfs(follows, "지민")
print(dist)                    # {'지민': 0, '서연': 1, '도윤': 1, '하준': 2, '예린': 2, '민호': 3, '수아': 4}
print(path_to(parent, "수아"))  # ['지민', '서연', '하준', '민호', '수아']
```

```mermaid
flowchart LR
    subgraph L0["거리 0"]
        A["지민"]
    end
    subgraph L1["거리 1"]
        B["서연"]
        C["도윤"]
    end
    subgraph L2["거리 2"]
        D["하준"]
        E["예린"]
    end
    subgraph L3["거리 3"]
        F["민호"]
    end
    subgraph L4["거리 4"]
        G["수아"]
    end
    A --> B
    A --> C
    B --> D
    B --> E
    D --> F
    F --> G
```

**왜 최단 경로인가.** 핵심은 큐에 대한 불변식입니다.

> 큐에 들어 있는 정점들의 거리는 앞에서부터 단조 증가하고, 맨 앞과 맨 뒤의 차이는 최대 1이다.

처음에는 시작점 하나(거리 0)뿐이므로 성립합니다. 맨 앞의 거리 d인 정점을 꺼내 이웃에 d + 1을 붙여 뒤에 넣어도, 큐에는 d 또는 d + 1인 정점만 남으므로 불변식이 유지됩니다. 그러면 정점은 거리 순으로 꺼내지고, 어떤 정점 v를 처음 발견하는 순간은 v의 이웃 중 가장 가까운 정점을 꺼냈을 때입니다. 그 정점까지의 최단 거리가 d라면 v까지는 d + 1보다 짧을 수 없습니다(더 짧다면 v의 다른 이웃이 더 일찍 꺼내졌을 것이므로). 그래서 **처음 발견할 때의 거리가 곧 최단 거리** 입니다.

> [!WARNING]
> 흔한 실수 두 가지입니다. (1) 방문 표시를 **꺼낼 때** 하면 같은 정점이 큐에 여러 번 들어가 최악의 경우 O(V²) 이상의 원소가 큐에 쌓입니다. 표시는 **넣을 때** 합니다. (2) `list.pop(0)`을 큐로 쓰면 꺼낼 때마다 O(n) 이동이 일어납니다. `collections.deque`를 씁니다.

BFS의 최단성은 **모든 간선의 비용이 같을 때만** 성립합니다. 도로처럼 간선마다 길이가 다르면 다음 강의의 다익스트라가 필요합니다. 그 중간 단계로, 간선 비용이 0 또는 1뿐이라면 비용 0 간선의 끝점을 덱의 **앞에** 넣는 **0-1 BFS** 로 O(V + E)에 풀 수 있습니다. 같은 불변식을 덱으로 유지하는 것입니다.

BFS가 실무에서 쓰이는 곳은 "최소 단계 수"를 묻는 모든 곳입니다. 퍼즐의 최소 이동 횟수, 웹 크롤러의 링크 깊이 제한, 가비지 컬렉터의 도달 가능성 표시(복사 수집기의 체니 알고리즘은 BFS입니다), 격자 지도의 최단 칸 수가 모두 그렇습니다.

## 핵심 개념 2: DFS — 시작·종료 시각이 드러내는 구조

DFS는 갈 수 있는 데까지 들어갔다가 막히면 되돌아옵니다. 앞 모듈의 백트래킹이 상태 공간 트리를 DFS로 탐색한 것이었습니다. 그래프 DFS에서 중요한 것은 각 정점에 대해 **들어간 시각(discovery)** 과 **나온 시각(finish)** 을 기록하는 것입니다.

```python
def dfs_times(graph):
    disc, fin, t = {}, {}, 0
    def visit(u):
        nonlocal t
        t += 1; disc[u] = t
        for v in graph[u]:
            if v not in disc:
                visit(v)
        t += 1; fin[u] = t
    for u in graph:                       # 시작점에서 닿지 않는 정점도 빠짐없이
        if u not in disc:
            visit(u)
    return disc, fin

g = {"a": ["b", "c"], "b": ["d"], "c": ["d"], "d": [], "e": ["d"]}
disc, fin = dfs_times(g)
for u in g:
    print(u, disc[u], fin[u])
# a 1 8 / b 2 5 / c 6 7 / d 3 4 / e 9 10
```

시각 구간 [disc, fin]은 **괄호 구조** 를 이룹니다. 두 정점의 구간은 완전히 포함되거나 완전히 떨어져 있고, 겹치기만 하는 경우는 없습니다. u의 구간이 v의 구간을 포함하면 v는 DFS 트리에서 u의 자손입니다. 이 구조로 방향 그래프의 간선 (u → v)를 네 종류로 나눌 수 있습니다.

| 간선 종류 | 판별(탐색 중 v의 상태) | 의미 |
|---|---|---|
| 트리 간선 | v를 처음 발견 | DFS 트리를 이룬다 |
| 역방향 간선(back edge) | v가 **진행 중**(들어갔지만 아직 안 나옴) | 조상으로 돌아감 → **사이클** |
| 순방향 간선 | v가 끝났고 disc[u] < disc[v] | 자손으로 가는 지름길 |
| 교차 간선 | v가 끝났고 disc[v] < disc[u] | 다른 가지로 감 |

**방향 그래프에 사이클이 있다 ⇔ DFS에 역방향 간선이 있다.** 역방향 간선이 있으면 트리 경로와 합쳐 사이클이 되는 것은 분명합니다. 반대로 사이클이 있으면, 그 사이클에서 DFS가 처음 들어가는 정점 w를 생각합니다. w가 끝나기 전에 사이클의 나머지 정점이 모두 w의 자손으로 방문되므로(괄호 구조), w로 돌아오는 사이클의 마지막 간선은 진행 중인 w를 가리키는 역방향 간선입니다.

> [!CAUTION]
> Python의 재귀 깊이 기본 한도는 1,000입니다. 정점이 수만 개인 긴 사슬 그래프에서 재귀 DFS는 `RecursionError`를 냅니다. `sys.setrecursionlimit`으로 늘리는 것은 C 스택 넘침으로 프로세스가 죽을 위험이 있으므로, 큰 그래프에서는 명시적 스택으로 바꾼 반복형 DFS를 씁니다. 이때 종료 시각이 필요하면 "이웃 반복자"를 스택에 함께 넣어야 합니다(아래 코사라주 코드 참고).

## 핵심 개념 3: 위상 정렬 — 의존성 순서 정하기

간선 u → v를 "u를 v보다 먼저 해야 한다"로 읽으면, 모든 간선이 왼쪽에서 오른쪽을 향하도록 정점을 한 줄로 세우는 것이 **위상 정렬(topological sort)** 입니다. 사이클이 없는 방향 그래프, 즉 **DAG(Directed Acyclic Graph)** 에서만 가능합니다. 사이클 위의 정점들은 서로 먼저 와야 하기 때문입니다.

```mermaid
flowchart LR
    utils --> core
    utils --> auth
    core --> auth
    core --> billing
    auth --> api
    billing --> api
    api --> web
    core --> web
```

### 칸 알고리즘 — 진입 차수 0부터 꺼내기

**칸 알고리즘(Kahn's algorithm)** 은 사람이 하는 방식과 같습니다. 아무것에도 의존하지 않는(진입 차수 0) 패키지를 먼저 빌드하고, 그것을 그래프에서 지우면 새로 진입 차수 0이 되는 패키지가 생깁니다. 이를 반복합니다.

```python
import heapq

def kahn(deps):
    """deps: {작업: [이 작업 뒤에 와야 하는 작업들]}"""
    indeg = {u: 0 for u in deps}
    for u in deps:
        for v in deps[u]:
            indeg[v] += 1
    ready = [u for u in deps if indeg[u] == 0]
    heapq.heapify(ready)                  # 후보가 여럿이면 이름순 — 결과를 결정적으로 만든다
    order = []
    while ready:
        u = heapq.heappop(ready)
        order.append(u)
        for v in deps[u]:
            indeg[v] -= 1
            if indeg[v] == 0:
                heapq.heappush(ready, v)
    if len(order) < len(deps):            # 꺼내지 못한 정점이 있다 = 사이클 위에 있거나 사이클 뒤에 있다
        stuck = sorted(u for u in deps if indeg[u] > 0)
        raise ValueError(f"순환 의존: {stuck}")
    return order

build = {
    "utils": ["core", "auth"], "core": ["auth", "billing", "web"], "auth": ["api"],
    "billing": ["api"], "api": ["web"], "web": [],
}
print(kahn(build))   # ['utils', 'core', 'auth', 'billing', 'api', 'web']

build["billing"].append("auth")           # 누군가 auth가 billing 뒤에 오게 만들고
build["auth"].append("billing")           # billing도 auth 뒤에 오게 만들었다
try:
    kahn(build)
except ValueError as e:
    print(e)          # 순환 의존: ['api', 'auth', 'billing', 'web']
```

**정확성.** 꺼낸 순서에서 간선 u → v가 거꾸로 놓일 수 없습니다. v의 진입 차수는 u를 꺼낸 뒤에야 0이 될 수 있기 때문입니다. 또 DAG에는 항상 진입 차수 0인 정점이 있으므로(없다면 간선을 거꾸로 계속 따라가 사이클을 만들 수 있음) 모든 정점이 꺼내집니다. 반대로 사이클이 있으면 사이클 위의 정점은 서로를 기다리며 영원히 진입 차수가 0이 되지 않으므로, **꺼낸 개수 < V** 가 사이클의 증거가 됩니다. 다만 위 오류 메시지처럼 남은 정점에는 사이클 **뒤** 에 있는 정점(`api`, `web`)도 섞여 있으므로, 사이클 자체를 보여 주려면 다음 절의 DFS가 필요합니다.

칸 알고리즘은 **병렬 빌드** 와 잘 맞습니다. 어느 시점에 `ready`에 있는 작업들은 서로 독립이므로 동시에 실행할 수 있습니다. 같은 라운드에 진입 차수 0이 된 것끼리 묶으면 "몇 단계면 끝나는가"(최장 경로의 길이)도 얻습니다.

### DFS 종료 순서 — 거꾸로 읽으면 위상 순서

DAG에서 DFS를 돌리면 **간선 u → v에 대해 항상 fin[u] > fin[v]** 입니다. v가 진행 중일 수는 없고(그러면 역방향 간선 = 사이클), v가 미방문이면 u 안에서 v를 끝까지 방문하고 나오며, v가 이미 끝났으면 당연히 v가 먼저 끝났기 때문입니다. 그래서 종료 순서의 **역순** 이 위상 순서입니다. 같은 DFS에서 세 가지 색(미방문·진행 중·완료)으로 역방향 간선을 잡으면 사이클을 **경로째로** 꺼낼 수 있습니다.

```python
WHITE, GRAY, BLACK = 0, 1, 2

def topo_dfs(deps):
    color = {u: WHITE for u in deps}
    stack, order = [], []                 # stack: 현재 DFS 경로(진행 중인 정점들)
    def visit(u):
        color[u] = GRAY; stack.append(u)
        for v in deps[u]:
            if color[v] == GRAY:          # 역방향 간선 → 경로에서 v부터 잘라 사이클로 보고
                cycle = stack[stack.index(v):] + [v]
                raise ValueError("순환 의존: " + " → ".join(cycle))
            if color[v] == WHITE:
                visit(v)
        color[u] = BLACK; stack.pop()
        order.append(u)                   # 종료 순서
    for u in deps:
        if color[u] == WHITE:
            visit(u)
    return order[::-1]

try:
    topo_dfs(build)
except ValueError as e:
    print(e)                                  # 순환 의존: auth → billing → auth
build["auth"].remove("billing")
print(topo_dfs(build))   # ['utils', 'core', 'billing', 'auth', 'api', 'web']
```

두 결과(`kahn`과 `topo_dfs`)의 순서가 다르지만 둘 다 옳습니다. 위상 순서는 보통 여러 개이고, 정답이 하나로 정해지기를 원한다면 칸 알고리즘에 힙을 쓴 것처럼 **동점 규칙** 을 명시해야 합니다.

Python 3.9부터는 표준 라이브러리에 `graphlib.TopologicalSorter`가 있습니다. 칸 알고리즘 방식이며, 사이클이 있으면 사이클 경로를 담은 `CycleError`를 냅니다. 병렬 실행용 `get_ready()`/`done()` 인터페이스도 있습니다.

```python
from graphlib import TopologicalSorter, CycleError

ts = TopologicalSorter({"web": {"api", "core"}, "api": {"auth"}, "auth": {"core"}, "core": set()})
print(list(ts.static_order()))            # ['core', 'auth', 'api', 'web']  — 값은 '선행 작업' 집합

try:
    list(TopologicalSorter({"a": {"b"}, "b": {"a"}}).static_order())
except CycleError as e:
    print(e.args[1])                      # ['a', 'b', 'a']
```

`graphlib`의 딕셔너리는 "키가 의존하는 것들", 즉 **간선 방향이 반대** 라는 점에 주의하세요. 방향을 헷갈리면 정확히 거꾸로 된 빌드 순서가 나옵니다.

## 핵심 개념 4: 강한 연결 요소

순환 의존이 이미 여러 곳에 퍼진 레거시 시스템을 생각해 봅시다. 개별 사이클을 하나씩 보는 것보다, "서로가 서로에게 도달 가능한" 정점들을 한 덩어리로 묶는 편이 유용합니다. 이런 극대 묶음이 **강한 연결 요소(SCC, Strongly Connected Component)** 입니다. 각 SCC를 하나의 정점으로 축약한 **축약 그래프(condensation)** 는 항상 DAG입니다. 축약 그래프에 사이클이 있다면 그 사이클 위의 SCC들은 서로 도달 가능하므로 하나의 SCC였어야 하기 때문입니다.

즉 SCC 분해는 "어떤 그래프든 DAG의 뼈대 + 뭉친 덩어리들"로 보이게 해 줍니다. 덩어리 하나는 함께 배포해야 하는 서비스 묶음이고, 뼈대 위에서는 위상 정렬을 할 수 있습니다.

**코사라주 알고리즘(Kosaraju's algorithm)** 은 DFS 두 번으로 SCC를 구합니다.

1. 원래 그래프에서 DFS를 돌려 종료 순서를 기록합니다.
2. 간선을 모두 뒤집은 그래프에서, 종료 시각이 **큰** 정점부터 DFS를 돌립니다. 한 번의 DFS가 닿는 정점들이 하나의 SCC입니다.

왜 될까요? 종료 시각이 가장 큰 정점은 축약 그래프의 **원천(source)** SCC에 속합니다. 간선을 뒤집으면 그 SCC는 **싱크(sink)** 가 되어, 거기서 시작한 DFS는 그 SCC 밖으로 나갈 수 없습니다. 그 SCC를 지우고 나면 다음으로 종료 시각이 큰 정점이 남은 그래프의 원천 SCC에 속하므로 같은 논리가 반복됩니다.

```python
def kosaraju(graph):
    # 1단계: 반복형 DFS로 종료 순서 기록 (재귀 한도를 피한다)
    seen, finish = set(), []
    for s in graph:
        if s in seen:
            continue
        seen.add(s)
        stack = [(s, iter(graph[s]))]
        while stack:
            u, it = stack[-1]
            for v in it:
                if v not in seen:
                    seen.add(v)
                    stack.append((v, iter(graph[v])))
                    break
            else:                          # 이웃을 다 봤다 → u 종료
                stack.pop()
                finish.append(u)
    # 2단계: 뒤집은 그래프에서 종료 시각 역순으로 탐색
    rev = {u: [] for u in graph}
    for u in graph:
        for v in graph[u]:
            rev[v].append(u)
    comp, sccs = {}, []
    for s in reversed(finish):
        if s in comp:
            continue
        group, stack = [], [s]
        comp[s] = len(sccs)
        while stack:
            u = stack.pop()
            group.append(u)
            for v in rev[u]:
                if v not in comp:
                    comp[v] = len(sccs)
                    stack.append(v)
        sccs.append(sorted(group))
    return sccs, comp

calls = {                                   # 마이크로서비스 호출 관계
    "gateway": ["order", "user"], "order": ["payment", "stock"], "payment": ["ledger"],
    "ledger": ["order", "notify"], "stock": ["notify"], "user": ["profile"],
    "profile": ["user"], "notify": [],
}
sccs, comp = kosaraju(calls)
print(sccs)   # [['gateway'], ['profile', 'user'], ['ledger', 'order', 'payment'], ['stock'], ['notify']]
dag = sorted({(comp[u], comp[v]) for u in calls for v in calls[u] if comp[u] != comp[v]})
print(dag)    # [(0, 1), (0, 2), (2, 3), (2, 4), (3, 4)]
```

```mermaid
flowchart LR
    G["gateway"] --> U["user ⇄ profile"]
    G --> O["order → payment → ledger → order"]
    O --> S["stock"]
    O --> N["notify"]
    S --> N
```

`order`·`payment`·`ledger`는 서로를 호출하는 하나의 덩어리이고, 이 덩어리를 한 정점으로 보면 전체가 DAG입니다. 출력의 SCC 순서 자체가 축약 그래프의 위상 순서라는 점도 눈여겨보세요. 코사라주는 DFS 두 번과 그래프 뒤집기 한 번이므로 O(V + E)입니다. 한 번의 DFS로 같은 일을 하는 **타잔 알고리즘(Tarjan's algorithm)** 도 있습니다. 각 정점이 도달할 수 있는 가장 이른 방문 시각(low-link)을 추적해, low-link가 자기 방문 시각과 같은 정점에서 덩어리를 잘라 냅니다. 상수는 더 작지만 구현이 까다롭습니다.

SCC는 2-SAT 문제 풀이, 컴파일러의 순환 import 분석, 데이터 파이프라인 DAG 검증, 그리고 웹 그래프 분석(서로 링크하는 사이트 묶음)에 쓰입니다.

## 어떤 탐색을 고를까

| 질문 | 도구 | 복잡도 |
|---|---|---|
| 간선 수 기준 최단 경로, 최소 단계 | BFS | O(V + E) |
| 간선 비용이 0 또는 1 | 0-1 BFS(덱) | O(V + E) |
| 도달 가능한가, 연결 요소 몇 개 | BFS·DFS 아무거나 (또는 [유니온 파인드](/courses/cs-ds/03-graphs-advanced/02-union-find)) | O(V + E) |
| 의존 순서, 병렬 단계 | 위상 정렬(칸) | O(V + E) |
| 방향 그래프의 사이클과 그 경로 | DFS 세 색 | O(V + E) |
| 서로 오갈 수 있는 묶음 | SCC(코사라주·타잔) | O(V + E) |
| 무방향 그래프의 사이클 | DFS에서 부모가 아닌 방문 정점을 만남 | O(V + E) |

무방향 그래프의 사이클 판정이 방향 그래프와 다르다는 점에 유의하세요. 무방향 그래프에서는 방금 지나온 간선을 거꾸로 보는 것이 사이클이 아니므로 "부모를 제외한" 방문 정점을 만날 때 사이클입니다. 방향 그래프에서 "이미 방문한 정점을 만나면 사이클"이라고 판단하는 것은 흔한 버그입니다. 교차 간선과 순방향 간선도 이미 방문한 정점으로 가지만 사이클이 아닙니다. 세 색이 필요한 이유입니다.

## 실무에서는

- **의존성 그래프는 어디에나 있습니다.** Make·Bazel·Gradle의 작업 순서, `pip`·`npm`의 패키지 해석, Airflow·Dagster의 DAG, 스프레드시트의 셀 재계산, DB 마이그레이션 순서, Kubernetes 리소스 생성 순서가 모두 위상 정렬입니다. "DAG"라는 이름의 도구는 내부에 사이클 검사가 있습니다.
- **사이클 오류는 경로를 보여 주세요.** "순환이 있음"보다 "auth → billing → auth"가 수정 시간을 크게 줄입니다. 칸 알고리즘만 쓰는 도구라면 남은 정점에서 DFS를 한 번 더 돌려 경로를 뽑으세요.
- **결정성을 챙기세요.** 딕셔너리 순회 순서나 집합 순서에 기대면 빌드 순서가 환경마다 달라져 재현하기 어려운 문제가 생깁니다. 위상 정렬의 동점 규칙을 정하세요.
- **그래프가 메모리보다 크면** BFS의 경계(frontier)를 디스크나 여러 기계에 나눠 층 단위로 처리합니다. 대규모 그래프 처리 시스템(Pregel 계열)이 "슈퍼스텝"마다 층을 넓히는 것이 바로 BFS 구조입니다.
- **가비지 컬렉션** 의 표시(mark) 단계는 루트에서 도달 가능한 객체를 찾는 그래프 탐색이고, 참조 카운팅이 놓치는 순환 참조를 찾는 것이 Python의 순환 GC가 하는 일입니다.

## 정리

- BFS는 큐의 "거리 단조, 차이 최대 1" 불변식 덕분에 처음 발견한 거리가 곧 간선 수 기준 최단 거리입니다. 방문 표시는 큐에 넣을 때 합니다.
- DFS의 시작·종료 시각은 괄호 구조를 이루며, 방향 그래프에서 진행 중인 정점으로 가는 역방향 간선이 있을 때만 사이클이 있습니다.
- 위상 정렬은 칸 알고리즘(진입 차수 0부터)이나 DFS 종료 순서의 역순으로 구하며, 둘 다 사이클을 탐지할 수 있습니다. 위상 순서는 여러 개일 수 있습니다.
- 강한 연결 요소를 축약하면 항상 DAG가 됩니다. 코사라주는 원래 그래프의 종료 순서대로 뒤집은 그래프를 탐색해 O(V + E)에 SCC를 구합니다.
- 모든 탐색은 O(V + E)이며, 문제를 "최소 단계·의존 순서·순환·상호 도달" 중 무엇으로 읽느냐가 도구를 정합니다.

## 다음 강의 예고

BFS는 모든 간선의 길이가 같을 때만 최단 경로를 줍니다. 실제 도로는 구간마다 거리와 소요 시간이 다릅니다. 다음 강의에서는 가중치가 있는 그래프의 **최단 경로** 를 다룹니다. 다익스트라가 왜 음수 간선에서 틀리는지, 벨만-포드가 음수 사이클을 어떻게 찾는지, 모든 쌍 최단 경로를 구하는 플로이드-워셜, 그리고 내비게이션이 쓰는 A* 탐색까지 이어집니다.

## 더 읽을거리

- [Python 문서: graphlib — 그래프 구조 작업을 위한 기능](https://docs.python.org/3/library/graphlib.html)
