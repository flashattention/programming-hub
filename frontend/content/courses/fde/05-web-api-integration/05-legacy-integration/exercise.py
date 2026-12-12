"""과제: 고정폭 레거시 주문 파일을 파싱하고 잘못된 행을 격리하세요.

`parse_legacy(path)` -> (records, errors)
- HDR/TRL 로 시작하는 헤더·트레일러는 건너뜁니다.
- 길이가 48자가 아니면 errors 에 사유를 넣습니다.
- amount 는 정수, 0 이하이면 errors.
- status 는 PAID/SHIPPED/CANCELLED/RETURNED 만 허용.
- date 는 YYYY-MM-DD 형식이어야 합니다.
- 정상 레코드는 dict 로 records 에 넣습니다.

실행: python exercise.py
정답: solution.py
"""

from datetime import date
from pathlib import Path

SPEC = {
    "order_id": (0, 8),
    "customer": (8, 20),
    "amount": (20, 28),
    "status": (28, 38),
    "date": (38, 48),
}
ALLOWED = {"PAID", "SHIPPED", "CANCELLED", "RETURNED"}


def parse_legacy(path: Path) -> tuple[list[dict], list[dict]]:
    records: list[dict] = []
    errors: list[dict] = []

    # TODO: 파일을 읽고 헤더·트레일러를 건너뛰며 검증하세요.
    return records, errors


if __name__ == "__main__":
    try:
        records, errors = parse_legacy(Path("data/legacy_orders.txt"))
        assert len(records) == 5, f"정상 레코드는 5건이어야 합니다 (현재 {len(records)})"
        assert len(errors) == 1, f"격리 레코드는 1건이어야 합니다 (현재 {len(errors)})"

        first = records[0]
        assert first["order_id"] == "HB-7001", first
        assert first["customer"] == "대성상사", first
        assert first["amount"] == 42000, first
        assert first["status"] == "PAID", first
        assert first["date"] == "2026-04-01", first

        ids = [r["order_id"] for r in records]
        assert ids == ["HB-7001", "HB-7002", "HB-7004", "HB-7005", "HB-7006"], ids

        bad = errors[0]
        assert bad["content"].startswith("HB-7003"), bad
        assert "금액" in bad["reason"], bad

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
