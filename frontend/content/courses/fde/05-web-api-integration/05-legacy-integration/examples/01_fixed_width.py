"""예제 1: 고정폭 레거시 파일 파싱 (헤더·트레일러 포함)"""

from pathlib import Path

SPEC = {
    "order_id": (0, 8),
    "customer": (8, 20),
    "amount": (20, 28),
    "status": (28, 38),
    "date": (38, 48),
}
ALLOWED = {"PAID", "SHIPPED", "CANCELLED", "RETURNED"}

lines = Path("data/legacy_orders.txt").read_text(encoding="utf-8").splitlines()
print("header:", lines[0])
print("trailer:", lines[-1])

for n, line in enumerate(lines[1:-1], start=2):
    if len(line) != 48:
        print("길이 오류:", n, len(line))
        continue
    row = {name: line[start:end].strip() for name, (start, end) in SPEC.items()}
    amount = int(row["amount"])
    ok = amount > 0 and row["status"] in ALLOWED
    print(f"{n}: {row['order_id']} {row['customer']} {amount} {row['status']} → {'OK' if ok else '격리'}")
