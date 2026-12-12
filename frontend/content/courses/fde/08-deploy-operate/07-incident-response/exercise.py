"""과제: 인시던트 지표와 고객 커뮤니케이션 간격을 계산하세요.

온콜 회고에서 "탐지가 몇 분 걸렸나, 고객에게 얼마나 자주 알렸나"를 숫자로 말할 수 있어야 합니다.

1) parse_ts(value)
   - "2026-12-11T09:03:00Z" 같은 ISO 8601 문자열을 timezone-aware datetime 으로 바꿉니다.
   - `Z` 는 `+00:00` 으로 바꿔 `datetime.fromisoformat` 에 넘깁니다.

2) incident_metrics(incident)
   - 다음 키를 가진 dict 를 돌려줍니다. 단위는 분(float).
     - time_to_detect_min: detected_at - started_at
     - time_to_ack_min: acknowledged_at - detected_at
     - time_to_mitigate_min: mitigated_at - started_at
     - time_to_resolve_min: resolved_at - started_at
   - 끝 시각이 없으면(None) 해당 값은 None 입니다.
   - 시작 시각은 항상 있다고 가정합니다.

3) comms_report(incident, target_minutes=30)
   - events 중 type 이 "customer_update" 인 것만 시간순으로 봅니다.
   - 첫 업데이트까지의 간격, 업데이트 사이 간격, (복구됐다면) 마지막 업데이트부터
     resolved_at 까지의 간격 중 최대값을 max_gap_min 으로 돌려줍니다.
   - overdue 는 max_gap_min > target_minutes 입니다.
   - 업데이트가 하나도 없으면 max_gap_min 은 None, overdue 는 True 입니다.
   - 반환 예: {"updates": 3, "max_gap_min": 18.0, "overdue": False}

실행: python exercise.py
정답: solution.py
"""

from __future__ import annotations

from datetime import datetime


def parse_ts(value: str) -> datetime:
    # TODO
    raise NotImplementedError("parse_ts 를 구현하세요")


def incident_metrics(incident: dict) -> dict:
    # TODO: 없는 시각은 None 으로 처리하세요.
    raise NotImplementedError("incident_metrics 를 구현하세요")


def comms_report(incident: dict, target_minutes: int = 30) -> dict:
    # TODO: 업데이트 간격의 최대값을 구하세요.
    raise NotImplementedError("comms_report 를 구현하세요")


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
