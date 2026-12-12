"""실습: SQL 필터·ACL 조인·벡터 순위

1. upsert_document — ON CONFLICT 업서트와 ACL 교체
2. search — JOIN/WHERE 로 후보를 줄인 뒤 코사인 정렬
"""

import sqlite3

import numpy as np


def to_blob(vec) -> bytes:
    return np.asarray(vec, dtype=np.float32).tobytes()


def from_blob(blob: bytes) -> np.ndarray:
    return np.frombuffer(blob, dtype=np.float32)


def init_db(conn: sqlite3.Connection) -> None:
    conn.execute("""
        CREATE TABLE IF NOT EXISTS documents (
            id TEXT PRIMARY KEY,
            tenant TEXT NOT NULL,
            content TEXT NOT NULL,
            embedding BLOB NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS document_acl (
            document_id TEXT NOT NULL,
            role TEXT NOT NULL,
            PRIMARY KEY (document_id, role)
        )
    """)
    conn.execute("CREATE INDEX IF NOT EXISTS documents_tenant ON documents (tenant)")
    conn.commit()


def upsert_document(conn, doc_id, tenant, content, embedding, roles):
    conn.execute("""
        INSERT INTO documents (id, tenant, content, embedding)
        VALUES (?, ?, ?, ?)
        ON CONFLICT (id) DO UPDATE SET
            tenant = excluded.tenant,
            content = excluded.content,
            embedding = excluded.embedding
    """, (doc_id, tenant, content, to_blob(embedding)))
    conn.execute("DELETE FROM document_acl WHERE document_id = ?", (doc_id,))
    conn.executemany(
        "INSERT INTO document_acl (document_id, role) VALUES (?, ?)",
        [(doc_id, role) for role in roles],
    )


def search(conn, query_vec, k: int = 3, tenant: str | None = None, role: str | None = None):
    sql = "SELECT DISTINCT d.id, d.embedding FROM documents d"
    params: list = []
    conditions = []
    if role is not None:
        sql += " JOIN document_acl a ON a.document_id = d.id"
        conditions.append("a.role = ?")
        params.append(role)
    if tenant is not None:
        conditions.append("d.tenant = ?")
        params.append(tenant)
    if conditions:
        sql += " WHERE " + " AND ".join(conditions)
    rows = conn.execute(sql, params).fetchall()

    query = np.asarray(query_vec, dtype=np.float32)
    query = query / max(float(np.linalg.norm(query)), 1e-12)
    scored = []
    for doc_id, blob in rows:
        vec = from_blob(blob)
        vec = vec / max(float(np.linalg.norm(vec)), 1e-12)
        scored.append((doc_id, float(vec @ query)))
    scored.sort(key=lambda row: (-row[1], row[0]))
    return scored[:k]


if __name__ == "__main__":
    conn = sqlite3.connect(":memory:")
    init_db(conn)
    upsert_document(conn, "doc-1", "acme", "반품 안내", np.array([1.0, 0.0]), ["support"])
    conn.commit()
    print("검색:", search(conn, np.array([1.0, 0.0]), k=1))
    conn.close()

    # ------------------------------------------------------------------ 자가 채점
    conn = sqlite3.connect(":memory:")
    init_db(conn)
    upsert_document(conn, "a", "acme", "반품", np.array([1.0, 0.0]), ["support"])
    upsert_document(conn, "b", "acme", "계약", np.array([0.0, 1.0]), ["finance"])
    upsert_document(conn, "c", "beta", "배송", np.array([0.6, 0.8]), ["support"])
    conn.commit()

    q = np.array([1.0, 0.0])
    all_rows = search(conn, q, k=3)
    assert [doc_id for doc_id, _ in all_rows] == ["a", "c", "b"], f"코사인 순서: {all_rows}"
    assert abs(all_rows[1][1] - 0.6) < 1e-6, f"점수 확인: {all_rows}"

    acme = search(conn, q, k=3, tenant="acme")
    assert [doc_id for doc_id, _ in acme] == ["a", "b"], f"tenant 필터: {acme}"
    support = search(conn, q, k=3, role="support")
    assert [doc_id for doc_id, _ in support] == ["a", "c"], f"역할 필터: {support}"
    finance_acme = search(conn, q, k=3, tenant="acme", role="finance")
    assert [doc_id for doc_id, _ in finance_acme] == ["b"], f"tenant+role: {finance_acme}"
    assert len(search(conn, q, k=1)) == 1, "k 를 지켜야 합니다"

    upsert_document(conn, "a", "acme", "반품(수정)", np.array([0.0, 1.0]), ["finance"])
    conn.commit()
    assert [doc_id for doc_id, _ in search(conn, q, k=3, role="support")] == ["c"], "역할이 회수된 문서는 제외"
    updated = search(conn, np.array([0.1, 0.9]), k=2, tenant="acme")
    assert updated[0][0] == "a", f"업서트로 벡터가 갱신되어야 합니다: {updated}"

    count = conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
    assert count == 3, f"업서트는 행을 늘리지 않습니다: {count}"
    acl = conn.execute("SELECT role FROM document_acl WHERE document_id = 'a'").fetchall()
    assert acl == [("finance",)], f"ACL 은 새 역할로 교체되어야 합니다: {acl}"

    conn.close()
    print("✅ 모든 테스트 통과!")
