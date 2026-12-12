"""Matryoshka 절단과 양자화 — 차원·정밀도를 줄일 때 recall이 어떻게 변하는가.

384차원 해시 임베딩을 기준(ground truth)으로 두고,
앞 d차원 절단, int8 스칼라 양자화, 바이너리 양자화의 recall@10을 비교한다.
바이너리는 후보를 넉넉히 뽑은 뒤 원본 float 벡터로 리스코어링한다.
"""

import numpy as np
from hublab import embed

rng = np.random.default_rng(3)
topics = ["반품", "교환", "환불", "배송비", "쿠폰", "적립금", "제주", "도서산간", "검수", "카드"]
docs = [f"{topics[i % 10]} 관련 안내 {i}: {topics[(i * 3) % 10]} 처리 기준과 기간을 설명합니다." for i in range(60)]
queries = [f"{topics[i]} 처리 기준이 궁금합니다." for i in range(8)]

D = embed.encode(docs, backend="hash").astype(np.float32)
Q = embed.encode(queries, kind="query", backend="hash").astype(np.float32)


def normalize(x):
    n = np.linalg.norm(x, axis=-1, keepdims=True)
    return np.divide(x, n, out=np.zeros_like(x), where=n != 0)


def recall_at_k(scores, truth, k=10):
    got = np.argsort(-scores, axis=1)[:, :k]
    return float(np.mean([len(set(g) & set(t)) / len(t) for g, t in zip(got, truth)]))


truth_scores = Q @ D.T
truth = np.argsort(-truth_scores, axis=1)[:, :10]
print("[1] 기준: 384차원 float32, recall@10 = 1.000")

print("\n[2] Matryoshka 절단 (앞 d차원 + 재정규화)")
for d in (64, 128, 256, 384):
    Dd, Qd = normalize(D[:, :d]), normalize(Q[:, :d])
    print(f"    d={d:>3}  recall@10={recall_at_k(Qd @ Dd.T, truth):.3f}  저장={D.nbytes * d / 384 / 1024:.1f}KB")

print("\n[3] int8 스칼라 양자화 (벡터별 scale)")


def sq_quantize(x):
    scale = np.max(np.abs(x), axis=1, keepdims=True) / 127.0
    scale[scale == 0] = 1.0
    return np.clip(np.round(x / scale), -127, 127).astype(np.int8), scale


Dq, ds = sq_quantize(D)
Qq, qs = sq_quantize(Q)
D_hat = Dq.astype(np.float32) * ds
Q_hat = Qq.astype(np.float32) * qs
print(f"    recall@10={recall_at_k(Q_hat @ D_hat.T, truth):.3f}  저장={Dq.nbytes / 1024:.1f}KB (float {D.nbytes / 1024:.1f}KB)")

print("\n[4] 바이너리 양자화 (부호 → 해밍 거리)")


def binary(x):
    return (x > 0).astype(np.uint8)


Db = np.packbits(binary(D), axis=1)      # 384비트 → 48바이트로 묶는다
Qb = np.packbits(binary(Q), axis=1)
Qbits, Dbits = np.unpackbits(Qb, axis=1), np.unpackbits(Db, axis=1)
hamming = (Qbits[:, None, :] != Dbits[None, :, :]).sum(axis=2)   # 작을수록 가깝다
print(f"    recall@10={recall_at_k(-hamming, truth):.3f}  저장={Db.nbytes / 1024:.1f}KB (패킹 후)")

# 바이너리 후보 30개를 원본 float 으로 리스코어링
cand = np.argsort(hamming, axis=1)[:, :30]
rescored = []
for qi in range(len(Q)):
    idx = cand[qi]
    order = idx[np.argsort(-(D[idx] @ Q[qi]))][:10]
    rescored.append(order)
recall = float(np.mean([len(set(g) & set(t)) / len(t) for g, t in zip(rescored, truth)]))
print(f"    리스코어링 후 recall@10={recall:.3f}  (후보 30개 → 원본 float 재정렬)")

print("""
[5] 읽을 것
 - 앞 d차원을 자른 뒤에는 반드시 재정규화한다. 노름이 1이 아니면 내적 스케일이 달라진다.
 - Matryoshka 모델이 아니면 절단 품질이 급격히 떨어질 수 있다. 차원별 곡선을 직접 그린다.
 - int8은 저장량이 1/4, 바이너리는 1/32이다. 대신 순위가 거칠어진다.
 - 바이너리 후보를 원본 float 으로 리스코어링하면 품질을 크게 회복한다.
 - 이 예제의 해시 임베딩은 차원 간 상관이 없어 절단 곡선이 비단조로 나올 수 있다.
   실제 모델보다 절단·양자화에 불리할 수 있으므로 숫자를 그대로 일반화하지 않는다.
   숫자를 그대로 일반화하지 말고 자기 데이터로 다시 잰다.""")
