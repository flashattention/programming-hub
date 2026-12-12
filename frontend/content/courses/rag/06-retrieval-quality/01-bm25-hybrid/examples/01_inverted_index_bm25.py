"""역색인과 BM25 — TF-IDF와 무엇이 다른가.

역색인은 단어 → (문서, tf) 목록이다. BM25는 IDF·TF 포화·길이 정규화로
점수를 계산한다. 같은 문서에서 단어를 반복해도 점수가 선형으로 늘지 않는다.
"""

import math
import re

TOKEN = re.compile(r"[0-9a-z가-힣]+(?:-[0-9a-z가-힣]+)*")

DOCS = [
    "반품 반품 반품 반품 처리 규정",
    "반품 처리 규정",
    "교환 처리 규정",
    "배송비 안내",
]

tokenized = [TOKEN.findall(d.lower()) for d in DOCS]
doc_len = [len(d) for d in tokenized]
avgdl = sum(doc_len) / len(doc_len)

postings: dict[str, dict[int, int]] = {}
for i, doc in enumerate(tokenized):
    for term in set(doc):
        postings.setdefault(term, {})[i] = doc.count(term)

print("[1] 역색인")
for term in ("반품", "처리", "규정", "배송비"):
    print(f"  {term:<5} → {postings.get(term, {})}")
print(f"  문서 길이: {doc_len}, 평균: {avgdl:.2f}")

n = len(DOCS)
df = {term: len(docs) for term, docs in postings.items()}


def idf(term):
    return math.log(1 + (n - df.get(term, 0) + 0.5) / (df.get(term, 0) + 0.5)) if df.get(term) else 0.0


def bm25(query, k1=1.5, b=0.75):
    scores = [0.0] * n
    for term in TOKEN.findall(query.lower()):
        if term not in postings:
            continue
        for i, tf in postings[term].items():
            norm = k1 * (1 - b + b * doc_len[i] / avgdl)
            scores[i] += idf(term) * tf * (k1 + 1) / (tf + norm)
    return scores


def tfidf(query):
    scores = [0.0] * n
    for term in TOKEN.findall(query.lower()):
        for i, tf in postings.get(term, {}).items():
            scores[i] += idf(term) * tf
    return scores


query = "반품 처리 규정"
print(f"\n[2] 질의: {query}")
print(f"  IDF: " + ", ".join(f"{t}={idf(t):.3f}" for t in ("반품", "처리", "규정")))
print(f"{'문서':<28}{'TF-IDF':>9}{'BM25':>9}")
for i, doc in enumerate(DOCS):
    print(f"{doc:<28}{tfidf(query)[i]:>9.3f}{bm25(query)[i]:>9.3f}")

print(f"""
[3] 읽을 것
 - doc-1 은 '반품'이 4번 나오지만 길이도 길다. TF-IDF 는 4배로 계산해 1위를 독식한다.
 - BM25 는 TF 포화와 길이 정규화로 반복의 이득을 줄인다. doc-1 과 doc-2 의 격차가 작아진다.
 - IDF 는 '반품'(2개 문서)이 '처리'(3개 문서)보다 높다. 희귀한 단어가 더 강한 신호다.
 - 색인이 바뀌면 df 가 바뀌고 점수도 바뀐다. 절대 임계값을 고정하지 않는다.""")

for k1 in (0.5, 1.5, 3.0):
    for b in (0.0, 0.75, 1.0):
        s = bm25(query, k1=k1, b=b)
        print(f"  k1={k1:<4} b={b:<4} → " + ", ".join(f"{v:.2f}" for v in s))
