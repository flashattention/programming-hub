"""컬렉션·포인트·페이로드의 최소 구현.

Chroma의 add/upsert/query, Qdrant의 payload filter, LanceDB의 where를
하나의 작은 API로 흉내 낸다. 실제 제품의 문법은 다르지만 의미는 같다.
"""

import numpy as np
from hublab import embed


def matches(meta: dict, where: dict | None) -> bool:
    if not where:
        return True
    if "$and" in where:
        return all(matches(meta, w) for w in where["$and"])
    if "$or" in where:
        return any(matches(meta, w) for w in where["$or"])
    for key, cond in where.items():
        value = meta.get(key)
        if isinstance(cond, dict):
            for op, target in cond.items():
                if op == "$eq" and value != target:
                    return False
                if op == "$in":
                    if isinstance(value, list):
                        if not any(v in target for v in value):
                            return False
                    elif value not in target:
                        return False
                if op == "$gte" and not (value is not None and value >= target):
                    return False
                if op == "$lte" and not (value is not None and value <= target):
                    return False
        elif isinstance(value, list):
            if cond not in value:
                return False
        elif value != cond:
            return False
    return True


class MiniCollection:
    def __init__(self, dim: int, metric: str = "cosine"):
        self.dim = dim
        self.metric = metric
        self.vectors: dict[str, np.ndarray] = {}
        self.payload: dict[str, dict] = {}

    def upsert(self, ids, vectors, payloads):
        for doc_id, vec, payload in zip(ids, vectors, payloads):
            self.vectors[doc_id] = np.asarray(vec, dtype=np.float32)
            self.payload[doc_id] = dict(payload)

    def delete(self, ids):
        for doc_id in ids:
            self.vectors.pop(doc_id, None)
            self.payload.pop(doc_id, None)

    def query(self, vector, k=3, where=None):
        vector = np.asarray(vector, dtype=np.float32)
        if self.metric == "cosine":
            vector = vector / max(float(np.linalg.norm(vector)), 1e-12)
        rows = []
        for doc_id, vec in self.vectors.items():
            if not matches(self.payload[doc_id], where):
                continue
            v = vec / max(float(np.linalg.norm(vec)), 1e-12) if self.metric == "cosine" else vec
            rows.append((doc_id, float(v @ vector)))
        rows.sort(key=lambda row: (-row[1], row[0]))
        return rows[:k]


DOCS = [
    ("doc-101", "반품은 수령 후 7일 이내에 신청할 수 있습니다.", {"tenant": "A", "year": 2026, "tag": ["반품"]}),
    ("doc-102", "반품 배송비는 왕복 6,000원입니다.", {"tenant": "A", "year": 2025, "tag": ["반품", "배송"]}),
    ("doc-103", "교환은 14일 이내에 가능합니다.", {"tenant": "B", "year": 2026, "tag": ["교환"]}),
    ("doc-104", "환불은 검수 후 3일 이내에 처리됩니다.", {"tenant": "B", "year": 2024, "tag": ["환불"]}),
]

collection = MiniCollection(dim=384)
vecs = embed.encode([d[1] for d in DOCS], backend="hash")
collection.upsert([d[0] for d in DOCS], vecs, [d[2] for d in DOCS])

query = embed.encode("반품", kind="query", backend="hash")[0]
print("[1] 전체 검색")
for doc_id, score in collection.query(query, k=4):
    print(f"  {score: .4f} {doc_id} {collection.payload[doc_id]}")

print("\n[2] where={'tenant': 'A'}")
for doc_id, score in collection.query(query, k=4, where={"tenant": "A"}):
    print(f"  {score: .4f} {doc_id}")

print("\n[3] where={'year': {'$gte': 2025}, 'tag': {'$in': ['반품']}}")
for doc_id, score in collection.query(query, k=4, where={"year": {"$gte": 2025}, "tag": {"$in": ["반품"]}}):
    print(f"  {score: .4f} {doc_id}")

print("\n[4] 같은 ID로 upsert — 중복이 생기지 않는다")
new_vec = embed.encode(["반품은 30일 이내로 변경되었습니다."], backend="hash")
collection.upsert(["doc-101"], new_vec, [{"tenant": "A", "year": 2026, "tag": ["반품"]}])
print(f"  포인트 수: {len(collection.vectors)}")
print(f"  doc-101 상위 결과 포함: {'doc-101' in [d for d, _ in collection.query(query, k=2)]}")

collection.delete(["doc-102"])
print(f"\n[5] doc-102 삭제 후 포인트 수: {len(collection.vectors)}, 포함 여부: {'doc-102' in collection.vectors}")
