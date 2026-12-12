"""실습: 역색인 BM25와 RRF — 정답"""

import math
import re

import numpy as np

TOKEN = re.compile(r"[0-9a-z가-힣]+(?:-[0-9a-z가-힣]+)*")


def tokenize(text: str) -> list[str]:
    return TOKEN.findall(text.lower())


def build_index(tokenized: list[list[str]]) -> dict[str, dict[int, int]]:
    index: dict[str, dict[int, int]] = {}
    for doc_i, tokens in enumerate(tokenized):
        for term in set(tokens):
            index.setdefault(term, {})[doc_i] = tokens.count(term)
    return index


def bm25_scores(tokenized: list[list[str]], query: str, k1: float = 1.5, b: float = 0.75) -> np.ndarray:
    n = len(tokenized)
    scores = np.zeros(n, dtype=np.float32)
    if n == 0:
        return scores
    avgdl = sum(len(d) for d in tokenized) / n
    index = build_index(tokenized)
    for term in tokenize(query):
        postings = index.get(term)
        if not postings:
            continue
        df = len(postings)
        idf = math.log(1 + (n - df + 0.5) / (df + 0.5))
        for doc_i, tf in postings.items():
            norm = k1 * (1 - b + b * len(tokenized[doc_i]) / avgdl)
            scores[doc_i] += idf * tf * (k1 + 1) / (tf + norm)
    return scores


def rrf(rankings: list[list[int]], k: int = 60) -> list[int]:
    scores: dict[int, float] = {}
    for ranking in rankings:
        for rank, doc in enumerate(ranking, start=1):
            scores[doc] = scores.get(doc, 0.0) + 1.0 / (k + rank)
    return sorted(scores, key=lambda doc: (-scores[doc], doc))


if __name__ == "__main__":
    print(tokenize("HB-2026-01 반품은 7일 이내"))
    docs = [tokenize("반품은 7일 이내"), tokenize("반품 배송비 6000원")]
    print(build_index(docs))
    print(bm25_scores(docs, "반품 7일"))
    print(rrf([[0, 1, 2], [2, 0, 1]]))

    # ------------------------------------------------------------------ 자가 채점
    assert tokenize("HB-2026-01 반품은") == ["hb-2026-01", "반품은"], tokenize("HB-2026-01 반품은")
    assert tokenize("E4021, 결제 실패!") == ["e4021", "결제", "실패"], "구두점은 분리"

    docs = [tokenize(t) for t in [
        "반품 반품 반품 반품 처리 규정",
        "반품 처리 규정",
        "교환 처리 규정",
        "오류 코드 E4021 결제 실패",
    ]]
    index = build_index(docs)
    assert index["반품"] == {0: 4, 1: 1}, f"tf 집계: {index.get('반품')}"
    assert index["e4021"] == {3: 1}, "식별자 토큰 보존"

    scores = bm25_scores(docs, "E4021")
    assert scores.shape == (4,), "문서 수만큼 점수"
    assert scores[3] > 0 and np.count_nonzero(scores) == 1, f"희귀 토큰만 매칭: {scores}"

    scores = bm25_scores(docs, "반품 처리 규정")
    assert scores[0] > scores[1] > scores[2], f"반품이 있는 문서가 위: {scores}"
    repeat = bm25_scores(docs[:2], "반품")
    assert repeat[1] < repeat[0] < 4 * repeat[1], f"TF 포화로 4배보다 작아야 합니다: {repeat}"

    assert np.allclose(bm25_scores(docs, "없는단어"), 0.0), "없는 단어는 0"
    assert np.allclose(bm25_scores(docs, ""), 0.0), "빈 질의는 0"

    fused = rrf([[0, 1, 2], [2, 0, 1]])
    assert fused == [0, 2, 1], f"RRF 순위: {fused}"
    assert rrf([[5]]) == [5], "단일 결과"
    assert rrf([]) == [], "빈 입력"
    tie = rrf([[0], [1]])
    assert tie == [0, 1], f"동점이면 인덱스 오름차순: {tie}"

    print("✅ 모든 테스트 통과!")
