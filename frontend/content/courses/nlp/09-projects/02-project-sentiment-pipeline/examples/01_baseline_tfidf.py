"""프로젝트 2-1: TF-IDF + 로지스틱 회귀 기준선.

리뷰 감성 분류의 가장 빠른 기준선을 만듭니다.
이 기준선보다 신경망·LLM이 얼마나 나은지 같은 테스트셋에서 비교합니다.
"""

from collections import Counter

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.model_selection import train_test_split

reviews = [
    ("배송이 하루 만에 와서 만족합니다", "긍정"),
    ("포장이 꼼꼼하고 상품 상태가 좋아요", "긍정"),
    ("가격 대비 품질이 훌륭합니다", "긍정"),
    ("상담원이 친절하게 안내해 주었습니다", "긍정"),
    ("재구매할 의사가 있습니다", "긍정"),
    ("설명과 실제 상품이 일치합니다", "긍정"),
    ("배송이 빨라서 기분이 좋았어요", "긍정"),
    ("선물용으로도 충분히 좋습니다", "긍정"),
    ("무난하게 사용하고 있습니다", "긍정"),
    ("가볍고 휴대하기 편합니다", "긍정"),
    ("교환 처리가 빠르고 좋았습니다", "긍정"),
    ("품질이 기대 이상입니다", "긍정"),
    ("배송이 정말 빨라요", "긍정"),
    ("포장이 예뻐서 선물하기 좋아요", "긍정"),
    ("사용법이 간단해서 편리합니다", "긍정"),
    ("가격 대비 만족스러운 선택입니다", "긍정"),
    ("상품 상태가 새것처럼 깨끗합니다", "긍정"),
    ("문의에 빠르게 답변해 주셨어요", "긍정"),
    ("크기와 색상이 사진과 같아요", "긍정"),
    ("배송 추적이 자세해서 좋았습니다", "긍정"),
    ("포장이 찢어져서 실망했습니다", "부정"),
    ("배송이 너무 늦어서 화가 납니다", "부정"),
    ("상품이 설명과 달라요", "부정"),
    ("환불이 아직 처리되지 않았습니다", "부정"),
    ("가격이 너무 비싸요", "부정"),
    ("상담원 응대가 불친절했습니다", "부정"),
    ("다시는 사지 않을 겁니다", "부정"),
    ("상품이 파손되어 도착했습니다", "부정"),
    ("쿠폰이 적용되지 않아 불편했습니다", "부정"),
    ("사이즈가 맞지 않아 반품합니다", "부정"),
    ("품질이 좋지 않아요", "부정"),
    ("주문한 색상과 다른 상품이 왔어요", "부정"),
    ("배송이 일주일이나 걸렸어요", "부정"),
    ("포장이 엉망이라 실망했습니다", "부정"),
    ("사용법이 어려워서 불편합니다", "부정"),
    ("가격에 비해 품질이 떨어집니다", "부정"),
    ("상품에 흠집이 있어서 교환합니다", "부정"),
    ("문의해도 답변이 없어서 답답했어요", "부정"),
    ("크기와 색상이 사진과 달라요", "부정"),
    ("배송 추적이 업데이트되지 않았습니다", "부정"),
    ("배송은 늦었지만 상품은 좋아요", "긍정"),
    ("가격은 비싸지만 품질은 만족합니다", "긍정"),
    ("포장은 아쉽지만 내용은 괜찮아요", "긍정"),
    ("상품은 좋은데 배송이 너무 느렸어요", "부정"),
    ("친절했지만 문제 해결은 안 됐어요", "부정"),
    ("사용법이 어려워서 적응이 필요합니다", "부정"),
]

texts = [r[0] for r in reviews]
y = [r[1] for r in reviews]
print("클래스 분포:", dict(Counter(y)))

X_train, X_test, y_train, y_test = train_test_split(
    texts, y, test_size=0.3, random_state=2, stratify=y
)
vectorizer = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), min_df=1)
Xtr = vectorizer.fit_transform(X_train)
Xte = vectorizer.transform(X_test)
clf = LogisticRegression(max_iter=1000, C=0.5, random_state=0)
clf.fit(Xtr, y_train)
pred = clf.predict(Xte)

print()
print(classification_report(y_test, pred, digits=3))
print("혼동 행렬 (행=실제, 열=예측):")
print(confusion_matrix(y_test, pred, labels=["긍정", "부정"]))
print("정확도:", round(sum(p == t for p, t in zip(pred, y_test)) / len(y_test), 3))

print()
print("오분류 사례:")
for text, gold, got in zip(X_test, y_test, pred):
    if gold != got:
        print(f"  '{text}' gold={gold} pred={got}")

print()
print("관찰:")
print("- '배송은 늦었지만 상품은 좋아요'처럼 대조 표현은 어려운 사례입니다.")
print("- 문자 n-gram은 조사·어미 변화에 비교적 강하지만 부정어를 놓칠 수 있습니다.")
print("- 이 기준선을 신경망·LLM과 같은 테스트셋에서 비교합니다.")
