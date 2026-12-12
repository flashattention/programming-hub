"""실습: TF-IDF 검색기 직접 구현하기

토큰화가 끝난 FAQ 문서들(토큰 리스트)을 받아 TF-IDF 벡터를 만들고, 질의와 가장 비슷한 문서를 찾습니다.
벡터는 {단어: 값} 형태의 dict(희소 표현)로 다룹니다. numpy 없이 math 만 씁니다.

1. doc_freq(docs)
   - docs: 토큰 리스트의 리스트
   - 반환: {단어: 그 단어가 나온 '문서 수'} (한 문서에 여러 번 나와도 1)
2. idf(docs)
   - 반환: {단어: ln((1 + N) / (1 + df)) + 1}   (N = 문서 수, scikit-learn 기본식)
3. tfidf_vector(tokens, idf_map)
   - TF(문서 안 등장 횟수) × IDF 를 계산한 뒤, 벡터 길이(L2 노름)가 1이 되도록 나눕니다.
   - idf_map 에 없는 단어는 버립니다. 남는 단어가 없으면 빈 dict 를 반환합니다.
4. cosine(a, b)
   - 두 희소 벡터의 코사인 유사도. 어느 한쪽이 빈 벡터(길이 0)면 0.0.
   - 입력이 정규화되어 있다고 가정하지 말고 노름으로 나누세요.
5. search(query_tokens, docs, k)
   - docs 로 IDF 를 구하고, 모든 문서와 질의를 tfidf_vector 로 바꿉니다.
   - 유사도가 0보다 큰 문서만, 유사도 내림차순(같으면 문서 번호 오름차순)으로 최대 k개를
     [(문서 번호, 유사도), ...] 로 반환합니다.
"""

import math
from collections import Counter

FAQ = [
    ["배송", "결제", "완료", "도착", "배송", "조회", "주문", "내역"],
    ["환불", "상품", "회수", "영업일", "결제", "수단", "환불"],
    ["교환", "상품", "수령", "신청", "교환", "배송비", "무료"],
    ["카드", "결제", "취소", "주문", "내역", "취소", "카드사", "반영"],
    ["회원", "등급", "최근", "주문", "금액"],
    ["포인트", "결제", "사용", "포인트", "주문", "금액", "적립"],
]


def doc_freq(docs: list[list[str]]) -> dict[str, int]:
    df: Counter = Counter()
    for tokens in docs:
        df.update(set(tokens))
    return dict(df)


def idf(docs: list[list[str]]) -> dict[str, float]:
    n = len(docs)
    return {w: math.log((1 + n) / (1 + d)) + 1 for w, d in doc_freq(docs).items()}


def tfidf_vector(tokens: list[str], idf_map: dict[str, float]) -> dict[str, float]:
    vec = {w: c * idf_map[w] for w, c in Counter(tokens).items() if w in idf_map}
    norm = math.sqrt(sum(v * v for v in vec.values()))
    if norm == 0:
        return {}
    return {w: v / norm for w, v in vec.items()}


def cosine(a: dict[str, float], b: dict[str, float]) -> float:
    na = math.sqrt(sum(v * v for v in a.values()))
    nb = math.sqrt(sum(v * v for v in b.values()))
    if na == 0 or nb == 0:
        return 0.0
    dot = sum(v * b[w] for w, v in a.items() if w in b)
    return dot / (na * nb)


def search(query_tokens: list[str], docs: list[list[str]], k: int = 3) -> list[tuple[int, float]]:
    idf_map = idf(docs)
    q = tfidf_vector(query_tokens, idf_map)
    scored = [(i, cosine(q, tfidf_vector(tokens, idf_map))) for i, tokens in enumerate(docs)]
    scored = [(i, s) for i, s in scored if s > 0]
    scored.sort(key=lambda x: (-x[1], x[0]))
    return scored[:k]


if __name__ == "__main__":
    for q in [["환불", "언제"], ["주문", "결제", "취소"], ["반품"]]:
        print(q, "→", [(i, round(s, 3)) for i, s in search(q, FAQ)])

# ------------------------------------------------------------------ 자가 채점
import numpy as np  # noqa: E402
from sklearn.feature_extraction.text import TfidfVectorizer  # noqa: E402

_docs = [["a", "b", "a"], ["b", "c"], ["c", "c", "d"], ["b"]]
assert doc_freq(_docs) == {"a": 1, "b": 3, "c": 2, "d": 1}, "doc_freq: 단어가 나온 '문서 수'를 셉니다(한 문서 안의 중복은 1번)"
assert doc_freq([]) == {}, "doc_freq: 문서가 없으면 빈 dict"

_idf = idf(_docs)
assert set(_idf) == {"a", "b", "c", "d"}, "idf: 모든 단어에 대해 값을 계산합니다"
assert math.isclose(_idf["a"], math.log(5 / 2) + 1), "idf: ln((1+N)/(1+df)) + 1 — N=4, df=1 이면 ln(5/2)+1"
assert math.isclose(_idf["b"], math.log(5 / 4) + 1), "idf: df=3 이면 ln(5/4)+1"
assert _idf["a"] > _idf["c"] > _idf["b"], "idf: 드문 단어일수록 값이 커야 합니다"

_v = tfidf_vector(["a", "b", "a", "zzz"], _idf)
assert set(_v) == {"a", "b"}, "tfidf_vector: idf_map 에 없는 단어(zzz)는 버립니다"
assert math.isclose(sum(x * x for x in _v.values()), 1.0), "tfidf_vector: L2 노름이 1이 되도록 정규화합니다"
assert math.isclose(_v["a"] / _v["b"], 2 * _idf["a"] / _idf["b"]), "tfidf_vector: 값은 (등장 횟수 × IDF) 에 비례합니다"
assert tfidf_vector(["zzz"], _idf) == {} and tfidf_vector([], _idf) == {}, "tfidf_vector: 남는 단어가 없으면 빈 dict (0 으로 나누지 않기)"

# scikit-learn 과 같은 값이어야 한다
_tv = TfidfVectorizer(analyzer=lambda toks: toks)
_T = _tv.fit_transform(FAQ).toarray()
_names = list(_tv.get_feature_names_out())
_fidf = idf(FAQ)
for _i, _toks in enumerate(FAQ):
    _mine = tfidf_vector(_toks, _fidf)
    _row = np.array([_mine.get(w, 0.0) for w in _names])
    assert np.allclose(_row, _T[_i]), f"tfidf_vector: {_i}번 문서의 값이 scikit-learn TfidfVectorizer 와 다릅니다"

assert math.isclose(cosine({"x": 1.0, "y": 1.0}, {"x": 2.0, "y": 2.0}), 1.0), "cosine: 방향이 같으면 길이가 달라도 1.0 (노름으로 나누세요)"
assert cosine({"x": 1.0}, {"y": 1.0}) == 0.0, "cosine: 겹치는 단어가 없으면 0.0"
assert math.isclose(cosine({"x": 3.0, "y": 4.0}, {"x": 1.0}), 0.6), "cosine: (3·1) / (5·1) = 0.6"
assert cosine({}, {"x": 1.0}) == 0.0 and cosine({"x": 1.0}, {}) == 0.0, "cosine: 빈 벡터와의 유사도는 0.0"

_r = search(["환불", "언제"], FAQ, k=3)
assert [i for i, _ in _r] == [1], "search: 유사도가 0인 문서는 결과에 넣지 않습니다('환불'은 1번 문서에만 있음)"
_r = search(["주문", "결제", "취소"], FAQ, k=3)
assert [i for i, _ in _r] == [3, 5, 0], f"search: 유사도 내림차순으로 k개. 지금 순서: {[i for i, _ in _r]}"
assert all(_r[j][1] >= _r[j + 1][1] for j in range(len(_r) - 1)), "search: 점수가 내림차순이어야 합니다"
_q = _tv.transform([["주문", "결제", "취소"]]).toarray()[0]
assert math.isclose(_r[0][1], float(_T[3] @ _q), rel_tol=1e-9), "search: 유사도 값이 scikit-learn 으로 계산한 코사인과 같아야 합니다"
assert search(["반품"], FAQ) == [], "search: 어휘에 없는 단어뿐이면 빈 리스트"
assert len(search(["주문"], FAQ, k=2)) == 2, "search: 최대 k개만 반환합니다"
assert [i for i, _ in search(["x"], [["x"], ["y"], ["x"]], k=5)] == [0, 2], "search: 점수가 같으면 문서 번호가 작은 것이 먼저"
print("✅ 모든 테스트 통과!")
