"""예제 2: 인시던트 타임라인에서 탐지·인지·완화·복구 시간을 계산합니다.

- TTD(탐지까지), TTA(인지까지), TTM(완화까지), TTR(복구까지)
- 고객 업데이트 간격이 목표(30분)를 넘었는지 확인합니다.

실행: python examples/02_incident_timeline.py
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

INCIDENT = Path("data/incident.json")
TARGET_UPDATE_MIN = 30


def parse_ts(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def minutes_between(start: str, end: str) -> float:
    return (parse_ts(end) - parse_ts(start)).total_seconds() / 60


data = json.loads(INCIDENT.read_text(encoding="utf-8"))

print(f"{data['id']} [{data['severity']}] {data['title']}")
print(f"고객: {data['customer']} / 서비스: {data['service']}")

print("\n=== 시간 지표 ===")
rows = [
    ("TTD 탐지", data["started_at"], data["detected_at"]),
    ("TTA 인지", data["detected_at"], data["acknowledged_at"]),
    ("TTM 완화", data["started_at"], data["mitigated_at"]),
    ("TTR 복구", data["started_at"], data["resolved_at"]),
]
for label, start, end in rows:
    print(f"- {label:10} {minutes_between(start, end):6.1f}분")

print("\n=== 이벤트 타임라인 ===")
for event in data["events"]:
    elapsed = minutes_between(data["started_at"], event["at"])
    print(f"[{elapsed:5.1f}분] {event['type']:20} {event['actor']:12} {event['note']}")

updates = [e for e in data["events"] if e["type"] == "customer_update"]
print("\n=== 고객 커뮤니케이션 ===")
print(f"- 업데이트 {len(updates)}회, 목표 간격 {TARGET_UPDATE_MIN}분")
previous = data["started_at"]
max_gap = 0.0
for update in updates:
    gap = minutes_between(previous, update["at"])
    max_gap = max(max_gap, gap)
    print(f"  - {update['at']} (이전 대비 {gap:.1f}분)")
    previous = update["at"]
gap_to_resolve = minutes_between(previous, data["resolved_at"])
max_gap = max(max_gap, gap_to_resolve)
print(f"- 복구까지 마지막 간격 {gap_to_resolve:.1f}분")
print(f"- 최대 간격 {max_gap:.1f}분 → {'목표 초과' if max_gap > TARGET_UPDATE_MIN else '목표 준수'}")

print("\n=== 영향 ===")
impact = data["impact"]
print(f"- 실패 요청 {impact['requests_failed']:,}건, 영향 고객 {impact['customers_affected']}곳, 지연 주문 {impact['orders_delayed']:,}건")
print("\n탐지가 늦으면 완화도 늦어집니다. TTD 를 줄이는 것이 관측 가능성의 첫 목표입니다.")
