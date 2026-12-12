"""실습: 청킹·검색·융합·인용 검증

1. chunk_sentences(sentences, max_chars, overlap_sentences=0) -> list[str]
2. rank_chunks(query, chunks, k=3) -> list[tuple[int, float]]
3. rrf(rankings, k=60) -> list[int]
4. extract_citations(answer) -> list[int]
"""

import re

import numpy as np

from hublab import embed


def chunk_sentences(sentences, max_chars, overlap_sentences=0):
    chunks, current = [], []
    for sentence in sentences:
        if current and len(" ".join(current + [sentence])) > max_chars:
            chunks.append(" ".join(current))
            current = current[-overlap_sentences:] if overlap_sentences else []
            if current and len(" ".join(current + [sentence])) > max_chars:
                current = []
        current.append(sentence)
    if current:
        chunks.append(" ".join(current))
    return chunks


def rank_chunks(query, chunks, k=3):
    if not chunks:
        return []
    vectors = embed.encode(chunks, backend="hash")
    q = embed.encode(query, kind="query", backend="hash")
    scores = vectors @ q[0]
    order = sorted(range(len(chunks)), key=lambda i: (-float(scores[i]), i))[:k]
    return [(i, float(scores[i])) for i in order]


def rrf(rankings, k=60):
    scores = {}
    for ranking in rankings:
        for rank, idx in enumerate(ranking):
            scores[idx] = scores.get(idx, 0.0) + 1.0 / (k + rank + 1)
    return sorted(scores, key=lambda i: (-scores[i], i))


def extract_citations(answer):
    seen, out = set(), []
    for value in re.findall(r"\[(\d+)\]", answer):
        number = int(value)
        if number not in seen:
            seen.add(number)
            out.append(number)
    return out


if __name__ == "__main__":
    print(chunk_sentences(["A" * 30, "B" * 30, "C" * 30], 70, 1))
    print(rank_chunks("환불", ["환불은 7일 이내", "배송은 2일"], k=2))

# ------------------------------------------------------------------ 자가 채점
_s = ["A" * 30, "B" * 30, "C" * 30]
_c = chunk_sentences(_s, max_chars=70, overlap_sentences=1)
assert len(_c) == 2, f"chunk_sentences: 30+30 은 70 이내, C 는 새 청크 (현재 {len(_c)}개)"
assert _c[0] == " ".join(_s[:2]), "chunk_sentences: 첫 청크는 A+B"
assert _c[1] == " ".join(_s[1:]), "chunk_sentences: 둘째 청크는 겹침 B + C"
assert chunk_sentences(_s, 70, 0)[1] == _s[2], "chunk_sentences: overlap 0 이면 C 만"
assert chunk_sentences(["X" * 100], 50) == ["X" * 100], "chunk_sentences: 긴 문장은 단독 청크"
assert chunk_sentences([], 50) == [], "chunk_sentences: 빈 입력은 빈 리스트"

_docs = ["환불은 7일 이내 처리됩니다", "배송은 2일 걸립니다", "교환은 7일 이내 가능합니다"]
_r = rank_chunks("환불 처리", _docs, k=2)
assert len(_r) == 2 and _r[0][0] == 0, "rank_chunks: '환불' 질의는 첫 문서가 1위"
assert all(_r[i][1] >= _r[i + 1][1] for i in range(len(_r) - 1)), "rank_chunks: 점수 내림차순"
assert rank_chunks("배송", _docs, k=1)[0][0] == 1, "rank_chunks: '배송' 질의는 두 번째 문서"
assert rank_chunks("없는말", [], k=3) == [], "rank_chunks: 빈 문서는 빈 리스트"

_fused = rrf([[0, 1, 2], [1, 0, 2]])
assert _fused == [0, 1, 2], f"rrf: 0과 1은 동점, id 순 (현재 {_fused})"
_fused2 = rrf([[2, 1, 0], [2, 0, 1]])
assert _fused2[0] == 2, "rrf: 두 순위 모두 1위인 2가 최종 1위"
assert rrf([]) == [], "rrf: 빈 입력은 빈 리스트"

assert extract_citations("근거는 [2]와 [1]입니다. 다시 [2].") == [2, 1], "extract_citations: 등장 순서, 중복 제거"
assert extract_citations("인용이 없습니다") == [], "extract_citations: 없으면 빈 리스트"

print("✅ 모든 테스트 통과!")
