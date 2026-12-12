"""예제 1: 통합 전에 원본을 프로파일링합니다.

무엇이 얼마나 잘못됐는지 먼저 세어야 합니다. 이 예제는 WMS 덤프·레거시 메모·이메일
문의의 행 수, 결측, 중복, 표기 불일치를 출력합니다.

실행: python examples/01_profile.py
"""

from __future__ import annotations

import csv
import json
import re
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data"


def read_csv(name: str) -> list[dict]:
    with (DATA / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main() -> None:
    shipments = read_csv("wms_shipments.csv")
    notes = read_csv("legacy_notes.csv")
    inquiries = [json.loads(line) for line in (DATA / "inquiries.jsonl").read_text(encoding="utf-8").splitlines() if line]

    print("== WMS 선적 덤프 ==")
    print(f"행: {len(shipments)}, 열: {len(shipments[0])}")
    for column in ("tracking_no", "carrier_code", "status_code", "weight_unit", "region"):
        blanks = sum(1 for row in shipments if not row[column].strip())
        values = Counter(row[column].strip() for row in shipments)
        print(f"- {column}: 결측 {blanks}건, 고유값 {len(values)}개 {dict(values)}")

    tracking_counts = Counter(row["tracking_no"].strip() for row in shipments if row["tracking_no"].strip())
    duplicated = {key: count for key, count in tracking_counts.items() if count > 1}
    print(f"- 운송장 중복: {duplicated}")
    date_formats = Counter(
        "YYYY/MM/DD" if "/" in row["shipped_at"] else "YYYY.MM.DD" if "." in row["shipped_at"] else "YYYY-MM-DD"
        for row in shipments
    )
    print(f"- 출고일 표기: {dict(date_formats)} / 예: {sorted({row['shipped_at'] for row in shipments})[:3]}")
    print(f"- 무게 단위: {dict(Counter(row['weight_unit'].strip() for row in shipments))}")

    print("\n== 레거시 배송 메모 ==")
    print(f"행: {len(notes)}, 열 이름: {list(notes[0])}")
    blank_tracking = sum(1 for row in notes if not row["운송장번호"].strip())
    exact = Counter(tuple(row.values()) for row in notes)
    print(f"- 운송장 결측: {blank_tracking}건")
    print(f"- 완전 중복: {sum(count - 1 for count in exact.values() if count > 1)}건")

    print("\n== 이메일 문의 ==")
    print(f"건수: {len(inquiries)}, 채널: {dict(Counter(item['channel'] for item in inquiries))}")
    with_tracking = [i for i in inquiries if re.search(r"(?<!\d)\d{12}(?!\d)", i["subject"] + i["body"])]
    print(f"- 본문에 12자리 운송장이 있는 문의: {len(with_tracking)}건")
    print(f"- 운송장이 없어 주문번호로 찾아야 하는 문의: {len(inquiries) - len(with_tracking)}건")
    print("\n정리 순서: 표기 통일 → 날짜·무게 파싱 → 중복 제거 → 격리 → 문의 연결")


if __name__ == "__main__":
    main()
