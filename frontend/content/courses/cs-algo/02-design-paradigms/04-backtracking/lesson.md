---
title: "백트래킹과 분기 한정: 상태 공간 트리와 가지치기"
summary: "가능한 해를 하나씩 만들어 가다 막히면 되돌아가는 백트래킹을 상태 공간 트리로 이해합니다. 순열·조합·부분집합을 빠짐없이 중복 없이 생성하는 틀을 익히고, 실행 가능성 검사·선택 순서 휴리스틱·상한값 비교로 탐색할 가지를 극적으로 줄이는 방법을 N-퀸, 회의 시간표 배정, 배낭 문제로 실습합니다."
duration: 50
level: 중급
tags: [algorithm, backtracking, branch-and-bound, pruning, n-queens, constraint-satisfaction]
requiresKey: false
objectives:
  - 문제의 해 공간을 상태 공간 트리로 그리고, 선택-탐색-되돌리기 템플릿으로 구현할 수 있다
  - 순열·조합·부분집합을 중복·누락 없이 생성하고 각 개수를 예측할 수 있다
  - 실행 가능성 가지치기와 '선택지가 가장 적은 변수 먼저' 휴리스틱으로 탐색 노드 수를 줄일 수 있다
  - 낙관적 상한을 계산해 최적화 문제에 분기 한정법을 적용할 수 있다
  - 백트래킹이 지수 시간으로 폭발하는 실무 사례(정규식 ReDoS 등)를 알아볼 수 있다
---

## 왜 필요한가요?

다음 주 사내 교육 일정을 짜야 합니다. 강의 8개를 시간대 3개에 배정하는데, 같은 강사가 맡은 강의나 같은 팀이 들어야 하는 강의는 같은 시간대에 둘 수 없습니다. 이런 제약은 수식 하나로 풀리지 않습니다. 가능한 배정은 3⁸ = 6,561가지이고, 강의가 30개면 3³⁰ ≈ 2×10¹⁴가지입니다.

하지만 사람은 이렇게 하지 않습니다. 첫 강의를 1교시에 놓고, 다음 강의를 놓다가 제약에 걸리면 **그 자리에서** 다른 시간을 시도하고, 어떤 시간도 안 되면 앞의 결정으로 **되돌아갑니다**. 첫 두 강의가 이미 충돌한다면 나머지 6개를 어떻게 놓든 소용없으므로 그 3⁶ = 729가지를 한 번에 버리는 것입니다.

이것이 **백트래킹(backtracking)** 입니다. 전수 조사와 같은 해 공간을 탐색하지만, 가망 없는 부분을 일찍 잘라 내 실제로 볼 경우의 수를 줄입니다. 스도쿠 풀이기, 테스트 조합 생성, 시간표·근무표 배정, 퍼즐, 그리고 SAT·제약 솔버의 바닥에 이 기법이 있습니다.

## 핵심 개념 1: 상태 공간 트리와 템플릿

해를 "선택의 연속"으로 보면, 모든 가능한 선택 과정은 트리가 됩니다. 이것이 **상태 공간 트리(state space tree)** 입니다. 루트는 아무것도 고르지 않은 상태, 각 간선은 선택 하나, 잎은 완성된 후보입니다. 집합 {A, B, C}의 부분집합을 만드는 트리는 다음과 같습니다.

```mermaid
flowchart TD
    R["{}"] -->|A 넣음| A["{A}"]
    R -->|A 뺌| N["{}"]
    A -->|B 넣음| AB["{A,B}"]
    A -->|B 뺌| A2["{A}"]
    N -->|B 넣음| B["{B}"]
    N -->|B 뺌| N2["{}"]
    AB -->|C 넣음| ABC["{A,B,C}<br/>예산 초과 → 가지치기"]
    AB -->|C 뺌| AB2["{A,B}"]
    A2 --> X1["..."]
    B --> X2["..."]
    N2 --> X3["..."]
```

백트래킹은 이 트리를 깊이 우선으로 탐색하는 것이고, 코드 모양은 거의 항상 같습니다.

```python
def backtrack(state, choices_left):            # 읽기용 틀 — 아래에서 구체적인 예로 실행한다
    if is_complete(state):
        report(state)
        return
    for choice in candidates(state, choices_left):
        if not feasible(state, choice):        # 가지치기
            continue
        apply(state, choice)                   # 1) 선택
        backtrack(state, ...)                  # 2) 탐색
        undo(state, choice)                    # 3) 되돌리기
```

핵심은 3단계 **되돌리기** 입니다. 상태를 복사하지 않고 하나의 상태 객체를 바꿨다 되돌리므로 메모리가 깊이에 비례하는 만큼만 듭니다. 되돌리기를 빠뜨리면 이전 가지의 선택이 다음 가지에 새어 들어가는 버그가 납니다.

## 핵심 개념 2: 순열·조합·부분집합 생성

조합 탐색 문제 대부분은 이 세 가지 생성의 변형입니다.

```python
def permutations_of(items):
    out, cur, used = [], [], [False] * len(items)
    def go():
        if len(cur) == len(items):
            out.append(cur[:]); return
        for i, x in enumerate(items):
            if used[i]:
                continue
            used[i] = True; cur.append(x)        # 선택
            go()                                 # 탐색
            cur.pop(); used[i] = False           # 되돌리기
    go()
    return out

def combinations_of(items, k):
    out, cur = [], []
    def go(start):
        if len(cur) == k:
            out.append(cur[:]); return
        for i in range(start, len(items)):       # start 이후만 → 같은 조합의 다른 순서를 만들지 않는다
            if len(items) - i < k - len(cur):    # 남은 원소로 k개를 채울 수 없으면 중단
                break
            cur.append(items[i]); go(i + 1); cur.pop()
    go(0)
    return out

def subsets_of(items):
    out, cur = [], []
    def go(i):
        if i == len(items):
            out.append(cur[:]); return
        cur.append(items[i]); go(i + 1); cur.pop()   # i번째를 넣는 가지
        go(i + 1)                                     # 빼는 가지
    go(0)
    return out

import itertools
menu = ["커피", "샌드위치", "샐러드", "쿠키"]
assert permutations_of(menu) == [list(p) for p in itertools.permutations(menu)]
assert combinations_of(menu, 2) == [list(c) for c in itertools.combinations(menu, 2)]
print(len(permutations_of(menu)), len(combinations_of(menu, 2)), len(subsets_of(menu)))   # 24 6 16
```

| 생성 대상 | 개수 | 중복을 막는 장치 |
|---|---|---|
| 순열 | n! | `used` 표시 |
| 조합(k개) | C(n, k) | 시작 인덱스 `start` — 항상 뒤쪽 원소만 고른다 |
| 부분집합 | 2ⁿ | 원소마다 넣기/빼기 두 갈래 |

실무에서는 Python의 `itertools.permutations`, `combinations`, `product`를 쓰면 됩니다. 직접 짜야 하는 것은 **생성 도중에 가지치기를 넣어야 할 때** 입니다. itertools는 모든 후보를 다 만들어 낸 뒤에야 걸러낼 수 있기 때문입니다.

### 입력에 중복이 있을 때

입력에 같은 값이 있으면 같은 결과가 여러 번 나옵니다. 입력을 정렬한 뒤 "같은 깊이에서 같은 값은 한 번만 시도"하면 됩니다.

```python
def unique_combinations_summing(prices, target):
    """합이 정확히 target인 가격 조합(각 상품 한 번씩, 결과 중복 없이)"""
    prices = sorted(prices)
    out, cur = [], []
    def go(start, remain):
        if remain == 0:
            out.append(cur[:]); return
        for i in range(start, len(prices)):
            if i > start and prices[i] == prices[i - 1]:
                continue                          # 같은 깊이에서 같은 값은 한 번만
            if prices[i] > remain:
                break                             # 정렬되어 있으므로 뒤는 모두 초과 → 가지치기
            cur.append(prices[i]); go(i + 1, remain - prices[i]); cur.pop()
    go(0, target)
    return out

gift_prices = [10, 1, 2, 7, 6, 1, 5]              # 단위: 천 원
print(unique_combinations_summing(gift_prices, 8))
# [[1, 1, 6], [1, 2, 5], [1, 7], [2, 6]]
```

`prices[i] > remain`에서 `break`하는 줄이 첫 가지치기입니다. 정렬 덕분에 한 번 초과하면 뒤의 모든 가지가 초과하므로 루프 자체를 끝낼 수 있습니다.

## 핵심 개념 3: 가지치기의 힘 — N-퀸

N×N 체스판에 퀸 N개를 서로 공격하지 못하게 놓는 **N-퀸** 문제는 가지치기의 효과를 보여 주는 고전입니다. 각 행에 퀸이 정확히 하나라는 것은 쉽게 알 수 있으므로 상태는 "0행부터 r−1행까지 각 행의 퀸 열 위치"입니다. 가지치기 없이 모든 행에 아무 열이나 고르면 잎이 Nᴺ개, N = 8이면 16,777,216개입니다.

```python
def n_queens(n):
    cols, diag1, diag2 = set(), set(), set()      # 사용 중인 열, ↘ 대각선(r-c), ↙ 대각선(r+c)
    placement, solutions = [], []
    nodes = 0
    def go(r):
        nonlocal nodes
        nodes += 1
        if r == n:
            solutions.append(placement[:]); return
        for c in range(n):
            if c in cols or (r - c) in diag1 or (r + c) in diag2:
                continue                           # 이미 공격받는 칸 → 이 가지 전체를 버린다
            cols.add(c); diag1.add(r - c); diag2.add(r + c); placement.append(c)
            go(r + 1)
            cols.remove(c); diag1.remove(r - c); diag2.remove(r + c); placement.pop()
    go(0)
    return solutions, nodes

for n in [4, 6, 8, 10]:
    sols, nodes = n_queens(n)
    print(f"N={n:>2}: 해 {len(sols):>3}개, 방문 노드 {nodes:>6,}개 (가지치기 없으면 잎만 {n**n:,}개)")
print(n_queens(8)[0][0])   # [0, 4, 7, 5, 2, 6, 1, 3] — 행마다 퀸의 열
```

N = 8에서 방문하는 노드는 약 2,000개로, 가지치기 없는 잎 1,677만 개의 1만분의 1 수준입니다. 대각선 판별을 `r - c`, `r + c`로 집합에 넣어 O(1)에 끝낸 것도 중요합니다. 가지치기 검사 자체가 비싸면 이득이 줄어듭니다.

> [!TIP]
> 가지치기는 **빨리, 싸게** 할수록 좋습니다. 완성된 배치를 마지막에 검사하는 대신 퀸 하나를 놓을 때마다 검사하는 것, 그리고 그 검사를 집합 조회로 O(1)에 하는 것이 둘 다 필요합니다.

## 핵심 개념 4: 제약 만족 문제와 선택 순서

교육 일정 문제로 돌아갑시다. 이런 문제를 **제약 만족 문제(CSP, Constraint Satisfaction Problem)** 라 부릅니다. 변수(강의), 도메인(가능한 시간대), 제약(충돌하는 강의는 다른 시간대)으로 이루어지며, 충돌 관계를 그래프로 보면 **그래프 색칠** 문제입니다.

CSP 백트래킹의 성능은 **어떤 변수를 먼저 정하느냐** 에 크게 좌우됩니다. 가장 효과적인 휴리스틱은 **MRV(Minimum Remaining Values)**, 즉 남은 선택지가 가장 적은 변수를 먼저 정하는 것입니다. 실패할 것이라면 일찍 실패해서(fail-first) 큰 가지를 빨리 잘라 내자는 원리입니다. 또 하나는 값을 정할 때마다 이웃 변수의 도메인에서 그 값을 지워 두는 **전방 검사(forward checking)** 입니다. 어떤 변수의 도메인이 비면 그 즉시 되돌아갑니다.

```python
def schedule(courses, conflicts, slots, use_mrv=True):
    neighbors = {c: set() for c in courses}
    for a, b in conflicts:
        neighbors[a].add(b); neighbors[b].add(a)
    domain = {c: set(slots) for c in courses}
    assign, nodes = {}, 0

    def go():
        nonlocal nodes
        nodes += 1
        if len(assign) == len(courses):
            return True
        unassigned = [c for c in courses if c not in assign]
        var = min(unassigned, key=lambda c: len(domain[c])) if use_mrv else unassigned[0]
        for s in sorted(domain[var]):
            removed = []                                   # 전방 검사: 이웃 도메인에서 s 제거
            for nb in neighbors[var]:
                if nb not in assign and s in domain[nb]:
                    domain[nb].discard(s); removed.append(nb)
            assign[var] = s
            if all(domain[nb] for nb in neighbors[var] if nb not in assign) and go():
                return True
            del assign[var]                                # 되돌리기
            for nb in removed:
                domain[nb].add(s)
        return False

    ok = go()
    return (dict(assign) if ok else None), nodes

courses = ["Python 기초", "SQL", "Git", "Docker", "보안", "클라우드", "테스트", "리뷰 문화"]
conflicts = [("Python 기초", "SQL"), ("Python 기초", "Git"), ("SQL", "Git"), ("Docker", "클라우드"),
             ("보안", "클라우드"), ("Docker", "보안"), ("Git", "리뷰 문화"), ("테스트", "리뷰 문화"),
             ("Python 기초", "테스트"), ("SQL", "Docker"), ("Git", "Docker"), ("클라우드", "테스트")]
plan, nodes = schedule(courses, conflicts, ["1교시", "2교시", "3교시"])
print(nodes, plan)   # 전방 검사 덕분에 되돌아가지 않고 노드 9개만에 배정 완료
print(schedule(courses, conflicts, ["1교시", "2교시"]))   # (None, 3) — 2교시로는 불가능함을 바로 확인
```

현실의 시간표·근무표 문제는 제약이 수백 개이고 "선호"까지 섞여 있어 직접 짠 백트래킹으로는 금방 한계에 닿습니다. 그때는 OR-Tools의 CP-SAT 같은 **제약 프로그래밍 솔버** 를 씁니다. 솔버 내부도 결국 탐색과 가지치기(제약 전파, 충돌 학습)의 정교한 조합이라, 이 강의의 개념이 솔버를 이해하고 모델을 잘 세우는 바탕이 됩니다.

## 핵심 개념 5: 분기 한정법

백트래킹이 "제약을 어기는 가지"를 자른다면, **분기 한정법(branch and bound)** 은 최적화 문제에서 "**아무리 잘해도 지금까지 찾은 최선보다 못한** 가지"를 자릅니다. 각 노드에서 그 아래에서 얻을 수 있는 값의 **낙관적 상한(bound)** 을 계산하고, 그것이 현재 최선 이하이면 내려가지 않습니다.

0/1 배낭에서는 앞 강의의 그리디가 상한을 줍니다. 물건을 쪼갤 수 있다고 가정한 분할 배낭의 최적값은 0/1 배낭의 최적값보다 항상 크거나 같으므로 낙관적 상한으로 쓸 수 있습니다.

```python
def knapsack_bb(items, W):
    items = sorted(items, key=lambda it: it[2] / it[1], reverse=True)   # 무게당 가치 내림차순
    best, nodes = 0, 0

    def bound(i, weight, value):            # i번째부터 쪼개서라도 채웠을 때의 최댓값(낙관적 상한)
        for _, w, v in items[i:]:
            if weight + w <= W:
                weight += w; value += v
            else:
                return value + v * (W - weight) / w
        return value

    def go(i, weight, value):
        nonlocal best, nodes
        nodes += 1
        best = max(best, value)
        if i == len(items) or bound(i, weight, value) <= best:
            return                           # 이 가지에서는 best를 넘을 수 없다 → 한정
        _, w, v = items[i]
        if weight + w <= W:
            go(i + 1, weight + w, value + v)  # 넣는 가지를 먼저(좋은 해를 빨리 찾아 best를 올린다)
        go(i + 1, weight, value)              # 빼는 가지

    go(0, 0, 0)
    return best, nodes

import random
rng = random.Random(9)
goods = [(f"상품{i}", rng.randint(5, 40), rng.randint(10, 100)) for i in range(25)]
value, nodes = knapsack_bb(goods, 150)

def knapsack_dp(items, W):                   # 앞 강의의 1차원 DP로 검증
    dp = [0] * (W + 1)
    for _, w, v in items:
        for c in range(W, w - 1, -1):
            dp[c] = max(dp[c], dp[c - w] + v)
    return dp[W]

assert value == knapsack_dp(goods, 150)
print(f"최적 가치 {value}, 방문 노드 {nodes:,}개 (전체 부분집합 {2**25:,}개)")
```

물건 25개의 부분집합 3,355만 개 중 실제로 방문하는 노드는 극히 일부입니다. 분기 한정법의 성능을 좌우하는 것은 두 가지입니다.

- **상한의 질**: 상한이 실제 값에 가까울수록(빡빡할수록) 많이 자릅니다. 너무 느슨한 상한(예: 남은 물건 가치 전부)은 거의 자르지 못합니다.
- **좋은 해를 빨리 찾기**: best가 일찍 높아질수록 이후의 가지가 잘립니다. 단위 가치 순 정렬과 "넣는 가지 먼저"가 이 역할을 합니다.

정수 계획법(ILP) 솔버의 핵심 알고리즘이 바로 분기 한정법입니다. 선형 계획 완화(LP relaxation)로 상한을 구하고, 정수가 아닌 변수에서 가지를 나눕니다.

## 핵심 개념 6: 백트래킹이 폭발할 때 — ReDoS

백트래킹의 최악은 여전히 지수 시간이고, 이것이 실제 장애로 이어진 대표 사례가 **정규식 서비스 거부(ReDoS)** 입니다. Python `re`, JavaScript, Java, PCRE 등 많은 정규식 엔진은 백트래킹으로 매칭합니다. `^(a+)+$` 같은 패턴에 `"aaaa…a!"`를 넣으면, 엔진은 a들을 바깥 그룹과 안쪽 그룹에 나누는 모든 방법(2ⁿ⁻¹가지)을 시도한 뒤에야 실패를 확정합니다. 2019년 Cloudflare의 전 세계 장애가 WAF 규칙의 정규식 하나에서 발생한 과도한 백트래킹으로 CPU가 고갈되어 일어났습니다.

```python
import re
import time

pattern = re.compile(r"^(a+)+$")              # 중첩 수량자: 위험한 패턴
for n in [16, 18, 20]:
    t = time.perf_counter()
    pattern.match("a" * n + "!")
    print(n, f"{time.perf_counter() - t:.3f}초")   # 글자 2개 늘 때마다 약 4배
```

대응은 중첩 수량자를 피하도록 패턴을 고치거나(`^a+$`), 입력 길이를 제한하거나, 선형 시간을 보장하는 엔진(RE2, Rust `regex`, Go `regexp`)을 쓰는 것입니다. 이 엔진들은 백트래킹 대신 오토마타 시뮬레이션을 써서 역참조 같은 일부 기능을 포기하고 최악 시간을 보장합니다.

## 실무에서는

- **먼저 해 공간의 크기를 계산하세요.** n!, 2ⁿ, kⁿ 중 무엇인지, n이 얼마인지를 보면 가지치기가 얼마나 잘 되어야 하는지 감이 옵니다. 첫 강의의 표에서 n ≤ 10~12면 순열 전수 조사, n ≤ 20~25면 부분집합 전수 조사가 가능하다는 감각이 출발점입니다.
- **같은 부분 상태가 반복되면 DP를 검토하세요.** 백트래킹 중 같은 (위치, 남은 자원) 상태를 여러 번 방문한다면 메모이제이션을 붙여 동적 계획법으로 바꿀 수 있습니다. 백트래킹과 DP는 같은 트리를 보는 두 방식입니다.
- **모든 해가 필요한지, 하나면 되는지, 최적이 필요한지 구분하세요.** 하나만 필요하면 찾는 즉시 `return True`로 끝내고(위 시간표 예), 모든 해가 필요하면 제너레이터(`yield`)로 흘려보내 메모리를 아낍니다.
- **테스트 조합 생성**에는 모든 조합(곱집합) 대신 짝 조합(pairwise) 테스트 도구를 고려하세요. 매개변수 10개에 값이 3개씩이면 전체는 3¹⁰ = 59,049가지지만, 모든 두 매개변수 쌍의 값 조합을 덮는 데는 수십 개면 충분합니다.
- **사용자 입력이 탐색 크기를 정하는 코드**(정규식, 조합 검색, 퍼즐 검증)에는 시간 제한과 입력 크기 제한을 두세요.

## 정리

- 백트래킹은 상태 공간 트리를 깊이 우선으로 탐색하며 선택 → 탐색 → 되돌리기를 반복하고, 가망 없는 가지를 일찍 잘라 냅니다.
- 순열은 `used` 표시, 조합은 시작 인덱스, 부분집합은 넣기/빼기 두 갈래로 생성하며, 입력 중복은 정렬 후 같은 깊이의 같은 값을 건너뛰어 처리합니다.
- 가지치기 검사는 일찍, 싸게 해야 합니다. N-퀸은 열·대각선 집합으로 O(1) 검사를 해 탐색 노드를 1만분의 1 수준으로 줄입니다.
- 제약 만족 문제에서는 MRV(선택지가 가장 적은 변수 먼저)와 전방 검사가 탐색을 크게 줄입니다.
- 분기 한정법은 낙관적 상한이 현재 최선 이하인 가지를 자릅니다. 상한이 빡빡하고 좋은 해를 빨리 찾을수록 효과적입니다.
- 백트래킹의 최악은 지수 시간이며, 정규식 ReDoS가 대표적인 실무 사고입니다.

## 다음 강의 예고

이 모듈의 마지막 강의에서는 반대 방향으로 갑니다. 지수 시간이 아니라 **선형 시간** 으로 배열 문제를 푸는 기법들, 즉 투 포인터, 슬라이딩 윈도, 누적 합, 단조 스택·단조 덱을 다룹니다. O(n²) 이중 루프가 왜 O(n)으로 줄어드는지, 그 근거가 되는 불변식과 분할 상환 분석을 함께 봅니다.

## 더 읽을거리

- [Cloudflare, "Details of the Cloudflare outage on July 2, 2019"](https://blog.cloudflare.com/details-of-the-cloudflare-outage-on-july-2-2019/)
- [Google OR-Tools: CP-SAT 솔버 소개](https://developers.google.com/optimization/cp/cp_solver)
