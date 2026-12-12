"""정확도만 보면 속는다: 혼동 행렬, 정밀도·재현율·F1, 임계값.

상황: 하루 1,000건의 고객 문의 중 '긴급 불만(파손·안전 문제)' 은 약 5% 입니다.
긴급 문의를 놓치면(재현율↓) 사고가 커지고, 오탐이 많으면(정밀도↓) 상담원이 지칩니다.
"""

import numpy as np
from sklearn.metrics import classification_report, confusion_matrix, f1_score, precision_score, recall_score

rng = np.random.default_rng(0)
n = 1000
y_true = (rng.random(n) < 0.05).astype(int)  # 1 = 긴급, 약 5%

# 가상의 분류기가 낸 '긴급일 확률'. 긴급 문의는 대체로 높게, 일반 문의는 대체로 낮게 나온다.
score = np.where(y_true == 1, rng.beta(5, 2, n), rng.beta(1.5, 6, n))


def report(name: str, y_pred: np.ndarray) -> None:
    tp = int(((y_pred == 1) & (y_true == 1)).sum())
    fp = int(((y_pred == 1) & (y_true == 0)).sum())
    fn = int(((y_pred == 0) & (y_true == 1)).sum())
    tn = int(((y_pred == 0) & (y_true == 0)).sum())
    acc = (tp + tn) / n
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    print(f"  {name:<22} TP={tp:3d} FP={fp:3d} FN={fn:3d} TN={tn:3d} | 정확도 {acc:.3f} 정밀도 {prec:.3f} 재현율 {rec:.3f} F1 {f1:.3f}")


print(f"긴급 문의 {y_true.sum()}건 / 전체 {n}건\n")
print("=== 1. 정확도의 함정 ===")
report("항상 '일반' 이라고 답함", np.zeros(n, dtype=int))
report("분류기 (임계값 0.5)", (score >= 0.5).astype(int))
print("  → 아무것도 안 하는 모델의 정확도가 95% 입니다. 희귀한 클래스가 중요하면 정확도는 쓸모가 없습니다.\n")

print("=== 2. 임계값을 바꾸면 정밀도와 재현율이 맞바뀐다 ===")
for th in [0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8]:
    report(f"임계값 {th}", (score >= th).astype(int))
print("  → 임계값을 낮추면 더 많이 잡지만(재현율↑) 헛경보도 늘어납니다(정밀도↓).\n")

print("=== 3. sklearn 으로 같은 값 확인 ===")
y_pred = (score >= 0.5).astype(int)
print("  혼동 행렬 [[TN FP] [FN TP]] =", confusion_matrix(y_true, y_pred).tolist())
print(f"  precision={precision_score(y_true, y_pred):.3f} recall={recall_score(y_true, y_pred):.3f} f1={f1_score(y_true, y_pred):.3f}")
print(classification_report(y_true, y_pred, target_names=["일반", "긴급"], digits=3))

print("=== 4. 여러 클래스일 때: macro 평균 vs micro 평균 ===")
# 문의 유형 분류(배송 70%, 환불 25%, 안전 5%). 모델이 다수 클래스는 잘 맞히고 소수 클래스는 자주 놓친다고 하자.
cls = np.array(["배송"] * 70 + ["환불"] * 25 + ["안전"] * 5)
pred = cls.copy()
pred[[70, 71, 72, 73, 74]] = "배송"  # 환불 5건을 배송으로 오분류
pred[[95, 96, 97]] = "배송"  # 안전 5건 중 3건을 놓침
for avg in ["micro", "macro", "weighted"]:
    print(f"  F1 {avg:<8} = {f1_score(cls, pred, average=avg):.3f}")
print("  → micro 는 다수 클래스에 끌려가고, macro 는 소수 클래스(안전)의 부진을 그대로 드러냅니다.")
