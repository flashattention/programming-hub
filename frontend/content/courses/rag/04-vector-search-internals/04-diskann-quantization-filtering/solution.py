"""실습: int8 양자화, 바이너리 코드, 필터 검색 전략

1. quantize_int8(vec) → (codes, scale)
   대칭 스칼라 양자화. scale = max|vec| / 127, 0이면 1.0.
   codes = clip(round(vec/scale), -127, 127) int8.

2. dequantize_int8(codes, scale)
   codes.astype(float32) * scale

3. binary_code(vec)
   원소가 0보다 크면 1, 아니면 0인 uint8 배열.

4. hamming(a, b)
   두 0/1 배열에서 값이 다른 위치 수.

5. filtered_search(vectors, metadata, query_vec, k=5, where=None, strategy="pre")
   벡터 내적으로 top-k 를 찾되 메타데이터 필터를 적용합니다.
   - where: {필드: 값}. 메타데이터 값이 리스트면 '값이 리스트에 포함'이면 만족.
   - strategy="pre": 필터를 만족하는 후보만 골라 top-k (사전 필터)
   - strategy="post": 전체 top-k 를 뽑은 뒤 필터 (사후 필터, 결과가 k보다 적을 수 있음)
   - strategy="over": 전체 top-(k*10) 을 뽑은 뒤 필터해 top-k (오버샘플)
   - 그 밖의 strategy 는 ValueError
   - 점수가 같으면 인덱스가 작은 쪽이 앞, 반환은 int 리스트.
"""

import numpy as np
from hublab import embed


def quantize_int8(vec):
    vec = np.asarray(vec, dtype=np.float32)
    scale = float(np.max(np.abs(vec)) / 127.0)
    if scale == 0:
        return np.zeros(len(vec), dtype=np.int8), 1.0
    return np.clip(np.round(vec / scale), -127, 127).astype(np.int8), scale


def dequantize_int8(codes, scale: float):
    return np.asarray(codes, dtype=np.float32) * np.float32(scale)


def binary_code(vec):
    return (np.asarray(vec) > 0).astype(np.uint8)


def hamming(a, b) -> int:
    return int(np.count_nonzero(np.asarray(a) != np.asarray(b)))


def _matches(meta: dict, where: dict) -> bool:
    for key, value in where.items():
        found = meta.get(key)
        if isinstance(found, list):
            if value not in found:
                return False
        elif found != value:
            return False
    return True


def filtered_search(vectors, metadata: list[dict], query_vec, k: int = 5, where: dict | None = None, strategy: str = "pre") -> list[int]:
    if strategy not in ("pre", "post", "over"):
        raise ValueError("strategy 는 pre, post, over 중 하나여야 합니다")
    vectors = np.asarray(vectors)
    q = np.asarray(query_vec)
    where = where or {}

    def ids_matching(indices):
        return [int(i) for i in indices if _matches(metadata[i], where)]

    if strategy == "pre":
        candidates = [i for i, meta in enumerate(metadata) if _matches(meta, where)]
        if not candidates or k <= 0:
            return []
        scores = vectors[candidates] @ q
        order = np.argsort(-scores, kind="stable")[:k]
        return [int(candidates[i]) for i in order]

    pool = np.argsort(-(vectors @ q), kind="stable")
    if strategy == "post":
        pool = pool[:k]
    else:
        pool = pool[: k * 10]
    return ids_matching(pool)[:k]


if __name__ == "__main__":
    vecs = np.array([[1.0, 0.0], [0.0, 1.0]])
    meta = [{"tenant": "A"}, {"tenant": "B"}]
    print("pre:", filtered_search(vecs, meta, np.array([1.0, 0.0]), 2, {"tenant": "A"}))

    # ------------------------------------------------------------------ 자가 채점
    # 1) int8
    v = np.array([0.0, 1.0, -0.5, 0.25], dtype=np.float32)
    codes, scale = quantize_int8(v)
    assert codes.dtype == np.int8 and codes.max() == 127 and codes.min() == -64, codes
    assert np.max(np.abs(dequantize_int8(codes, scale) - v)) <= scale, "복원 오차는 scale 이하"
    z, zs = quantize_int8(np.zeros(3, dtype=np.float32))
    assert np.all(z == 0) and zs == 1.0, "영벡터 처리"

    # 2) binary / hamming
    bits = binary_code(np.array([1.0, -2.0, 0.0, 3.0]))
    assert np.array_equal(bits, [1, 0, 0, 1]), bits
    assert hamming(np.array([1, 0, 1, 1]), np.array([1, 1, 0, 1])) == 2, "다른 위치 2개"
    assert hamming(bits, bits) == 0, "같으면 0"

    # 3) 필터 전략 — 상위 5개는 모두 tenant B, tenant A는 그 아래에 있다
    scores = np.array([1.0, 0.95, 0.9, 0.85, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3])
    vectors = np.stack([s * np.array([1.0, 0.0]) + np.array([0.0, 1e-6]) for s in scores])
    meta = [{"tenant": "B" if i < 5 else "A", "acl": ["legal"] if i % 2 == 0 else ["support"]} for i in range(10)]
    q = np.array([1.0, 0.0])

    post = filtered_search(vectors, meta, q, k=5, where={"tenant": "A"}, strategy="post")
    assert post == [], f"사후 필터는 상위 5개가 모두 B라 결과가 빈다: {post}"
    over = filtered_search(vectors, meta, q, k=5, where={"tenant": "A"}, strategy="over")
    assert over == [5, 6, 7, 8, 9], f"오버샘플은 A 상위 5개를 찾는다: {over}"
    pre = filtered_search(vectors, meta, q, k=5, where={"tenant": "A"}, strategy="pre")
    assert pre == [5, 6, 7, 8, 9], f"사전 필터도 같은 결과: {pre}"
    assert filtered_search(vectors, meta, q, k=5, where={"tenant": "A"}, strategy="pre")[0] == 5, "점수 순"
    assert filtered_search(vectors, meta, q, k=2, where={"tenant": "A"}, strategy="pre") == [5, 6], "k 를 지킵니다"
    legal = filtered_search(vectors, meta, q, k=3, where={"tenant": "A", "acl": "legal"}, strategy="pre")
    assert legal == [6, 8], f"리스트 acl 은 포함으로 비교: {legal}"
    assert filtered_search(vectors, meta, q, k=5, where={"tenant": "C"}, strategy="pre") == [], "후보 없음"
    assert len(filtered_search(vectors, meta, q, k=3, where=None, strategy="pre")) == 3, "where 가 없으면 전체"
    try:
        filtered_search(vectors, meta, q, k=3, strategy="bad")
    except ValueError:
        pass
    else:
        raise AssertionError("알 수 없는 strategy 는 ValueError")

    # 실제 임베딩에서도 동작
    docs = embed.encode(["반품은 7일 이내입니다.", "배송비는 6,000원입니다.", "환불은 3일 이내입니다."], backend="hash")
    md = [{"tenant": "A"}, {"tenant": "B"}, {"tenant": "A"}]
    got = filtered_search(docs, md, docs[0], k=3, where={"tenant": "A"}, strategy="pre")
    assert all(md[i]["tenant"] == "A" for i in got) and 0 in got, got

    print("✅ 모든 테스트 통과!")
