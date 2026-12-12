"""정답: 작은 RAG 지식베이스"""

from __future__ import annotations

import numpy as np

from hublab import embed, llm

SYSTEM = (
    "당신은 한빛물류 고객센터 상담원입니다. 제공된 자료에 근거해서만 답하고, "
    "각 주장 끝에 [1] 같은 근거 번호를 붙입니다. 자료에 답이 없으면 "
    "'제공된 자료에서 확인할 수 없습니다'라고만 답합니다."
)

DOCS = [
    ("ship", "배송 기간", "일반 배송은 출고 후 평균 2~3일 걸립니다. 도서산간은 1~2일 더 걸립니다."),
    ("jeju", "제주 배송비", "제주 지역은 추가 배송비 3,000원이 붙습니다. 결제 화면에서 미리 안내합니다."),
    ("return", "반품 기간", "반품은 상품 수령 후 7일 이내에 신청할 수 있습니다. 개봉 상품은 검수 후 결정됩니다."),
    ("refund", "환불 기간", "환불은 상품 확인 후 영업일 기준 5일 안에 결제 수단으로 처리됩니다."),
]


def chunk_text(text: str, size: int = 100, overlap: int = 20) -> list[str]:
    if size <= 0:
        raise ValueError("size 는 1 이상이어야 합니다")
    if overlap < 0 or overlap >= size:
        raise ValueError("overlap 은 0 이상 size 미만이어야 합니다")
    if not text:
        return []
    step = size - overlap
    chunks = []
    for start in range(0, len(text), step):
        chunks.append(text[start : start + size])
        if start + size >= len(text):
            break
    return chunks


class KnowledgeBase:
    def __init__(self) -> None:
        self.doc_ids: list[str] = []
        self.titles: list[str] = []
        self.chunks: list[str] = []
        self.chunk_indices: list[int] = []
        self.locations: dict[tuple[str, int], int] = {}
        self.vectors = np.zeros((0, embed.DIM), dtype=np.float32)

    def add(self, doc_id: str, title: str, text: str) -> int:
        pieces = chunk_text(text)
        for index, piece in enumerate(pieces):
            self.doc_ids.append(doc_id)
            self.titles.append(title)
            self.chunks.append(piece)
            self.chunk_indices.append(index)
            self.locations[(doc_id, index)] = len(self.chunks) - 1
        if pieces:
            new_vectors = embed.encode([f"{title}\n{piece}" for piece in pieces])
            self.vectors = np.vstack([self.vectors, new_vectors])
        return len(pieces)

    def search(self, query: str, k: int = 2) -> list[tuple[str, int, float]]:
        if not self.chunks:
            return []
        query_vector = embed.encode(query, kind="query")[0]
        scores = self.vectors @ query_vector
        order = np.argsort(-scores)[:k]
        return [(self.doc_ids[i], self.chunk_indices[i], float(scores[i])) for i in order]

    def ask(self, query: str, k: int = 2, mock=None) -> dict:
        hits = self.search(query, k)
        if not hits:
            return {"answer": "제공된 자료에서 확인할 수 없습니다.", "sources": [], "prompt": ""}
        index_by_hit = [self.locations[(doc_id, chunk_index)] for doc_id, chunk_index, _ in hits]
        passages = "\n\n".join(
            f"[{n}] ({self.titles[i]}) {self.chunks[i]}" for n, i in enumerate(index_by_hit, start=1)
        )
        prompt = f"자료:\n{passages}\n\n질문: {query}"
        response = llm.chat(prompt, system=SYSTEM, mock=mock)
        return {"answer": response.text, "sources": [doc_id for doc_id, _, _ in hits], "prompt": prompt}


if __name__ == "__main__":
    # 1) 청킹
    text = "".join(str(i % 10) for i in range(300))
    chunks = chunk_text(text, size=100, overlap=20)
    assert len(chunks) == 4
    assert chunks[0] == text[:100] and chunks[1] == text[80:180]
    assert all(len(c) <= 100 for c in chunks)
    assert chunk_text("") == []
    try:
        chunk_text("abc", size=10, overlap=10)
    except ValueError:
        pass
    else:
        raise AssertionError("overlap >= size 이면 ValueError 여야 합니다")

    # 2) 색인
    kb = KnowledgeBase()
    assert kb.search("제주") == []
    added = kb.add(*DOCS[0]) + kb.add(*DOCS[1]) + kb.add(*DOCS[2]) + kb.add(*DOCS[3])
    assert added == len(kb.chunks) and added >= 4
    assert kb.vectors.shape == (len(kb.chunks), embed.DIM)

    # 3) 검색
    hit = kb.search("제주도 배송비는 얼마인가요?", k=2)
    assert len(hit) == 2
    assert hit[0][0] == "jeju"
    assert hit[0][2] >= hit[1][2]
    assert kb.search("환불은 언제 되나요?", k=1)[0][0] == "refund"
    assert kb.search("반품은 며칠 안에 해야 하나요?", k=1)[0][0] == "return"

    # 4) 근거 있는 답변
    result = kb.ask("제주도 배송비 얼마인가요?", k=2, mock="제주는 추가 배송비 3,000원입니다. [1]")
    assert result["sources"][0] == "jeju"
    assert result["prompt"].startswith("자료:\n[1] (제주 배송비) ")
    assert "\n\n[2] (" in result["prompt"] and result["prompt"].endswith("질문: 제주도 배송비 얼마인가요?")
    assert "[1]" in result["answer"] and "3,000" in result["prompt"]

    # 5) 근거가 없을 때
    empty = KnowledgeBase()
    refusal = empty.ask("오늘 날씨 어때요?", mock="호출되면 안 됩니다")
    assert refusal["answer"] == "제공된 자료에서 확인할 수 없습니다."
    assert refusal["sources"] == [] and refusal["prompt"] == ""

    # 6) 청크 인덱스
    doc_id, chunk_index, _ = kb.search("제주도 배송비", k=1)[0]
    assert doc_id == "jeju" and chunk_index == 0

    print("✅ 모든 테스트 통과!")
