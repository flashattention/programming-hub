"""실습: 메타데이터 필터가 있는 컬렉션과 RRF 결합

1. matches(meta, where) -> bool
   where 는 다음을 지원합니다.
   - {"tenant": "A"}                  : 같음
   - {"year": {"$gte": 2025}}         : 크거나 같음
   - {"year": {"$lte": 2025}}         : 작거나 같음
   - {"tag": {"$in": ["반품"]}}       : 값이 목록에 포함(meta 값이 리스트면 교집합)
   - {"$and": [where, ...]}           : 모두 만족
   - {"$or": [where, ...]}            : 하나 이상 만족
   where 가 None 이면 True.

2. MiniCollection.query(vector, k=3, where=None) -> list[(id, score)]
   - cosine 유사도(내적)로 정렬, 같으면 ID 오름차순.
   - where 를 통과한 포인트만 대상.
   - 최대 k개.

3. rrf_fuse(rankings, k=60) -> list[str]
   - rankings: 문서 ID 문자열의 순위 목록들.
   - 각 목록의 rank(1부터)에 1/(k+rank)를 더한다.
   - 합이 큰 순서, 같으면 ID 오름차순.

힌트: dict.get, sorted(key=...), set 연산을 사용합니다.
"""

import numpy as np


def matches(meta: dict, where: dict | None) -> bool:
    # TODO: $and, $or, $gte, $lte, $in, 같음 처리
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
        # TODO: 필터 통과 포인트만 코사인 유사도로 정렬
        return []


def rrf_fuse(rankings: list[list[str]], k: int = 60) -> list[str]:
    # TODO: 순위 기반 점수 합산
    return []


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
