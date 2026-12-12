"""사내 문서 Q&A 파이프라인: 청킹 → BM25 + 벡터 → RRF → 인용 답변."""

import math
import re

from hublab import embed, llm

DOCS = {
    "policy-return": (
        "반품은 수령 후 7일 이내에 가능합니다. "
        "상품이 손상된 경우 별도 접수 후 교환할 수 있습니다. "
        "반품 배송비는 고객 부담입니다."
    ),
    "policy-shipping": (
        "배송비는 6,000원이며 3만 원 이상 구매 시 무료입니다. "
        "제주·도서산간 지역은 추가 배송비가 발생합니다. "
        "평균 배송 기간은 2~3일입니다."
    ),
    "faq-warranty": (
        "충전기 보증 기간은 구매일로부터 12개월입니다. "
        "보증 수리는 영수증이 필요합니다. "
        "임의 분해 시 보증이 제한됩니다."
    ),
}


def chunk_text(text, size=20, overlap=5):
    words = text.split()
    chunks = []
    step = max(1, size - overlap)
    for start in range(0, len(words), step):
        piece = words[start : start + size]
        if not piece:
            break
        chunks.append(" ".join(piece))
        if start + size >= len(words):
            break
    return chunks


def tokenize(text):
    return re.findall(r"[0-9A-Za-z가-힣]+", text.lower())


chunks = []
for doc_id, text in DOCS.items():
    for i, piece in enumerate(chunk_text(text), start=1):
        chunks.append({"id": f"{doc_id}#c{i}", "doc_id": doc_id, "text": piece})


def bm25_scores(query, items, k1=1.5, b=0.75):
    q = set(tokenize(query))
    docs = [tokenize(item["text"]) for item in items]
    n = len(docs)
    avgdl = sum(len(d) for d in docs) / max(n, 1)
    scores = []
    for tokens in docs:
        dl = len(tokens)
        score = 0.0
        for term in q:
            tf = tokens.count(term)
            if tf == 0:
                continue
            df = sum(1 for d in docs if term in d)
            idf = math.log(1 + (n - df + 0.5) / (df + 0.5))
            score += idf * (tf * (k1 + 1)) / (tf + k1 * (1 - b + b * dl / max(avgdl, 1e-9)))
        scores.append(score)
    return scores


def vector_scores(query, items):
    q = embed.encode(query, kind="query", backend="hash")[0]
    doc_vecs = embed.encode([item["text"] for item in items], backend="hash")
    return doc_vecs @ q


def rrf(rankings, k=60):
    scores = {}
    for ranking in rankings:
        for rank, item_id in enumerate(ranking, start=1):
            scores[item_id] = scores.get(item_id, 0.0) + 1.0 / (k + rank)
    return sorted(scores.items(), key=lambda pair: (-pair[1], pair[0]))


query = "반품은 며칠 이내이고 배송비는 얼마인가요?"

bm25 = bm25_scores(query, chunks)
vec = vector_scores(query, chunks)
bm25_rank = [chunks[i]["id"] for i in sorted(range(len(chunks)), key=lambda i: (-bm25[i], i))][:5]
vec_rank = [chunks[i]["id"] for i in sorted(range(len(chunks)), key=lambda i: (-vec[i], i))][:5]
fused = rrf([bm25_rank, vec_rank])[:3]

by_id = {chunk["id"]: chunk for chunk in chunks}
context = "\n".join(f"[{cid}] {by_id[cid]['text']}" for cid, _ in fused)

print("[1] 청크 수:", len(chunks))
print("[2] BM25 상위:", bm25_rank)
print("[3] 벡터 상위:", vec_rank)
print("[4] RRF 상위:", [cid for cid, _ in fused])
print("\n[5] 컨텍스트")
print(context)

answer = llm.chat(
    f"질문: {query}\n컨텍스트:\n{context}",
    system="컨텍스트에 근거해서만 답하고 문장마다 [청크ID]를 붙인다.",
    mock="반품은 수령 후 7일 이내에 가능합니다 [{}]. 배송비는 6,000원이며 3만 원 이상 구매 시 무료입니다 [{}].".format(
        fused[0][0], fused[1][0] if len(fused) > 1 else fused[0][0]
    ),
).text

print("\n[6] 답변")
print(answer)

print("\n[7] 읽을 것")
print("  - BM25는 '반품', '배송비' 같은 정확한 단어를 잡는다.")
print("  - 벡터는 표현이 달라도 의미가 가까운 청크를 보완한다.")
print("  - RRF는 두 순위를 합쳐 한쪽 편향을 줄인다.")
print("  - 답변의 [청크ID]는 실제 컨텍스트에 존재해야 한다.")
