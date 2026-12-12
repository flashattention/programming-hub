"""분류 지표: 혼동 행렬, 정밀도·재현율·F1, micro/macro 평균.

고객 문의 자동 분류기를 평가하는 상황을 가정합니다.
클래스가 불균형할 때 accuracy 하나만 보면 무엇을 놓치는지 확인합니다.
"""

from collections import Counter

import numpy as np
from sklearn.metrics import confusion_matrix, precision_recall_fscore_support

LABELS = ["배송", "환불", "결제", "기타"]

# 실제 라벨과 모델 예측 (작은 평가셋 24건)
gold = [
    "배송", "배송", "배송", "배송", "배송", "배송",
    "환불", "환불", "환불", "환불",
    "결제", "결제", "결제",
    "기타", "기타", "기타",
    "배송", "배송", "환불", "환불", "결제", "기타", "배송", "환불",
]
pred = [
    "배송", "배송", "배송", "환불", "배송", "기타",
    "환불", "환불", "배송", "환불",
    "결제", "결제", "배송",
    "기타", "기타", "배송",
    "배송", "결제", "환불", "배송", "결제", "기타", "배송", "환불",
]

print("클래스 분포:", dict(Counter(gold)))
print("정확도(accuracy):", round(np.mean(np.array(gold) == np.array(pred)), 3))
print()
print("혼동 행렬 (행=실제, 열=예측)")
print("라벨 순서:", LABELS)
print(confusion_matrix(gold, pred, labels=LABELS))
print()

p, r, f1, support = precision_recall_fscore_support(
    gold, pred, labels=LABELS, zero_division=0
)
print(f"{'클래스':<6}{'정밀도':>8}{'재현율':>8}{'F1':>8}{'지지도':>8}")
for i, label in enumerate(LABELS):
    print(f"{label:<6}{p[i]:>8.3f}{r[i]:>8.3f}{f1[i]:>8.3f}{support[i]:>8d}")

print()
print("macro F1 (클래스별 F1의 단순 평균):", round(f1.mean(), 3))
print("weighted F1 (지지도 가중 평균):", round(np.average(f1, weights=support), 3))
print("micro F1 (전체 TP/FP/FN으로 계산):", round(
    precision_recall_fscore_support(gold, pred, average="micro", zero_division=0)[2], 3
))

print()
print("해석:")
print("- '환불'을 '배송'으로 3건 잘못 예측해 재현율이 낮습니다.")
print("- 정확도 0.708 은 그럴듯해 보이지만, 소수 클래스의 실패를 가립니다.")
print("- 어떤 클래스를 놓치면 비용이 큰지에 따라 지표와 임계값을 정해야 합니다.")
