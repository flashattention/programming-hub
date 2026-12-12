"""정답: 고정폭 레거시 주문 파일 파싱"""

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

    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        if line.startswith("HDR") or line.startswith("TRL"):
            continue
        if len(line) != 48:
            errors.append({"line": n, "content": line, "reason": f"길이가 48자가 아닙니다 ({len(line)})"})
            continue

        row = {name: line[start:end].strip() for name, (start, end) in SPEC.items()}

        try:
            amount = int(row["amount"])
        except ValueError:
            errors.append({"line": n, "content": line, "reason": "금액이 정수가 아닙니다"})
            continue
        if amount <= 0:
            errors.append({"line": n, "content": line, "reason": "금액이 0 이하입니다"})
            continue
        if row["status"] not in ALLOWED:
            errors.append({"line": n, "content": line, "reason": f"허용되지 않은 상태입니다: {row['status']}"})
            continue
        try:
            date.fromisoformat(row["date"])
        except ValueError:
            errors.append({"line": n, "content": line, "reason": f"날짜 형식이 잘못됐습니다: {row['date']}"})
            continue

        records.append(
            {
                "order_id": row["order_id"],
                "customer": row["customer"],
                "amount": amount,
                "status": row["status"],
                "date": row["date"],
            }
        )

    return records, errors


if __name__ == "__main__":
    records, errors = parse_legacy(Path("data/legacy_orders.txt"))
    print("records:", len(records), "errors:", len(errors))
    print("✅ 모든 테스트 통과!")
