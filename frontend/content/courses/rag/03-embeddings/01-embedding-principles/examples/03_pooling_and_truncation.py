"""풀링과 최대 길이 — 토큰 벡터를 문장 벡터로 합치는 과정과 잘림의 영향.

 1. 평균 풀링에서 패딩을 빼지 않으면 벡터가 희석된다.
 2. 최대 길이에서 자르면 뒤쪽 토큰의 정보가 사라진다.
 3. 질의·문서 접두사를 바꾸면 같은 문장도 다른 벡터가 된다.
"""

import numpy as np
from hublab import embed


def normalize(v):
    n = np.linalg.norm(v)
    return v / n if n else v


# ------------------------------------------------------------ 1. 평균 풀링과 패딩
tokens = np.array([
    [1.0, 0.0],   # 반품
    [0.9, 0.1],   # 기간
    [0.8, 0.2],   # 7일
    [0.2, 0.9],   # 배송비
    [0.1, 0.8],   # 6,000원
    [0.0, 0.0],   # padding
    [0.0, 0.0],   # padding
])
mask = np.array([1, 1, 1, 1, 1, 0, 0])
q_refund = np.array([1.0, 0.0])
q_fee = np.array([0.0, 1.0])

mean_all = normalize(tokens.mean(axis=0))
mean_masked = normalize((tokens * mask[:, None]).sum(axis=0) / mask.sum())
print("[1] 패딩을 포함한 평균 vs 마스크 평균")
print("    패딩 포함:", np.round(mean_all, 4), "→ 반품 유사도", round(float(mean_all @ q_refund), 3))
print("    패딩 제외:", np.round(mean_masked, 4), "→ 반품 유사도", round(float(mean_masked @ q_refund), 3))
print("    패딩 0 벡터를 평균에 넣으면 문장 벡터의 길이가 줄고 방향이 희석된다.")

# ------------------------------------------------------------ 2. 최대 길이에서 자르기
for keep in (3, 5):
    pooled = normalize(tokens[:keep].mean(axis=0))
    print(f"\n[2] 앞 {keep}개 토큰만 사용")
    print(f"    반품 질의 유사도: {float(pooled @ q_refund):.3f}")
    print(f"    배송비 질의 유사도: {float(pooled @ q_fee):.3f}")
print("    뒤쪽 토큰(배송비·6,000원)을 잘라 내면 배송비 질문과의 유사도가 사라진다.")
print("    실제 모델도 최대 토큰을 넘으면 뒤쪽을 조용히 버린다. 청크 길이를 검사해야 하는 이유다.")

# ------------------------------------------------------------ 3. 접두사와 정규화
docs = [
    "반품은 7일 이내에 신청할 수 있습니다.",
    "배송비는 왕복 6,000원입니다.",
    "환불은 3일 이내에 처리됩니다.",
]
question = "환불은 언제 처리되나요?"
for kind in ("query", "passage"):
    qv = embed.encode(question, kind=kind, backend="hash")[0]
    dv = embed.encode(docs, backend="hash")
    order = np.argsort(-(dv @ qv))
    print(f"\n[3] 질문을 kind={kind!r} 로 인코딩한 경우")
    for i in order:
        print(f"    {float(dv[i] @ qv):.3f}  {docs[i]}")

print("""
[4] 읽을 것
 - 풀링은 모델이 학습한 방식과 맞춰야 한다. 평균 풀링 모델에 CLS 벡터를 쓰면
   학습 때와 다른 표현이 되어 품질이 떨어진다.
 - 패딩 마스크를 빼먹으면 짧은 문장일수록 벡터가 희석된다.
 - 최대 길이 초과는 오류가 아니라 조용한 절단이다. 청크 토큰 수를 검사한다.
 - 접두사·정규화·풀링 설정을 색인과 질의에서 똑같이 유지한다.""")
