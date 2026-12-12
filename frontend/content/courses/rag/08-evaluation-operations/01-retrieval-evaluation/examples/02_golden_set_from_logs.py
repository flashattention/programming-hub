"""실제 질문 로그를 의도 단위로 묶어 골든셋 후보를 만든다.

같은 의도의 표현 변형을 하나로 합치면, 평가 질문이 중복되는 것을 막고
대표 표현을 고를 수 있다.
"""

import re
from collections import Counter


def tokens(text):
    return {w for w in re.split(r"[^0-9A-Za-z가-힣]+", text.lower()) if w}


def jaccard(a, b):
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


LOGS = [
    "반품 며칠",
    "반품 기간",
    "반품은 며칠까지 가능해요?",
    "반품 며칠",
    "배송비 얼마",
    "배송비는 얼마인가요",
    "배송비 얼마",
    "충전기 발열",
    "충전기가 뜨거워요",
    "충전기 발열",
    "충전기 발열",
    "교환 어떻게 해요",
    "교환 절차 알려줘",
    "반품 며칠",
]

counts = Counter(LOGS)
unique = list(counts)

# 유사도 임계값으로 표현 변형을 묶는다.
parent = {q: q for q in unique}


def find(x):
    while parent[x] != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
    return x


def union(a, b):
    ra, rb = find(a), find(b)
    if ra != rb:
        parent[rb] = ra


for i, a in enumerate(unique):
    for b in unique[i + 1 :]:
        if jaccard(tokens(a), tokens(b)) >= 0.5:
            union(a, b)

groups = {}
for q in unique:
    groups.setdefault(find(q), []).append(q)

print("[1] 원본 로그와 고유 표현")
print(f"  전체 {len(LOGS)}건, 고유 표현 {len(unique)}개")

print("\n[2] 의도 클러스터")
intents = []
for members in groups.values():
    representative = max(members, key=lambda q: (counts[q], q))
    total = sum(counts[q] for q in members)
    intents.append((representative, total, sorted(members)))
for rep, total, members in sorted(intents, key=lambda x: (-x[1], x[0])):
    print(f"  대표: {rep:<20} 빈도 {total}  변형 {members}")

print("\n[3] 골든셋 후보")
golden = []
for rep, total, _ in sorted(intents, key=lambda x: (-x[1], x[0])):
    golden.append({"query": rep, "frequency": total, "relevant": [], "grades": {}})
for item in golden:
    print(f"  {item}")

print("\n[4] 읽을 것")
print("  - 로그를 그대로 쓰면 같은 의도가 여러 번 평가되어 지표가 왜곡된다.")
print("  - 대표 표현은 빈도가 높은 것을 쓰되, 실제 사용자가 쓰는 말투를 유지한다.")
print("  - relevant 는 사람이 문서를 확인해 채운다. 여기서는 비워 두었다.")
print("  - 유사도 임계값은 데이터에 맞춰 조정하고, 표본을 눈으로 확인한다.")
