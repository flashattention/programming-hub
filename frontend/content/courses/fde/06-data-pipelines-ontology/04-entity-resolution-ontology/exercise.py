"""과제: 고객 레코드를 정규화·블로킹·유사도로 묶어 클러스터를 만드세요.

`resolve_customers(rows)` -> list[list[customer_id]]
- 전화번호(정규화)가 같으면 같은 클러스터
- 같은 지역 안에서 정규화된 이름 유사도가 0.8 이상이면 같은 클러스터
- union-find 사용, 결과는 클러스터별 정렬

실행: python exercise.py
정답: solution.py
"""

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
    # TODO: union-find 로 전화번호·이름 유사도 매칭을 합치세요.
    return []


if __name__ == "__main__":
    try:
        rows = list(csv.DictReader(Path("data/customers.csv").open(encoding="utf-8")))
        clusters = resolve_customers(rows)
        got = {frozenset(c) for c in clusters}
        want = {
            frozenset({"1", "2", "3"}),
            frozenset({"4", "5"}),
            frozenset({"6", "7"}),
            frozenset({"8", "9"}),
            frozenset({"10"}),
        }
        assert got == want, f"클러스터가 다릅니다: {got}"
        all_ids = {r["customer_id"] for r in rows}
        assert set().union(*got) == all_ids, "모든 고객이 정확히 한 클러스터에 있어야 합니다"

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
