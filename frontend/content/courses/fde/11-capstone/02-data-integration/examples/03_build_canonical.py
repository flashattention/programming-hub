"""예제 3: 선적·메모·문의를 하나의 표준 모델로 합치고 품질 리포트를 만듭니다.

여기서는 solution.py 의 파이프라인을 그대로 호출해 결과를 살펴봅니다.
학습자는 exercise.py 에서 같은 단계를 직접 구현합니다.

실행: python examples/03_build_canonical.py
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import solution


def main() -> None:
    records, report = solution.build_canonical()
    solution.write_outputs(records, report)

    shipments = [r for r in records if r["record_type"] == "shipment"]
    inquiries = [r for r in records if r["record_type"] == "inquiry"]

    print("== 품질 리포트 ==")
    for key in (
        "raw_shipment_rows",
        "unique_shipments",
        "duplicates_removed",
        "quarantined_shipments",
        "linked_inquiries",
        "unresolved_inquiries",
    ):
        print(f"- {key}: {report[key]}")
    print(f"- 격리 사유: {report['quarantine_reasons']}")

    print("\n== 표준 선적 모델 (2건) ==")
    for row in shipments[:2]:
        print(json.dumps(row, ensure_ascii=False))

    print("\n== 연결된 문의 (2건) ==")
    for row in inquiries[:2]:
        print(f"{row['inquiry_id']} → {row['shipment_id']} / {row['intent']} / 검토={row['needs_review']}")

    print("\n== 문의 의도 분포 ==")
    print(dict(sorted(Counter(r["intent"] for r in inquiries).items())))
    print("\n산출물: out/canonical.jsonl, out/quality_report.json")


if __name__ == "__main__":
    main()
