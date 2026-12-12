"""예제 2: 지역으로 블로킹하고 이름 유사도로 후보 쌍 찾기"""

import csv
import re
from collections import defaultdict
from difflib import SequenceMatcher


def normalize_name(name: str) -> str:
    s = name.strip().lower()
    s = re.sub(r"\(주\)|주식회사|㈜", "", s)
    return re.sub(r"[\s\-_.]", "", s)


rows = list(csv.DictReader(open("data/customers.csv", encoding="utf-8")))
blocks: dict[str, list[dict]] = defaultdict(list)
for row in rows:
    blocks[row["region"]].append(row)

print("=== 유사도 0.8 이상 후보 쌍 ===")
for region, group in blocks.items():
    for i in range(len(group)):
        for j in range(i + 1, len(group)):
            a, b = normalize_name(group[i]["name"]), normalize_name(group[j]["name"])
            score = SequenceMatcher(None, a, b).ratio()
            if score >= 0.8:
                print(region, group[i]["customer_id"], group[j]["customer_id"], round(score, 3))
