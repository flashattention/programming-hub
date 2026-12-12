"""캡스톤 2단계 정답: 한빛물류 데이터를 하나의 표준 모델로 통합합니다.

입력
- data/wms_shipments.csv  : WMS 일일 덤프(날짜·상태·운송장 표기가 제각각)
- data/legacy_notes.csv   : 엑셀에서 CSV 로 내보낸 배송 메모(빈 행·중복 포함)
- data/inquiries.jsonl    : 이메일 문의(운송장이 본문에 섞여 있음)

출력
- out/canonical.jsonl     : shipment / inquiry 레코드
- out/quality_report.json : 원본·정제·격리·연결 건수

실행: python solution.py
"""

from __future__ import annotations

import csv
import json
import re
from collections import Counter
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).resolve().parent
DATA = BASE / "data"
OUT = BASE / "out"

STATUS_MAP = {
    "배송중": "IN_TRANSIT",
    "IN_TRANSIT": "IN_TRANSIT",
    "집화": "PICKED_UP",
    "PICKED_UP": "PICKED_UP",
    "배송완료": "DELIVERED",
    "DELIVERED": "DELIVERED",
    "주소오류": "ADDRESS_ISSUE",
    "ADDRESS_ISSUE": "ADDRESS_ISSUE",
    "배송지연": "DELAYED",
    "DELAYED": "DELAYED",
    "반송": "RETURNED",
    "RETURNED": "RETURNED",
}

CARRIER_MAP = {
    "cj": "CJ대한통운",
    "대한통운": "CJ대한통운",
    "ky": "로젠",
    "로젠": "로젠",
    "롯데": "롯데글로벌로지스",
    "hanjin": "한진택배",
    "한진": "한진택배",
}

INTENT_RULES = [
    ("DAMAGED", ("파손", "깨졌", "찌그러", "부서졌")),
    ("ADDRESS_CHANGE", ("주소를 변경", "주소 변경", "주소지 변경")),
    ("ADDRESS_ISSUE", ("주소오류", "주소 오류", "주소가 잘못")),
    ("RETURN", ("반품", "환불", "회수")),
    ("DELIVERED_ISSUE", ("배송 완료", "받지 못", "없습니다")),
    ("DELAYED", ("지연", "예정일이 지났", "아직 안 와", "아직입니다")),
    ("ETA", ("언제 도착", "도착 예정", "언제쯤")),
]


def parse_date(value: str) -> str | None:
    """여러 날짜 표기를 YYYY-MM-DD 로 통일합니다."""
    value = (value or "").strip()
    if not value:
        return None
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%Y.%m.%d"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            continue
    return None


def parse_timestamp(value: str) -> str | None:
    """여러 날짜·시각 표기를 ISO 8601(초 단위)로 통일합니다."""
    value = (value or "").strip()
    if not value:
        return None
    try:
        return datetime.fromisoformat(value).replace(microsecond=0).isoformat()
    except ValueError:
        pass
    for fmt in ("%Y-%m-%d %H:%M", "%Y/%m/%d %H:%M", "%Y.%m.%d %H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(value, fmt).isoformat(timespec="seconds")
        except ValueError:
            continue
    return None


def only_digits(value: str) -> str:
    return re.sub(r"\D", "", value or "")


def classify_intent(text: str) -> str:
    lowered = (text or "").lower()
    for intent, words in INTENT_RULES:
        if any(w in lowered for w in words):
            return intent
    return "GENERAL"


def normalize_shipments(rows: list[dict]) -> tuple[list[dict], list[dict]]:
    """행을 표준 선적 레코드로 바꾸고, 고칠 수 없는 행은 사유와 함께 격리합니다."""
    good: list[dict] = []
    quarantined: list[dict] = []

    for row in rows:
        row = {k: (v or "").strip() for k, v in row.items()}
        shipment_id = row.get("shipment_id", "")
        tracking_no = only_digits(row.get("tracking_no", ""))
        if len(tracking_no) != 12:
            quarantined.append({"shipment_id": shipment_id, "reason": "missing_tracking", "raw": row})
            continue

        status = STATUS_MAP.get(row.get("status_code", "").strip().upper())
        if status is None:
            quarantined.append({"shipment_id": shipment_id, "reason": "unknown_status", "raw": row})
            continue

        carrier = CARRIER_MAP.get(row.get("carrier_code", "").strip().lower())
        if carrier is None:
            quarantined.append({"shipment_id": shipment_id, "reason": "unknown_carrier", "raw": row})
            continue

        shipped_at = parse_date(row.get("shipped_at", ""))
        promised_date = parse_date(row.get("promised_date", ""))
        delivered_at = parse_timestamp(row.get("delivered_at", ""))
        updated_at = parse_timestamp(row.get("updated_at", "")) or delivered_at or shipped_at
        if not shipped_at or not promised_date or not updated_at:
            quarantined.append({"shipment_id": shipment_id, "reason": "invalid_date", "raw": row})
            continue

        weight_raw = row.get("weight", "")
        weight_missing = weight_raw == ""
        weight_kg: float | None = None
        if not weight_missing:
            try:
                weight = float(weight_raw)
            except ValueError:
                quarantined.append({"shipment_id": shipment_id, "reason": "invalid_weight", "raw": row})
                continue
            if weight < 0:
                quarantined.append({"shipment_id": shipment_id, "reason": "invalid_weight", "raw": row})
                continue
            unit = row.get("weight_unit", "").strip().lower()
            if unit == "g":
                weight_kg = round(weight / 1000, 3)
            elif unit == "kg":
                weight_kg = round(weight, 3)
            else:
                quarantined.append({"shipment_id": shipment_id, "reason": "invalid_unit", "raw": row})
                continue

        good.append(
            {
                "record_type": "shipment",
                "shipment_id": shipment_id,
                "tracking_no": tracking_no,
                "carrier": carrier,
                "status": status,
                "shipped_at": shipped_at,
                "promised_date": promised_date,
                "delivered_at": delivered_at,
                "customer_id": row.get("customer_id", ""),
                "region": row.get("region", ""),
                "weight_kg": weight_kg,
                "weight_missing": weight_missing,
                "last_note": row.get("memo", ""),
                "updated_at": updated_at,
            }
        )
    return good, quarantined


def dedupe_shipments(rows: list[dict]) -> tuple[list[dict], int]:
    """운송장번호를 업무 키로 삼아 가장 최근 updated_at 행만 남깁니다."""
    latest: dict[str, dict] = {}
    for row in sorted(rows, key=lambda r: r["updated_at"]):
        latest[row["tracking_no"]] = row
    out = sorted(latest.values(), key=lambda r: r["shipment_id"])
    return out, len(rows) - len(out)


def normalize_notes(rows: list[dict]) -> tuple[dict[str, str], dict[str, int]]:
    """엑셀 메모의 빈 행·중복을 정리하고 운송장별 최신 메모를 만듭니다."""
    stats = {"raw": len(rows), "rejected": 0, "duplicates": 0}
    seen: set[tuple] = set()
    latest: dict[str, tuple[str, str]] = {}

    for row in rows:
        row = {k: (v or "").strip() for k, v in row.items()}
        tracking_no = only_digits(row.get("운송장번호", ""))
        note = row.get("고객 요청", "")
        if len(tracking_no) != 12 or not note:
            stats["rejected"] += 1
            continue
        recorded_at = parse_timestamp(row.get("기록일시", "")) or ""
        key = (tracking_no, note, row.get("담당", ""), recorded_at)
        if key in seen:
            stats["duplicates"] += 1
            continue
        seen.add(key)
        previous = latest.get(tracking_no)
        if previous is None or recorded_at >= previous[0]:
            latest[tracking_no] = (recorded_at, note)

    stats["valid"] = len(seen)
    return {tracking: note for tracking, (_, note) in latest.items()}, stats


def build_canonical() -> tuple[list[dict], dict]:
    with (DATA / "wms_shipments.csv").open(encoding="utf-8-sig", newline="") as f:
        raw_shipments = list(csv.DictReader(f))
    with (DATA / "legacy_notes.csv").open(encoding="utf-8-sig", newline="") as f:
        raw_notes = list(csv.DictReader(f))
    with (DATA / "inquiries.jsonl").open(encoding="utf-8") as f:
        inquiries = [json.loads(line) for line in f if line.strip()]

    good, quarantined = normalize_shipments(raw_shipments)
    shipments, duplicates = dedupe_shipments(good)
    notes, note_stats = normalize_notes(raw_notes)
    for shipment in shipments:
        if shipment["tracking_no"] in notes:
            shipment["last_note"] = notes[shipment["tracking_no"]]

    by_tracking = {s["tracking_no"]: s["shipment_id"] for s in shipments}
    linked = 0
    inquiry_records = []
    for inquiry in inquiries:
        text = f"{inquiry.get('subject', '')}\n{inquiry.get('body', '')}"
        match = re.search(r"(?<!\d)(\d{12})(?!\d)", text)
        tracking_no = match.group(1) if match else None
        shipment_id = by_tracking.get(tracking_no) if tracking_no else None
        link_status = "LINKED" if shipment_id else "UNRESOLVED"
        linked += link_status == "LINKED"
        intent = classify_intent(text)
        inquiry_records.append(
            {
                "record_type": "inquiry",
                "inquiry_id": inquiry["inquiry_id"],
                "received_at": parse_timestamp(inquiry["received_at"]),
                "channel": inquiry.get("channel", ""),
                "from_email": inquiry.get("from_email", ""),
                "subject": inquiry.get("subject", ""),
                "body": inquiry.get("body", ""),
                "tracking_no": tracking_no,
                "shipment_id": shipment_id,
                "link_status": link_status,
                "intent": intent,
                "needs_review": link_status == "UNRESOLVED" or intent in {"DAMAGED", "RETURN", "DELIVERED_ISSUE"},
            }
        )

    report = {
        "raw_shipment_rows": len(raw_shipments),
        "valid_shipment_rows": len(good),
        "unique_shipments": len(shipments),
        "duplicates_removed": duplicates,
        "quarantined_shipments": len(quarantined),
        "quarantine_reasons": dict(sorted(Counter(q["reason"] for q in quarantined).items())),
        "raw_note_rows": note_stats["raw"],
        "valid_note_rows": note_stats["valid"],
        "note_duplicates_removed": note_stats["duplicates"],
        "note_rows_rejected": note_stats["rejected"],
        "inquiries": len(inquiry_records),
        "linked_inquiries": linked,
        "unresolved_inquiries": len(inquiry_records) - linked,
        "intent_counts": dict(sorted(Counter(r["intent"] for r in inquiry_records).items())),
    }
    records = shipments + inquiry_records
    return records, report


def write_outputs(records: list[dict], report: dict) -> None:
    OUT.mkdir(exist_ok=True)
    with (OUT / "canonical.jsonl").open("w", encoding="utf-8") as f:
        for record in records:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
    (OUT / "quality_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    records, report = build_canonical()
    write_outputs(records, report)

    shipments = {r["shipment_id"]: r for r in records if r["record_type"] == "shipment"}
    inquiries = {r["inquiry_id"]: r for r in records if r["record_type"] == "inquiry"}

    # ---- 자가 채점
    assert report["raw_shipment_rows"] == 15, "원본 선적 행 수를 세어야 합니다"
    assert report["unique_shipments"] == 10, f"중복 제거 후 선적은 10건이어야 합니다 (현재 {report['unique_shipments']})"
    assert report["duplicates_removed"] == 2, "운송장 중복 1건과 완전 중복 1건을 제거해야 합니다"
    assert report["quarantined_shipments"] == 3, "격리된 선적은 3건이어야 합니다"
    assert report["quarantine_reasons"] == {"invalid_weight": 1, "missing_tracking": 1, "unknown_status": 1}, (
        "격리 사유를 정확히 분류해야 합니다"
    )
    assert report["linked_inquiries"] == 7, f"연결된 문의는 7건이어야 합니다 (현재 {report['linked_inquiries']})"
    assert report["unresolved_inquiries"] == 3, "연결되지 않은 문의는 3건이어야 합니다"
    assert report["note_duplicates_removed"] == 1 and report["note_rows_rejected"] == 1, (
        "메모의 중복 1건과 빈 운송장 1건을 처리해야 합니다"
    )

    hb1001 = shipments["HB-1001"]
    assert hb1001["status"] == "DELIVERED", "HB-1001 은 최신 행의 배송완료 상태를 유지해야 합니다"
    assert hb1001["delivered_at"] == "2026-05-03T16:20:00", "HB-1001 의 배송 시각을 ISO 8601 로 바꿉니다"
    assert hb1001["weight_kg"] == 1.2, "1200g 은 1.2kg 입니다"
    assert hb1001["last_note"] == "경비실에 맡겨 주세요", "레거시 메모가 WMS 메모보다 우선합니다"

    hb1002 = shipments["HB-1002"]
    assert hb1002["carrier"] == "CJ대한통운", "대한통운 표기를 CJ대한통운 으로 통일합니다"
    assert hb1002["last_note"] == "부재 시 문자 주세요", "최신 메모를 붙여야 합니다"
    assert shipments["HB-1003"]["status"] == "PICKED_UP", "집화 상태를 PICKED_UP 으로 매핑합니다"
    assert shipments["HB-1003"]["weight_kg"] == 0.8, "800g 은 0.8kg 입니다"
    assert shipments["HB-1006"]["weight_missing"] is True and shipments["HB-1006"]["weight_kg"] is None, (
        "무게 결측은 0 이 아니라 None 과 플래그로 남깁니다"
    )
    assert shipments["HB-1009"]["weight_kg"] == 15.0, "kg 단위는 그대로 둡니다"
    assert shipments["HB-1010"]["status"] == "RETURNED", "반송 상태를 RETURNED 로 매핑합니다"

    assert inquiries["I-001"]["shipment_id"] == "HB-1001", "본문의 운송장으로 문의를 선적에 연결해야 합니다"
    assert inquiries["I-001"]["intent"] == "DELIVERED_ISSUE", "배송 완료 후 미수령 문의로 분류합니다"
    assert inquiries["I-006"]["link_status"] == "UNRESOLVED", "격리된 운송장은 문의와 연결하지 않습니다"
    assert inquiries["I-009"]["intent"] == "RETURN" and inquiries["I-009"]["needs_review"] is True, (
        "환불 문의는 RETURN 으로 분류하고 사람 검토 대상으로 표시합니다"
    )

    assert (OUT / "canonical.jsonl").exists(), "out/canonical.jsonl 을 만들어야 합니다"
    print("✅ 모든 테스트 통과!")
