"""가장 단순한 RAG 전체 — 문서 → 청크 → 임베딩 → 코사인 유사도 → 프롬프트 → 답변.

앞의 두 예제를 클래스 하나로 묶었다. 40줄 남짓이 RAG 의 뼈대 전부다.
API 키가 없으면 Mock 이 프롬프트에서 질문과 가장 겹치는 문장을 뽑아 답한다(추출식).
"""

from pathlib import Path

import numpy as np

from hublab import embed, llm

SYSTEM = "주어진 자료에 근거해서만 답한다. 답 끝에 근거 번호를 [1] 처럼 붙인다. 자료에 답이 없으면 모른다고 말한다."


class NaiveRAG:
    def __init__(self) -> None:
        self.chunks: list[str] = []
        self.vectors = np.zeros((0, embed.DIM), dtype=np.float32)

    # ---------------- 색인 경로: 문서가 들어올 때 한 번
    def index(self, text: str) -> int:
        new = [p.strip() for p in text.split("\n\n")]  # 1) 청킹: 빈 줄 기준으로 나누고
        new = [c for c in new if len(c) >= 40]  #    제목처럼 너무 짧은 조각은 뺀다
        vecs = embed.encode(new)  # 2) 임베딩 (정규화되어 나온다)
        self.chunks += new  # 3) 저장: 원문과 벡터를 같은 순서로
        self.vectors = np.vstack([self.vectors, vecs])
        return len(new)

    # ---------------- 질의 경로: 질문이 올 때마다
    def search(self, question: str, k: int = 3) -> list[tuple[int, float]]:
        q = embed.encode(question, kind="query")[0]  # 4) 질문 임베딩
        scores = self.vectors @ q  # 5) 코사인 유사도
        top = np.argsort(-scores)[:k]  # 6) top-k
        return [(int(i), float(scores[i])) for i in top]

    def ask(self, question: str, k: int = 3) -> dict:
        hits = self.search(question, k)
        context = "\n\n".join(f"[{n}] {self.chunks[i]}" for n, (i, _) in enumerate(hits, start=1))
        prompt = f"자료:\n{context}\n\n질문: {question}"  # 7) 프롬프트 조립
        response = llm.chat(prompt, system=SYSTEM)  # 8) 생성
        return {"answer": response.text, "sources": [i for i, _ in hits], "prompt": prompt, "usage": response.usage}


rag = NaiveRAG()
n = rag.index(Path("data/handbook.txt").read_text(encoding="utf-8"))
print(f"색인: 청크 {n}개, 벡터 행렬 {rag.vectors.shape}")
print("모드:", "Mock" if llm.is_mock() else "실제 모델")

# ------------------------------------------------------------ 한 질문을 끝까지 따라가 본다
result = rag.ask("주말에도 문의할 수 있나요?")
print("\n" + "=" * 20, "모델에게 실제로 보낸 프롬프트", "=" * 20)
print(result["prompt"])
print("=" * 70)
print("답:", result["answer"])
print("근거 청크:", [rag.chunks[i].split("\n")[0] for i in result["sources"]])
print("입력 토큰:", result["usage"]["input_tokens"])
if llm.is_mock():
    print("※ Mock 은 추론하지 않는다. 프롬프트에서 질문과 글자가 많이 겹치는 문장 두 개를 뽑을 뿐이라")
    print("  관계없는 문장이 섞여 나오기도 한다. 실제 모델은 자료를 읽고 질문에 맞는 내용만 정리해 답한다.")

# ------------------------------------------------------------ 여러 질문
print()
for q in ["비밀번호를 여러 번 틀리면 어떻게 되나요?", "제주도 배송비는 얼마인가요?", "적립금은 언제 사라지나요?"]:
    r = rag.ask(q)
    print(f"Q. {q}\n   근거: {[rag.chunks[i].split(chr(10))[0] for i in r['sources']]}\n   A. {r['answer']}\n")

# ------------------------------------------------------------ 지식 갱신: 문서를 추가하면 바로 답할 수 있다
q = "선물 포장은 얼마인가요?"
before = rag.search(q, k=1)[0]
rag.index("[선물 포장]\n선물 포장은 상품 하나당 2,000원입니다. 결제 화면에서 선물 포장을 선택하면 메시지 카드를 함께 넣어 드립니다.")
after = rag.ask(q, k=1)
print(f"Q. {q}")
print(f"   문서 추가 전 1위: {rag.chunks[before[0]].split(chr(10))[0]} ({before[1]:.3f}) ← 답이 없는데도 '가장 가까운 것'은 항상 나온다")
print(f"   문서 추가 후 1위: {rag.chunks[after['sources'][0]].split(chr(10))[0]}")
print(f"   A. {after['answer']}")
