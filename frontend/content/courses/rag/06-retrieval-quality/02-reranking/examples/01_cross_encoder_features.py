"""질의·문서 상호작용 특징으로 리랭킹한다.

1차 dense 검색은 질의와 문서를 따로 인코딩한다.
리랭커는 두 텍스트를 함께 읽고 용어 겹침·바이그램·정확 구문으로 다시 점수화한다.
"""

import re

import numpy as np
from hublab import embed

TOKEN = re.compile(r"[0-9a-z가-힣]+(?:-[0-9a-z가-힣]+)*")
DOCS = [
    ("doc-0", "반품 7일 이내에 신청할 수 있습니다."),
    ("doc-1", "반품 배송비는 왕복 6,000원입니다."),
    ("doc-2", "교환 14일 이내에 가능합니다."),
    ("doc-3", "환불 검수 후 3일 이내에 처리됩니다."),
    ("doc-4", "오류 코드 E4021 결제 승인 실패입니다."),
    ("doc-5", "배송은 보통 2일 걸립니다."),
]
IDS = [d[0] for d in DOCS]
vectors = embed.encode([d[1] for d in DOCS], backend="hash")


def tokenize(text):
    return TOKEN.findall(text.lower())


def cross_score(query, doc):
    q, d = tokenize(query), tokenize(doc)
    if not q:
        return 0.0
    coverage = len(set(q) & set(d)) / len(set(q))
    q_bigrams = set(zip(q, q[1:]))
    d_bigrams = set(zip(d, d[1:]))
    bigram = len(q_bigrams & d_bigrams) / max(len(q_bigrams), 1)
    exact = 1.0 if query.lower() in doc.lower() else 0.0
    return 0.5 * coverage + 0.3 * bigram + 0.2 * exact


def dense_rank(query):
    qv = embed.encode(query, kind="query", backend="hash")[0]
    scores = {IDS[i]: float(vectors[i] @ qv) for i in range(len(IDS))}
    return sorted(scores, key=lambda doc: (-scores[doc], doc)), scores


def rerank(query, candidates, top_k=3):
    text = dict(DOCS)
    scored = [(cross_score(query, text[doc]), doc) for doc in candidates]
    scored.sort(key=lambda row: (-row[0], candidates.index(row[1])))
    return scored[:top_k]


for query in ("반품 7일", "E4021 결제", "교환 14일"):
    first, scores = dense_rank(query)
    print(f"\n질의: {query}")
    print("  1차 dense:", [(d, round(scores[d], 3)) for d in first[:3]])
    print("  리랭킹  :", [(d, round(s, 3)) for s, d in rerank(query, first, 3)])

print("""
[읽을 것]
 - 1차 검색은 '반품'과 '교환'이 모두 비슷한 주제라 순위가 흔들린다.
 - 리랭커는 질의 토큰이 문서에 실제로 있는지, 연속된 표현이 일치하는지 함께 본다.
 - 'E4021' 같은 식별자는 정확 구문 보너스로 강하게 올라간다.
 - 이 점수는 학습된 cross-encoder 가 아니라 구조를 보여 주는 결정적 대체물이다.
 - 실제 모델은 부정·조건·문맥까지 읽지만, 1차 후보만 본다는 점은 같다.""")
