"""부트스트랩으로 두 시스템의 recall 차이에 대한 신뢰구간을 구한다.

같은 질문에 대한 paired 차이를 재표집하므로 질문 난이도 차이가 섞이지 않는다.
"""

import numpy as np

# 질문별 recall@5: A와 B가 같은 질문에 대해 얻은 값
A = np.array([1, 1, 0, 1, 0, 1, 1, 0, 1, 1, 0, 1, 1, 1, 0, 1, 0, 1, 1, 0], dtype=float)
B = np.array([1, 0, 0, 1, 1, 1, 0, 0, 1, 0, 0, 1, 1, 1, 1, 1, 0, 0, 1, 0], dtype=float)


def bootstrap_mean_ci(values, n_boot=5000, seed=0):
    rng = np.random.default_rng(seed)
    n = len(values)
    means = np.array([values[rng.integers(0, n, n)].mean() for _ in range(n_boot)])
    return values.mean(), np.percentile(means, [2.5, 97.5])


def bootstrap_diff_ci(a, b, n_boot=5000, seed=0):
    rng = np.random.default_rng(seed)
    n = len(a)
    diffs = np.array([(a[idx] - b[idx]).mean() for idx in (rng.integers(0, n, n) for _ in range(n_boot))])
    return diffs.mean(), np.percentile(diffs, [2.5, 97.5])


mean_a, ci_a = bootstrap_mean_ci(A)
mean_b, ci_b = bootstrap_mean_ci(B)
print("[1] 각 시스템의 recall@5 평균과 95% 신뢰구간")
print(f"  A: {mean_a:.3f}  CI [{ci_a[0]:.3f}, {ci_a[1]:.3f}]")
print(f"  B: {mean_b:.3f}  CI [{ci_b[0]:.3f}, {ci_b[1]:.3f}]")

diff, ci_diff = bootstrap_diff_ci(A, B)
print("\n[2] paired 차이 A - B")
print(f"  평균 차이 {diff:+.3f}  CI [{ci_diff[0]:+.3f}, {ci_diff[1]:+.3f}]")
if ci_diff[0] > 0 or ci_diff[1] < 0:
    print("  → 신뢰구간이 0을 포함하지 않는다. 차이가 우연이라고 보기 어렵다.")
else:
    print("  → 신뢰구간이 0을 포함한다. 아직 차이를 확신할 수 없다.")

print("\n[3] 질문별 불일치")
a_only = int(((A == 1) & (B == 0)).sum())
b_only = int(((A == 0) & (B == 1)).sum())
both = int(((A == 1) & (B == 1)).sum())
neither = int(((A == 0) & (B == 0)).sum())
print(f"  A만 맞음 {a_only}, B만 맞음 {b_only}, 둘 다 맞음 {both}, 둘 다 틀림 {neither}")

print("\n[4] 읽을 것")
print("  - 평균 차이만 보고하면 표본 크기가 작을 때 과신하게 된다.")
print("  - 같은 질문의 차이를 재표집하는 paired 부트스트랩이 독립 비교보다 정확하다.")
print("  - 신뢰구간이 0을 포함하면 더 많은 질문이나 더 큰 개선이 필요하다.")
print("  - 여기 숫자는 설명용이다. 실제 평가에서는 골든셋 전체로 계산한다.")
