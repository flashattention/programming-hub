"""예제 3: 날짜 범위 백필을 멱등하게 실행하기"""

from datetime import date, timedelta

done: set[str] = set()


def run_partition(day: str) -> None:
    print("run", day)


def backfill(start: date, end: date) -> None:
    day = start
    while day <= end:
        key = day.isoformat()
        if key in done:
            print("skip", key)
        else:
            run_partition(key)
            done.add(key)
        day += timedelta(days=1)


backfill(date(2026, 4, 1), date(2026, 4, 3))
print("--- rerun ---")
backfill(date(2026, 4, 1), date(2026, 4, 3))
