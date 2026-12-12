"""dense·BM25·RRF 하이브리드를 질의 유형별로 평가한다.

dense 는 결정적 해시 임베딩과 동의어 확장 목을 쓴다.
BM25 는 원 질의 토큰만 본다. RRF 가 두 장점을 합치는지 확인한다.
"""

import math
import re

import numpy as np
from hublab import embed

TOKEN = re.compile(r"[0-9a-z가-힣]+(?:-[0-9a-z가-힣]+)*")

DOCS = [
    ("doc-0", "주문 HB-2026-01 반품 상태는 검수 중입니다."),
    ("doc-1", "반품 배송비는 왕복 6,000원입니다."),
    ("doc-2", "환불은 검수 후 3일 이내에 처리됩니다."),
    ("doc-3", "오류 코드 E4021 결제 승인 실패입니다."),
    ("doc-4", "교환은 14일 이내에 가능합니다."),
    ("doc-5", "배송이 지연되면 보통 2일 더 걸립니다."),
    ("doc-6", "RTX-5090 그래픽카드 재고가 있습니다."),
]
IDS = [d[0] for d in DOCS]
tokenized = [TOKEN.findall(d[1].lower()) for d in DOCS]
vectors = embed.encode([d[1] for d in DOCS], backend="hash")

SYNONYMS = {
    "돌려받": "환불 처리",
    "택배": "배송",
    "늦어": "지연",
    "그래픽카드": "RTX-5090",
}


def expand(query):
    extra = [word for key, word in SYNONYMS.items() if key in query]
    return query + (" " + " ".join(extra) if extra else "")


def dense_scores(query):
    vec = embed.encode(expand(query), kind="query", backend="hash")[0]
    return {doc_id: float(vectors[i] @ vec) for i, doc_id in enumerate(IDS)}


def bm25_scores(query):
    n = len(tokenized)
    avgdl = sum(len(d) for d in tokenized) / n
    scores = {doc_id: 0.0 for doc_id in IDS}
    for term in TOKEN.findall(query.lower()):
        df = sum(1 for d in tokenized if term in d)
        if df == 0:
            continue
        idf = math.log(1 + (n - df + 0.5) / (df + 0.5))
        for i, doc in enumerate(tokenized):
            tf = doc.count(term)
            if tf:
                norm = 1.5 * (1 - 0.75 + 0.75 * len(doc) / avgdl)
                scores[IDS[i]] += idf * tf * 2.5 / (tf + norm)
    return scores


def ranking(scores):
    # 0점(매칭 없음) 문서는 순위에 넣지 않는다. RRF가 무관한 문서를 끌어오지 않게 한다.
    return sorted((doc for doc, score in scores.items() if score > 0), key=lambda doc: (-scores[doc], doc))


def rrf(rankings, k=60):
    fused: dict[str, float] = {}
    for r in rankings:
        for rank_no, doc in enumerate(r, start=1):
            fused[doc] = fused.get(doc, 0.0) + 1.0 / (k + rank_no)
    return ranking(fused)


QUERIES = [
    {"q": "HB-2026-01", "type": "exact", "rel": {"doc-0"}},
    {"q": "E4021", "type": "exact", "rel": {"doc-3"}},
    {"q": "RTX-5090", "type": "exact", "rel": {"doc-6"}},
    {"q": "돈은 언제 돌려받나요", "type": "paraphrase", "rel": {"doc-2"}},
    {"q": "택배가 늦어요", "type": "paraphrase", "rel": {"doc-5"}},
    {"q": "HB-2026-01 반품", "type": "mixed", "rel": {"doc-0", "doc-1"}},
]


def metrics(scores_fn, k=3):
    recalls, mrrs = [], []
    for item in QUERIES:
        ranked = ranking(scores_fn(item["q"]))[:k]
        hits = set(ranked) & item["rel"]
        recalls.append(len(hits) / len(item["rel"]))
        mrr = 0.0
        for rank_no, doc in enumerate(ranked, start=1):
            if doc in item["rel"]:
                mrr = 1.0 / rank_no
                break
        mrrs.append(mrr)
    return np.mean(recalls), np.mean(mrrs)


def hybrid_scores(query):
    fused = rrf([ranking(dense_scores(query)), ranking(bm25_scores(query))])
    return {doc: 1.0 / (1 + i) for i, doc in enumerate(fused)}


print(f"{'type':<12}{'retriever':<8}{'recall@3':>10}{'MRR':>8}")
for qtype in ("exact", "paraphrase", "mixed"):
    subset = [x for x in QUERIES if x["type"] == qtype]
    for name, fn in (("dense", dense_scores), ("BM25", bm25_scores), ("RRF", hybrid_scores)):
        recalls, mrrs = [], []
        for item in subset:
            ranked = ranking(fn(item["q"]))[:3]
            hits = set(ranked) & item["rel"]
            recalls.append(len(hits) / len(item["rel"]))
            mrr = 0.0
            for rank_no, doc in enumerate(ranked, start=1):
                if doc in item["rel"]:
                    mrr = 1.0 / rank_no
                    break
            mrrs.append(mrr)
        print(f"{qtype:<12}{name:<8}{np.mean(recalls):>10.3f}{np.mean(mrrs):>8.3f}")

print("\n[질의별 RRF 상위 3]")
for item in QUERIES:
    print(f"  {item['q']:<24} → {ranking(hybrid_scores(item['q']))[:3]}  (정답 {sorted(item['rel'])})")

print("""
[읽을 것]
 - exact 질의는 BM25 가 식별자를 정확히 맞히고 dense 도 문자 겹침으로 일부 잡는다.
 - paraphrase 질의는 동의어 확장을 거친 dense 가 강하고, 원 질의만 보는 BM25 는 약하다.
   (여기서 dense 는 설명을 위한 결정적 목 확장을 사용한다.)
 - RRF 는 두 유형 모두에서 상위권을 유지한다. 한 검색이 놓친 정답을 다른 검색이 보완한다.
 - 실제 모델에서는 dense 가 더 강하지만, 정확 토큰에서 BM25 가 여전히 필요한 경우가 많다.
 - 전체 평균만 보지 말고 유형별로 나눠야 튜닝 방향이 보인다.""")
