"""과제 정답: 인시던트 지표와 고객 커뮤니케이션 간격.

실행: python solution.py
"""

from __future__ import annotations

from datetime import datetime


def parse_ts(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _minutes(start: str, end: str | None) -> float | None:
    if end is None:
        return None
    return (parse_ts(end) - parse_ts(start)).total_seconds() / 60


def incident_metrics(incident: dict) -> dict:
    started = incident["started_at"]
    detected = incident.get("detected_at")
    acknowledged = incident.get("acknowledged_at")
    return {
        "time_to_detect_min": _minutes(started, detected),
        "time_to_ack_min": None if detected is None or acknowledged is None else _minutes(detected, acknowledged),
        "time_to_mitigate_min": _minutes(started, incident.get("mitigated_at")),
        "time_to_resolve_min": _minutes(started, incident.get("resolved_at")),
    }


def comms_report(incident: dict, target_minutes: int = 30) -> dict:
    updates = sorted(
        (e["at"] for e in incident.get("events", []) if e.get("type") == "customer_update")
    )
    if not updates:
        return {"updates": 0, "max_gap_min": None, "overdue": True}

    started = incident["started_at"]
    gaps = [_minutes(started, updates[0]) or 0.0]
    for previous, current in zip(updates, updates[1:]):
        gaps.append(_minutes(previous, current) or 0.0)
    if incident.get("resolved_at"):
        gaps.append(_minutes(updates[-1], incident["resolved_at"]) or 0.0)

    max_gap = max(gaps)
    return {"updates": len(updates), "max_gap_min": max_gap, "overdue": max_gap > target_minutes}


if __name__ == "__main__":
    try:
        base = {
            "started_at": "2026-12-11T09:03:00Z",
            "detected_at": "2026-12-11T09:05:30Z",
            "acknowledged_at": "2026-12-11T09:07:00Z",
            "mitigated_at": "2026-12-11T09:24:00Z",
            "resolved_at": "2026-12-11T09:41:00Z",
            "events": [
                {"at": "2026-12-11T09:09:00Z", "type": "customer_update"},
                {"at": "2026-12-11T09:12:00Z", "type": "investigation"},
                {"at": "2026-12-11T09:22:00Z", "type": "customer_update"},
                {"at": "2026-12-11T09:40:00Z", "type": "customer_update"},
            ],
        }

        assert parse_ts("2026-12-11T09:03:00Z").utcoffset().total_seconds() == 0, \
            "Z 는 UTC(+00:00) 로 해석해야 합니다"

        metrics = incident_metrics(base)
        assert abs(metrics["time_to_detect_min"] - 2.5) < 1e-9, "탐지까지 2.5분입니다"
        assert abs(metrics["time_to_ack_min"] - 1.5) < 1e-9, "탐지 후 인지까지 1.5분입니다"
        assert abs(metrics["time_to_mitigate_min"] - 21.0) < 1e-9, "시작부터 완화까지 21분입니다"
        assert abs(metrics["time_to_resolve_min"] - 38.0) < 1e-9, "시작부터 복구까지 38분입니다"

        partial = dict(base, mitigated_at=None)
        pm = incident_metrics(partial)
        assert pm["time_to_mitigate_min"] is None, "완화 시각이 없으면 None 이어야 합니다"
        assert abs(pm["time_to_resolve_min"] - 38.0) < 1e-9, "복구 시각은 여전히 계산됩니다"

        report = comms_report(base)
        assert report["updates"] == 3, "customer_update 이벤트는 3건입니다"
        assert abs(report["max_gap_min"] - 18.0) < 1e-9, "최대 간격은 18분입니다(09:22→09:40)"
        assert report["overdue"] is False, "18분은 목표 30분을 넘지 않습니다"

        strict = comms_report(base, target_minutes=10)
        assert strict["overdue"] is True, "목표가 10분이면 18분은 초과입니다"

        silent = dict(base, events=[])
        sr = comms_report(silent)
        assert sr["updates"] == 0 and sr["max_gap_min"] is None, "업데이트가 없으면 간격은 None 입니다"
        assert sr["overdue"] is True, "업데이트가 없다는 것 자체가 목표 위반입니다"

        late = {
            "started_at": "2026-12-11T09:00:00Z",
            "resolved_at": "2026-12-11T10:00:00Z",
            "events": [
                {"at": "2026-12-11T09:10:00Z", "type": "customer_update"},
                {"at": "2026-12-11T09:55:00Z", "type": "customer_update"},
            ],
        }
        lr = comms_report(late)
        assert abs(lr["max_gap_min"] - 45.0) < 1e-9, "업데이트 사이 간격 45분이 최대입니다"
        assert lr["overdue"] is True, "45분은 목표를 초과합니다"

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
