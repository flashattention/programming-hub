---
title: "수학과 비트: 유클리드, 모듈러 연산, 소수, 비트마스크"
summary: "알고리즘 문제와 실무 시스템에 반복해서 등장하는 수학 도구를 정리합니다. 최대공약수와 확장 유클리드, 모듈러 연산의 함정, 빠른 거듭제곱, 소수 판정과 에라토스테네스의 체, 그리고 비트 연산과 비트마스크 DP를 코드와 함께 설명합니다. 암호·해시·권한 관리·경쟁 프로그래밍에서 이 도구들이 어디에 쓰이는지도 다룹니다."
duration: 55
level: 중급
tags: [algorithm, math, number-theory, bit-manipulation, modular-arithmetic, sieve, bitmask]
requiresKey: false
objectives:
  - 2의 보수와 비트 연산으로 플래그를 켜고 끄는 코드를 작성하고, 언어별 오버플로·시프트 함정을 설명할 수 있다
  - 유클리드 호제법과 확장 유클리드로 최대공약수·모듈러 역원을 구할 수 있다
  - 모듈러 덧셈·곱셈·거듭제곱을 구현하고, 음수 나머지와 역원 존재 조건을 판별할 수 있다
  - 에라토스테네스의 체와 밀러-라빈으로 소수를 판정하고 각 방법의 적용 범위를 비교할 수 있다
  - 비트마스크로 집합을 표현하고, 부분집합 순회와 비트마스크 DP의 상태 전이를 설명할 수 있다
---

## 왜 필요한가요?

서비스의 기능 플래그가 64개 있고, 사용자마다 어떤 기능을 쓸 수 있는지 저장해야 한다고 합시다. 불리언 64개를 컬럼 64개로 두면 스키마가 금세 지저분해집니다. 대신 **정수 하나의 비트**로 표현하면 저장도, 전송도, 부분 검사도 간단해집니다. `perm & WRITE` 한 번이면 쓰기 권한을 확인할 수 있습니다.

수학 도구는 이렇게 조용히 곳곳에 숨어 있습니다.

- 데이터 분산: `hash(key) % shard_count`로 샤드를 고릅니다.
- 암호: RSA는 모듈러 거듭제곱과 소수, 확장 유클리드로 만들어집니다.
- 해시 테이블: 좋은 해시 함수와 테이블 크기 선택에 정수론이 쓰입니다.
- 확률적 자료구조: 블룸 필터·카운트-민 스케치의 매개변수에 로그와 소수가 등장합니다.
- 경쟁 프로그래밍: 큰 수의 조합을 10⁹+7로 나눈 나머지로 구합니다.
- 게임·그래프: n ≤ 20인 외판원 문제를 비트마스크 DP로 풉니다.

이 강의는 "공식 암기"가 아니라 **왜 그 공식이 성립하는지**와 **어디서 깨지는지**에 초점을 맞춥니다. 특히 모듈러 연산과 비트 연산은 언어별로 동작이 달라서, 원리를 모르면 조용히 틀린 값을 냅니다.

## 핵심 개념 1: 2의 보수와 비트 연산

컴퓨터는 음수를 **2의 보수(two's complement)** 로 표현합니다. n비트에서 −x는 2ⁿ − x이고, 이는 `~x + 1`과 같습니다. 덕분에 덧셈 회로 하나로 음수 덧셈까지 처리할 수 있습니다.

| 연산 | 기호 | 예 | 의미 |
|---|---|---|---|
| AND | `&` | `0b1100 & 0b1010 = 0b1000` | 둘 다 1인 비트 |
| OR | `\|` | `0b1100 \| 0b1010 = 0b1110` | 하나라도 1인 비트 |
| XOR | `^` | `0b1100 ^ 0b1010 = 0b0110` | 서로 다른 비트 |
| NOT | `~` | `~0b1100 = ...11110011` | 비트 반전 |
| 왼쪽 시프트 | `<<` | `0b0011 << 2 = 0b1100` | 2배씩 곱함 |
| 오른쪽 시프트 | `>>` | `0b1100 >> 2 = 0b0011` | 2로 나눔(내림) |

Python의 정수는 **임의 정밀도**라서 비트 수 제한이 없고, 음수는 "무한한 2의 보수"로 동작합니다. `~x`는 항상 `-x - 1`입니다. 반면 C·Java·Rust의 고정 폭 정수에서는 시프트·오버플로 규칙이 언어마다 다릅니다. C에서 부호 있는 정수의 왼쪽 시프트 오버플로는 정의되지 않은 동작(UB)입니다.

```python
READ, WRITE, ADMIN = 1 << 0, 1 << 1, 1 << 2   # 1, 2, 4

perm = READ | ADMIN                 # 0b101
print(bool(perm & WRITE))           # False: 쓰기 권한 없음
perm |= WRITE                       # 권한 추가
perm &= ~READ                       # 권한 제거
perm ^= ADMIN                       # 토글
print(bin(perm), perm.bit_count())  # 0b10 1

print(0b1011 & -0b1011)             # 1: 가장 낮은 1비트(lowbit)
```

`x & -x`가 최하위 1비트만 남기는 성질은 펜윅 트리, 비트 집합, 최소 공통 조상 등에서 반복해서 쓰입니다. `x & (x - 1)`은 최하위 1비트를 지웁니다. 이 두 관용구로 "1비트 개수 세기"를 다음과 같이 쓸 수 있습니다.

```python
def popcount(x):
    count = 0
    while x:
        x &= x - 1          # 가장 낮은 1비트 제거
        count += 1
    return count

print(popcount(0b101101))   # 4
```

> [!CAUTION]
> C·C++에서 `x & 1 == 1`은 연산자 우선순위 때문에 `x & (1 == 1)`로 해석됩니다(비교가 비트 AND보다 우선). `(x & 1) == 1`처럼 괄호를 쓰세요. Python은 비트 연산이 비교보다 우선해 이 함정이 없지만, 다른 언어로 옮길 때 자주 사고가 납니다.

## 핵심 개념 2: 유클리드 호제법과 확장 유클리드

**최대공약수(gcd)** 는 두 수를 나누는 가장 큰 정수입니다. 유클리드 호제법은 다음 등식 하나에 기대합니다.

$$
\gcd(a, b) = \gcd(b,\ a \bmod b)
$$

직관은 이렇습니다. a를 b로 나눈 나머지 r = a − qb는 a와 b의 정수 결합이므로, a와 b의 공약수는 b와 r의 공약수이기도 합니다. 반대도 성립합니다. 나머지가 0이 될 때까지 반복하면 마지막 0이 아닌 수가 gcd입니다. 최악의 경우는 연속된 피보나치 수이고, 두 단계마다 수가 절반 이하로 줄어들므로 O(log min(a,b))입니다.

```python
def gcd(a, b):
    while b:
        a, b = b, a % b
    return a

print(gcd(1071, 462))        # 21
print(1071 * 462 // gcd(1071, 462))   # 23562: 최소공배수
```

**확장 유클리드(extended Euclidean)** 는 한 걸음 더 나아가 다음을 만족하는 정수 x, y를 구합니다.

$$
ax + by = \gcd(a, b)
$$

```python
def extended_gcd(a, b):
    if b == 0:
        return a, 1, 0
    g, x1, y1 = extended_gcd(b, a % b)
    return g, y1, x1 - (a // b) * y1

print(extended_gcd(240, 46))     # (2, -9, 47): 240·(-9) + 46·47 = 2
```

이 등식은 **베주 항등식(Bézout's identity)** 이고, 모듈러 역원을 구하는 실용적인 도구입니다. `a`와 `m`이 서로소이면 `ax + my = 1`이므로 `x mod m`이 `a`의 역원입니다. RSA의 개인키 계산, 중국인 나머지 정리, 분수 연산이 모두 이 원리를 씁니다.

> [!NOTE]
> gcd가 1이 아니면 모듈러 역원은 존재하지 않습니다. 예를 들어 6 mod 9의 역원은 없습니다. 6x ≡ 1 (mod 9)를 만족하는 x가 없기 때문입니다. 역원을 구하기 전에 gcd를 확인하는 습관이 중요합니다.

## 핵심 개념 3: 모듈러 연산과 빠른 거듭제곱

프로그래밍에서 "나머지"는 언어마다 부호가 다릅니다. Python의 `%`는 나누는 수의 부호를 따르고, C·Java는 피제수의 부호를 따릅니다.

```python
print(-7 % 5)      # 3 (Python)
# C/Java: -7 % 5 == -2
```

모듈러 연산에서 음수를 다룰 때는 `(x % m + m) % m`으로 0 이상으로 정규화하거나, Python처럼 항상 0 이상인 나머지를 주는 언어의 동작을 활용합니다. 언어를 옮길 때 이 차이가 버그가 됩니다.

덧셈·뺄셈·곱셈은 중간 결과에 나머지를 취해도 됩니다.

$$
(a + b) \bmod m,\quad (a - b) \bmod m,\quad (a \cdot b) \bmod m
$$

하지만 **나눗셈은 그냥 나눌 수 없습니다**. `a / b mod m`은 `a · b⁻¹ mod m`이며, b의 역원이 존재할 때만 정의됩니다. m이 소수이고 b가 m의 배수가 아니면 페르마의 소정리로 역원을 구할 수 있습니다.

$$
b^{m-1} \equiv 1 \pmod m \quad \Rightarrow \quad b^{-1} \equiv b^{m-2} \pmod m
$$

**빠른 거듭제곱(binary exponentiation)** 은 지수를 이진수로 보고 O(log b)에 a^b를 계산합니다. 각 단계에서 밑을 제곱하고, 지수의 해당 비트가 1이면 결과에 곱합니다.

```python
def power_mod(base, exp, mod):
    result = 1
    base %= mod
    while exp:
        if exp & 1:                 # 지수의 현재 비트가 1
            result = result * base % mod
        base = base * base % mod
        exp >>= 1
    return result

print(power_mod(3, 200, 13))        # 9
print(pow(2, 100, 1000))            # 376 (내장 pow도 같은 방식)
```

```mermaid
flowchart TD
    A["result = 1, base = a mod m, exp = b"] --> B{"exp > 0?"}
    B -->|"아니오"| Z["result 반환"]
    B -->|"예"| C{"exp가 홀수?"}
    C -->|"예"| D["result = result · base mod m"]
    C -->|"아니오"| E["base = base² mod m"]
    D --> E
    E --> F["exp = exp // 2"]
    F --> B
```

Python에서는 `pow(base, exp, mod)`가 C로 구현되어 있어 직접 짠 루프보다 훨씬 빠릅니다. 직접 구현은 원리를 이해하거나 다른 언어로 옮길 때 의미가 있습니다.

> [!WARNING]
> 고정 폭 정수에서 `a * b`가 자료형 범위를 넘으면 모듈러 연산 전에 이미 오버플로합니다. 64비트에서 두 값이 10⁹ 수준이면 곱이 10¹⁸을 넘어 64비트 한계(약 9.22×10¹⁸)에 근접합니다. C++에서는 `__int128`, Java에서는 `Math.multiplyHigh`나 BigInteger, Rust에서는 `u128`을 쓰거나 모듈러 곱셈을 직접 구현해야 합니다.

## 핵심 개념 4: 소수 판정과 에라토스테네스의 체

소수는 1과 자기 자신만을 약수로 갖는 1보다 큰 정수입니다. 작은 수 하나를 판정할 때는 √n까지 나눠 보면 충분합니다. √n보다 큰 약수는 반드시 √n보다 작은 짝과 함께 존재하기 때문입니다.

```python
import math

def is_prime_trial(n):
    if n < 2:
        return False
    if n % 2 == 0:
        return n == 2
    d = 3
    while d * d <= n:
        if n % d == 0:
            return False
        d += 2
    return True
```

여러 소수를 한꺼번에 구할 때는 **에라토스테네스의 체(sieve of Eratosthenes)** 가 효율적입니다. 2부터 시작해 소수의 배수를 지워 나갑니다. 시간 O(n log log n), 공간 O(n)입니다.

```python
def sieve(n):
    is_prime = bytearray(b"\x01") * (n + 1)
    is_prime[0:2] = b"\x00\x00"
    for p in range(2, math.isqrt(n) + 1):
        if is_prime[p]:
            start = p * p
            is_prime[start::p] = b"\x00" * (((n - start) // p) + 1)
    return [i for i in range(n + 1) if is_prime[i]]

print(len(sieve(100)))        # 25
print(sieve(100)[-5:])        # [73, 79, 83, 89, 97]
```

큰 수 하나가 소수인지 판정할 때는 **밀러-라빈(Miller-Rabin)** 을 씁니다. 확률적 알고리즘이지만, 정해진 밑을 쓰면 특정 범위에서 결정적으로 동작합니다. 64비트 범위에서는 `[2, 325, 9375, 28178, 450775, 9780504, 1795265022]`를 쓰면 확정적으로 판정할 수 있다고 알려져 있습니다.

```python
def is_prime(n):
    if n < 2:
        return False
    for p in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
        if n % p == 0:
            return n == p
    d, s = n - 1, 0
    while d % 2 == 0:
        d //= 2
        s += 1
    for a in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
        x = pow(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(s - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True

print(is_prime(1_000_000_007))    # True
print(is_prime(561))              # False: 카마이클 수
```

이 코드의 12개 소수 밑은 n < 약 3.18×10²³ 범위에서 결정적으로 동작하는 것으로 알려져 있습니다. 64비트 전체를 확정하려면 앞에서 언급한 7개 밑을 쓰되, 밑이 n의 배수인 경우를 건너뛰는 처리를 추가하세요.

| 방법 | 시간 | 적용 |
|---|---|---|
| 시험 나눗셈 | O(√n) | 작은 수 하나, 수십억 이하 |
| 에라토스테네스의 체 | O(n log log n) | n 이하 소수 목록, n이 수천만 이하 |
| 분할 체 | O(n log log n) 구간별 | n이 매우 크고 메모리가 작음 |
| 밀러-라빈 | O(k log³ n) | 큰 수 하나, 64비트·암호 |

## 핵심 개념 5: 비트마스크로 집합 표현하기

원소 n개로 이루어진 집합은 n비트 정수 하나로 표현할 수 있습니다. i번 원소가 있으면 i번째 비트가 1입니다. n ≤ 20~25 정도면 모든 부분집합(2ⁿ개)을 순회할 수 있어, 완전 탐색 문제에서 강력합니다.

**부분집합 순회**는 다음과 같이 씁니다. mask의 모든 부분집합을 내림차순으로 방문합니다.

```python
mask = 0b1011
sub = mask
while sub:
    print(bin(sub))
    sub = (sub - 1) & mask
# 0b1011, 0b1010, 0b1001, 0b1000, 0b11, 0b10, 0b1
```

전체 부분집합 쌍을 순회하면 O(3ⁿ)입니다. n = 20이면 3²⁰ ≈ 3.5×10⁹라 너무 크지만, n = 15 정도면 현실적입니다. **SOS DP(Sum Over Subsets)** 는 "각 mask의 모든 부분집합에 대한 합"을 O(n·2ⁿ)에 구합니다.

**비트마스크 DP**의 대표 예는 외판원 문제(TSP)입니다. 상태를 (방문한 도시 집합 mask, 마지막 도시 last)로 두고, 다음 도시를 추가합니다. 도시가 20개면 2²⁰ × 20 ≈ 2천만 상태로, 완전 순열(20! ≈ 2.4×10¹⁸)보다 훨씬 작습니다.

```python
INF = float("inf")

def tsp(dist):
    n = len(dist)
    full = (1 << n) - 1
    dp = [[INF] * n for _ in range(1 << n)]
    dp[1][0] = 0                     # 0번 도시에서 시작
    for mask in range(1 << n):
        for last in range(n):
            if dp[mask][last] == INF:
                continue
            for nxt in range(n):
                if mask >> nxt & 1:      # 이미 방문
                    continue
                nmask = mask | (1 << nxt)
                nd = dp[mask][last] + dist[last][nxt]
                if nd < dp[nmask][nxt]:
                    dp[nmask][nxt] = nd
    return min(dp[full][i] + dist[i][0] for i in range(1, n))

D = [
    [0, 10, 15, 20],
    [10, 0, 35, 25],
    [15, 35, 0, 30],
    [20, 25, 30, 0],
]
print(tsp(D))        # 80
```

이 코드는 시작 도시를 0으로 고정합니다(사이클이므로 일반성을 잃지 않음). `dp[1][0] = 0`은 "0번만 방문, 마지막이 0"이라는 뜻입니다.

> [!TIP]
> n이 20을 넘으면 2ⁿ 메모리가 급격히 커집니다. 2²⁵ × 25개의 부동소수점은 수 GB입니다. 이때는 분기 한정, 근사 알고리즘, 문제 구조(거리 행렬의 삼각 부등식 등)를 활용해야 합니다. 비트마스크 DP는 만능이 아니라 **n이 작을 때의 정확한 알고리즘**입니다.

## 실무에서는

- **암호를 직접 구현하지 마세요.** 모듈러 거듭제곱·확장 유클리드·밀러-라빈은 원리를 이해하기 위한 도구입니다. 실제 암호는 `cryptography`, `libsodium`, `ring` 같은 검증된 라이브러리를 쓰고, 키 생성은 OS의 CSPRNG(`secrets`)에 맡기세요. 타이밍 공격·패딩 오라클 같은 함정은 수학 공식만으로 막을 수 없습니다.
- **해시와 나머지의 차이를 구분하세요.** `hash(key) % m`은 해시 테이블 내부용이고, 저장·서명·무결성에는 SHA-256/BLAKE3 같은 암호 해시를 씁니다. Python의 `hash()`는 실행마다 시드가 달라 재시작 후 값이 바뀝니다.
- **테이블 크기와 소수.** 해시 테이블 크기를 소수로 두면 나쁜 해시의 충돌이 줄어드는 전통적 이유가 있습니다. 다만 현대 해시 테이블은 2의 거듭제곱 크기와 비트 마스킹을 쓰고, 해시 함수 자체를 잘 설계해 충돌을 줄입니다. "소수여야 한다"를 절대 규칙으로 외우기보다 구현의 요구를 확인하세요.
- **비트 플래그의 한계.** 권한을 비트로 표현하면 빠르지만, 권한이 수백 개로 늘면 정수의 비트 폭과 스키마 관리가 어려워집니다. RBAC/ABAC처럼 권한 모델 자체를 분리하는 편이 나을 수 있습니다. 데이터베이스에서는 `BIGINT` 비트마스크보다 조인 테이블이 확장에 유리한 경우가 많습니다.
- **오버플로를 설계 단계에서 확인하세요.** 금액·좌표·해시를 다루는 코드는 중간 곱셈의 최댓값을 계산해 두세요. 64비트로 부족하면 128비트나 BigInteger를 쓰고, 성능이 중요하면 모듈러 곱셈을 나눠서 계산합니다.
- **랜덤은 용도별로.** 시뮬레이션·샘플링에는 `random`(시드 고정), 보안에는 `secrets`, 분산 시스템의 ID에는 UUID v7이나 Snowflake 같은 시간 기반 설계를 씁니다. 수학적으로 좋은 난수와 암호학적으로 안전한 난수는 다릅니다.

## 정리

- 2의 보수 덕분에 덧셈 회로로 음수를 표현한다. 비트 마스크로 권한·집합을 표현하고, `x & -x`, `x & (x-1)` 같은 관용구를 익힌다.
- 유클리드 호제법은 O(log min(a,b))에 gcd를 구하고, 확장 유클리드는 ax + by = gcd를 풀어 모듈러 역원을 준다.
- 모듈러 연산은 언어별 음수 나머지 규칙이 다르고, 나눗셈은 역원이 있을 때만 가능하다. 빠른 거듭제곱은 O(log b)이다.
- 소수는 작은 수에 시험 나눗셈, 범위에 체, 큰 수에 밀러-라빈을 쓴다. 64비트는 정해진 밑으로 결정적 판정이 가능하다.
- 비트마스크 DP는 n ≤ 20~25의 부분집합 문제를 2ⁿ·n 상태로 푼다. n이 커지면 다른 전략이 필요하다.

## 다음 강의 예고

수학 도구로 "정확히 풀 수 있는" 문제를 다뤘습니다. 다음 강의는 정반대 질문입니다. **빠른 알고리즘이 알려지지 않은 문제**를 어떻게 다룰까요? P vs NP, 환원, NP-완전성의 의미를 정리하고, 근사 알고리즘과 랜덤 알고리즘이 "정답 대신 무엇을 보장하는지" 배웁니다.

## 더 읽을거리

- [CLRS, Introduction to Algorithms, 4판 31장 "Number-Theoretic Algorithms"](https://mitpress.mit.edu/9780262046305/introduction-to-algorithms/)
- [CP-Algorithms: Euclidean algorithm for GCD](https://cp-algorithms.com/algebra/euclid-algorithm.html)
- [CP-Algorithms: Binary exponentiation](https://cp-algorithms.com/algebra/binary-exp.html)
- [CP-Algorithms: Sieve of Eratosthenes](https://cp-algorithms.com/algebra/sieve-of-eratosthenes.html)
- [Miller–Rabin primality test (Wikipedia)](https://en.wikipedia.org/wiki/Miller%E2%80%93Rabin_primality_test)
- [Python 문서: `int.bit_count()`](https://docs.python.org/3/library/stdtypes.html#int.bit_count)
