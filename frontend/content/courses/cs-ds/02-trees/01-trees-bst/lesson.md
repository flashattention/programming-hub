---
title: "트리와 이진 탐색 트리: 순회, 삽입·삭제, 편향 문제"
summary: "계층 데이터를 표현하는 트리의 용어와 표현 방법을 익히고, 전위·중위·후위·레벨 순회가 각각 어떤 실무 작업에 대응하는지 배웁니다. 순서를 유지하며 탐색하는 이진 탐색 트리의 삽입·삭제·범위 질의를 구현 수준에서 이해하고, 정렬된 데이터가 트리를 연결 리스트로 무너뜨리는 편향 문제를 진단할 수 있게 됩니다."
duration: 50
level: 초급
tags: [tree, binary-tree, bst, traversal, inorder, skewed-tree]
requiresKey: false
objectives:
  - 트리의 기본 용어(루트, 잎, 깊이, 높이, 완전 이진 트리)를 정확히 쓰고 표현 방식을 고를 수 있다
  - 전위·중위·후위·레벨 순회의 방문 순서를 구하고 각 순회가 맞는 작업을 고를 수 있다
  - 이진 탐색 트리의 불변식을 설명하고 탐색·삽입·삭제(세 가지 경우)를 수행할 수 있다
  - 정렬된 입력이 편향 트리를 만드는 이유와 그 영향(시간·스택)을 설명할 수 있다
---

## 왜 필요한가요?

쿠폰 서비스에 "만료 시각이 지금부터 한 시간 안인 쿠폰을 모두 찾아 알림 보내기" 기능이 필요합니다. 해시 테이블은 범위 질의를 못 하고(앞 강의), 정렬된 배열은 쿠폰이 계속 발급되는 상황에서 삽입마다 O(n) 이동이 듭니다. 그래서 한 개발자가 교과서대로 **이진 탐색 트리** 를 직접 구현했습니다. 삽입도 조회도 O(log n) 이라고 배웠으니까요.

테스트에서는 빨랐는데, 운영에서는 시간이 갈수록 느려지다가 결국 재귀 순회에서 `RecursionError` 까지 났습니다. 쿠폰은 발급 순서대로 들어오고, 만료 시각도 대체로 발급 순서와 같이 증가합니다. **정렬된 순서로 들어온 키** 는 이진 탐색 트리를 한쪽으로만 뻗은 막대기로 만들고, 그 순간 트리는 그냥 느린 연결 리스트가 됩니다.

이 강의에서는 트리의 기초와 이진 탐색 트리(BST)를 제대로 이해하고, 왜 이런 일이 생기는지, 그리고 다음 강의의 균형 트리가 왜 필요한지를 봅니다.

## 핵심 개념 1: 트리의 용어와 표현

**트리(tree)** 는 순환이 없는 연결된 계층 구조입니다. 파일 시스템, HTML DOM, 조직도, JSON 문서, 컴파일러의 구문 트리(AST)가 모두 트리입니다.

```mermaid
flowchart TB
    R["/ (루트)"] --> E["etc"]
    R --> H["home"]
    R --> V["var"]
    H --> A["alice"]
    H --> B["bob"]
    V --> L["log"]
    L --> S["syslog (잎)"]
```

| 용어 | 뜻 | 위 그림에서 |
|---|---|---|
| 루트(root) | 부모가 없는 유일한 노드 | `/` |
| 잎(leaf) | 자식이 없는 노드 | `etc`, `alice`, `bob`, `syslog` |
| 깊이(depth) | 루트에서 그 노드까지의 간선 수 | `syslog` 는 3 |
| 높이(height) | 루트에서 가장 깊은 잎까지의 간선 수 | 트리 높이 3 |
| 서브트리(subtree) | 어떤 노드와 그 자손 전체 | `home` 아래 전체 |

**이진 트리(binary tree)** 는 자식이 최대 둘(왼쪽, 오른쪽)인 트리입니다. 그중 **완전 이진 트리(complete binary tree)** 는 마지막 층을 빼면 모두 꽉 차 있고 마지막 층은 왼쪽부터 채워진 트리입니다. 노드가 n개인 완전 이진 트리의 높이는 ⌊log₂ n⌋ 이라서, 높이가 작다는 것이 곧 연산이 빠르다는 뜻이 됩니다.

### 표현 방법

| 방식 | 구조 | 적합한 곳 |
|---|---|---|
| 노드 + 포인터 | `Node(value, left, right)` | 모양이 자유로운 트리, BST |
| 배열 | 인덱스 i 의 자식은 2i+1, 2i+2, 부모는 (i−1)//2 | **완전 이진 트리** (힙, 세그먼트 트리) |
| 자식 목록 | `Node(value, children=[...])` | 자식 수가 가변인 트리 (DOM, 파일 시스템) |
| 부모 포인터 배열 | `parent[i]` | 위로만 올라가면 되는 경우 (유니온 파인드, 조직도) |

배열 표현은 포인터가 없어 메모리를 아끼고 캐시 효율이 좋지만, 완전 이진 트리가 아니면 빈칸이 생겨 낭비가 큽니다. [힙](/courses/cs-ds/02-trees/03-heaps-priority-queues)이 배열로 구현되는 이유가 "항상 완전 이진 트리 모양을 유지하기" 때문입니다.

## 핵심 개념 2: 네 가지 순회와 그 쓰임

트리의 모든 노드를 한 번씩 방문하는 방법은 "부모를 자식보다 먼저 방문하는가, 나중에 방문하는가"에 따라 나뉩니다.

```python
def preorder(n):            # 전위: 부모 → 왼쪽 → 오른쪽
    if n: yield n.key; yield from preorder(n.left); yield from preorder(n.right)

def inorder(n):             # 중위: 왼쪽 → 부모 → 오른쪽
    if n: yield from inorder(n.left); yield n.key; yield from inorder(n.right)

def postorder(n):           # 후위: 왼쪽 → 오른쪽 → 부모
    if n: yield from postorder(n.left); yield from postorder(n.right); yield n.key
```

```mermaid
flowchart TB
    n50["50"] --> n30["30"]
    n50 --> n70["70"]
    n30 --> n20["20"]
    n30 --> n40["40"]
    n70 --> n60["60"]
    n70 --> n80["80"]
```

| 순회 | 위 트리의 방문 순서 | 실무 쓰임 |
|---|---|---|
| 전위(preorder) | 50 30 20 40 70 60 80 | 트리 복사·직렬화(부모를 먼저 만들어야 자식을 붙일 수 있음), 디렉터리 목록 출력 |
| 중위(inorder) | 20 30 40 50 60 70 80 | **BST 를 정렬 순서로 순회** |
| 후위(postorder) | 20 40 30 60 80 70 50 | 자식 결과를 모아 부모 계산(`du` 의 디렉터리 크기 합산), 트리 삭제(자식부터 해제), 수식 트리 계산 |
| 레벨(level order) | 50 30 70 20 40 60 80 | 깊이별 처리, 루트에서 가까운 것부터 찾기(BFS), 조직도의 직급별 출력 |

레벨 순회는 재귀가 아니라 **큐** 로 합니다. 앞 모듈의 큐가 여기서 쓰입니다.

```python
from collections import deque
def level_order(root):
    q = deque([root] if root else [])
    while q:
        n = q.popleft()
        yield n.key
        if n.left: q.append(n.left)
        if n.right: q.append(n.right)
```

> [!TIP]
> 재귀 순회는 트리 높이만큼 호출 스택을 씁니다. 높이를 보장할 수 없는 트리(사용자 입력, 편향 가능성이 있는 BST)라면 명시적 스택으로 바꿉니다. 중위 순회를 스택으로 쓰면 "왼쪽 끝까지 내려가며 쌓고, 꺼내 방문하고, 오른쪽으로 한 번 이동"을 반복하는 형태가 됩니다.

## 핵심 개념 3: 이진 탐색 트리

**이진 탐색 트리(BST, Binary Search Tree)** 는 모든 노드에서 다음 **불변식(invariant)** 을 지키는 이진 트리입니다.

> 왼쪽 서브트리의 모든 키 < 노드의 키 < 오른쪽 서브트리의 모든 키

"왼쪽 **자식**보다 크다"가 아니라 "왼쪽 **서브트리 전체**보다 크다"라는 점이 중요합니다. 이 불변식 덕분에 비교 한 번마다 서브트리 하나를 통째로 버릴 수 있어, 이진 탐색을 트리 모양으로 펼친 것처럼 동작합니다. 그리고 중위 순회가 곧 정렬된 순서가 됩니다.

### 탐색과 삽입

```python
class Node:
    __slots__ = ("key", "value", "left", "right")
    def __init__(self, key, value):
        self.key, self.value, self.left, self.right = key, value, None, None

def search(node, key):
    while node and node.key != key:
        node = node.left if key < node.key else node.right
    return node

def insert(root, key, value):
    if root is None:
        return Node(key, value)
    cur = root
    while True:
        if key == cur.key:
            cur.value = value; return root          # 같은 키는 값 갱신
        side = "left" if key < cur.key else "right"
        child = getattr(cur, side)
        if child is None:
            setattr(cur, side, Node(key, value)); return root
        cur = child
```

두 연산 모두 루트에서 한 경로를 따라 내려가므로 비용은 **O(h)**, 트리 높이에 비례합니다. 높이가 log n 이면 O(log n), 높이가 n 이면 O(n) 입니다. BST 의 모든 성능 이야기는 결국 "높이를 얼마로 유지하는가"입니다.

### 범위 질의: 해시 테이블이 못 하는 일

BST 의 진짜 가치는 순서입니다. 서두의 "만료 시각이 [lo, hi] 인 쿠폰"은 범위 밖 서브트리를 건너뛰는 중위 순회로 풀립니다.

```python
def range_query(node, lo, hi, out):
    if node is None:
        return
    if lo < node.key:                 # 왼쪽에 범위 안 키가 있을 수 있을 때만 내려감
        range_query(node.left, lo, hi, out)
    if lo <= node.key <= hi:
        out.append(node.key)
    if node.key < hi:                 # 오른쪽도 마찬가지
        range_query(node.right, lo, hi, out)
```

비용은 O(h + k) 이며 k 는 결과 개수입니다. "x 이하 중 가장 큰 키"(floor), "x 이상 중 가장 작은 키"(ceiling), 최솟값(왼쪽 끝), 최댓값(오른쪽 끝)도 모두 O(h) 입니다.

### 삭제: 세 가지 경우

삭제는 불변식을 지키면서 구멍을 메워야 해서 가장 까다롭습니다.

1. **자식이 없음(잎)**: 그냥 떼어 냅니다.
2. **자식이 하나**: 그 자식을 부모 자리에 올립니다.
3. **자식이 둘**: 오른쪽 서브트리의 최솟값, 즉 **중위 후속자(inorder successor)** 를 찾아 그 키·값을 이 노드로 복사하고, 후속자를 대신 삭제합니다. 후속자는 오른쪽 서브트리의 왼쪽 끝이므로 왼쪽 자식이 없어, 1번이나 2번 경우로 줄어듭니다.

```python
def delete(node, key):
    if node is None:
        return None
    if key < node.key:
        node.left = delete(node.left, key)
    elif key > node.key:
        node.right = delete(node.right, key)
    else:
        if node.left is None:  return node.right      # 경우 1, 2
        if node.right is None: return node.left       # 경우 2
        succ = node.right                             # 경우 3
        while succ.left:
            succ = succ.left
        node.key, node.value = succ.key, succ.value
        node.right = delete(node.right, succ.key)
    return node
```

```mermaid
flowchart LR
    subgraph Before["50 삭제 전"]
        a50["50"] --> a30["30"]
        a50 --> a70["70"]
        a70 --> a60["60 ← 후속자"]
        a70 --> a80["80"]
    end
    subgraph After["50 삭제 후"]
        b60["60"] --> b30["30"]
        b60 --> b70["70"]
        b70 --> b80["80"]
    end
    Before --> After
```

> [!WARNING]
> 경우 3에서 후속자 대신 항상 같은 쪽만 쓰면, 삽입·삭제를 오래 반복할 때 트리가 한쪽으로 기우는 경향이 있다는 것이 알려져 있습니다. 또 키·값을 복사하는 방식은 외부에서 노드 객체를 참조하고 있다면(예: 노드 핸들을 해시 맵에 보관) 엉뚱한 노드의 내용이 바뀌는 버그를 만듭니다. 그런 경우에는 값을 복사하지 말고 노드 자체를 옮겨 연결합니다.

### 흔한 실수: BST 검증을 자식과만 비교하기

"이 트리가 BST 인가?"를 검사할 때 각 노드를 왼쪽·오른쪽 자식과만 비교하면, 앞에서 강조한 "서브트리 **전체**" 조건을 놓칩니다. 루트 50 의 왼쪽 자식 30 아래 오른쪽에 55 가 있으면, 30 < 55 라서 국소 비교는 통과하지만 55 는 50 의 왼쪽에 있으면 안 됩니다. 올바른 검사는 내려가면서 **허용 범위(하한, 상한)를 좁혀 전달** 합니다.

```python
def is_bst(node, lo=float("-inf"), hi=float("inf")):
    stack = [(node, lo, hi)]                  # 깊은 트리를 위해 명시적 스택
    while stack:
        n, lo, hi = stack.pop()
        if n is None:
            continue
        if not (lo < n.key < hi):
            return False
        stack.append((n.left, lo, n.key))     # 왼쪽은 상한이 내 키로 좁아짐
        stack.append((n.right, n.key, hi))    # 오른쪽은 하한이 내 키로 좁아짐
    return True
```

중위 순회 결과가 엄격하게 증가하는지 확인하는 방법도 같은 답을 줍니다. 직접 만든 트리 구조를 디버깅하거나, 직렬화된 트리를 외부에서 받아 쓸 때 이런 불변식 검사를 테스트에 넣어 두면 미묘한 삭제 버그를 일찍 잡을 수 있습니다.

## 핵심 개념 4: 편향 문제

키가 무작위 순서로 들어오면 BST 의 높이는 평균적으로 O(log n) 입니다(노드의 평균 깊이가 약 1.39 log₂ n). 하지만 현실의 데이터는 무작위가 아닙니다. 타임스탬프, 자동 증가 ID, 정렬된 파일에서 읽은 키는 **이미 정렬된 순서** 로 들어옵니다.

```text
삽입 순서: 1, 2, 3, 4, 5

1
 \
  2
   \
    3          높이 = n − 1
     \         탐색·삽입 = O(n)
      4        재귀 순회 깊이 = n
       \
        5
```

이렇게 한쪽으로만 자란 **편향 트리(skewed tree)** 는 포인터만 많은 연결 리스트입니다. 영향은 세 겹입니다.

| 영향 | 균형 잡힌 경우 (n = 100만) | 편향된 경우 |
|---|---|---|
| 탐색 한 번 | 약 20번 비교 | 최대 100만 번 비교 |
| n개 삽입 전체 | O(n log n) | O(n²), 약 5×10¹¹ 비교 |
| 재귀 순회 스택 깊이 | 약 20 | 100만 → CPython 재귀 한도(1,000) 초과 |

입력을 섞으면 되지 않느냐고 생각할 수 있지만, 온라인 서비스에서는 데이터가 오는 순서를 고를 수 없습니다. 거의 정렬된 데이터, 같은 값이 많은 데이터도 비슷하게 트리를 망가뜨립니다. 해법은 **삽입·삭제 때마다 트리 모양을 스스로 고쳐 높이를 O(log n) 으로 보장하는** 구조입니다. 그것이 다음 강의의 균형 트리입니다.

## 실무에서는

**직접 구현한 BST 를 운영 코드에 두지 않습니다.** 순서가 필요한 맵은 표준 라이브러리의 균형 트리(Java `TreeMap`, C++ `std::map`, Rust `BTreeMap`)를 씁니다. 파이썬 표준 라이브러리에는 정렬 맵이 없어서, 정렬된 리스트 + `bisect` 나 서드파티 `sortedcontainers` 를 씁니다. 어느 쪽이든 "높이 보장"이 핵심 요구사항입니다.

**트리를 다루는 코드는 깊이를 의심합니다.** 사용자가 만든 트리(댓글 스레드, 카테고리, 폴더)는 깊이가 무한정 커질 수 있습니다. 재귀 대신 명시적 스택을 쓰고, 저장 단계에서 최대 깊이를 제한합니다.

**계층 데이터를 DB 에 저장할 때도 순회를 생각합니다.** 부모 ID 만 저장하면(인접 목록) 서브트리 조회에 재귀 쿼리(`WITH RECURSIVE`)가 필요하고, 경로 문자열(`/1/4/9/`)을 저장하면 접두사 검색으로 서브트리를 한 번에 가져올 수 있습니다. 어떤 순회·질의가 잦은지에 따라 표현을 고릅니다.

**BST 는 이진 탐색과 같은 사고방식입니다.** 정렬된 배열의 이진 탐색이 갱신 없는 데이터에서 BST 보다 빠르고 단순하다는 점도 기억해 둡니다. 경계 찾기 기법은 [이진 탐색](/courses/cs-algo/01-foundations/04-binary-search)에서 다룹니다.

## 정리

- 트리는 순환 없는 계층 구조이며, 연산 비용은 대개 **높이** 에 비례합니다. 완전 이진 트리는 높이가 ⌊log₂ n⌋ 이고 배열로 표현할 수 있습니다.
- 전위는 복사·직렬화, 중위는 BST 정렬 순회, 후위는 자식 결과 집계·삭제, 레벨 순회(큐)는 깊이별 처리에 맞습니다.
- BST 는 "왼쪽 서브트리 < 노드 < 오른쪽 서브트리" 불변식으로 탐색·삽입·삭제를 O(h) 에 하고, 해시 테이블이 못 하는 **범위 질의와 정렬 순회** 를 제공합니다.
- 삭제는 잎·자식 하나·자식 둘(중위 후속자로 대체)의 세 경우로 나뉩니다.
- 정렬된 입력은 BST 를 **편향 트리** 로 만들어 모든 연산을 O(n) 으로, 재귀 깊이를 n 으로 만듭니다. 그래서 실무에서는 균형 트리를 씁니다.

## 다음 강의 예고

다음 강의 [균형 트리](/courses/cs-ds/02-trees/02-balanced-trees)에서는 삽입·삭제 때마다 **회전(rotation)** 으로 높이를 O(log n) 으로 유지하는 AVL 트리와 레드-블랙 트리를 배웁니다. 두 트리가 어떤 절충을 했는지, 그리고 Java, C++, Rust, 리눅스 커널이 각각 어떤 균형 트리를 왜 골랐는지 살펴봅니다.
