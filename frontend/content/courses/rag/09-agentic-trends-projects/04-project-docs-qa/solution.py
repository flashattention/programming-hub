"""실습: 청킹·BM25 점수·RRF 융합

1. chunk_text(text, size=20, overlap=5) -> list[str]
   공백으로 나눈 단어를 size 개씩 묶어 청크를 만든다.
   다음 청크는 overlap 개만큼 겹쳐 시작한다.
   step = max(1, size - overlap).
   마지막 조각이 size 보다 짧아도 포함하고, 끝에 도달하면 멈춘다.
   빈 텍스트는 빈 리스트.

2. bm25_scores(query, docs, k1=1.5, b=0.75) -> list[float]
   docs 는 문자열 리스트다. 각 문서의 BM25 점수를 docs 순서대로 돌려준다.
   토큰은 re.findall(r"[0-9A-Za-z가-힣]+", text.lower()) 로 만든다.
   idf = ln(1 + (N - df + 0.5) / (df + 0.5))
   score = sum(idf * tf*(k1+1) / (tf + k1*(1-b+b*dl/avgdl)))
   avgdl 은 문서 길이 평균, df 는 질의 term 을 포함한 문서 수.
   docs 가 비어 있으면 [].

3. rrf_fuse(rankings, k=60) -> list[tuple[str, float]]
   각 순위 목록의 1위부터 rank=1 로 두고, 문서마다 1/(k+rank)를 더한다.
   점수 내림차순, 동점이면 ID 오름차순. 점수는 소수점 여섯 자리 반올림.

힌트: math.log 로 idf 를 계산하고, tf 는 tokens.count(term) 로 구합니다.
"""

import math
import re


def _tokens(text: str) -> list[str]:
    return re.findall(r"[0-9A-Za-z가-힣]+", text.lower())


def chunk_text(text: str, size: int = 20, overlap: int = 5) -> list[str]:
    words = text.split()
    if not words:
        return []
    step = max(1, size - overlap)
    chunks = []
    for start in range(0, len(words), step):
        piece = words[start : start + size]
        if not piece:
            break
        chunks.append(" ".join(piece))
        if start + size >= len(words):
            break
    return chunks


def bm25_scores(query: str, docs: list[str], k1: float = 1.5, b: float = 0.75) -> list[float]:
    if not docs:
        return []
    q = set(_tokens(query))
    tokenized = [_tokens(doc) for doc in docs]
    n = len(tokenized)
    avgdl = sum(len(tokens) for tokens in tokenized) / n
    scores = []
    for tokens in tokenized:
        dl = len(tokens)
        score = 0.0
        for term in q:
            tf = tokens.count(term)
            if tf == 0:
                continue
            df = sum(1 for other in tokenized if term in other)
            idf = math.log(1 + (n - df + 0.5) / (df + 0.5))
            score += idf * (tf * (k1 + 1)) / (tf + k1 * (1 - b + b * dl / max(avgdl, 1e-9)))
        scores.append(score)
    return scores


def rrf_fuse(rankings: list[list[str]], k: int = 60) -> list[tuple[str, float]]:
    scores = {}
    for ranking in rankings:
        for rank, doc in enumerate(ranking, start=1):
            scores[doc] = scores.get(doc, 0.0) + 1.0 / (k + rank)
    result = [(doc, round(score, 6)) for doc, score in scores.items()]
    result.sort(key=lambda pair: (-pair[1], pair[0]))
    return result


if __name__ == "__main__":
    print(chunk_text("a b c d e f g", size=3, overlap=1))
    print(bm25_scores("apple", ["apple apple", "banana"]))
    print(rrf_fuse([["a", "b"], ["b", "c"]]))

    # ------------------------------------------------------------------ 자가 채점
    words = " ".join(f"w{i}" for i in range(10))
    assert chunk_text(words, size=3, overlap=1) == ["w0 w1 w2", "w2 w3 w4", "w4 w5 w6", "w6 w7 w8", "w8 w9"], "3개씩 1개 겹침"
    assert chunk_text("a b c", size=5, overlap=0) == ["a b c"], "size보다 짧으면 한 청크"
    assert chunk_text("", size=3, overlap=1) == [], "빈 텍스트"
    assert chunk_text("a b c d", size=2, overlap=2) == ["a b", "b c", "c d"], "overlap이 size 이상이면 한 단어씩 전진"

    scores = bm25_scores("apple", ["apple apple", "banana"])
    assert scores[0] > 0 and scores[1] == 0.0, f"apple 문서만 점수: {scores}"
    scores2 = bm25_scores("banana", ["apple apple", "banana"])
    assert scores2[0] == 0.0 and scores2[1] > 0, f"banana 문서만 점수: {scores2}"
    assert bm25_scores("", ["apple", "banana"]) == [0.0, 0.0], "빈 질의는 모두 0"
    assert bm25_scores("apple", []) == [], "문서가 없으면 빈 리스트"
    mixed = bm25_scores("apple", ["apple", "apple banana", "banana"])
    assert mixed[0] > mixed[2], f"apple이 많은 문서가 높다: {mixed}"

    assert rrf_fuse([["a", "b"], ["b", "c"]]) == [
        ("b", round(1 / 62 + 1 / 61, 6)),
        ("a", round(1 / 61, 6)),
        ("c", round(1 / 62, 6)),
    ], "RRF 순위"
    assert rrf_fuse([["a", "b"], ["b", "a"]], k=0) == [("a", 1.5), ("b", 1.5)], "동점이면 ID 순"
    assert rrf_fuse([["x"], ["x"]], k=0) == [("x", 2.0)], "중복은 합산"
    assert rrf_fuse([]) == [], "빈 입력"

    print("✅ 모든 테스트 통과!")
