"""TF-IDF 와 코사인 유사도를 numpy 로 직접 구현하고, FAQ 검색에 써 봅니다."""

import math
from collections import Counter

import numpy as np
from kiwipiepy import Kiwi

kiwi = Kiwi()

faq = [
    "배송은 결제 완료 후 2~3일 안에 도착합니다. 배송 조회는 주문 내역에서 할 수 있습니다.",
    "환불은 상품 회수 후 3영업일 안에 결제 수단으로 환불됩니다.",
    "교환은 상품 수령 후 7일 안에 신청할 수 있습니다. 교환 배송비는 무료입니다.",
    "카드 결제 취소는 주문 내역에서 할 수 있습니다. 취소 후 카드사 반영까지 3~5일이 걸립니다.",
    "회원 등급은 최근 6개월 주문 금액으로 정해집니다.",
    "포인트는 결제할 때 사용할 수 있습니다. 포인트는 적립 비율은 주문 금액의 1%입니다.",
]


def tokenize(text: str) -> list[str]:
    out = []
    for t in kiwi.tokenize(text):
        if t.tag in ("NNG", "NNP"):
            out.append(t.form)
        elif t.tag.startswith(("VV", "VA")):
            out.append(t.lemma)
    return out


tokenized = [tokenize(d) for d in faq]
vocab = {w: i for i, w in enumerate(sorted({w for toks in tokenized for w in toks}))}
N, V = len(faq), len(vocab)

# ---- TF: 문서 안에서 몇 번 나왔나
tf = np.zeros((N, V))
for i, toks in enumerate(tokenized):
    for w, c in Counter(toks).items():
        tf[i, vocab[w]] = c

# ---- DF 와 IDF: 몇 개의 문서에 나왔나 → 드물수록 큰 가중치
df = (tf > 0).sum(axis=0)
idf = np.log((1 + N) / (1 + df)) + 1  # scikit-learn 기본식(smooth_idf=True)

print("=== 1. 단어별 DF 와 IDF ===")
print(f"  {'단어':<6}{'DF':>3}{'IDF':>7}")
order = np.argsort(idf)
words = list(vocab)
for j in list(order[:5]) + list(order[-4:]):
    print(f"  {words[j]:<6}{df[j]:>3}{idf[j]:>7.2f}")
print(f"  → 여러 문서에 나오는 '결제', '있다', '주문'은 IDF 가 낮고, 한 문서에만 나오는 단어는 {math.log((1 + N) / 2) + 1:.2f} 로 가장 높습니다.\n")

# ---- TF-IDF 와 L2 정규화
tfidf = tf * idf
tfidf_norm = tfidf / np.linalg.norm(tfidf, axis=1, keepdims=True)

print("=== 2. 문서별 TF-IDF 상위 단어 ===")
for i in range(N):
    top = np.argsort(-tfidf_norm[i])[:4]
    print(f"  d{i}: " + ", ".join(f"{words[j]}({tfidf_norm[i, j]:.2f})" for j in top))
print("  → 각 문서를 대표하는 단어(배송, 환불, 교환, 취소·카드, 등급, 포인트)가 위로 올라옵니다.\n")


# ---- 코사인 유사도
def cosine(a: np.ndarray, b: np.ndarray) -> float:
    na, nb = np.linalg.norm(a), np.linalg.norm(b)
    return float(a @ b / (na * nb)) if na and nb else 0.0


print("=== 3. 길이의 영향: 내적 vs 코사인 ===")
short = tf[1]
long = tf[1] * 5  # 같은 내용을 5번 반복한 문서
print(f"  d1 과 'd1 을 5번 반복한 문서'   내적 {short @ long:.0f}   코사인 {cosine(short, long):.2f}")
print(f"  d1 과 d1 자신                   내적 {short @ short:.0f}   코사인 {cosine(short, short):.2f}")
print("  → 내적은 문서가 길수록 커지지만, 코사인은 방향(단어 비율)만 보므로 길이에 흔들리지 않습니다.\n")


# ---- 검색: 질의도 같은 방식으로 벡터로 만든다
def vectorize(text: str, use_idf: bool = True) -> np.ndarray:
    v = np.zeros(V)
    for w, c in Counter(tokenize(text)).items():
        if w in vocab:  # 어휘에 없는 단어는 버려진다
            v[vocab[w]] = c
    return v * idf if use_idf else v


print("=== 4. FAQ 검색: 개수(BoW) vs TF-IDF ===")
for query in ["주문한 상품 환불할 수 있나요", "결제 취소는 어떻게 하나요", "반품하고 싶어요"]:
    print(f"  질의: {query}  → 토큰 {tokenize(query)}")
    for name, use_idf, mat in [("BoW   ", False, tf), ("TF-IDF", True, tfidf)]:
        q = vectorize(query, use_idf)
        scores = [cosine(q, mat[i]) for i in range(N)]
        ranked = sorted(range(N), key=lambda i: -scores[i])[:3]
        print(f"    {name} " + "  ".join(f"d{i}:{scores[i]:.2f}" for i in ranked))
print("  → '환불' 질의: BoW 는 '있다', '주문', '상품'이 겹치는 문서들과 점수 차가 작지만, TF-IDF 는 d1 을 분명하게 1등으로 올립니다.")
print("  → '반품': FAQ 에 없는 단어라 벡터가 전부 0 입니다. 뜻이 같은 '환불' 문서를 찾지 못합니다(어휘 불일치 문제).")
