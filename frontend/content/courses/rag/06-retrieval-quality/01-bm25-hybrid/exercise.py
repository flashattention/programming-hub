"""실습: 역색인 BM25와 RRF

1. tokenize(text) -> list[str]
   - 소문자로 바꾸고 `[0-9a-z가-힣]+` 토큰을 찾는다.
   - 하이픈으로 이어진 토큰은 하나로 유지한다: "hb-2026-01" → ["hb-2026-01"]

2. build_index(tokenized) -> dict[str, dict[int, int]]
   - term -> {문서 인덱스: tf}

3. bm25_scores(tokenized, query, k1=1.5, b=0.75) -> np.ndarray
   - IDF = ln(1 + (N - df + 0.5) / (df + 0.5))
   - norm = k1 * (1 - b + b * dl / avgdl)
   - 점수 += IDF * tf * (k1 + 1) / (tf + norm)
   - 문서 수만큼 float 배열을 돌려준다. 없는 단어는 건너뛴다.

4. rrf(rankings, k=60) -> list[int]
   - rankings: 문서 인덱스의 순위 목록들.
   - 각 순위(1부터)에 1/(k+rank)를 더한다.
   - 합 내림차순, 동점이면 인덱스 오름차순.

힌트: math.log, collections.Counter, np.zeros 를 사용합니다.
"""

import math
import re

import numpy as np

TOKEN = re.compile(r"[0-9a-z가-힣]+(?:-[0-9a-z가-힣]+)*")


def tokenize(text: str) -> list[str]:
    # TODO: 소문자화 후 TOKEN.findall
    return []


def build_index(tokenized: list[list[str]]) -> dict[str, dict[int, int]]:
    # TODO: term -> {doc_index: tf}
    return {}


def bm25_scores(tokenized: list[list[str]], query: str, k1: float = 1.5, b: float = 0.75) -> np.ndarray:
    # TODO: IDF, TF 포화, 길이 정규화
    return np.zeros(len(tokenized), dtype=np.float32)


def rrf(rankings: list[list[int]], k: int = 60) -> list[int]:
    # TODO: 순위 기반 점수 합산
    return []


if __name__ == "__main__":
    print(tokenize("HB-2026-01 반품은 7일 이내"))
    docs = [tokenize("반품은 7일 이내"), tokenize("반품 배송비 6000원")]
    print(build_index(docs))
    print(bm25_scores(docs, "반품 7일"))
    print(rrf([[0, 1, 2], [2, 0, 1]]))

    # ------------------------------------------------------------------ 자가 채점
    assert tokenize("HB-2026-01 반품은") == ["hb-2026-01", "반품은"], f"HB-2026-01은 하나의 토큰, 반품은은 소문자 토큰이어야 합니다: {tokenize('HB-2026-01 반품은')}"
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
