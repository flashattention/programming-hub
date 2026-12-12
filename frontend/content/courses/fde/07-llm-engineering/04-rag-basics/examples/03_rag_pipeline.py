"""RAG 한 바퀴 — 검색한 근거를 프롬프트에 넣고, 출처와 함께 답합니다.

1. 정책 문서를 청크로 나눠 임베딩합니다.
2. 질문과 가까운 청크를 k개 검색합니다.
3. 근거를 [1], [2] 번호로 붙인 프롬프트를 만들고 모델에 보냅니다.
4. 답변에 근거 번호가 있는지 확인하고, 근거가 없으면 거절합니다.
(Mock 응답을 지정해 결정적으로 확인합니다. 실제 모델은 같은 프롬프트로 더 유연하게 답합니다.)
"""

from __future__ import annotations

import numpy as np

from hublab import embed, llm

SYSTEM = (
    "당신은 한빛물류 고객센터 상담원입니다. "
    "제공된 자료에 근거해서만 답하고, 각 주장 끝에 [1] 같은 근거 번호를 붙입니다. "
    "자료에 답이 없으면 '제공된 자료에서 확인할 수 없습니다'라고만 답합니다."
)

DOCS = [
    ("배송 기간", "일반 배송은 출고 후 평균 2~3일 걸립니다. 도서산간은 1~2일 더 걸립니다."),
    ("제주 배송비", "제주 지역은 추가 배송비 3,000원이 붙습니다. 결제 화면에서 미리 안내합니다."),
    ("반품 기간", "반품은 상품 수령 후 7일 이내에 신청할 수 있습니다. 개봉 상품은 검수 후 결정됩니다."),
    ("환불 기간", "환불은 상품 확인 후 영업일 기준 5일 안에 결제 수단으로 처리됩니다."),
]


class Rag:
    def __init__(self) -> None:
        self.titles: list[str] = []
        self.chunks: list[str] = []
        self.vectors = np.zeros((0, embed.DIM), dtype=np.float32)

    def index(self) -> None:
        for title, text in DOCS:
            self.titles.append(title)
            self.chunks.append(text)
        self.vectors = embed.encode([f"{t}\n{c}" for t, c in zip(self.titles, self.chunks, strict=True)])

    def search(self, question: str, k: int = 2) -> list[tuple[int, float]]:
        if not self.chunks:
            return []
        query = embed.encode(question, kind="query")[0]
        scores = self.vectors @ query
        order = np.argsort(-scores)[:k]
        return [(int(i), float(scores[i])) for i in order]


def build_prompt(question: str, rag: Rag, hits: list[tuple[int, float]]) -> str:
    passages = "\n\n".join(f"[{n}] ({rag.titles[i]}) {rag.chunks[i]}" for n, (i, _) in enumerate(hits, start=1))
    return f"자료:\n{passages}\n\n질문: {question}\n\n답변에는 근거 번호를 붙이세요."


def ask(question: str, rag: Rag, mock=None, k: int = 2) -> dict:
    hits = rag.search(question, k)
    if not hits:
        return {"answer": "제공된 자료에서 확인할 수 없습니다.", "sources": [], "prompt": ""}
    prompt = build_prompt(question, rag, hits)
    response = llm.chat(prompt, system=SYSTEM, mock=mock)
    return {"answer": response.text, "sources": [rag.titles[i] for i, _ in hits], "prompt": prompt}


rag = Rag()
rag.index()
print(f"색인: {len(rag.chunks)}개 청크, 벡터 {rag.vectors.shape}")

question = "제주도로 보내면 배송비가 얼마인가요?"
result = ask(question, rag, mock="제주 지역은 추가 배송비 3,000원입니다. [1]")
print("\n[프롬프트]")
print(result["prompt"])
print("\n[답변]", result["answer"])
print("[출처]", result["sources"])

assert result["sources"][0] == "제주 배송비", "1위 출처가 제주 배송비 문서여야 합니다"
assert "[1]" in result["prompt"] and "3,000" in result["prompt"], "프롬프트에 근거와 번호가 있어야 합니다"
assert "[1]" in result["answer"], "답변에 근거 번호가 있어야 합니다"

# 근거가 없는 질문: 검색 결과가 비어 있으면 모델을 부르지 않고 거절합니다.
empty = Rag()
refusal = ask("오늘 서울 날씨 어때요?", empty)
print("\n[빈 지식베이스]", refusal["answer"])
assert refusal["answer"].startswith("제공된 자료에서") and refusal["sources"] == []

# 검색 결과가 있어도 근거에 없는 질문이면 모델이 거절하도록 지시합니다.
off_topic = ask("사장님 이름이 뭐예요?", rag, mock="제공된 자료에서 확인할 수 없습니다.")
print("[근거 없음]", off_topic["answer"])
assert "확인할 수 없습니다" in off_topic["answer"]

print("\n정리")
print("- RAG는 검색(recall)과 생성(grounding) 두 단계입니다. 둘을 따로 평가해야 합니다.")
print("- 프롬프트에는 근거를 번호로 붙이고, 답변에도 같은 번호를 요구합니다.")
print("- 검색 결과가 없거나 근거가 부족하면 추측하지 말고 거절하는 경로를 둡니다.")
