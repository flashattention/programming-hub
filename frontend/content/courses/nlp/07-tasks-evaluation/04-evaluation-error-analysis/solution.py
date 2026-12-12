"""실습: 평가의 불확실성과 오류 유형화

1. bootstrap_ci(correct, n_boot=2000, seed=0) -> tuple[float, float]
2. paired_bootstrap_diff(correct_a, correct_b, n_boot=2000, seed=0) -> tuple[float, float]
3. error_summary(errors) -> dict[str, int]
"""

from collections import Counter

import numpy as np


def bootstrap_ci(correct, n_boot=2000, seed=0):
    arr = np.asarray(correct, dtype=float)
    if arr.size == 0:
        return (0.0, 0.0)
    rng = np.random.default_rng(seed)
    means = np.array([
        rng.choice(arr, size=arr.size, replace=True).mean() for _ in range(n_boot)
    ])
    lo, hi = np.percentile(means, [2.5, 97.5])
    return (float(lo), float(hi))


def paired_bootstrap_diff(correct_a, correct_b, n_boot=2000, seed=0):
    a = np.asarray(correct_a, dtype=float)
    b = np.asarray(correct_b, dtype=float)
    if a.size != b.size:
        raise ValueError("두 리스트의 길이가 같아야 합니다")
    if a.size == 0:
        return (0.0, 0.0)
    rng = np.random.default_rng(seed)
    diffs = np.array([
        b[idx].mean() - a[idx].mean()
        for idx in (rng.integers(0, a.size, size=a.size) for _ in range(n_boot))
    ])
    lo, hi = np.percentile(diffs, [2.5, 97.5])
    return (float(lo), float(hi))


def error_summary(errors):
    counts = Counter(e["type"] for e in errors)
    return dict(sorted(counts.items(), key=lambda item: (-item[1], item[0])))


if __name__ == "__main__":
    print(bootstrap_ci([1, 1, 1, 0, 1, 1, 0, 1]))
    print(error_summary([{"type": "의도 혼동"}, {"type": "정보 부족"}, {"type": "의도 혼동"}]))

# ------------------------------------------------------------------ 자가 채점
_lo, _hi = bootstrap_ci([1] * 50 + [0] * 50, n_boot=500)
assert _lo <= 0.5 <= _hi, "bootstrap_ci: 구간이 표본 평균을 포함해야 합니다"
assert 0.0 <= _lo < _hi <= 1.0, "bootstrap_ci: 구간은 0~1 이고 lo < hi"
assert bootstrap_ci([1] * 30, n_boot=200) == (1.0, 1.0), "bootstrap_ci: 모두 맞으면 (1.0, 1.0)"
assert bootstrap_ci([1, 0, 1, 0, 1, 0], n_boot=300, seed=3) == bootstrap_ci([1, 0, 1, 0, 1, 0], n_boot=300, seed=3), "bootstrap_ci: 같은 seed 면 같은 결과"

_a = np.array([1] * 50 + [0] * 50)
_b = _a.copy()
_b[50:70] = 1
_dlo, _dhi = paired_bootstrap_diff(_a, _b, n_boot=500, seed=0)
assert abs((_b.mean() - _a.mean()) - 0.2) < 1e-9, "paired_bootstrap_diff: B-A 평균 차이는 0.2"
assert _dlo > 0 and _dhi > _dlo, f"paired_bootstrap_diff: 개선이 뚜렷하면 구간이 0보다 커야 합니다 (현재 {_dlo:.3f}, {_dhi:.3f})"
assert paired_bootstrap_diff(_a, _a, n_boot=200) == (0.0, 0.0), "paired_bootstrap_diff: 같은 모델이면 차이 구간은 (0, 0)"

_summary = error_summary([
    {"type": "의도 혼동"}, {"type": "정보 부족"}, {"type": "의도 혼동"},
    {"type": "유사 범주"}, {"type": "의도 혼동"}, {"type": "정보 부족"},
])
assert list(_summary.items()) == [("의도 혼동", 3), ("정보 부족", 2), ("유사 범주", 1)], "error_summary: 많은 순, 동률은 이름순"
assert error_summary([]) == {}, "error_summary: 오류가 없으면 빈 dict"

print("✅ 모든 테스트 통과!")
