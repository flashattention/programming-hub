"""골든셋으로 검색 recall·MRR·인용 정확도·기권을 평가한다."""

import math
import re

CHUNKS = {
    "return#c1": "반품은 수령 후 7일 이내에 가능합니다.",
    "shipping#c1": "배송비는 6,000원이며 3만 원 이상 구매 시 무료입니다.",
    "warranty#c1": "충전기 보증 기간은 구매일로부터 12개월입니다.",
    "ticket#c1": "고객이 충전기 발열을 신고했습니다.",
}

GOLDEN = [
    {"q": "반품 기간", "relevant": {"return#c1"}, "answerable": True},
    {"q": "배송비 무료 조건", "relevant": {"shipping#c1"}, "answerable": True},
    {"q": "보증 기간", "relevant": {"warranty#c1"}, "answerable": True},
    {"q": "재고 수량", "relevant": set(), "answerable": False},
]


def tokens(text):
    return [w for w in re.findall(r"[0-9A-Za-z가-힣]+", text.lower()) if len(w) >= 2]


def bm25(query, items):
    q = set(tokens(query))
    docs = [tokens(text) for text in items.values()]
    n = len(docs)
    avgdl = sum(len(d) for d in docs) / max(n, 1)
    scores = {}
    for (cid, _), doc_tokens in zip(items.items(), docs):
        dl = len(doc_tokens)
        score = 0.0
        for term in q:
            tf = doc_tokens.count(term)
            if not tf:
                continue
            df = sum(1 for d in docs if term in d)
            idf = math.log(1 + (n - df + 0.5) / (df + 0.5))
            score += idf * (tf * 2.5) / (tf + 1.5 * (1 - 0.75 + 0.75 * dl / max(avgdl, 1e-9)))
        scores[cid] = score
    return sorted(scores.items(), key=lambda pair: (-pair[1], pair[0]))


def recall_at_k(ranked, relevant, k):
    if not relevant:
        return None
    return len(set(ranked[:k]) & relevant) / len(relevant)


def mrr(ranked, relevant):
    for rank, cid in enumerate(ranked, start=1):
        if cid in relevant:
            return 1.0 / rank
    return 0.0


def run(item):
    ranked = bm25(item["q"], CHUNKS)
    ids = [cid for cid, _ in ranked]
    top_score = ranked[0][1] if ranked else 0.0
    if not item["answerable"] or top_score < 0.5:
        return {"ranked": ids, "answer": "모르겠습니다.", "citations": []}
    cid = ids[0]
    return {
        "ranked": ids,
        "answer": f"{CHUNKS[cid]} [{cid}]",
        "citations": [cid],
    }


rows = []
for item in GOLDEN:
    result = run(item)
    recall = recall_at_k(result["ranked"], item["relevant"], 3)
    reciprocal = mrr(result["ranked"], item["relevant"])
    citation_ok = all(cid in result["ranked"] for cid in result["citations"])
    abstained = result["answer"].startswith("모르겠습니다")
    rows.append((item, result, recall, reciprocal, citation_ok, abstained))

print("[1] 질문별 결과")
for item, result, recall, reciprocal, citation_ok, abstained in rows:
    print(f"  {item['q']:<12} recall@3={recall} MRR={reciprocal:.3f} "
          f"citation={citation_ok} abstain={abstained}")
    print(f"    top={result['ranked'][:3]}")

answerable = [row for row in rows if row[0]["answerable"]]
unanswerable = [row for row in rows if not row[0]["answerable"]]
print("\n[2] 요약")
print(f"  recall@3 평균: {sum(r for _, _, r, _, _, _ in answerable) / len(answerable):.3f}")
print(f"  MRR 평균: {sum(m for _, _, _, m, _, _ in answerable) / len(answerable):.3f}")
print(f"  인용 정확도: {sum(c for _, _, _, _, c, _ in rows) / len(rows):.3f}")
print(f"  기권 정확도: {sum(a for _, _, _, _, _, a in unanswerable) / len(unanswerable):.3f}")

print("\n[3] 읽을 것")
print("  - 검색 recall과 인용 정확도는 별개다. 검색이 맞아도 인용이 틀릴 수 있다.")
print("  - 답할 수 없는 질문에는 기권해야 한다. 기권 정확도를 따로 측정한다.")
print("  - 골든셋은 실제 질문 로그로 계속 키운다.")
print("  - 이 예제의 점수는 작은 코퍼스 설명용이다. 실제 시스템은 더 큰 골든셋으로 평가한다.")
