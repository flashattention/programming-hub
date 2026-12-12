"""예제 1: 이름·전화번호를 정규화하고 결정적 키로 묶기"""

import csv
import re
from collections import defaultdict


def normalize_name(name: str) -> str:
    s = name.strip().lower()
    s = re.sub(r"\(주\)|주식회사|㈜", "", s)
    return re.sub(r"[\s\-_.]", "", s)


def normalize_phone(phone: str) -> str:
    return re.sub(r"\D", "", phone)


rows = list(csv.DictReader(open("data/customers.csv", encoding="utf-8")))
by_phone: dict[str, list[str]] = defaultdict(list)
for row in rows:
    by_phone[normalize_phone(row["phone"])].append(row["customer_id"])

print("=== 전화번호로 묶인 그룹 ===")
for phone, ids in sorted(by_phone.items()):
    print(phone, ids)

print("\n=== 정규화된 이름 ===")
for row in rows:
    print(row["customer_id"], normalize_name(row["name"]))
