"""HyDE — 가상 답변을 임베딩해 검색하고, 원 질의와 융합한다.

가상 답변은 Mock LLM 으로 고정한다. 실제 모델에서는 환각 위험이 있으므로
원 질의 결과와 반드시 함께 사용한다.
"""

import numpy as np
from hublab import embed, llm

DOCS = [
    ("doc-0", "환불은 반품 검수 완료 후 영업일 기준 3일 이내에 처리됩니다."),
    ("doc-1", "반품은 수령 후 7일 이내에 신청할 수 있습니다."),
    ("doc-2", "배송은 보통 2일 걸립니다."),
    ("doc-3", "교환은 14일 이내에 가능합니다."),
]
IDS = [d[0] for d in DOCS]
vectors = embed.encode([d[1] for d in DOCS], backend="hash")


def rank(scores):
    return sorted(scores, key=lambda d: (-scores[d], d))


def dense_scores(text, kind):
    vec = embed.encode(text, kind=kind, backend="hash")[0]
    return {IDS[i]: float(vectors[i] @ vec) for i in range(len(IDS))}


QUERY = "돈은 언제 돌려받나요?"
prompt = f"다음 질문에 답하는 짧은 안내문을 작성하세요. 수치를 단정하지 마세요.\n질문: {QUERY}"
mock = "환불은 반품 검수 완료 후 영업일 기준 3일 이내에 처리됩니다."
hypothetical = llm.chat(prompt, mock=mock).text

base_scores = dense_scores(QUERY, "query")
hyde_scores = dense_scores(hypothetical, "passage")
# 두 점수를 각각 순위로 바꿔 RRF 로 합친다.
rankings = [rank(base_scores), rank(hyde_scores)]
fused: dict[str, float] = {}
for ranking in rankings:
    for i, doc_id in enumerate(ranking, start=1):
        fused[doc_id] = fused.get(doc_id, 0.0) + 1.0 / (60 + i)

print("[1] 원 질의:", QUERY)
print("  원 질의 상위 3:", rank(base_scores)[:3])
print("\n[2] 가상 답변 (Mock LLM)")
print(" ", hypothetical)
print("  HyDE 상위 3:", rank(hyde_scores)[:3])
print("\n[3] RRF 융합 상위 3:", sorted(fused, key=lambda d: (-fused[d], d))[:3])

print("""
[읽을 것]
 - 원 질의는 '돈', '돌려받' 같은 구어라 문서의 '환불', '처리'와 어휘가 다르다.
 - 가상 답변은 문서와 비슷한 문체·용어를 가져 doc-0 을 위로 올린다.
 - 원 질의에서 최하위였던 doc-0 이 HyDE 로 2위까지 올라온다.
 - HyDE 단독은 환각에 취약하다. 원 질의가 지킨 doc-1 과 함께 융합해 안전성을 확보한다.
 - 수치·정책을 단정하지 않게 프롬프트로 제한한다. 그래도 생성 결과를 검증해야 한다.
 - 질의마다 LLM 호출이 필요하므로 비용·지연을 측정하고 선택적으로 적용한다.""")
