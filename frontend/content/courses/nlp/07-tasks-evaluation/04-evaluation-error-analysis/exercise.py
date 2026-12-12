"""실습: 평가의 불확실성과 오류 유형화 (TODO를 채우세요)

1. bootstrap_ci(correct, n_boot=2000, seed=0) -> tuple[float, float]
   - 0/1 정답 리스트를 복원추출해 평균의 2.5%, 97.5% 백분위수를 반환
2. paired_bootstrap_diff(correct_a, correct_b, n_boot=2000, seed=0) -> tuple[float, float]
   - 같은 인덱스로 두 모델을 함께 복원추출해 (B-A) 평균 차이의 95% 구간을 반환
   - 두 리스트 길이는 같아야 합니다.
3. error_summary(errors) -> dict[str, int]
   - 각 항목은 {"type": "..."} 형태. 유형별 개수를 많은 순으로, 동률이면 이름순으로 정렬한 dict
"""

import numpy as np


def bootstrap_ci(correct, n_boot=2000, seed=0):
    # TODO: 복원추출로 평균 분포를 만들고 95% 구간을 반환하세요.
    return (0.0, 0.0)


def paired_bootstrap_diff(correct_a, correct_b, n_boot=2000, seed=0):
    a = np.asarray(correct_a, dtype=float)
    b = np.asarray(correct_b, dtype=float)
    # TODO: 같은 인덱스로 a, b를 함께 추출해 차이의 95% 구간을 반환하세요.
    return (0.0, 0.0)


def error_summary(errors):
    # TODO: 유형별 개수를 정렬해 반환하세요.
    return {}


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
_b[50:70] = 1  # B가 A의 오답 20개를 고침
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
