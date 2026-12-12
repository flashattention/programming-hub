"""권한 ACL 을 SQL JOIN 으로 먼저 적용한다.

검색 후 필터는 권한 없는 문서를 중간 결과에 노출하고, 결과 수가 부족해진다.
여기서는 같은 질의를 두 방식으로 실행해 차이를 본다.
"""

import sqlite3

import numpy as np
from hublab import embed


def to_blob(vec):
    return np.asarray(vec, dtype=np.float32).tobytes()


def from_blob(blob):
    return np.frombuffer(blob, dtype=np.float32)


DOCS = [
    ("doc-101", "acme", "반품 접수 방법", ["support", "admin"]),
    ("doc-102", "acme", "반품 배송비 안내", ["support", "admin"]),
    ("doc-103", "acme", "2026년 계약 금액과 조건", ["finance", "admin"]),
    ("doc-104", "acme", "계약 갱신 일정", ["finance", "admin"]),
    ("doc-105", "acme", "환불 처리 기간", ["support", "admin"]),
    ("doc-106", "beta", "반품 정책", ["support", "admin"]),
]

conn = sqlite3.connect(":memory:")
conn.execute("CREATE TABLE documents (id TEXT PRIMARY KEY, tenant TEXT, content TEXT, embedding BLOB)")
conn.execute("CREATE TABLE document_acl (document_id TEXT, role TEXT, PRIMARY KEY (document_id, role))")

vecs = embed.encode([d[2] for d in DOCS], backend="hash")
for (doc_id, tenant, content, roles), vec in zip(DOCS, vecs):
    conn.execute("INSERT INTO documents VALUES (?, ?, ?, ?)", (doc_id, tenant, content, to_blob(vec)))
    for role in roles:
        conn.execute("INSERT INTO document_acl VALUES (?, ?)", (doc_id, role))
conn.commit()

# 지원팀 사용자가 '계약 금액'을 묻는다. 가장 가까운 문서는 finance 전용 doc-103 이다.
query = embed.encode("계약 금액", kind="query", backend="hash")[0]
query = query / np.linalg.norm(query)
role = "support"
tenant = "acme"
k = 3


def rank(rows):
    scored = [(float(from_blob(blob) @ query), doc_id, content) for doc_id, content, blob in rows]
    return sorted(scored, key=lambda row: (-row[0], row[1]))


all_rows = conn.execute("SELECT id, content, embedding FROM documents WHERE tenant = ?", (tenant,)).fetchall()
post = rank(all_rows)[:10]
allowed_ids = {row[0] for row in conn.execute(
    "SELECT d.id FROM documents d JOIN document_acl a ON a.document_id = d.id WHERE a.role = ?", (role,))}
post_allowed = [row for row in post if row[1] in allowed_ids][:k]

pre_rows = conn.execute("""
    SELECT d.id, d.content, d.embedding
    FROM documents d
    JOIN document_acl a ON a.document_id = d.id
    WHERE d.tenant = ? AND a.role = ?
""", (tenant, role)).fetchall()
pre = rank(pre_rows)[:k]

print(f"질의: '계약 금액', role={role}, tenant={tenant}, k={k}")
print("\n[1] 검색 후 필터 (사후)")
print("  상위 10개 중 권한 없는 문서:", [doc_id for _, doc_id, _ in post if doc_id not in allowed_ids])
for score, doc_id, content in post_allowed:
    print(f"  {score: .4f} {doc_id} {content}")

print("\n[2] SQL JOIN 으로 권한 먼저 (사전)")
for score, doc_id, content in pre:
    print(f"  {score: .4f} {doc_id} {content}")

print(f"""
[3] 비교
  사후: 전체 {len(all_rows)}건을 검색한 뒤 권한을 확인 → 권한 없는 문서가 중간 결과에 포함됨
  사전: 조인으로 {len(pre_rows)}건만 검색 → 노출 위험과 불필요한 벡터 계산이 줄어듦
  실제 서비스에서는 권한을 애플리케이션이 아니라 SQL/RLS 에서 먼저 제한한다.""")

conn.close()
