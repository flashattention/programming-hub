"""멀티 쿼리 + RRF — 하나의 질의를 여러 표현으로 검색한다.

변형 생성은 LLM 프롬프트로 요청하되, 예제에서는 Mock 응답을 고정한다.
원 질의를 항상 포함해 변환이 실패해도 기본 결과를 유지한다.
"""

import json

import numpy as np
from hublab import embed, llm

DOCS = [
    ("doc-0", "반품은 수령 후 7일 이내에 신청할 수 있습니다."),
    ("doc-1", "환불은 검수 완료 후 영업일 기준 3일 이내에 처리됩니다."),
    ("doc-2", "반품 배송비는 왕복 6,000원입니다."),
    ("doc-3", "교환은 14일 이내에 같은 상품의 다른 옵션으로 가능합니다."),
    ("doc-4", "배송은 보통 2일 걸립니다."),
]
IDS = [d[0] for d in DOCS]
vectors = embed.encode([d[1] for d in DOCS], backend="hash")


def search(query, top_n=4):
    qv = embed.encode(query, kind="query", backend="hash")[0]
    scores = {IDS[i]: float(vectors[i] @ qv) for i in range(len(IDS))}
    return sorted((d for d in scores if scores[d] > 0), key=lambda d: (-scores[d], d))[:top_n]


def rrf(rankings, k=60):
    fused: dict[str, float] = {}
    for ranking in rankings:
        for rank, doc_id in enumerate(ranking, start=1):
            fused[doc_id] = fused.get(doc_id, 0.0) + 1.0 / (k + rank)
    return sorted(fused, key=lambda d: (-fused[d], d))


QUERY = "반품 접수하면 돈은 언제 들어오나요?"
prompt = f"다음 질의를 같은 의미의 검색 질의 3개로 바꿔 JSON 배열로만 답하세요: {QUERY}"
mock = '["반품 처리 기간", "환불 소요 시간", "환불 처리 며칠"]'
variants = json.loads(llm.chat(prompt, mock=mock).text)

print("[1] 원 질의와 변형")
print("  원 질의:", QUERY)
for i, variant in enumerate(variants, 1):
    print(f"  변형 {i}: {variant}")

rankings = [search(QUERY)] + [search(v) for v in variants]
print("\n[2] 각 검색의 상위 3")
for label, ranking in zip(["원 질의"] + [f"변형 {i}" for i in range(1, len(variants) + 1)], rankings):
    print(f"  {label}: {ranking[:3]}")

fused = rrf(rankings)
print("\n[3] RRF 융합 상위 3:", fused[:3])
print("  정답 후보: doc-1(환불 3일), doc-0(반품 7일), doc-2(배송비)")

print("""
[읽을 것]
 - 원 질의는 '반품' 문서를 강하게 찾지만 '환불' 문서는 아래로 밀린다.
 - '환불 소요 시간' 변형이 doc-1 을 끌어올리고, RRF 가 원 질의와 변형의 후보를 함께 살린다.
 - 원 질의를 포함하면 변형이 의도를 벗어나도 기본 결과가 남는다.
 - 변형이 서로 비슷하면 효과가 작다. 어휘·관점을 다양하게 만든다.
 - 변형 수만큼 검색 비용이 늘어난다. 2~4개에서 시작해 평가로 정한다.""")
