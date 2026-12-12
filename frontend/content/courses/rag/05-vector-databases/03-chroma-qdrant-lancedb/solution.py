"""실습: 메타데이터 필터가 있는 컬렉션과 RRF 결합

1. matches(meta, where) -> bool — 같음, $gte, $lte, $in, $and, $or 지원
2. MiniCollection.query(vector, k=3, where=None) — cosine 정렬, 필터, top-k
3. rrf_fuse(rankings, k=60) — 순위 기반 점수 합산
"""

import numpy as np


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
                        if not set(value) & set(target):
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
    def __init__(self, dim: int):
        self.dim = dim
        self.vectors: dict[str, np.ndarray] = {}
        self.payload: dict[str, dict] = {}

    def upsert(self, ids, vectors, payloads):
        for doc_id, vec, payload in zip(ids, vectors, payloads):
            self.vectors[doc_id] = np.asarray(vec, dtype=np.float32)
            self.payload[doc_id] = dict(payload)

    def query(self, vector, k: int = 3, where: dict | None = None):
        vector = np.asarray(vector, dtype=np.float32)
        norm = max(float(np.linalg.norm(vector)), 1e-12)
        rows = []
        for doc_id, vec in self.vectors.items():
            if not matches(self.payload[doc_id], where):
                continue
            v = vec / max(float(np.linalg.norm(vec)), 1e-12)
            rows.append((doc_id, float(v @ (vector / norm))))
        rows.sort(key=lambda row: (-row[1], row[0]))
        return rows[:k]


def rrf_fuse(rankings: list[list[str]], k: int = 60) -> list[str]:
    scores: dict[str, float] = {}
    for ranking in rankings:
        for rank, doc_id in enumerate(ranking, start=1):
            scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + rank)
    return sorted(scores, key=lambda doc_id: (-scores[doc_id], doc_id))


if __name__ == "__main__":
    meta = {"tenant": "A", "year": 2026, "tag": ["반품", "배송"]}
    print("필터:", matches(meta, {"tenant": "A"}))
    print("RRF:", rrf_fuse([["a", "b"], ["b", "c"]]))

    # ------------------------------------------------------------------ 자가 채점
    assert matches(meta, None) is True, "where 가 None 이면 통과"
    assert matches(meta, {"tenant": "A"}) is True, "같음 비교"
    assert matches(meta, {"tenant": "B"}) is False, "다른 테넌트는 탈락"
    assert matches(meta, {"year": {"$gte": 2025}}) is True, "$gte"
    assert matches(meta, {"year": {"$lte": 2025}}) is False, "$lte"
    assert matches(meta, {"tag": {"$in": ["교환"]}}) is False, "배열 교집합 없음"
    assert matches(meta, {"tag": {"$in": ["배송"]}}) is True, "배열에 포함"
    assert matches(meta, {"$and": [{"tenant": "A"}, {"year": {"$lte": 2025}}]}) is False, "$and"
    assert matches(meta, {"$or": [{"tenant": "B"}, {"year": 2026}]}) is True, "$or"

    c = MiniCollection(2)
    c.upsert(
        ["a", "b", "c"],
        np.array([[1.0, 0.0], [0.0, 1.0], [0.6, 0.8]], dtype=np.float32),
        [{"tenant": "A"}, {"tenant": "B"}, {"tenant": "A"}],
    )
    q = np.array([1.0, 0.0], dtype=np.float32)
    got = c.query(q, k=3)
    assert [doc for doc, _ in got] == ["a", "c", "b"], f"코사인 순서: {got}"
    assert got[0][1] == 1.0 and abs(got[1][1] - 0.6) < 1e-6, f"점수: {got}"
    only_a = c.query(q, k=3, where={"tenant": "A"})
    assert [doc for doc, _ in only_a] == ["a", "c"], f"tenant A 만: {only_a}"
    assert len(c.query(q, k=1)) == 1, "k 를 지켜야 합니다"

    fused = rrf_fuse([["a", "b", "c"], ["c", "a"]], k=60)
    assert fused == ["a", "c", "b"], f"RRF 순위: {fused}"
    assert rrf_fuse([["x"]], k=0) == ["x"], "k=0 단일 목록"
    assert rrf_fuse([]) == [], "빈 입력은 빈 결과"

    print("✅ 모든 테스트 통과!")
