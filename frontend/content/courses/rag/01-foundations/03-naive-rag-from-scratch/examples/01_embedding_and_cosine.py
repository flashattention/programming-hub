"""임베딩과 코사인 유사도 — 글을 벡터로 바꾸고, 벡터 사이의 가까움을 numpy 로 직접 잰다.

hublab.embed 는 로컬 다국어 임베딩 모델(multilingual-e5-small, 384차원)을 쓴다.
API 키와 상관없이 항상 같은 값을 돌려준다.
"""

import numpy as np

from hublab import embed

np.set_printoptions(precision=3, suppress=True)

# ------------------------------------------------------------ 1. 글 → 벡터
docs = [
    "일반 배송은 결제 완료 후 영업일 기준 2~3일 안에 도착합니다.",
    "전화 상담은 평일 오전 9시부터 오후 6시까지 운영합니다.",
    "비밀번호를 5번 연속으로 틀리면 계정이 30분 동안 잠깁니다.",
]
doc_vecs = embed.encode(docs)  # 문서는 kind="passage" (기본값)
print("[1] 문서 3개를 임베딩한 결과")
print("    모양:", doc_vecs.shape, "→ 문서 하나가 숫자", doc_vecs.shape[1], "개")
print("    첫 문서의 앞 8개 값:", doc_vecs[0, :8])
print("    각 벡터의 길이(노름):", np.linalg.norm(doc_vecs, axis=1), "← 길이 1 로 정규화되어 있다")


# ------------------------------------------------------------ 2. 코사인 유사도를 직접 계산
def cosine(a: np.ndarray, b: np.ndarray) -> float:
    """두 벡터가 이루는 각의 코사인. 방향이 같으면 1, 수직이면 0, 반대면 -1."""
    return float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b)))


query = "택배는 며칠 만에 와요?"  # 1강의 글자 겹침 검색이 찾지 못한 질문
q = embed.encode(query, kind="query")[0]  # 질의는 kind="query"

print(f"\n[2] 질의: {query!r}")
for text, v in zip(docs, doc_vecs):
    print(f"    {cosine(q, v):.3f}  {text}")
print("    '택배/배송', '와요/도착합니다'는 글자가 다르지만 배송 문서의 점수가 가장 높다.")

# ------------------------------------------------------------ 3. 정규화된 벡터라면 내적 = 코사인
print("\n[3] 길이가 1 인 벡터끼리는 내적이 곧 코사인 유사도다")
print("    코사인:", np.array([cosine(q, v) for v in doc_vecs]))
print("    내적  :", doc_vecs @ q, "← 행렬 곱 한 번으로 모든 문서의 점수가 나온다")

# 정규화되지 않은 벡터에서는 내적과 코사인이 달라진다
long_vec = doc_vecs[0] * 5  # 방향은 같고 길이만 5배
print("\n    길이만 5배 늘린 벡터: 내적 =", round(float(long_vec @ q), 3), "/ 코사인 =", round(cosine(q, long_vec), 3))
print("    코사인은 방향만 본다. 그래서 검색 전에 벡터를 정규화해 두고 내적으로 계산한다.")

# ------------------------------------------------------------ 4. 점수의 '절댓값'은 믿지 않는다
unrelated = embed.encode("오늘 점심은 김치찌개를 먹었다")[0]
print("\n[4] 전혀 관계없는 문장과의 유사도:", round(cosine(q, unrelated), 3))
print("    이 모델은 관계없는 글끼리도 0.7~0.8 이 나온다. 점수는 '몇 점 이상이면 관련 있다'가 아니라")
print("    '어느 문서가 더 가까운가'를 비교하는 데 쓴다. 기준선은 모델마다 다르다.")

# ------------------------------------------------------------ 5. 질의와 문서를 구분하는 이유
same = embed.encode(query, kind="passage")[0]
print("\n[5] 같은 문장을 query 로 / passage 로 임베딩하면 벡터가 다르다. 코사인 =", round(cosine(q, same), 3))
print("    e5 계열 모델은 질의 앞에 'query: ', 문서 앞에 'passage: ' 를 붙여 학습했다.")
print("    질문은 kind='query', 저장할 문서는 kind='passage' 로 임베딩해야 제 성능이 난다.")
