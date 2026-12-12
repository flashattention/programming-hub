"""문서 청킹과 임베딩 검색.

긴 문서를 문장 단위로 나누고, 일부를 겹쳐 문맥이 끊기지 않게 합니다.
hublab.embed 의 hash 백엔드는 어휘 겹침만 잡습니다(의미 유사도는 e5 백엔드).
여기서는 검색 절차와 점수 계산을 결정적으로 확인합니다.
"""

import numpy as np

from hublab import embed

DOC = (
    "환불 정책: 상품 수령 후 7일 이내에 환불을 요청할 수 있습니다. "
    "단순 변심은 왕복 배송비를 고객이 부담합니다. "
    "상품 불량은 배송비를 회사가 부담하며 3일 이내 처리됩니다. "
    "배송 정책: 일반 배송은 결제 후 2일, 도서산간은 4일 걸립니다. "
    "교환 정책: 사이즈 교환은 수령 후 7일 이내 가능하며 재고가 있어야 합니다."
)


def chunk_sentences(text, max_chars=90, overlap_sentences=1):
    sentences = [s.strip() for s in text.replace("\n", " ").split(". ") if s.strip()]
    sentences = [s + "." if not s.endswith(".") else s for s in sentences]
    chunks, current = [], []
    for sentence in sentences:
        candidate = " ".join(current + [sentence])
        if current and len(candidate) > max_chars:
            chunks.append(" ".join(current))
            current = current[-overlap_sentences:] if overlap_sentences else []
        current.append(sentence)
    if current:
        chunks.append(" ".join(current))
    return chunks


chunks = chunk_sentences(DOC)
print("청크 수:", len(chunks))
for i, chunk in enumerate(chunks):
    print(f"[{i}] ({len(chunk)}자) {chunk}")

vectors = embed.encode(chunks, backend="hash")
print("\n임베딩 모양:", vectors.shape)

queries = ["환불은 며칠 이내에 요청할 수 있나요?", "배송은 얼마나 걸리나요?", "사이즈 교환 조건"]
for query in queries:
    q = embed.encode(query, kind="query", backend="hash")
    scores = vectors @ q[0]
    order = np.argsort(-scores)[:2]
    print(f"\n질의: {query}")
    for idx in order:
        print(f"  [{idx}] score={scores[idx]:.3f} | {chunks[idx][:60]}...")

print("\n주의:")
print("- hash 백엔드는 '환불', '배송' 같은 글자 겹침으로 순위를 만듭니다.")
print("- 실제 의미 검색은 e5 같은 다국어 임베딩을 쓰고, 순위·대소 관계로 평가합니다.")
print("- 청크가 너무 작으면 근거가 끊기고, 너무 크면 잡음이 늘어납니다.")
