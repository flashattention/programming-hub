"""실습: 상호작용 특징 리랭커와 nDCG

1. tokenize(text) -> list[str]
   - 소문자, `[0-9a-z가-힣]+`, 하이픈 연결 유지.

2. cross_score(query, doc) -> float
   - coverage = |질의 토큰 ∩ 문서 토큰| / |질의 토큰|
   - bigram  = |질의 바이그램 ∩ 문서 바이그램| / |질의 바이그램|
   - exact   = 질의 문자열이 문서에 그대로 있으면 1, 아니면 0
   - score = 0.5*coverage + 0.3*bigram + 0.2*exact
   - 빈 질의는 0.0

3. rerank(query, docs, top_k=3) -> list[(doc_id, score)]
   - docs: [(doc_id, text), ...]
   - 점수 내림차순. 점수가 같으면 원래 순서를 유지한다(안정 정렬).

4. ndcg_at_k(ranked, relevant, k) -> float
   - DCG = Σ 1/log2(i+2) (i는 0부터, 상위 k개 중 relevant만)
   - IDCG = Σ 1/log2(i+2) (i는 0..min(len(relevant), k)-1)
   - IDCG가 0이면 0.0

힌트: set(zip(tokens, tokens[1:])), math.log2, sorted(key=lambda ...) 를 사용합니다.
"""

import math
import re

TOKEN = re.compile(r"[0-9a-z가-힣]+(?:-[0-9a-z가-힣]+)*")


def tokenize(text: str) -> list[str]:
    # TODO
    return []


def cross_score(query: str, doc: str) -> float:
    # TODO: coverage, bigram, exact
    return 0.0


def rerank(query: str, docs: list[tuple[str, str]], top_k: int = 3) -> list[tuple[str, float]]:
    # TODO: 점수 계산 후 안정 정렬
    return []


def ndcg_at_k(ranked: list[str], relevant: set[str], k: int) -> float:
    # TODO: DCG / IDCG
    return 0.0


if __name__ == "__main__":
    docs = [("d1", "반품 7일 이내 신청"), ("d2", "반품 배송비 6000원")]
    print(cross_score("반품 7일", docs[0][1]))
    print(rerank("반품 7일", docs))
    print(ndcg_at_k(["d1", "d2"], {"d1"}, 2))

    # ------------------------------------------------------------------ 자가 채점
    assert tokenize("E4021, HB-2026-01") == ["e4021", "hb-2026-01"], f"E4021과 HB-2026-01이 각각 하나의 토큰이어야 합니다: {tokenize('E4021, HB-2026-01')}"

    docs = [
        ("doc-0", "반품 7일 이내 신청"),
        ("doc-1", "반품 배송비 6000원"),
        ("doc-2", "교환 14일 이내 가능"),
        ("doc-3", "오류 코드 E4021 결제 실패"),
    ]
    s0 = cross_score("반품 7일", docs[0][1])
    s1 = cross_score("반품 7일", docs[1][1])
    assert s0 > s1, f"두 토큰이 모두 맞는 문서가 위: {s0}, {s1}"
    assert cross_score("E4021", docs[3][1]) > cross_score("E4021", docs[0][1]), "식별자 정확 매칭"
    assert cross_score("", docs[0][1]) == 0.0, "빈 질의는 0"

    ranked = rerank("반품 7일", docs, top_k=2)
    assert [doc for doc, _ in ranked] == ["doc-0", "doc-1"], f"리랭킹 순서: {ranked}"
    assert len(ranked) == 2, "top_k 를 지켜야 합니다"
    assert ranked[0][1] == 1.0, f"coverage+bigram+exact = 1.0: {ranked[0]}"

    tie_docs = [("first", "반품"), ("second", "반품")]
    tie = rerank("반품", tie_docs, top_k=2)
    assert [doc for doc, _ in tie] == ["first", "second"], f"동점이면 원래 순서: {tie}"
    assert rerank("반품", [], top_k=3) == [], "빈 후보"

    assert abs(ndcg_at_k(["a", "b", "c"], {"a", "c"}, 3) - 0.9197) < 1e-3, ndcg_at_k(["a", "b", "c"], {"a", "c"}, 3)
    assert ndcg_at_k(["a"], {"a"}, 1) == 1.0, "1등이 정답이면 1.0"
    assert ndcg_at_k(["b", "a"], {"a"}, 2) == 1 / math.log2(3), "2등 정답"
    assert ndcg_at_k(["a"], set(), 1) == 0.0, "정답이 없으면 0"

    print("✅ 모든 테스트 통과!")
