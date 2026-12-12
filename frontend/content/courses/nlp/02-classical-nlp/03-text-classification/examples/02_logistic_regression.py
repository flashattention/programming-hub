"""로지스틱 회귀와 특성 설계: 같은 데이터, 다른 특성, 다른 모델.

scikit-learn 으로 나이브 베이즈와 로지스틱 회귀를 비교하고,
어떤 특성(형태소 유니그램, 바이그램, 글자 n-gram)을 쓰느냐에 따라 결과가 어떻게 바뀌는지 봅니다.
데이터가 120개뿐이라 한 번의 분할로는 숫자가 크게 흔들리므로 5겹 교차 검증 평균을 씁니다.
"""

from pathlib import Path

import numpy as np
from kiwipiepy import Kiwi
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import make_pipeline

kiwi = Kiwi()
rows = (Path(__file__).parent.parent / "reviews.tsv").read_text(encoding="utf-8").strip().split("\n")[1:]
y = np.array([1 if r.split("\t")[0] == "pos" else 0 for r in rows])
texts = [r.split("\t")[1] for r in rows]
# 형태소를 공백으로 이어 붙여 두면 sklearn 벡터라이저가 공백 기준으로 다시 나눈다
morph = [" ".join(t.form for t in kiwi.tokenize(x)) for x in texts]

cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=0)
WORD = dict(tokenizer=str.split, token_pattern=None, lowercase=False)

setups = {
    "NB  + 형태소 개수": (morph, make_pipeline(CountVectorizer(**WORD), MultinomialNB())),
    "LR  + 형태소 TF-IDF": (morph, make_pipeline(TfidfVectorizer(**WORD), LogisticRegression(C=10, max_iter=1000))),
    "LR  + 형태소 1~2gram": (morph, make_pipeline(TfidfVectorizer(**WORD, ngram_range=(1, 2)), LogisticRegression(C=10, max_iter=1000))),
    "LR  + 글자 2~3gram(원문)": (texts, make_pipeline(TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 3)), LogisticRegression(C=10, max_iter=1000))),
    "NB  + 글자 2~3gram(원문)": (texts, make_pipeline(CountVectorizer(analyzer="char_wb", ngram_range=(2, 3)), MultinomialNB())),
}
print("=== 5겹 교차 검증 정확도 (평균 ± 표준편차) ===")
for name, (X, model) in setups.items():
    s = cross_val_score(model, X, y, cv=cv, scoring="accuracy")
    print(f"  {name:<24} {s.mean():.3f} ± {s.std():.3f}")
print("  → 데이터가 작으면 표준편차가 커서, 0.02 차이는 '차이 없음' 으로 읽어야 합니다.\n")

# ---- 로지스틱 회귀의 가중치 읽기 --------------------------------------------
vec = TfidfVectorizer(**WORD, ngram_range=(1, 2))
lr = LogisticRegression(C=10, max_iter=1000).fit(vec.fit_transform(morph), y)
names = vec.get_feature_names_out()
order = np.argsort(lr.coef_[0])
print("=== 로지스틱 회귀 가중치: 부정(-) / 긍정(+) 쪽으로 가장 크게 미는 특성 ===")
print("  부정:", ", ".join(f"'{names[j]}' {lr.coef_[0][j]:+.2f}" for j in order[:8]))
print("  긍정:", ", ".join(f"'{names[j]}' {lr.coef_[0][j]:+.2f}" for j in order[::-1][:8]))

# ---- 확률 출력과 부정 표현 -----------------------------------------------------
print("\n=== 새 문장의 P(긍정) ===")
uni = make_pipeline(TfidfVectorizer(**WORD), LogisticRegression(C=10, max_iter=1000)).fit(morph, y)
bi = make_pipeline(TfidfVectorizer(**WORD, ngram_range=(1, 2)), LogisticRegression(C=10, max_iter=1000)).fit(morph, y)
for s in ["품질이 좋아요", "품질이 좋지 않아요", "안 좋아요", "나쁘지 않아요", "배송은 빨랐지만 품질이 별로예요"]:
    m = " ".join(t.form for t in kiwi.tokenize(s))
    print(f"  유니그램 {uni.predict_proba([m])[0, 1]:.2f}  1~2gram {bi.predict_proba([m])[0, 1]:.2f}   {s}")
print("  → '안 좋아요'(부정)는 긍정으로, '나쁘지 않아요'(긍정)는 부정으로 틀립니다.")
print("    단어를 따로 세는 모델에게 '좋' 은 긍정 증거, '나쁘'·'않' 은 부정 증거일 뿐이고,")
print("    '안 좋' 같은 바이그램은 120문장에서 거의 본 적이 없어 가중치가 작습니다.")
