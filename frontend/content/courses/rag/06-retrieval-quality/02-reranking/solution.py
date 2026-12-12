"""실습: 상호작용 특징 리랭커와 nDCG — 정답"""

import math
import re

TOKEN = re.compile(r"[0-9a-z가-힣]+(?:-[0-9a-z가-힣]+)*")


def tokenize(text: str) -> list[str]:
    return TOKEN.findall(text.lower())


def cross_score(query: str, doc: str) -> float:
    q, d = tokenize(query), tokenize(doc)
    if not q:
        return 0.0
    coverage = len(set(q) & set(d)) / len(set(q))
    q_bigrams = set(zip(q, q[1:]))
    d_bigrams = set(zip(d, d[1:]))
    bigram = len(q_bigrams & d_bigrams) / max(len(q_bigrams), 1)
    exact = 1.0 if query.lower() in doc.lower() else 0.0
    return 0.5 * coverage + 0.3 * bigram + 0.2 * exact


def rerank(query: str, docs: list[tuple[str, str]], top_k: int = 3) -> list[tuple[str, float]]:
    scored = [(doc_id, cross_score(query, text)) for doc_id, text in docs]
    scored.sort(key=lambda row: -row[1])  # 안정 정렬: 동점이면 원래 순서
    return scored[:top_k]


def ndcg_at_k(ranked: list[str], relevant: set[str], k: int) -> float:
    dcg = sum(1 / math.log2(i + 2) for i, doc in enumerate(ranked[:k]) if doc in relevant)
    ideal = sum(1 / math.log2(i + 2) for i in range(min(len(relevant), k)))
    return dcg / ideal if ideal else 0.0


if __name__ == "__main__":
    docs = [("d1", "반품 7일 이내 신청"), ("d2", "반품 배송비 6000원")]
    print(cross_score("반품 7일", docs[0][1]))
    print(rerank("반품 7일", docs))
    print(ndcg_at_k(["d1", "d2"], {"d1"}, 2))

    # ------------------------------------------------------------------ 자가 채점
    assert tokenize("E4021, HB-2026-01") == ["e4021", "hb-2026-01"], tokenize("E4021, HB-2026-01")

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
