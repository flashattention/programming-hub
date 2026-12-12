"""중복 청크 제거 — 같은 내용이 top-k를 차지하면 다른 근거가 밀린다.

정확 중복은 정규화 해시로, 근접 중복은 문자 3-gram 자카드 유사도로 찾는다.
중복을 제거하기 전후의 top-5를 비교한다.
"""

import hashlib
import re
import unicodedata

import numpy as np
from hublab import embed

chunks = [
    "반품 배송비는 왕복 6,000원이며 제주는 12,000원입니다.",
    "반품 배송비는 왕복 6,000원이며 제주는 12,000원입니다.",          # 정확 중복
    "반품  배송비는 왕복 6,000원이며 제주는 12,000원입니다.\u200b",  # 공백·제로 폭만 다름
    "반품 배송비는 왕복 6,000원이며 제주는 12,000원입니다!!",  # 근접 중복(문장부호만 다름)
    "교환은 상품 수령 후 14일 이내에 신청할 수 있습니다.",
    "환불은 검수 후 영업일 기준 3일 이내에 처리됩니다.",
]


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", unicodedata.normalize("NFC", text))
    text = text.replace("\u200b", "").replace("\ufeff", "")
    return re.sub(r"\s+", " ", text).strip().lower()


def content_hash(text: str) -> str:
    return hashlib.sha256(normalize(text).encode("utf-8")).hexdigest()


def shingles(text: str, n: int = 3) -> set[str]:
    t = normalize(text).replace(" ", "")
    return {t[i : i + n] for i in range(max(0, len(t) - n + 1))}


def jaccard(a: set[str], b: set[str]) -> float:
    return len(a & b) / len(a | b) if a or b else 1.0


def dedupe(texts: list[str], threshold: float = 0.85) -> list[str]:
    kept: list[str] = []
    kept_sets: list[set[str]] = []
    for text in texts:
        grams = shingles(text)
        if any(jaccard(grams, other) >= threshold for other in kept_sets):
            continue
        kept.append(text)
        kept_sets.append(grams)
    return kept


print("[1] 정확 중복: 정규화 해시가 같은가")
for i in (0, 1, 2, 3):
    print(f"    [{i}] {content_hash(chunks[i])[:12]}  {chunks[i][:42]}")

print("\n[2] 근접 중복: 3-gram 자카드 유사도")
for i in (1, 2, 3):
    print(f"    [0] vs [{i}] = {jaccard(shingles(chunks[0]), shingles(chunks[i])):.3f}")

kept = dedupe(chunks)
print(f"\n[3] 중복 제거: {len(chunks)}개 → {len(kept)}개")
for c in kept:
    print("    -", c)

vectors = embed.encode(chunks, backend="hash")
query = embed.encode("반품 배송비 제주", kind="query", backend="hash")[0]


def top(texts: list[str], vecs) -> list[tuple[float, str]]:
    scores = vecs @ query
    order = np.argsort(-scores, kind="stable")[:5]
    return [(float(scores[i]), texts[i]) for i in order]


print("\n[4] 제거 전 top-5")
for score, text in top(chunks, vectors):
    print(f"    {score:.3f}  {text[:58]}")

kept_vectors = embed.encode(kept, backend="hash")
print("\n[5] 제거 후 top-5")
for score, text in top(kept, kept_vectors):
    print(f"    {score:.3f}  {text[:58]}")

print("""
[6] 읽을 것
 - 정확 중복은 정규화 규칙이 같아야 같은 해시가 된다. 공백·제로 폭·NFC 차이를 먼저 없앤다.
 - 근접 중복은 자카드 임계값으로 자른다. 0.85~0.9 부근에서 시작해 실제 데이터로 조정한다.
 - 중복을 지우면 top-k가 다른 근거로 채워진다. 프롬프트 토큰도 줄고 답변 근거가 다양해진다.
 - 같은 약관이 여러 문서에 필요한 경우에는 청크를 지우지 말고 출처 목록을 합친다.""")
