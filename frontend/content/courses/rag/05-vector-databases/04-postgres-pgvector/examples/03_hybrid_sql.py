"""SQL 필터 + 벡터 + 어휘 점수를 RRF 로 결합한다.

pgvector 에서는 벡터 부분을 ORDER BY embedding <=> :q 로,
어휘 부분을 ts_rank 로 바꾸면 같은 구조가 된다.
"""

import math
import re
import sqlite3

import numpy as np
from hublab import embed

TOKEN = re.compile(r"[0-9a-z가-힣]+(?:-[0-9a-z가-힣]+)*")

DOCS = [
    ("doc-101", "acme", "주문 HB-2026-01의 반품 상태는 검수 중입니다."),
    ("doc-102", "acme", "반품 배송비는 왕복 6,000원입니다."),
    ("doc-103", "acme", "환불은 검수 후 영업일 기준 3일 이내에 처리됩니다."),
    ("doc-104", "beta", "오류 코드 E4021은 결제 승인 실패입니다."),
    ("doc-105", "beta", "교환은 14일 이내에 가능합니다."),
]

vectors = embed.encode([d[2] for d in DOCS], backend="hash")
tokenized = [TOKEN.findall(d[2].lower()) for d in DOCS]

conn = sqlite3.connect(":memory:")
conn.execute("CREATE TABLE documents (id TEXT PRIMARY KEY, tenant TEXT, content TEXT, embedding BLOB)")
for (doc_id, tenant, content), vec in zip(DOCS, vectors):
    conn.execute("INSERT INTO documents VALUES (?, ?, ?, ?)", (doc_id, tenant, content, vec.astype(np.float32).tobytes()))
conn.commit()


def bm25(query, indices):
    q = TOKEN.findall(query.lower())
    n = len(indices)
    avgdl = sum(len(tokenized[i]) for i in indices) / max(n, 1)
    scores = {i: 0.0 for i in indices}
    for term in q:
        df = sum(1 for i in indices if term in tokenized[i])
        if df == 0:
            continue
        idf = math.log(1 + (n - df + 0.5) / (df + 0.5))
        for i in indices:
            tf = tokenized[i].count(term)
            if tf:
                norm = 1.5 * (1 - 0.75 + 0.75 * len(tokenized[i]) / avgdl)
                scores[i] += idf * tf * 2.5 / (tf + norm)
    return scores


def search(query, tenant, k=3):
    rows = conn.execute("SELECT id, content, embedding FROM documents WHERE tenant = ?", (tenant,)).fetchall()
    ids = [row[0] for row in rows]
    qvec = embed.encode(query, kind="query", backend="hash")[0]
    qvec = qvec / np.linalg.norm(qvec)
    dense_scores = {row[0]: float(np.frombuffer(row[2], dtype=np.float32) @ qvec) for row in rows}
    # DOCS 순서를 인덱스로 쓰기 위해 id → 위치 매핑
    pos = {d[0]: i for i, d in enumerate(DOCS)}
    sparse_scores = bm25(query, [pos[i] for i in ids])
    sparse_scores = {DOCS[i][0]: score for i, score in sparse_scores.items()}

    dense_rank = sorted(ids, key=lambda doc_id: (-dense_scores[doc_id], doc_id))
    sparse_rank = sorted(ids, key=lambda doc_id: (-sparse_scores[doc_id], doc_id))
    fused = {}
    for ranking in (dense_rank, sparse_rank):
        for rank, doc_id in enumerate(ranking, start=1):
            fused[doc_id] = fused.get(doc_id, 0.0) + 1.0 / (60 + rank)
    return dense_rank, sparse_rank, sorted(fused, key=lambda doc_id: (-fused[doc_id], doc_id)), dense_scores, sparse_scores


for tenant, query in [("acme", "HB-2026-01 반품"), ("acme", "돈은 언제 돌려받나요?"), ("beta", "E4021")]:
    dense, sparse, fused, ds, ss = search(query, tenant)
    print(f"\n질의: {query} (tenant={tenant})")
    print("  dense :", [(i, round(ds[i], 3)) for i in dense[:3]])
    print("  BM25  :", [(i, round(ss[i], 2)) for i in sparse[:3]])
    print("  RRF   :", fused[:3])

print("""
[읽을 것]
 - 두 검색 모두 tenant 필터를 먼저 적용했다. 합친 뒤 거르면 k가 비고 권한 문제가 생긴다.
 - 주문 번호는 BM25, 의역 질의는 dense 가 상위에 올린다. RRF 는 둘을 함께 살린다.
 - SQL 안에서 하려면 각 검색을 CTE 로 만들고 ROW_NUMBER() 순위를 RRF 로 합친다.
 - 실제 PostgreSQL 에서는 full-text 인덱스(GIN)와 한국어 설정을 함께 검토한다.""")

conn.close()
