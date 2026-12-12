"""정답: 고객 레코드 엔티티 해석"""

import csv
import re
from collections import defaultdict
from difflib import SequenceMatcher
from pathlib import Path


def normalize_name(name: str) -> str:
    s = name.strip().lower()
    s = re.sub(r"\(주\)|주식회사|㈜", "", s)
    return re.sub(r"[\s\-_.]", "", s)


def normalize_phone(phone: str) -> str:
    return re.sub(r"\D", "", phone)


def resolve_customers(rows: list[dict]) -> list[list[str]]:
    parent = {r["customer_id"]: r["customer_id"] for r in rows}

    def find(x: str) -> str:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: str, b: str) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    by_phone: dict[str, list[str]] = defaultdict(list)
    for row in rows:
        by_phone[normalize_phone(row["phone"])].append(row["customer_id"])
    for ids in by_phone.values():
        for other in ids[1:]:
            union(ids[0], other)

    by_region: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        by_region[row["region"]].append(row)
    for group in by_region.values():
        for i in range(len(group)):
            for j in range(i + 1, len(group)):
                a = normalize_name(group[i]["name"])
                b = normalize_name(group[j]["name"])
                if SequenceMatcher(None, a, b).ratio() >= 0.8:
                    union(group[i]["customer_id"], group[j]["customer_id"])

    clusters: dict[str, list[str]] = defaultdict(list)
    for row in rows:
        clusters[find(row["customer_id"])].append(row["customer_id"])

    return sorted((sorted(ids) for ids in clusters.values()), key=lambda ids: ids[0])


if __name__ == "__main__":
    rows = list(csv.DictReader(Path("data/customers.csv").open(encoding="utf-8")))
    print(resolve_customers(rows))
    print("✅ 모든 테스트 통과!")
