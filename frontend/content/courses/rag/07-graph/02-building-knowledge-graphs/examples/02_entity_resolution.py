"""엔티티 정규화와 유니온 파인드로 별칭을 하나의 노드로 합친다."""

import re
from difflib import SequenceMatcher


def normalize(name: str) -> str:
    s = name.lower().strip()
    s = s.replace("(주)", "").replace("㈜", "").replace("주식회사", "")
    s = re.sub(r"[\s\-_.,]+", "", s)
    return s


def find(parent: dict[str, str], x: str) -> str:
    while parent[x] != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
    return x


def union(parent: dict[str, str], a: str, b: str) -> None:
    ra, rb = find(parent, a), find(parent, b)
    if ra != rb:
        parent[rb] = ra


names = [
    "김민수",
    "Kim Min-su",
    "이영희",
    "(주)대성전자",
    "대성 전자",
    "Daesung Electronics",
    "한빛물산",
]

alias_pairs = [
    ("김민수", "Kim Min-su"),
    ("(주)대성전자", "대성 전자"),
]

keys = [normalize(n) for n in names]
parent = {k: k for k in keys}
for a, b in alias_pairs:
    union(parent, normalize(a), normalize(b))

groups: dict[str, list[str]] = {}
for key in keys:
    groups.setdefault(find(parent, key), []).append(key)

print("[1] 정규화 결과")
for original, key in zip(names, keys):
    print(f"  {original:<20} -> {key}")

print("\n[2] 병합된 엔티티 클러스터")
for root, members in sorted(groups.items()):
    print(f"  {root}: {sorted(set(members))}")

print("\n[3] 자동 병합 후보 — 문자열 유사도만 참고한다")
candidates = ["대성전자", "대성전기", "대성물산"]
for a, b in [("대성전자", "대성전기"), ("대성전자", "대성물산")]:
    score = SequenceMatcher(None, a, b).ratio()
    print(f"  {a} ~ {b}: {score:.2f}")

print("\n[읽을 것]")
print("  - 정규화만으로 합쳐지는 표기 변형과, 별칭 정보가 필요한 동의어를 구분해야 한다.")
print("  - 문자열 유사도는 후보를 좁히는 데만 쓰고, 자동 병합은 보수적으로 한다.")
print("  - Daesung Electronics 처럼 번역된 이름은 규칙만으로 연결하기 어렵다.")
print("  - 병합 결과에는 근거와 신뢰도를 남겨 되돌릴 수 있어야 한다.")
