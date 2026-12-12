"""예제 1: 구조화 로그에서 RED 지표를 뽑습니다.

- JSON Lines 로그를 읽어 라우트별 요청 수, 5xx 오류율, p50/p95 지연을 계산합니다.
- 주문 ID 가 붙은 경로를 라우트 템플릿으로 정규화해 카디널리티를 줄입니다.
- 분당 5xx 추이와 상위 오류 메시지를 확인합니다.

실행: python examples/01_log_red_metrics.py
"""

from __future__ import annotations

import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

LOG_PATH = Path("data/api_logs.jsonl")


def load_logs(path: Path) -> list[dict]:
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def normalize_route(route: str) -> str:
    """/api/orders/HB-1001 -> /api/orders/{id} 로 바꿔 지표 카디널리티를 줄입니다."""
    return re.sub(r"/api/orders/[A-Za-z0-9-]+$", "/api/orders/{id}", route)


def percentile(values: list[int], p: int) -> int:
    """nearest-rank 방식 백분위수. 값이 없으면 0."""
    if not values:
        return 0
    ordered = sorted(values)
    rank = max(1, math.ceil(p / 100 * len(ordered)))
    return ordered[rank - 1]


rows = load_logs(LOG_PATH)
print(f"전체 로그 {len(rows)}건, 서비스 {sorted({r['service'] for r in rows})}")

by_route: dict[str, list[dict]] = defaultdict(list)
for row in rows:
    by_route[normalize_route(row["route"])].append(row)

print("\n=== 라우트별 RED 지표 ===")
print(f"{'route':24} {'요청':>4} {'5xx':>4} {'오류율':>7} {'p50':>5} {'p95':>5}")
for route in sorted(by_route):
    items = by_route[route]
    durations = [r["duration_ms"] for r in items]
    errors = sum(1 for r in items if r["status"] >= 500)
    rate = errors / len(items)
    print(f"{route:24} {len(items):4d} {errors:4d} {rate:7.1%} {percentile(durations, 50):5d} {percentile(durations, 95):5d}")

print("\n=== 분당 5xx 추이 ===")
per_minute: Counter[str] = Counter()
for row in rows:
    if row["status"] >= 500:
        per_minute[row["ts"][:16]] += 1
for minute in sorted(per_minute):
    print(f"- {minute}Z: {'█' * per_minute[minute]} {per_minute[minute]}건")

print("\n=== 상위 오류 메시지 ===")
errors = Counter(r.get("error", "(메시지 없음)") for r in rows if r["status"] >= 500)
for message, count in errors.most_common(5):
    print(f"- {count}건: {message}")

print("\n=== 해석 ===")
print("- 404 는 5xx 가 아니므로 서버 오류율에 넣지 않습니다.")
print("- 평균 대신 p50/p95 를 봅니다. 소수의 느린 요청이 사용자 경험을 망칩니다.")
print("- 경로에 ID 가 그대로 들어가면 시계열이 폭발합니다. 라우트 템플릿으로 정규화합니다.")
