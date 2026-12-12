"""코사인·내적·L2 — 언제 같은 순위이고 언제 갈라지는가.

길이가 다른 벡터에서는 내적이 긴 벡터를 편애하고, L2는 길이와 방향을 함께 본다.
정규화하면 세 지표의 순위가 같아진다.
"""

import numpy as np
from hublab import embed

raw = np.array([
    [10.0, 0.0],    # 길이가 긴 문서
    [1.0, 0.1],     # 질의와 거의 같은 방향, 짧음
    [0.2, 1.0],     # 다른 주제
])
query = np.array([1.0, 0.1])
names = ["긴 문서", "짧은 문서", "다른 주제"]


def cosine(a, b):
    return float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b)))


def report(title, scores, lower_is_better=False):
    order = np.argsort(scores if lower_is_better else -scores)
    print(f"    {title:<12}", end="")
    for i in order:
        print(f" {names[i]}({scores[i]:.3f})", end="")
    print()


print("[1] 정규화하지 않은 벡터")
report("내적", raw @ query)
report("코사인", np.array([cosine(v, query) for v in raw]))
report("L2 거리", np.linalg.norm(raw - query, axis=1), lower_is_better=True)
print("    → 내적은 길이 10짜리 '긴 문서'를 1위로 뽑고, L2는 질의와 거의 같은 '짧은 문서'를 뽑는다.")

unit = raw / np.linalg.norm(raw, axis=1, keepdims=True)
q_unit = query / np.linalg.norm(query)
print("\n[2] 정규화한 벡터")
report("내적", unit @ q_unit)
report("코사인", np.array([cosine(v, q_unit) for v in unit]))
report("L2 거리", np.linalg.norm(unit - q_unit, axis=1), lower_is_better=True)
print("    → 세 순위가 같다. 정규화된 벡터에서는 내적=코사인, L2²=2-2cos 이기 때문이다.")

print("\n[3] 실제 문서에서 길이 편향 흉내 내기")
docs = [
    "반품은 7일 이내에 신청할 수 있습니다.",
    "배송비는 왕복 6,000원입니다.",
    "환불은 검수 후 3일 이내에 처리됩니다.",
]
vecs = embed.encode(docs, backend="hash")
vecs[0] *= 5.0                                  # 첫 문서의 노름만 5배로
q = embed.encode("반품 기간", kind="query", backend="hash")[0]
for label, scores in [("정규화 전 내적", vecs @ q), ("코사인", np.array([cosine(v, q) for v in vecs]))]:
    i = int(np.argmax(scores))
    print(f"    {label:<14} 1위: {docs[i]}  (점수 {scores[i]:.3f})")
print("    → 같은 문서라도 길이를 키우면 내적 1위가 바뀔 수 있다. 코사인은 변하지 않는다.")

print("""
[4] 선택 기준
 - 모델이 코사인으로 학습되었으면 코사인(또는 정규화+내적)을 쓴다.
 - 정규화된 벡터를 저장한다면 내적이 가장 빠르고 결과도 같다.
 - L2는 좌표 자체의 거리가 중요한 데이터(이미지 특징, 위치)에서 쓴다.
 - 어느 지표든 색인과 질의에 같은 정규화를 적용한다.""")
