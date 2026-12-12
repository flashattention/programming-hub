"""fastText: 단어를 문자 n-gram의 합으로 표현한다.

단어에 경계 기호를 붙이고, 3~5글자 조각을 해시 버킷에 대응시킨 뒤
버킷 빈도 벡터의 코사인을 계산한다. 학습에 없던 단어·오타·조사 붙은 형태가
아는 조각을 공유해 얼마나 가까워지는지 확인한다.
"""

import hashlib

import numpy as np


def subword_ngrams(word, nmin=2, nmax=4):
    w = f"<{word}>"
    return [w[i:i + n] for n in range(nmin, nmax + 1) for i in range(len(w) - n + 1)]


def bucket(ng, buckets=2 ** 18):
    h = int.from_bytes(hashlib.blake2b(ng.encode("utf-8"), digest_size=8).digest(), "little")
    return h % buckets


def hash_vector(word, nmin=2, nmax=4, buckets=2 ** 18):
    vec = np.zeros(buckets, dtype=np.float32)
    for ng in subword_ngrams(word, nmin, nmax):
        vec[bucket(ng, buckets)] += 1.0
    return vec


def cosine(a, b):
    return float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-12))


for word in ["배송", "배송하다", "배송지", "환불"]:
    print(f"{word:5} → {subword_ngrams(word)}")

print("\n=== n-gram 자카드 유사도 ===")
pairs = [("배송", "배송하다"), ("배송", "배송지"), ("배송", "환불"), ("택배", "택배가"), ("카드", "카드사")]
for a, b in pairs:
    sa, sb = set(subword_ngrams(a)), set(subword_ngrams(b))
    print(f"  {a:4} - {b:5}: {len(sa & sb) / len(sa | sb):.3f}")

print("\n=== 해시 서브워드 벡터의 코사인 ===")
vecs = {w: hash_vector(w) for pair in pairs for w in pair}
for a, b in pairs:
    print(f"  {a:4} - {b:5}: {cosine(vecs[a], vecs[b]):.3f}")

print("\n=== 처음 보는 단어의 이웃 찾기 ===")
VOCAB = ["배송", "배송지", "택배", "도착", "환불", "반품", "카드", "결제", "친절", "만족"]
for query in ["배송하다", "택배가", "배송ㅇ"]:
    q = hash_vector(query)
    scores = sorted(((w, cosine(q, hash_vector(w))) for w in VOCAB), key=lambda x: -x[1])[:3]
    print(f"  {query}: " + ", ".join(f"{w}({s:.3f})" for w, s in scores))

print("\n읽는 법: 해시 충돌은 약간의 노이즈를 주지만, 처음 보는 단어도 아는 조각으로 벡터를 만듭니다.")
print("실제 fastText는 이 서브워드 벡터를 문맥 예측 학습으로 조정합니다.")
