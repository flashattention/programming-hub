"""SQL 필터 + 벡터 순위 — pgvector 쿼리 구조를 SQLite로 재현한다.

실제 pgvector 에서는 마지막 정렬이 ORDER BY embedding <=> :q 로 바뀐다.
여기서는 BLOB 에 float32 를 저장하고 numpy 로 코사인 거리를 계산한다.
"""

import sqlite3

import numpy as np
from hublab import embed


def to_blob(vec: np.ndarray) -> bytes:
    return np.asarray(vec, dtype=np.float32).tobytes()


def from_blob(blob: bytes) -> np.ndarray:
    return np.frombuffer(blob, dtype=np.float32)


DOCS = [
    ("doc-101", "acme", 2026, "반품은 수령 후 7일 이내에 신청할 수 있습니다."),
    ("doc-102", "acme", 2025, "반품 배송비는 왕복 6,000원입니다."),
    ("doc-103", "acme", 2024, "교환은 14일 이내에 가능합니다."),
    ("doc-104", "beta", 2026, "환불은 검수 후 3일 이내에 처리됩니다."),
    ("doc-105", "beta", 2025, "오류 코드 E4021은 결제 승인 실패입니다."),
]

conn = sqlite3.connect(":memory:")
conn.execute("""
    CREATE TABLE documents (
        id TEXT PRIMARY KEY,
        tenant TEXT NOT NULL,
        year INTEGER NOT NULL,
        content TEXT NOT NULL,
        embedding BLOB NOT NULL
    )
""")
conn.execute("CREATE INDEX documents_tenant_year ON documents (tenant, year)")

vectors = embed.encode([d[3] for d in DOCS], backend="hash")
conn.executemany(
    "INSERT INTO documents (id, tenant, year, content, embedding) VALUES (?, ?, ?, ?, ?)",
    [(d[0], d[1], d[2], d[3], to_blob(v)) for d, v in zip(DOCS, vectors)],
)
conn.commit()

query = embed.encode("반품", kind="query", backend="hash")[0]
query = query / np.linalg.norm(query)


def search(tenant=None, min_year=None, k=3):
    sql = "SELECT id, tenant, year, content, embedding FROM documents WHERE 1=1"
    params = []
    if tenant:
        sql += " AND tenant = ?"
        params.append(tenant)
    if min_year is not None:
        sql += " AND year >= ?"
        params.append(min_year)
    rows = conn.execute(sql, params).fetchall()
    scored = []
    for doc_id, doc_tenant, year, content, blob in rows:
        vec = from_blob(blob)
        score = float(vec @ query)
        scored.append((score, doc_id, doc_tenant, year, content))
    scored.sort(key=lambda row: (-row[0], row[1]))
    return scored[:k]


print("[1] 전체 검색")
for score, doc_id, tenant, year, content in search(k=5):
    print(f"  {score: .4f} {doc_id} [{tenant}/{year}] {content}")

print("\n[2] WHERE tenant='acme' AND year >= 2025")
for score, doc_id, tenant, year, content in search(tenant="acme", min_year=2025, k=5):
    print(f"  {score: .4f} {doc_id} [{tenant}/{year}] {content}")

print("\n[3] EXPLAIN QUERY PLAN")
for row in conn.execute("EXPLAIN QUERY PLAN SELECT id FROM documents WHERE tenant = ? AND year >= ?", ("acme", 2025)):
    print("  ", row)

print("""
[4] pgvector 로 옮기면
  CREATE INDEX ... USING hnsw (embedding vector_cosine_ops);
  SELECT id, content, embedding <=> :q AS distance
  FROM documents
  WHERE tenant = 'acme' AND year >= 2025
  ORDER BY embedding <=> :q
  LIMIT 3;
  → 필터를 먼저 적용하고, 정렬과 LIMIT 을 SQL 안에서 끝낸다.""")

conn.close()
