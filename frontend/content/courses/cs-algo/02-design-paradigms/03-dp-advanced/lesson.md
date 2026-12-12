---
title: "동적 계획법 2: 배낭, LCS·편집 거리, 구간 DP, 비트마스크 DP"
summary: "대표 문제 유형으로 상태 설계를 연습합니다. 0/1 배낭과 의사 다항 시간, diff·맞춤법 교정의 바탕인 LCS와 편집 거리, 구간을 상태로 삼는 행렬 곱셈 순서, 방문 집합을 비트로 담는 외판원 문제를 풀고, 표를 한두 행으로 줄이는 공간 최적화와 그 함정을 익힙니다."
duration: 55
level: 고급
tags: [algorithm, dynamic-programming, knapsack, edit-distance, lcs, interval-dp, bitmask-dp]
requiresKey: false
objectives:
  - 0/1 배낭을 2차원·1차원 표로 풀고, 1차원에서 역순으로 순회해야 하는 이유를 설명할 수 있다
  - LCS와 편집 거리 점화식을 세우고 표를 거꾸로 따라가 실제 편집 연산을 복원할 수 있다
  - 구간 길이 순으로 채우는 구간 DP를 설계할 수 있다
  - 부분집합을 비트마스크로 표현하는 DP를 설계하고 적용 가능한 입력 크기를 판단할 수 있다
  - 의존 관계를 분석해 DP 표의 공간을 줄이고, 그때 잃는 것(해 복원)을 설명할 수 있다
---

## 왜 필요한가요?

동적 계획법은 낯선 문제를 만나면 막막하지만, 실제로 만나는 문제들은 몇 가지 **상태 모양** 으로 묶입니다. 이 강의의 장면들을 보세요.

- 분기 인프라 예산 3,000만 원 안에서 효과가 가장 큰 개선 과제 조합을 고른다 → **배낭**
- 코드 리뷰 도구가 두 버전의 차이를 줄 단위로 보여 준다, 검색창이 "pyhton"을 "python"으로 고쳐 준다 → **LCS·편집 거리**
- 행렬 여러 개를 곱하는 딥러닝 연산에서 곱하는 순서를 정해 계산량을 줄인다 → **구간 DP**
- 배달 기사가 가게 12곳을 모두 들르는 가장 짧은 순서를 찾는다 → **비트마스크 DP**

각 유형의 상태가 "무엇을 기억하는지"에 주목하며 읽으면, 처음 보는 문제에서도 비슷한 모양을 찾아낼 수 있습니다.

## 핵심 개념 1: 0/1 배낭과 의사 다항 시간

물건 n개에 무게 wᵢ와 가치 vᵢ가 있고, 용량 W 안에서 가치 합을 최대화합니다. 각 물건은 넣거나 빼거나 둘 중 하나입니다. 앞 강의에서 본 것처럼 그리디는 틀립니다.

1. **상태**: `dp[i][c]` = 앞의 i개 물건만 고려하고 용량이 c일 때의 최대 가치
2. **점화식**: i번째 물건을 넣지 않으면 `dp[i-1][c]`, 넣으면 `dp[i-1][c-wᵢ] + vᵢ` (c ≥ wᵢ일 때)
3. **기저**: `dp[0][c] = 0`
4. **순서**: i 오름차순
5. **답**: `dp[n][W]`

```python
def knapsack(items, W):
    """items: [(이름, 무게, 가치)] → (최대 가치, 고른 이름들)"""
    n = len(items)
    dp = [[0] * (W + 1) for _ in range(n + 1)]
    for i, (_, w, v) in enumerate(items, start=1):
        for c in range(W + 1):
            dp[i][c] = dp[i - 1][c]
            if c >= w and dp[i - 1][c - w] + v > dp[i][c]:
                dp[i][c] = dp[i - 1][c - w] + v
    chosen, c = [], W                       # 값이 바뀐 행을 거꾸로 찾아 복원
    for i in range(n, 0, -1):
        if dp[i][c] != dp[i - 1][c]:
            name, w, _ = items[i - 1]
            chosen.append(name)
            c -= w
    return dp[n][W], chosen[::-1]

projects = [  # (과제, 비용(백만 원), 기대 효과 점수)
    ("DB 인덱스 재설계", 8, 40), ("CDN 도입", 12, 50), ("로그 파이프라인 교체", 10, 35),
    ("오토스케일링", 9, 45), ("캐시 계층 추가", 6, 30),
]
print(knapsack(projects, 30))   # (135, ['DB 인덱스 재설계', 'CDN 도입', '오토스케일링'])
```

시간은 O(nW)입니다. 다항식처럼 보이지만 W는 입력의 **값** 이지 크기가 아닙니다. W를 적는 데 필요한 비트 수는 log W이므로, 입력 길이에 대해서는 W가 지수적입니다. 이런 복잡도를 **의사 다항 시간(pseudo-polynomial time)** 이라 부릅니다. 0/1 배낭은 NP-난해 문제이지만, 용량이 작은 실무 문제는 이 DP로 충분히 풀립니다. 위 예에서 비용을 원 단위로 쓰면 W = 3,000만이 되어 표가 너무 커지므로 백만 원 단위로 줄였습니다.

### 1차원으로 줄이기와 역순 순회

`dp[i]` 행은 `dp[i-1]` 행만 참조하므로 행 하나로 덮어쓸 수 있습니다. 단, 용량을 **큰 쪽에서 작은 쪽으로** 순회해야 합니다.

```python
def knapsack_1d(items, W, reverse=True):
    dp = [0] * (W + 1)
    for _, w, v in items:
        caps = range(W, w - 1, -1) if reverse else range(w, W + 1)
        for c in caps:
            dp[c] = max(dp[c], dp[c - w] + v)
    return dp[W]

print(knapsack_1d(projects, 30))                 # 135 (0/1 배낭)
print(knapsack_1d(projects, 30, reverse=False))  # 150 — 같은 과제를 여러 번 고른 값
```

정방향으로 돌면 `dp[c - w]`가 **이번 물건을 이미 넣은 값** 으로 갱신된 뒤에 읽히므로, 같은 물건을 여러 번 넣는 셈이 됩니다. 예를 들어 "캐시 계층 추가"(6, 30)를 다섯 번 고르면 150이 됩니다. 역순으로 돌면 `dp[c - w]`는 아직 이전 행의 값이므로 0/1 조건이 지켜집니다. 거꾸로 말하면, 정방향 순회는 물건을 무제한으로 쓸 수 있는 **무한 배낭(unbounded knapsack)** 의 올바른 풀이입니다. 앞 강의의 동전 문제가 바로 무한 배낭의 한 형태였습니다.

## 핵심 개념 2: LCS와 편집 거리

두 문자열(또는 두 줄 목록) 사이의 관계를 묻는 문제는 **두 접두사** 를 상태로 삼습니다.

**최장 공통 부분 수열(LCS, Longest Common Subsequence)**: `L[i][j]` = A의 앞 i글자와 B의 앞 j글자의 LCS 길이. 마지막 글자가 같으면 `L[i-1][j-1] + 1`, 다르면 둘 중 하나를 버린 `max(L[i-1][j], L[i][j-1])`입니다. 두 파일의 LCS에 속하지 않는 줄이 곧 삭제·추가된 줄이므로, 이것이 diff의 원리입니다.

**편집 거리(edit distance, 레벤슈타인 거리)**: 삽입·삭제·치환 각 비용 1로 A를 B로 바꾸는 최소 연산 수입니다.

1. **상태**: `D[i][j]` = A[:i]를 B[:j]로 바꾸는 최소 비용
2. **점화식**: 마지막 연산을 기준으로 나눕니다.
   - A[i−1]을 삭제: `D[i-1][j] + 1`
   - B[j−1]을 삽입: `D[i][j-1] + 1`
   - 마지막 글자를 맞추기: `D[i-1][j-1] + (A[i-1] != B[j-1])` (같으면 0, 다르면 치환 1)
3. **기저**: `D[i][0] = i` (모두 삭제), `D[0][j] = j` (모두 삽입)
4. **순서**: i, j 오름차순
5. **답**: `D[m][n]`

```python
def edit_distance(a, b):
    m, n = len(a), len(b)
    D = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(m + 1):
        D[i][0] = i
    for j in range(n + 1):
        D[0][j] = j
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            D[i][j] = min(D[i - 1][j] + 1,                            # 삭제
                          D[i][j - 1] + 1,                            # 삽입
                          D[i - 1][j - 1] + (a[i - 1] != b[j - 1]))   # 일치/치환
    ops, i, j = [], m, n                       # 표를 거꾸로 따라가며 연산 복원
    while i > 0 or j > 0:
        if i > 0 and j > 0 and D[i][j] == D[i - 1][j - 1] + (a[i - 1] != b[j - 1]):
            if a[i - 1] != b[j - 1]:
                ops.append(f"치환 {a[i - 1]}→{b[j - 1]}")
            i, j = i - 1, j - 1
        elif i > 0 and D[i][j] == D[i - 1][j] + 1:
            ops.append(f"삭제 {a[i - 1]}")
            i -= 1
        else:
            ops.append(f"삽입 {b[j - 1]}")
            j -= 1
    return D[m][n], ops[::-1]

print(edit_distance("pyhton", "python"))   # (2, ['치환 h→t', '치환 t→h'])
print(edit_distance("kitten", "sitting"))  # (3, ['치환 k→s', '치환 e→i', '삽입 g'])
```

"pyhton"의 거리가 2인 것에 주목하세요. 사람에게는 "두 글자를 맞바꾼" 오타 하나인데, 레벤슈타인 거리에는 맞바꾸기 연산이 없어 치환 두 번으로 셉니다. 인접 문자 교환을 연산으로 추가한 것이 **다메라우-레벤슈타인(Damerau-Levenshtein)** 거리로, 상태는 그대로 두고 점화식에 `D[i-2][j-2] + 1` 경우를 하나 더하면 됩니다. 요구가 바뀌면 상태가 아니라 "마지막 연산의 종류"를 늘리는 것입니다.

같은 표로 줄 단위 diff도 만들 수 있습니다. 문자 대신 줄을 원소로 쓰고 치환을 금지(비용 2 = 삭제 + 삽입)하면 됩니다.

```python
def line_diff(old, new):
    m, n = len(old), len(new)
    L = [[0] * (n + 1) for _ in range(m + 1)]       # LCS 표
    for i in range(m - 1, -1, -1):                   # 뒤에서부터 채우면 앞에서부터 출력하기 쉽다
        for j in range(n - 1, -1, -1):
            L[i][j] = L[i + 1][j + 1] + 1 if old[i] == new[j] else max(L[i + 1][j], L[i][j + 1])
    out, i, j = [], 0, 0
    while i < m or j < n:
        if i < m and j < n and old[i] == new[j]:
            out.append("  " + old[i]); i += 1; j += 1
        elif i < m and (j == n or L[i + 1][j] >= L[i][j + 1]):
            out.append("- " + old[i]); i += 1       # 동점이면 삭제를 먼저 보여 준다
        else:
            out.append("+ " + new[j]); j += 1
    return out

v1 = ["timeout = 30", "retries = 3", "log_level = INFO", "region = ap-northeast-2"]
v2 = ["timeout = 60", "retries = 3", "region = ap-northeast-2", "tracing = on"]
print("\n".join(line_diff(v1, v2)))
# - timeout = 30
# + timeout = 60
#   retries = 3
# - log_level = INFO
#   region = ap-northeast-2
# + tracing = on
```

> [!NOTE]
> 실제 `git diff`의 기본 알고리즘은 이 O(mn) 표가 아니라 마이어스(Myers) 알고리즘입니다. 두 파일의 차이 D가 작을 때 O((m + n)·D) 시간에 동작해, 대부분 비슷한 큰 파일에서 훨씬 빠릅니다. 하지만 풀고 있는 문제(최소 편집 스크립트)는 같고, 점화식의 구조를 이해하면 `--patience`, `--histogram` 같은 옵션이 왜 다른 결과를 낼 수 있는지(최소 편집이 여럿일 때 무엇을 고르는가)도 이해할 수 있습니다.

## 핵심 개념 3: 구간 DP — 행렬 곱셈 순서

행렬 A(10×300), B(300×5), C(5×600)를 곱한다고 합시다. 행렬 곱셈은 결합 법칙이 성립하므로 결과는 같지만 계산량은 다릅니다.

- (AB)C: 10·300·5 + 10·5·600 = 15,000 + 30,000 = 45,000번의 곱셈
- A(BC): 300·5·600 + 10·300·600 = 900,000 + 1,800,000 = 2,700,000번의 곱셈

60배 차이입니다. 행렬이 n개일 때 가능한 괄호 묶음은 카탈랑 수만큼 지수적으로 많습니다. 이 문제의 상태는 **구간** 입니다.

1. **상태**: `cost[i][j]` = 행렬 i부터 j까지를 곱하는 최소 비용
2. **점화식**: 마지막 곱셈이 (i..k)와 (k+1..j)를 곱한다고 하면 `cost[i][k] + cost[k+1][j] + dims[i]·dims[k+1]·dims[j+1]`, 모든 k에 대해 최솟값
3. **기저**: `cost[i][i] = 0`
4. **순서**: **구간 길이** 가 짧은 것부터. 긴 구간은 더 짧은 구간들에만 의존합니다.
5. **답**: `cost[0][n-1]`

```python
def matrix_chain(dims):
    """dims[i] x dims[i+1] 크기의 행렬 n개. (최소 곱셈 수, 괄호 묶음 문자열)"""
    n = len(dims) - 1
    cost = [[0] * n for _ in range(n)]
    split = [[0] * n for _ in range(n)]
    for length in range(2, n + 1):                  # 짧은 구간부터
        for i in range(n - length + 1):
            j = i + length - 1
            cost[i][j] = float("inf")
            for k in range(i, j):
                c = cost[i][k] + cost[k + 1][j] + dims[i] * dims[k + 1] * dims[j + 1]
                if c < cost[i][j]:
                    cost[i][j], split[i][j] = c, k
    def paren(i, j):
        return "ABCDEFGHIJ"[i] if i == j else f"({paren(i, split[i][j])}{paren(split[i][j] + 1, j)})"
    return cost[0][n - 1], paren(0, n - 1)

print(matrix_chain([10, 300, 5, 600]))          # (45000, '((AB)C)')
print(matrix_chain([40, 20, 30, 10, 30]))       # (26000, '((A(BC))D)')
```

상태 O(n²)개, 전이 O(n)이므로 O(n³)입니다. NumPy의 `einsum`에 `optimize=True`를 주거나 `np.einsum_path`를 쓰면 여러 텐서를 축약하는 순서를 비슷한 원리로 최적화합니다. "구간을 둘로 쪼개는 마지막 지점"을 고르는 이 모양은 최적 이진 탐색 트리, 파일 합치기 비용, 문자열 분할 문제에서도 그대로 나옵니다.

## 핵심 개념 4: 비트마스크 DP — 외판원 문제

배달 기사가 출발지(0번)에서 출발해 가게 n−1곳을 모두 한 번씩 들르고 돌아오는 최단 경로를 찾습니다. **외판원 문제(TSP)** 입니다. 순서를 모두 시도하면 (n−1)!가지, n = 13이면 약 4.8억 가지입니다.

핵심 관찰은 "지금까지 **어떤 가게들** 을 들렀고 **지금 어디에** 있는가"만 알면 앞으로의 최적 경로가 정해진다는 것입니다. 들른 순서는 상관없습니다. 방문한 집합을 정수의 비트로 표현합니다(i번 비트가 1이면 i번 방문).

1. **상태**: `dp[mask][v]` = 집합 mask를 방문했고 지금 v에 있을 때까지의 최소 거리 (mask에는 0과 v가 포함)
2. **점화식**: v 직전에 u에 있었다면 `dp[mask without v][u] + dist[u][v]`의 최솟값
3. **기저**: `dp[{0}][0] = 0`
4. **순서**: mask 오름차순(부분집합은 항상 더 작은 정수)
5. **답**: `min(dp[전체][v] + dist[v][0])`

이 방법을 **헬드-카프(Held-Karp) 알고리즘** 이라 하며, 상태 2ⁿ·n개, 전이 O(n)이므로 O(2ⁿ·n²)입니다.

```python
from itertools import permutations
import random

def tsp(dist):
    n = len(dist)
    INF = float("inf")
    dp = [[INF] * n for _ in range(1 << n)]
    parent = [[-1] * n for _ in range(1 << n)]
    dp[1][0] = 0                                       # mask=0b1: 출발지만 방문
    for mask in range(1 << n):
        if not mask & 1:
            continue                                   # 출발지를 포함하지 않는 상태는 없다
        for v in range(n):
            if dp[mask][v] == INF:
                continue
            for w in range(n):
                if mask & (1 << w):
                    continue                           # 이미 방문
                nmask = mask | (1 << w)
                if dp[mask][v] + dist[v][w] < dp[nmask][w]:
                    dp[nmask][w] = dp[mask][v] + dist[v][w]
                    parent[nmask][w] = v
    full = (1 << n) - 1
    last = min(range(1, n), key=lambda v: dp[full][v] + dist[v][0])
    best = dp[full][last] + dist[last][0]
    route, mask, v = [], full, last                    # 경로 복원
    while v != -1:
        route.append(v)
        mask, v = mask ^ (1 << v), parent[mask][v]
    return best, route[::-1] + [0]

def tsp_brute(dist):
    n = len(dist)
    return min(sum(dist[a][b] for a, b in zip((0,) + p, p + (0,))) for p in permutations(range(1, n)))

rng = random.Random(4)
pts = [(rng.randint(0, 100), rng.randint(0, 100)) for _ in range(8)]
dist = [[abs(ax - bx) + abs(ay - by) for bx, by in pts] for ax, ay in pts]   # 맨해튼 거리
best, route = tsp(dist)
assert best == tsp_brute(dist)
print(best, route)   # 278 [0, 3, 4, 7, 1, 6, 5, 2, 0]
```

이 구현은 "앞으로 미는(push)" 방식입니다. 상태에서 다음 상태로 값을 전달하므로, 점화식을 "당겨 오는(pull)" 방식으로 적을 때와 같은 결과이면서 코드가 더 단순할 때가 있습니다.

입력 크기 감각이 중요합니다. 2ⁿ·n² 연산은 n = 15에서 약 740만, n = 20에서 약 4억, n = 25에서 약 200억입니다. 메모리도 2ⁿ·n칸이 필요합니다. 그래서 비트마스크 DP는 n이 대략 20 안팎일 때의 도구이고, 첫 강의의 "n ≤ 20이면 2ⁿ" 감각이 여기서 나옵니다. 그 이상은 근사·휴리스틱(2-opt, OR-Tools 같은 솔버)의 영역입니다.

## 핵심 개념 5: 공간 최적화와 그 대가

DP 표의 각 행이 바로 앞 행에만 의존하면 행 두 개(또는 하나)만 남길 수 있습니다. 편집 거리는 `D[i]`가 `D[i-1]`만 참조하므로 O(mn) 공간을 O(n)으로 줄일 수 있습니다.

```python
def edit_distance_2rows(a, b):
    prev = list(range(len(b) + 1))                  # D[0][*]
    for i in range(1, len(a) + 1):
        cur = [i] + [0] * len(b)                     # D[i][0] = i
        for j in range(1, len(b) + 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a[i - 1] != b[j - 1]))
        prev = cur
    return prev[-1]

assert edit_distance_2rows("kitten", "sitting") == 3
print(edit_distance_2rows("intention", "execution"))   # 5
```

10만 자 두 문서를 비교하면 전체 표는 100억 칸이지만 두 행은 20만 칸입니다. 대신 **잃는 것** 이 있습니다. 표를 버렸으므로 거꾸로 따라가 편집 연산을 복원할 수 없습니다. 값만 필요하면 이것으로 충분하고, 해 복원까지 필요하면 분할 정복을 결합해 O(n) 공간으로 경로까지 구하는 **허슈버그(Hirschberg) 알고리즘** 을 씁니다.

공간 최적화를 할 때 확인할 것은 하나입니다. **덮어쓰는 칸을 아직 누군가 읽어야 하는가?** 배낭의 역순 순회, 편집 거리의 `prev[j-1]` 보존이 모두 이 질문에 대한 답입니다.

## 유형별 상태 모양 정리

| 유형 | 상태 | 순서 | 전형적 복잡도 | 예 |
|---|---|---|---|---|
| 접두사(1차원) | `dp[i]` 앞 i개 | i 오름차순 | O(n)~O(n²) | 카데인, LIS, 동전 |
| 접두사 + 자원 | `dp[i][c]` | i 오름차순 | O(nW) 의사 다항 | 배낭 |
| 두 접두사 | `dp[i][j]` | i, j 오름차순 | O(mn) | LCS, 편집 거리, 서열 정렬 |
| 구간 | `dp[i][j]` 구간 i..j | 길이 오름차순 | O(n³) | 행렬 곱 순서, 최적 BST |
| 부분집합 | `dp[mask][v]` | mask 오름차순 | O(2ⁿ·n²) | TSP, 작업 배정 |

## 실무에서는

- **검색어 교정·중복 탐지에는 편집 거리를 직접 짜기보다 검증된 라이브러리를 씁니다.** 다만 O(mn)이라는 사실은 기억하세요. 사용자 입력 하나와 사전 100만 단어를 모두 비교하면 너무 느리므로, 실무에서는 길이 차이로 먼저 거르거나, 거리 상한 k를 두어 대각선 띠(폭 2k+1)만 계산하거나(O(kn)), BK-트리·n-gram 인덱스로 후보를 줄인 뒤 계산합니다.
- **배낭 문제는 용량의 단위를 먼저 보세요.** 비용·용량을 적절한 단위로 반올림하면 표 크기가 극적으로 줄어듭니다. 반올림이 허용되지 않으면 가치 기준 DP나 정수 계획법(ILP) 솔버를 검토합니다.
- **n이 20을 넘는 조합 최적화에 비트마스크 DP를 고집하지 마세요.** 배송 경로·작업 배정 같은 문제는 OR-Tools 같은 최적화 솔버나 근사 알고리즘이 현실적입니다. 정확한 DP는 작은 하위 문제(한 기사가 들르는 10곳의 순서)에 씁니다.
- **공간 최적화는 측정 후에.** 표 크기가 메모리를 실제로 위협할 때 적용하고, 해 복원이 필요한지 먼저 확인하세요. 최적화된 버전은 원래 버전과 무작위 대조 테스트로 검증합니다.

## 정리

- 0/1 배낭은 O(nW) 의사 다항 시간이며, 1차원 표에서는 용량을 역순으로 돌아야 각 물건을 한 번만 씁니다. 정방향은 무한 배낭입니다.
- LCS·편집 거리는 두 접두사를 상태로 삼고, 마지막 연산의 종류로 점화식을 나눕니다. 표를 거꾸로 따라가면 diff와 편집 연산이 복원됩니다.
- 구간 DP는 "마지막으로 쪼개는 지점"을 고르며, 구간 길이 순으로 채웁니다.
- 비트마스크 DP는 방문 집합을 정수로 담아 순서 대신 집합을 기억하며, n이 약 20 이하일 때 쓸 수 있습니다.
- 공간 최적화는 이전 행만 남겨 메모리를 줄이지만 해 복원 능력을 잃습니다. 덮어쓰는 칸을 누가 아직 읽는지 확인하세요.

## 다음 강의 예고

비트마스크 DP로도 다룰 수 없을 만큼 경우의 수가 많지만, 대부분의 경우가 "가망이 없다"는 것을 일찍 알 수 있다면 어떨까요? 다음 강의에서는 해 공간을 트리로 탐색하면서 가지를 쳐 내는 **백트래킹** 과 **분기 한정법** 을 다룹니다. N-퀸, 순열·조합 생성, 그리고 배낭 문제를 상한값으로 가지치기하는 방법을 봅니다.
