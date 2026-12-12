"""scikit-learn 의 CountVectorizer / TfidfVectorizer 를 한국어에 쓰는 법.

- 기본 설정은 공백·문장 부호 기준이라 한국어에는 맞지 않습니다 → tokenizer 를 바꿔 끼웁니다.
- 직접 계산한 값과 라이브러리 값이 같은지 확인합니다.
- 형태소 분석기 없이 쓰는 대안: 문자 n-gram.
"""

import numpy as np
from kiwipiepy import Kiwi
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

kiwi = Kiwi()

docs = [
    "배송이 너무 늦어요. 배송 조회도 안 돼요.",
    "환불 요청했는데 환불이 아직 안 됐어요.",
    "카드 결제가 두 번 됐어요. 결제 취소해 주세요.",
    "배송은 빨랐는데 상품이 파손됐어요. 교환 가능한가요?",
    "결제 취소하고 환불 받고 싶어요.",
    "상품 교환 배송은 무료인가요?",
]


def tokenize(text: str) -> list[str]:
    out = []
    for t in kiwi.tokenize(text):
        if t.tag in ("NNG", "NNP"):
            out.append(t.form)
        elif t.tag.startswith(("VV", "VA")):
            out.append(t.lemma)
    return out


# 1) 기본 설정: 어절이 그대로 '단어'가 된다
print("=== 1. 기본 설정(공백 기준) ===")
default = CountVectorizer().fit(docs)
print("  어휘:", list(default.get_feature_names_out()))
print("  → '배송은', '배송이', '환불이'가 서로 다른 특성입니다. 한 글자 단어('안', '두')는 기본 token_pattern 이 버립니다.\n")

# 2) 형태소 분석기를 tokenizer 로 넣는다
print("=== 2. tokenizer=형태소 분석 ===")
cv = CountVectorizer(tokenizer=tokenize, token_pattern=None, lowercase=False)
X = cv.fit_transform(docs)
print("  어휘:", list(cv.get_feature_names_out()))
print(f"  X 의 타입: {type(X).__name__}, 크기 {X.shape}, 저장된 값 {X.nnz}개 (전체 {X.shape[0] * X.shape[1]}칸 중)")
print("  d0 의 희소 표현(열 번호 → 개수):", dict(zip(X[0].indices.tolist(), X[0].data.tolist())), "\n")

# 3) TfidfVectorizer = CountVectorizer + IDF 가중 + L2 정규화
print("=== 3. TfidfVectorizer 와 직접 계산 비교 ===")
tv = TfidfVectorizer(tokenizer=tokenize, token_pattern=None, lowercase=False)
T = tv.fit_transform(docs)

counts = X.toarray().astype(float)
N = len(docs)
df = (counts > 0).sum(axis=0)
idf = np.log((1 + N) / (1 + df)) + 1
manual = counts * idf
manual /= np.linalg.norm(manual, axis=1, keepdims=True)
print("  직접 계산한 IDF == tv.idf_ :", np.allclose(idf, tv.idf_))
print("  직접 계산한 TF-IDF == sklearn :", np.allclose(manual, T.toarray()))
print("  → 기본식: idf = ln((1+N)/(1+df)) + 1, 그리고 문서 벡터를 길이 1로(L2) 정규화합니다.\n")

# 4) 정규화된 벡터끼리는 내적이 곧 코사인 유사도
print("=== 4. 문서 간 코사인 유사도 ===")
S = cosine_similarity(T)
print("       " + "   ".join(f"d{j}" for j in range(N)))
for i in range(N):
    print(f"  d{i}  " + " ".join(f"{S[i, j]:.2f}" for j in range(N)))
print("  (T @ T.T) 와 같은가:", np.allclose((T @ T.T).toarray(), S), "\n")

# 5) 새 문서는 transform 만: 어휘와 IDF 는 학습 데이터에서 정해진 것을 그대로 쓴다
print("=== 5. 새 질의 검색 ===")
for q in ["환불은 언제 되나요", "교환 배송비 있나요", "반품 접수"]:
    qv = tv.transform([q])
    scores = (T @ qv.T).toarray().ravel()
    best = int(scores.argmax())
    hit = f"d{best} ({scores[best]:.2f}) {docs[best]}" if scores[best] > 0 else "겹치는 단어 없음"
    print(f"  {q:<12} → {hit}")
print("  → 질의에 fit_transform 을 쓰면 안 됩니다. 어휘와 IDF 가 새로 만들어져 문서 벡터와 열이 맞지 않게 됩니다.\n")

# 6) 형태소 분석기 없는 대안: 문자 n-gram
print("=== 6. 문자 n-gram (analyzer='char_wb') ===")
cg = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 3))
G = cg.fit_transform(docs)
print(f"  특성 수 {G.shape[1]}개, 예: {[f for f in cg.get_feature_names_out() if '환' in f][:6]}")
for q in ["환불은 언제 되나요", "베송은 언제 와요"]:  # 두 번째는 오타
    scores = (G @ cg.transform([q]).T).toarray().ravel()
    m_scores = (T @ tv.transform([q]).T).toarray().ravel()
    print(f"  {q:<12} 문자 n-gram → d{int(scores.argmax())} ({scores.max():.2f})   형태소 → d{int(m_scores.argmax())} ({m_scores.max():.2f})")
print("  → 오타 '베송'은 형태소 어휘에 없어 점수가 0.00(겹치는 단어 없음)이지만, 문자 n-gram 은 '송은' 조각으로 배송 문서를 찾습니다.")
print("  → 문자 n-gram 은 분석기가 필요 없고 오타·띄어쓰기에 강하지만, 특성 수가 많고 뜻과 무관한 조각도 섞입니다.")
