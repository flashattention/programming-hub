"""Bag of Words: 문서를 '단어 개수 벡터'로 바꾸기.

고객 문의 6건을 형태소로 나누고, 문서-단어 행렬을 직접 만듭니다.
"""

from collections import Counter

import numpy as np
from kiwipiepy import Kiwi

kiwi = Kiwi()

docs = [
    "배송이 너무 늦어요. 배송 조회도 안 돼요.",
    "환불 요청했는데 환불이 아직 안 됐어요.",
    "카드 결제가 두 번 됐어요. 결제 취소해 주세요.",
    "배송은 빨랐는데 상품이 파손됐어요. 교환 가능한가요?",
    "결제 취소하고 환불 받고 싶어요.",
    "상품 교환 배송은 무료인가요?",
]


def tokenize(text: str) -> list[str]:
    """명사와 용언 원형만 남긴다. (조사·어미는 문서의 주제를 구분하는 데 도움이 안 된다)"""
    out = []
    for t in kiwi.tokenize(text):
        if t.tag in ("NNG", "NNP"):
            out.append(t.form)
        elif t.tag.startswith(("VV", "VA")):
            out.append(t.lemma)
    return out


tokenized = [tokenize(d) for d in docs]
print("=== 1. 토큰화 ===")
for d, toks in zip(docs, tokenized):
    print(f"  {d}\n     → {toks}")

# 어휘: 단어 → 열 번호
vocab = {w: i for i, w in enumerate(sorted({w for toks in tokenized for w in toks}))}
print(f"\n=== 2. 어휘 {len(vocab)}개 ===\n  {list(vocab)}")

# 문서-단어 행렬 (document-term matrix)
X = np.zeros((len(docs), len(vocab)), dtype=int)
for i, toks in enumerate(tokenized):
    for w, c in Counter(toks).items():
        X[i, vocab[w]] = c

print("\n=== 3. 문서-단어 행렬 (행=문서, 열=단어) ===")
cols = list(vocab)
print("      " + " ".join(f"{w[:3]:<3}" for w in cols))
for i, row in enumerate(X):
    print(f"  d{i}  " + " ".join(f"{v if v else '·':<4}" for v in row))

nonzero = int((X > 0).sum())
print(f"\n  행렬 크기 {X.shape}, 0이 아닌 칸 {nonzero}/{X.size} ({nonzero / X.size:.0%}) → 대부분이 0 인 '희소(sparse)' 행렬")
print("  문서가 10만 건, 어휘가 5만 개면 칸은 50억 개지만 0이 아닌 칸은 문서당 수십 개뿐입니다.")

# 희소 표현: 0이 아닌 것만 저장
print("\n=== 4. 희소 표현 ===")
for i, toks in enumerate(tokenized[:2]):
    print(f"  d{i} → {dict(Counter(toks))}")

# 순서를 버린다는 것
print("\n=== 5. '가방(bag)'의 의미: 순서가 사라진다 ===")
a, b = "배송은 빠른데 포장이 나빠요", "포장은 빠른데 배송이 나빠요"
print(f"  {a!r} → {sorted(Counter(tokenize(a)).items())}")
print(f"  {b!r} → {sorted(Counter(tokenize(b)).items())}")
print("  → 뜻이 다른 두 문장이 완전히 같은 벡터가 됩니다. BoW 는 '무엇에 대한 글인가'는 잡지만 '누가 무엇을 어떻게'는 놓칩니다.")

# 단어 겹침으로 보는 유사도
print("\n=== 6. 내적 = 겹치는 단어의 개수 곱의 합 ===")
sim = X @ X.T
print("      " + "  ".join(f"d{j}" for j in range(len(docs))))
for i, row in enumerate(sim):
    print(f"  d{i}  " + "  ".join(f"{v:>2}" for v in row))
print("  → d1(환불)과 d4(결제 취소·환불), d2(결제)와 d4 가 높은 값을 가집니다.")
print("    하지만 배송 문의 d0 와 환불 문의 d1 도 1점입니다. 어느 문의에나 나오는 '되다' 하나가 겹쳤기 때문입니다.")
print("    모든 단어를 똑같이 1점으로 치는 것이 문제입니다. 이를 바로잡는 것이 TF-IDF 입니다.")
