"""페이지 패치 벡터와 질의 토큰 벡터로 late interaction(MaxSim) 점수를 계산한다.

실제 모델은 수백 개 패치와 수십 개 질의 토큰을 쓰지만, 계산 원리는 같다.
"""

import numpy as np

# 4차원 합성 벡터. 실제로는 페이지 패치·질의 토큰 임베딩이다.
PAGES = {
    "page:1": np.array([[1.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0]]),
    "page:2": np.array([[1.0, 0.0, 0.0, 0.0], [0.0, 0.0, 1.0, 0.0]]),
    "page:3": np.array([[0.0, 0.0, 0.0, 1.0]]),
    "page:4": np.array([[0.7, 0.7, 0.0, 0.0], [0.0, 0.0, 0.7, 0.7]]),
}

QUERY = np.array([[1.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0]])


def maxsim(query_vecs, page_vecs):
    sims = query_vecs @ page_vecs.T
    return float(sims.max(axis=1).sum())


scores = {page: maxsim(QUERY, vecs) for page, vecs in PAGES.items()}
ranked = sorted(scores.items(), key=lambda pair: (-pair[1], pair[0]))

print("[1] 질의 토큰")
for i, vec in enumerate(QUERY, 1):
    print(f"  q{i}: {vec}")

print("\n[2] 페이지별 MaxSim")
for page, score in ranked:
    print(f"  {page}: {score:.3f}")

print("\n[3] 상위 페이지")
for page, score in ranked[:2]:
    print(f"  {page} (score={score:.3f})")

print("\n[4] 읽을 것")
print("  - 각 질의 토큰은 페이지 패치 중 가장 잘 맞는 것 하나만 골라 점수에 반영한다.")
print("  - page:1 은 두 질의 토큰을 모두 강하게 맞아 2.0 이다.")
print("  - page:4 는 부분적으로 맞아 중간 점수다.")
print("  - 페이지당 패치가 많을수록 저장·계산 비용이 늘어난다.")
print("  - 실제 시스템은 차원 축소·양자화·패치 수 제한을 함께 쓴다.")
