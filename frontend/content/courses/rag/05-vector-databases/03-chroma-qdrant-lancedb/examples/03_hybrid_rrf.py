"""dense + 어휘 검색을 RRF로 결합한다.

정확한 주문 번호는 어휘 검색이, 의역 질의는 dense 가 강하다.
RRF 는 점수 스케일 대신 순위를 사용한다.
"""

import math
import re

import numpy as np
from hublab import embed

DOCS = [
    ("doc-101", "주문 HB-2026-01의 반품 상태는 검수 중입니다.", "A"),
    ("doc-102", "반품 배송비는 왕복 6,000원이며 제주는 12,000원입니다.", "A"),
    ("doc-103", "환불은 검수 후 영업일 기준 3일 이내에 처리됩니다.", "A"),
    ("doc-104", "오류 코드 E4021은 결제 승인 실패를 뜻합니다.", "B"),
    ("doc-105", "교환은 수령 후 14일 이내에 다른 옵션으로 가능합니다.", "B"),
]

TOKEN = re.compile(r"[0-9a-z가-힣]+(?:-[0-9a-z가-힣]+)*")
texts = [d[1] for d in DOCS]
tokenized = [TOKEN.findall(t.lower()) for t in texts]
vectors = embed.encode(texts, backend="hash")


def bm25(query, k1=1.5, b=0.75):
    q = TOKEN.findall(query.lower())
    n = len(tokenized)
    avgdl = sum(len(t) for t in tokenized) / n
    scores = np.zeros(n)
    for term in q:
        df = sum(1 for doc in tokenized if term in doc)
        if df == 0:
            continue
        idf = math.log(1 + (n - df + 0.5) / (df + 0.5))
        for i, doc in enumerate(tokenized):
            tf = doc.count(term)
            if tf:
                norm = k1 * (1 - b + b * len(doc) / avgdl)
                scores[i] += idf * tf * (k1 + 1) / (tf + norm)
    return scores


def ranking(scores, allowed=None):
    order = np.argsort(-scores, kind="stable")
    return [DOCS[i][0] for i in order if (allowed is None or DOCS[i][2] == allowed) and scores[i] > 0]


def rrf(rankings, k=60):
    fused = {}
    for ranking_ids in rankings:
        for rank, doc_id in enumerate(ranking_ids, start=1):
            fused[doc_id] = fused.get(doc_id, 0.0) + 1.0 / (k + rank)
    return sorted(fused, key=lambda doc_id: (-fused[doc_id], doc_id)), fused


def show(query, allowed=None):
    dense_scores = vectors @ embed.encode(query, kind="query", backend="hash")[0]
    sparse_scores = bm25(query)
    dense_ids = ranking(dense_scores, allowed)
    sparse_ids = ranking(sparse_scores, allowed)
    fused_ids, fused_scores = rrf([dense_ids, sparse_ids])
    print(f"\n질의: {query}" + (f" (tenant={allowed})" if allowed else ""))
    print("  dense :", [(i, round(float(dense_scores[[d[0] for d in DOCS].index(i)]), 3)) for i in dense_ids[:3]])
    print("  BM25  :", [(i, round(float(sparse_scores[[d[0] for d in DOCS].index(i)]), 2)) for i in sparse_ids[:3]])
    print("  RRF   :", [(i, round(fused_scores[i], 4)) for i in fused_ids[:3]])


show("HB-2026-01 반품")
show("돈은 언제 돌려받나요?")
show("E4021", allowed="B")

print("""
[읽을 것]
 - 'HB-2026-01' 질의는 BM25 가 정확히 맞히고 dense 는 문자 겹침에 약하다.
 - '돈은 언제 돌려받나요?'는 BM25 점수가 0에 가깝고 dense 가 환불 문서를 찾는다.
 - RRF 는 두 목록의 순위만 보므로 점수 스케일을 맞출 필요가 없다.
 - 필터를 각 검색에 먼저 적용해야 한다. 합친 뒤 거르면 k개가 비고, 권한이 없는 문서가 노출될 수 있다.""")
