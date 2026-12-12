"""예제 2: 코드값·날짜·단위를 표준화하고 중복과 불량 행을 분리합니다.

이 예제는 선적과 레거시 메모만 다룹니다. 문의 연결은 예제 3에서 합니다.

실행: python examples/02_normalize.py
"""

from __future__ import annotations

import csv
from collections import Counter
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data"

STATUS_MAP = {
    "배송중": "IN_TRANSIT",
    "집화": "PICKED_UP",
    "배송완료": "DELIVERED",
    "주소오류": "ADDRESS_ISSUE",
    "배송지연": "DELAYED",
    "반송": "RETURNED",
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


def parse_timestamp(value: str) -> str | None:
    value = value.strip()
    if not value:
        return None
    try:
        return datetime.fromisoformat(value).isoformat(timespec="seconds")
    except ValueError:
        pass
    for fmt in ("%Y-%m-%d %H:%M", "%Y/%m/%d %H:%M", "%Y.%m.%d %H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(value, fmt).isoformat(timespec="seconds")
        except ValueError:
            continue
    return None


def normalize(rows: list[dict]) -> tuple[list[dict], list[dict]]:
    good, bad = [], []
    for raw in rows:
        row = {k: (v or "").strip() for k, v in raw.items()}
        tracking = "".join(ch for ch in row["tracking_no"] if ch.isdigit())
        if len(tracking) != 12:
            bad.append({"shipment_id": row["shipment_id"], "reason": "missing_tracking"})
            continue
        status = STATUS_MAP.get(row["status_code"].upper())
        carrier = CARRIER_MAP.get(row["carrier_code"].lower())
        if status is None:
            bad.append({"shipment_id": row["shipment_id"], "reason": "unknown_status"})
            continue
        if carrier is None:
            bad.append({"shipment_id": row["shipment_id"], "reason": "unknown_carrier"})
            continue

        weight = None
        missing = row["weight"] == ""
        if not missing:
            value = float(row["weight"])
            if value < 0:
                bad.append({"shipment_id": row["shipment_id"], "reason": "invalid_weight"})
                continue
            weight = round(value / 1000, 3) if row["weight_unit"].lower() == "g" else round(value, 3)

        good.append(
            {
                "shipment_id": row["shipment_id"],
                "tracking_no": tracking,
                "carrier": carrier,
                "status": status,
                "weight_kg": weight,
                "weight_missing": missing,
                "updated_at": parse_timestamp(row["updated_at"]) or "",
            }
        )
    return good, bad


def main() -> None:
    with (DATA / "wms_shipments.csv").open(encoding="utf-8-sig", newline="") as f:
        raw = list(csv.DictReader(f))
    good, bad = normalize(raw)

    latest = {}
    for row in sorted(good, key=lambda r: r["updated_at"]):
        latest[row["tracking_no"]] = row

    print(f"원본 {len(raw)}행 → 유효 {len(good)}행 → 중복 제거 후 {len(latest)}건")
    print(f"격리 {len(bad)}건: {dict(Counter(item['reason'] for item in bad))}")
    print("\n표준화 결과 (일부)")
    print(f"{'ID':8} {'운송장':14} {'택배사':12} {'상태':14} {'무게(kg)':>8}")
    for row in sorted(latest.values(), key=lambda r: r["shipment_id"])[:8]:
        weight = "-" if row["weight_kg"] is None else f"{row['weight_kg']:.1f}"
        print(f"{row['shipment_id']:8} {row['tracking_no']:14} {row['carrier']:12} {row['status']:14} {weight:>8}")

    notes = {}
    with (DATA / "legacy_notes.csv").open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            tracking = "".join(ch for ch in row["운송장번호"] if ch.isdigit())
            if len(tracking) == 12 and row["고객 요청"].strip():
                notes[tracking] = row["고객 요청"].strip()
    print(f"\n메모 {len(notes)}건을 운송장별 최신 메모로 정리했습니다: {notes}")


if __name__ == "__main__":
    main()
