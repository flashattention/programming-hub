"""벤치마크 하네스 — 워밍업, 반복, 백분위 지연.

작은 브루트포스 인덱스에서 콜드 스타트와 워밍업 후 지연을 비교하고
p50·p95·p99를 계산한다. 시간은 하드웨어에 따라 달라진다.
"""

import time

import numpy as np

rng = np.random.default_rng(10)
n, d, nq = 10_000, 64, 100
X = rng.normal(size=(n, d)).astype(np.float32)
X /= np.linalg.norm(X, axis=1, keepdims=True)
queries = rng.normal(size=(nq, d)).astype(np.float32)
queries /= np.linalg.norm(queries, axis=1, keepdims=True)


def search(q, k=10):
    scores = X @ q
    return np.argpartition(-scores, k)[:k]


cold = []
t0 = time.perf_counter()
search(queries[0])
cold.append((time.perf_counter() - t0) * 1000)

for q in queries[:20]:
    search(q)

times = []
for _ in range(3):
    for q in queries:
        t0 = time.perf_counter()
        search(q)
        times.append((time.perf_counter() - t0) * 1000)
times = np.array(times)

print("[1] 지연")
print(f"    콜드 첫 질의: {cold[0]:.2f}ms")
print(f"    워밍업 후 p50: {np.percentile(times, 50):.2f}ms")
print(f"    p95          : {np.percentile(times, 95):.2f}ms")
print(f"    p99          : {np.percentile(times, 99):.2f}ms")
print(f"    평균         : {times.mean():.2f}ms")
print(f"    단일 스레드 QPS: {1000 / times.mean():.0f}")

print("\n[2] 동시성에 따른 차이 (개념 설명)")
print("    이 예제는 단일 스레드만 측정한다. 실제 서비스에서는 동시 요청이 큐를 만들고")
print("    p95가 단일 스레드보다 크게 높아질 수 있다. 동시성 1·10·50에서 따로 재야 한다.")

print("\n[3] 콜드 스타트를 줄이는 법")
print("    - 서버 시작 시 대표 질의로 워밍업")
print("    - 인덱스·모델·페이지 캐시 예열")
print("    - 첫 요청 전에 헬스체크에서 검색 경로 호출")
print("    - 오토스케일링 시 새 인스턴스도 워밍업")

print("""
[4] 읽을 것
 - 평균보다 p95·p99가 사용자 경험을 더 잘 보여 준다.
 - 워밍업 질의는 측정에서 제외한다. 콜드 스타트는 별도 지표로 보고한다.
 - 타이밍은 CI assert로 쓰지 않는다. 품질 지표는 assert, 지연은 리포트로 관리한다.
 - 질의 수가 적으면 p99는 불안정하다. p99를 보고하려면 수천 번 측정한다.""")
