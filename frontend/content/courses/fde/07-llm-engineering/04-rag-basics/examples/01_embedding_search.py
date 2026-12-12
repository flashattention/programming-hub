"""임베딩으로 문서 검색하기 — 키워드가 아니라 의미로 찾습니다.

고객센터 정책 문서를 임베딩하고, 질문과 가까운 문서를 코사인 유사도로 고릅니다.
hublab.embed 는 로컬 다국어 모델을 쓰며, 모델이 없으면 해시 임베딩으로 대체됩니다.
(해시 임베딩은 글자 겹침만 잡으므로, 아래 예시는 두 방식 모두에서 순위가 맞도록
 문서에 질문의 핵심 단어를 포함시켰습니다. 실제 모델은 동의어도 더 잘 잡습니다.)
"""

from __future__ import annotations

import numpy as np

from hublab import embed

DOCS = [
    {
        "id": "ship-period",
        "title": "배송 기간",
        "text": "일반 배송은 출고 후 평균 2~3일 걸립니다. 도서산간 지역은 1~2일 더 걸릴 수 있습니다.",
    },
    {
        "id": "jeju-fee",
        "title": "제주 추가 배송비",
        "text": "제주 지역은 추가 배송비 3,000원이 붙습니다. 결제 화면에서 미리 안내합니다.",
    },
    {
        "id": "return-window",
        "title": "반품 신청 기간",
        "text": "반품은 상품 수령 후 7일 이내에 신청할 수 있습니다. 개봉한 상품은 검수 후 결정됩니다.",
    },
    {
        "id": "refund-time",
        "title": "환불 처리 기간",
        "text": "환불은 상품 확인 후 영업일 기준 5일 안에 결제 수단으로 처리됩니다.",
    },
    {
        "id": "exchange",
        "title": "교환 절차",
        "text": "단순 변심 교환은 왕복 배송비를 고객이 부담합니다. 상품 불량은 판매자가 부담합니다.",
    },
]

print("임베딩 백엔드:", embed.backend(), "| 차원:", embed.DIM)

doc_vectors = embed.encode([doc["text"] for doc in DOCS])
print("문서 벡터 모양:", doc_vectors.shape)


def search(query: str, k: int = 2) -> list[tuple[str, float, str]]:
    query_vector = embed.encode(query, kind="query")[0]
    scores = doc_vectors @ query_vector
    order = np.argsort(-scores)[:k]
    return [(DOCS[i]["id"], float(scores[i]), DOCS[i]["text"]) for i in order]


questions = [
    "제주도로 보내면 배송비가 얼마인가요?",
    "반품은 며칠 안에 해야 하나요?",
    "환불금은 언제 들어오나요?",
    "교환하면 배송비를 누가 내나요?",
]

for question in questions:
    hits = search(question, k=2)
    print(f"\nQ. {question}")
    for rank, (doc_id, score, text) in enumerate(hits, start=1):
        print(f"  {rank}위 {doc_id:12s} 유사도 {score:.3f}  {text[:38]}...")
    assert hits[0][1] >= hits[1][1], "유사도 높은 순서로 정렬해야 합니다"

# 순위 검증: 첫 질문은 제주 문서, 두 번째는 반품, 세 번째는 환불 문서가 1위여야 합니다.
assert search(questions[0], k=1)[0][0] == "jeju-fee"
assert search(questions[1], k=1)[0][0] == "return-window"
assert search(questions[2], k=1)[0][0] == "refund-time"

print("\n정리")
print("- 임베딩 검색은 질문과 문서를 같은 벡터 공간에 놓고 가까운 것을 찾습니다.")
print("- '택배'와 '배송'처럼 표현이 달라도 의미가 가까우면 찾을 수 있습니다(모델 품질에 의존).")
print("- 검색 결과는 항상 근거 문서와 함께 보여 주고, 출처 ID를 로그에 남깁니다.")
