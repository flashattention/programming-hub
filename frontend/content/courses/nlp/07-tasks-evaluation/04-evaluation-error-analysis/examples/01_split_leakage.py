"""데이터 누수: 거의 같은 문서가 훈련셋과 평가셋에 나뉘어 들어가면?

고객 리뷰를 복사·수정해 만든 데이터에서 무작위 분할과 그룹 분할을 비교합니다.
1-최근접 이웃 분류기로 '훈련셋의 쌍둥이'를 찾아내는 효과를 확인합니다.
"""

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.model_selection import GroupShuffleSplit, train_test_split

base = [
    "배송이 빨라서 만족합니다",
    "배송이 너무 늦어서 화가 납니다",
    "포장이 꼼꼼해서 좋아요",
    "포장이 찢어져서 실망했습니다",
    "상품 품질이 기대 이상입니다",
    "상품이 설명과 달라요",
    "가격 대비 훌륭한 선택입니다",
    "가격이 너무 비싸요",
    "상담원이 친절했습니다",
    "상담원 응대가 불친절했습니다",
    "재구매 의사 있습니다",
    "다시는 사지 않을 겁니다",
]
labels = [1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0]

texts, ys, groups = [], [], []
for i, (text, label) in enumerate(zip(base, labels)):
    for j in range(2):
        # 같은 그룹의 거의 같은 문장 (조사·어미만 살짝 다름)
        variant = text if j == 0 else text + " 정말"
        texts.append(variant)
        ys.append(label)
        groups.append(i)

X = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4)).fit_transform(texts)
y = np.array(ys)
g = np.array(groups)
sim = cosine_similarity(X)


def nn_accuracy(train_idx, test_idx):
    correct = 0
    for i in test_idx:
        best = train_idx[np.argmax(sim[i, train_idx])]
        correct += y[best] == y[i]
    return correct / len(test_idx)


def max_overlap(train_idx, test_idx):
    return max(sim[i, train_idx].max() for i in test_idx)


tr, te = train_test_split(np.arange(len(texts)), test_size=0.4, random_state=0, stratify=y)
print("무작위 분할")
print(f"  훈련 {len(tr)} / 평가 {len(te)}")
print(f"  평가 문장의 훈련셋 최대 유사도: {max_overlap(tr, te):.3f}")
print(f"  1-NN 정확도: {nn_accuracy(tr, te):.3f}")

gss = GroupShuffleSplit(n_splits=1, test_size=0.4, random_state=0)
tr2, te2 = next(gss.split(texts, y, groups=g))
print("그룹 분할 (같은 원본은 한쪽에만)")
print(f"  훈련 {len(tr2)} / 평가 {len(te2)}")
print(f"  평가 문장의 훈련셋 최대 유사도: {max_overlap(tr2, te2):.3f}")
print(f"  1-NN 정확도: {nn_accuracy(tr2, te2):.3f}")

print()
print("해석:")
print("- 무작위 분할은 거의 같은 문장이 양쪽에 있어 점수가 부풀려집니다.")
print("- 그룹 분할은 원본 단위로 나눠 실제 일반화 성능에 가깝습니다.")
print("- 중복 제거는 학습 전에 하고, 평가셋은 별도 보관합니다.")
