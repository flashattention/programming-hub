"""부트스트랩 신뢰구간과 쌍체 비교.

정확도 0.80과 0.83의 차이가 우연인지 확인합니다.
같은 평가 샘플에서 두 모델을 비교하는 paired bootstrap을 사용합니다.
"""

import numpy as np

rng = np.random.default_rng(7)
n = 200

# 모델 A: 정확도 약 0.80, 모델 B: 약 0.83 (같은 샘플에서 상관된 예측)
a_correct = (rng.random(n) < 0.80).astype(int)
b_correct = a_correct.copy()
# B는 A가 틀린 샘플 일부를 고친 모델 (같은 샘플에서 상관된 예측)
fix = (b_correct == 0) & (rng.random(n) < 0.18)
b_correct[fix] = 1


def bootstrap_ci(correct, n_boot=5000, seed=0):
    rng = np.random.default_rng(seed)
    values = []
    for _ in range(n_boot):
        sample = rng.choice(correct, size=len(correct), replace=True)
        values.append(sample.mean())
    return np.percentile(values, [2.5, 97.5])


def paired_diff(a, b, n_boot=5000, seed=0):
    rng = np.random.default_rng(seed)
    values = []
    for _ in range(n_boot):
        idx = rng.integers(0, len(a), size=len(a))
        values.append(b[idx].mean() - a[idx].mean())
    return np.array(values)


print(f"A 정확도: {a_correct.mean():.3f}")
print(f"B 정확도: {b_correct.mean():.3f}")
print(f"A 95% CI: {np.round(bootstrap_ci(a_correct), 3)}")
print(f"B 95% CI: {np.round(bootstrap_ci(b_correct), 3)}")

diffs = paired_diff(a_correct, b_correct)
lo, hi = np.percentile(diffs, [2.5, 97.5])
print(f"B-A 차이: {b_correct.mean() - a_correct.mean():+.3f}")
print(f"차이 95% CI: [{lo:+.3f}, {hi:+.3f}]")
print("0을 포함하는가:", lo <= 0 <= hi)

print()
print("해석:")
print("- 각 모델의 신뢰구간이 겹쳐도 쌍체 차이의 구간은 0을 포함하지 않을 수 있습니다.")
print("- 같은 평가 샘플을 쓰면 두 모델의 차이에서 공통 변동이 상쇄됩니다.")
print("- 구간이 0을 포함하면 '차이가 있다'고 단정하지 않습니다.")
print("- 평가셋을 늘리면 구간이 좁아지지만, 분포가 바뀌면 소용없습니다.")
