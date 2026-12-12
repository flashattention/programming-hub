"""예제 3: 시계열 변환·리샘플링·롤링·차분을 확인합니다."""

from __future__ import annotations

import pandas as pd

orders = pd.DataFrame(
    {
        "ordered_at": pd.to_datetime(
            ["2026-12-01", "2026-12-01", "2026-12-03", "2026-12-04", "2026-12-08"]
        ),
        "qty": [2, 1, 5, 3, 4],
        "region": ["서울", "부산", "서울", "대구", "서울"],
    }
)

daily = orders.set_index("ordered_at")["qty"].resample("D").sum()
print("일별 합계:")
print(daily)

print("\n주별 합계:")
print(daily.resample("W").sum())

print("\n2일 이동 평균:")
print(daily.rolling(2).mean())

print("\n전일 대비:")
print(daily.diff())

print("\n요일:")
print(orders["ordered_at"].dt.day_name())

print("\n월·일 추출:")
print(orders.assign(month=orders["ordered_at"].dt.month, day=orders["ordered_at"].dt.day)[["ordered_at", "month", "day"]])

print("\n없는 날짜는 리샘플링에서 0으로 채워집니다.")
