"""검색 증강 생성(RAG): 검색 결과를 근거로 답하고 인용을 붙인다.

LLM에게 문서를 그대로 믿으라고 하지 않고, 번호가 붙은 문맥과 함께
'문맥에 없으면 모른다고 답하라'는 규칙을 줍니다. 답의 인용 번호를 검증합니다.
"""

import re

from hublab import embed, llm

docs = [
    "환불은 상품 수령 후 7일 이내에 요청할 수 있습니다.",
    "단순 변심 환불은 왕복 배송비를 고객이 부담합니다.",
    "상품 불량 환불은 배송비를 회사가 부담하며 3일 이내 처리됩니다.",
    "배송은 결제 후 2일 정도 걸립니다.",
]

vectors = embed.encode(docs, backend="hash")


def retrieve(query, k=2):
    q = embed.encode(query, kind="query", backend="hash")
    scores = vectors @ q[0]
    order = scores.argsort()[::-1][:k]
    return [(int(i), float(scores[i])) for i in order]


query = "상품이 불량인데 환불 배송비는 누가 내나요?"
hits = retrieve(query)
print("질의:", query)
for rank, (i, score) in enumerate(hits, 1):
    print(f"  [{rank}] score={score:.3f} {docs[i]}")

context = "\n".join(f"[{rank}] {docs[i]}" for rank, (i, _) in enumerate(hits, 1))
prompt = f"""다음 문맥만 사용해 답하세요. 문맥에 없으면 '확인할 수 없습니다'라고 하세요.
답의 근거가 된 문맥 번호를 [1] 형식으로 붙이세요.

{context}

질문: {query}
답:"""

answer = (
    "상품 불량으로 인한 환불 배송비는 회사가 부담합니다. [1]"
)
r = llm.chat(prompt, system="검색 근거에만 답하는 도우미", mock=answer, temperature=0)
print()
print("프롬프트 길이:", len(prompt), "자")
print("답변:", r.text)

cited = [int(x) for x in re.findall(r"\[(\d+)\]", r.text)]
print("인용 번호:", cited)
in_range = all(1 <= c <= len(hits) for c in cited) and bool(cited)
supported = all("회사" in docs[hits[c - 1][0]] for c in cited if 1 <= c <= len(hits))
print("인용 범위:", "통과" if in_range else "실패")
print("인용 근거 일치:", "통과" if supported else "실패")

print()
print("검증 포인트:")
print("- 답의 모든 주장이 인용된 문맥에 의해 뒷받침되는가?")
print("- 인용 번호가 제공된 문맥 범위 안에 있는가?")
print("- 문맥에 없는 내용을 추가하지 않았는가?")
print("- 검색이 정답 문맥을 포함하지 못하면, 답이 아니라 '검색 실패'로 처리해야 한다.")
