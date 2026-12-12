"""문장 임베딩 검색: hublab.embed + BM25 비교.

FAQ 8개를 문장 임베딩으로 인코딩해 코사인 순위를 내고,
같은 질의를 BM25로 검색해 순위를 비교한다.
로컬 임베딩 모델이 없으면 해시 기반 백엔드로 떨어지며, 이때는 어휘 겹침만 잡는다.
"""

import re

import numpy as np
from hublab import embed

DOCS = [
    "환불은 결제 후 3일 안에 처리됩니다.",
    "반품 접수 후 수거까지 2일이 걸립니다.",
    "카드 승인이 중복되면 자동으로 취소됩니다.",
    "배송은 주문 후 1~2일 소요됩니다.",
    "포인트 결제는 1,000점부터 가능합니다.",
    "상담원 연결은 평일 9시부터 18시까지입니다.",
    "교환은 상품 수령 후 7일 이내에 신청할 수 있습니다.",
    "배송지 변경은 발송 전까지만 가능합니다.",
    "환불 금액이 잘못 청구되었습니다.",
]
QUERY = "환불은 얼마나 걸리나요"


def tokenize(text):
    """아주 단순한 규칙 토크나이저. 실제 한국어 검색은 형태소 분석기를 쓴다."""
    text = re.sub(r"[.,?!]", " ", text)
    out = []
    for w in text.split():
        for suf in ("입니다", "됩니다", "합니다", "까지", "부터", "은", "는", "이", "가", "을", "를", "의", "에", "후"):
            if w.endswith(suf) and len(w) > len(suf) + 1:
                w = w[: -len(suf)]
                break
        out.append(w)
    return out


def bm25(query, docs, k1=1.5, b=0.75):
    toks = [tokenize(d) for d in docs]
    N = len(toks)
    avgdl = sum(len(d) for d in toks) / N
    scores = np.zeros(N)
    for t in tokenize(query):
        df = sum(t in d for d in toks)
        if df == 0:
            continue
        idf = np.log(1 + (N - df + 0.5) / (df + 0.5))
        for i, d in enumerate(toks):
            f = d.count(t)
            if f:
                scores[i] += idf * f * (k1 + 1) / (f + k1 * (1 - b + b * len(d) / avgdl))
    return scores


print(f"임베딩 백엔드: {embed.backend()}")
D = embed.encode(DOCS)
Q = embed.encode(QUERY, kind="query")[0]
sims = D @ Q
emb_order = np.argsort(-sims)
bm_scores = bm25(QUERY, DOCS)
bm_order = np.argsort(-bm_scores)

print(f"\n질의: {QUERY}\n")
print("=== 문장 임베딩 순위 ===")
for rank, i in enumerate(emb_order, 1):
    print(f"  {rank}. {sims[i]:.3f}  {DOCS[i]}")

print("\n=== BM25 순위 ===")
for rank, i in enumerate(bm_order, 1):
    print(f"  {rank}. {bm_scores[i]:.3f}  {DOCS[i]}")

print("\n=== 비교 ===")
print("  임베딩 1위:", DOCS[emb_order[0]])
print("  BM25 1위  :", DOCS[bm_order[0]])
print("  두 방법의 상위 3개 집합이 같은가:", set(emb_order[:3]) == set(bm_order[:3]))
print("\n읽는 법: 임베딩은 '반품 처리 기간'처럼 단어가 다른 문서를 잡고, BM25는 '환불'이라는 단어를 정확히 포함한 문서를 강하게 올립니다.")
print("실무에서는 두 후보를 합친 뒤 cross-encoder로 재순위화합니다.")
