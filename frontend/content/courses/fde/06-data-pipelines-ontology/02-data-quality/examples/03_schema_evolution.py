"""예제 3: 스키마 진화 — 필수 열 누락과 추가 열을 구분하기"""

import csv

REQUIRED = {"order_id", "order_date", "customer", "amount_cents", "status"}
OPTIONAL = {"memo", "promised_date"}

with open("data/orders.csv", encoding="utf-8", newline="") as f:
    header = set(next(csv.reader(f)))

missing = REQUIRED - header
extra = header - REQUIRED - OPTIONAL

print("필수 누락:", sorted(missing))
print("추가 열:", sorted(extra))

if missing:
    print("→ 필수 열이 없어 파이프라인을 중단하고 고객에게 알립니다")
elif extra:
    print("→ 추가 열은 경고·기록하고, 개인정보·타입을 검토합니다")
else:
    print("→ 계약과 일치합니다")
