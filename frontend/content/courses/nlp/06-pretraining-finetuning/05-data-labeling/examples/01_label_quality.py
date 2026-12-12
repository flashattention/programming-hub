"""주석자 간 일치도: 일치율, Cohen's kappa, 라벨별 혼동."""

import numpy as np

rng = np.random.default_rng(0)
LABELS = ["배송", "환불", "결제", "회원"]
N = 80

gold = rng.choice(LABELS, size=N, p=[0.4, 0.25, 0.2, 0.15])
ann_a = gold.copy()
ann_b = gold.copy()

# A: 15% 실수, B: 25% 실수 (서로 다른 위치)
for i in rng.choice(N, size=int(N * 0.15), replace=False):
    ann_a[i] = rng.choice([x for x in LABELS if x != gold[i]])
for i in rng.choice(N, size=int(N * 0.25), replace=False):
    ann_b[i] = rng.choice([x for x in LABELS if x != gold[i]])


def cohen_kappa(a, b):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum((list(a).count(k) / n) * (list(b).count(k) / n) for k in set(a) | set(b))
    return (po - pe) / (1 - pe) if pe < 1 else 1.0


po = sum(x == y for x, y in zip(ann_a, ann_b)) / N
print("표본 수:", N)
print("관찰 일치율 po:", round(po, 3))
print("Cohen's kappa:", round(cohen_kappa(ann_a, ann_b), 3))

print("\n라벨별 일치율과 빈도:")
for k in LABELS:
    idx = [i for i in range(N) if gold[i] == k]
    agree = sum(ann_a[i] == ann_b[i] for i in idx) / len(idx) if idx else 0.0
    print(f"  {k}: gold {len(idx):2d}건, 두 주석자 일치 {agree:.2f}")

print("\n혼동(A 행, B 열):")
cm = np.zeros((4, 4), dtype=int)
for x, y in zip(ann_a, ann_b):
    cm[LABELS.index(x), LABELS.index(y)] += 1
print("      " + " ".join(f"{k:>4s}" for k in LABELS))
for i, k in enumerate(LABELS):
    print(f"{k:>4s}  " + " ".join(f"{v:4d}" for v in cm[i]))

# 우연 일치가 높은 경우: 두 주석자 모두 배송이 90%지만 위치가 무작위로 다름
skew_a = ["배송"] * 900 + list(rng.choice(["환불", "결제", "회원"], 100))
skew_b = ["배송"] * 900 + list(rng.choice(["환불", "결제", "회원"], 100))
rng.shuffle(skew_b)
print("\n두 주석자 모두 배송이 90%이고 위치가 무작위인 경우 (1,000건)")
print("  일치율:", round(sum(x == y for x, y in zip(skew_a, skew_b)) / 1000, 3))
print("  kappa:", round(cohen_kappa(skew_a, skew_b), 3), "(우연 일치가 대부분을 차지)")

# 완전 불일치에 가까운 경우
print("\n무작위에 가까운 라벨링의 kappa:", round(cohen_kappa(
    rng.choice(LABELS, 100), rng.choice(LABELS, 100)), 3))
