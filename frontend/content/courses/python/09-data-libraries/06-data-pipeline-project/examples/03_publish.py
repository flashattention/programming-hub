"""예제 3: 원자적 쓰기와 결정적 JSON 해시를 확인합니다."""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
from pathlib import Path

REPORT = {
    "schema_version": 1,
    "rows_in": 5,
    "accepted": 4,
    "rejected": 1,
    "duplicates_removed": 1,
    "revenue": 5600.0,
    "by_region": [
        {"region": "부산", "revenue": 2500.0, "orders": 1},
        {"region": "서울", "revenue": 2700.0, "orders": 1},
        {"region": "서울,강남", "revenue": 400.0, "orders": 1},
    ],
}


def publish(report: dict, path: Path) -> str:
    payload = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(payload, encoding="utf-8")
    os.replace(tmp, path)
    return hashlib.sha256(payload.encode()).hexdigest()


with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "report.json"
    first = publish(REPORT, path)
    second = publish(REPORT, path)

    print("파일:", path.name)
    print("첫 해시:", first[:16], "...")
    print("재실행 해시:", second[:16], "...")
    print("멱등:", first == second)
    print("임시 파일 남음:", path.with_suffix(".json.tmp").exists())

    restored = json.loads(path.read_text(encoding="utf-8"))
    print("\n다시 읽은 리포트:")
    print(json.dumps(restored, ensure_ascii=False, indent=2))

    print("\n정렬된 키:", list(restored.keys()) == sorted(REPORT.keys()))
    print("바이트 수:", path.stat().st_size)
