"""실습: numpy 만으로 가장 단순한 RAG 만들기

data/handbook.txt(한빛마켓 고객센터 핸드북)로 질문에 답하는 RAG 를 완성하세요.
임베딩은 hublab.embed 를, 유사도 계산과 top-k 선택은 numpy 를 씁니다.

1. split_paragraphs(text, min_chars=40)
   - 빈 줄("\\n\\n")로 나누고, 각 조각의 앞뒤 공백을 떼고, min_chars 보다 짧은 조각은 버립니다
2. normalize(vectors)
   - (n, d) 배열의 각 행을 길이(L2 노름) 1 로 만든 새 배열을 반환합니다
   - 길이가 0 인 행은 0 벡터 그대로 둡니다 (0 으로 나누지 않게)
3. top_k(query_vec, doc_vecs, k)
   - 코사인 유사도가 높은 순서로 [(문서 번호, 점수), ...] 를 최대 k 개 반환합니다
   - 입력 벡터는 정규화되어 있지 않을 수 있습니다 → normalize 를 쓰세요
   - 번호는 int, 점수는 float 로 바꿔 담습니다
4. NaiveRAG
   - index(text): 청킹 → embed.encode(청크들) → self.chunks 와 self.vectors 에 이어 붙이고, 추가한 청크 수를 반환
   - search(question, k): 질문을 embed.encode(question, kind="query") 로 임베딩해 top_k 결과를 반환
   - ask(question, k): 검색 → 프롬프트 조립 → llm.chat(프롬프트, system=SYSTEM)
       프롬프트 모양:  "자료:\\n[1] 청크\\n\\n[2] 청크\\n\\n질문: 질문"   (청크 사이와 질문 앞은 빈 줄 하나)
       반환: {"answer": 응답 텍스트, "sources": [청크 번호, ...]}   (sources 는 검색 순위 순서)
"""

from pathlib import Path

import numpy as np

from hublab import embed, llm

SYSTEM = "주어진 자료에 근거해서만 답한다. 답 끝에 근거 번호를 [1] 처럼 붙인다. 자료에 답이 없으면 모른다고 말한다."


# 1. 청킹
def split_paragraphs(text: str, min_chars: int = 40) -> list[str]:
    parts = [p.strip() for p in text.split("\n\n")]
    return [p for p in parts if len(p) >= min_chars]


# 2. 정규화
def normalize(vectors: np.ndarray) -> np.ndarray:
    vectors = np.asarray(vectors, dtype=np.float32)
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    return vectors / np.where(norms == 0, 1.0, norms)


# 3. 코사인 유사도 top-k
def top_k(query_vec: np.ndarray, doc_vecs: np.ndarray, k: int) -> list[tuple[int, float]]:
    q = normalize(np.asarray(query_vec).reshape(1, -1))[0]
    scores = normalize(doc_vecs) @ q
    order = np.argsort(-scores)[:k]
    return [(int(i), float(scores[i])) for i in order]


# 4. 파이프라인
class NaiveRAG:
    def __init__(self) -> None:
        self.chunks: list[str] = []
        self.vectors = np.zeros((0, embed.DIM), dtype=np.float32)

    def index(self, text: str) -> int:
        new = split_paragraphs(text)
        if not new:
            return 0
        self.chunks += new
        self.vectors = np.vstack([self.vectors, embed.encode(new)])
        return len(new)

    def search(self, question: str, k: int = 3) -> list[tuple[int, float]]:
        q = embed.encode(question, kind="query")[0]
        return top_k(q, self.vectors, k)

    def ask(self, question: str, k: int = 3) -> dict:
        hits = self.search(question, k)
        context = "\n\n".join(f"[{n}] {self.chunks[i]}" for n, (i, _) in enumerate(hits, start=1))
        prompt = f"자료:\n{context}\n\n질문: {question}"
        response = llm.chat(prompt, system=SYSTEM)
        return {"answer": response.text, "sources": [i for i, _ in hits]}


if __name__ == "__main__":
    handbook = Path("data/handbook.txt").read_text(encoding="utf-8")
    rag = NaiveRAG()
    print("색인한 청크 수:", rag.index(handbook))
    for q in ["제주도 배송비는 얼마인가요?", "적립금은 언제 사라지나요?"]:
        r = rag.ask(q)
        print(f"Q. {q}\n   근거 청크 번호: {r['sources']}\n   A. {r['answer']}\n")

    # ------------------------------------------------------------------ 자가 채점
    # 1) 청킹
    sample = "제목\n\n  첫 단락입니다. 충분히 긴 문장으로 채웁니다.  \n\n\n\n둘째 단락입니다. 이것도 충분히 깁니다.\n줄바꿈도 있습니다."
    got = split_paragraphs(sample, min_chars=10)
    assert got == ["첫 단락입니다. 충분히 긴 문장으로 채웁니다.", "둘째 단락입니다. 이것도 충분히 깁니다.\n줄바꿈도 있습니다."], (
        f"빈 줄로 나누고, 공백을 떼고, 짧은 조각을 버리세요. 결과: {got}"
    )
    assert split_paragraphs(sample, min_chars=1)[0] == "제목", "min_chars 인자를 사용하세요"
    chunks = split_paragraphs(handbook)
    assert len(chunks) == 10 and chunks[0].startswith("[배송 기간]"), "핸드북은 제목을 뺀 10개 청크가 되어야 합니다"

    # 2) 정규화
    m = np.array([[3.0, 4.0], [0.0, 0.0], [-2.0, 0.0]])
    n = normalize(m)
    assert n is not None and np.allclose(n, [[0.6, 0.8], [0.0, 0.0], [-1.0, 0.0]]), "각 행을 자기 길이로 나누세요 (0 벡터는 그대로)"
    assert np.allclose(m, [[3.0, 4.0], [0.0, 0.0], [-2.0, 0.0]]), "입력 배열을 바꾸지 말고 새 배열을 반환하세요"

    # 3) top-k: 정규화되지 않은 벡터로 검증한다
    docs = np.array([[10.0, 0.0], [1.0, 1.0], [0.0, 3.0], [-1.0, 0.0], [2.0, 0.1]])
    res = top_k(np.array([5.0, 0.0]), docs, 3)
    assert [i for i, _ in res] == [0, 4, 1], f"코사인 유사도 순서가 아닙니다 (길이가 아니라 방향으로 비교하세요): {res}"
    assert abs(res[0][1] - 1.0) < 1e-5 and abs(res[2][1] - 0.70710678) < 1e-5, "점수는 코사인 유사도여야 합니다 (내적 그대로가 아닙니다)"
    assert all(type(i) is int and type(s) is float for i, s in res), "번호는 int, 점수는 float 로 바꿔 담으세요"
    assert [i for i, _ in top_k(np.array([0.0, 1.0]), docs, 10)] == [2, 1, 4, 0, 3], "k 가 문서 수보다 크면 전부를 순서대로 반환합니다"
    assert [i for i, _ in top_k(np.array([-1.0, 0.2]), docs, 1)] == [3], "k=1 이면 가장 가까운 하나만 반환합니다"

    # 4) 파이프라인
    rag = NaiveRAG()
    assert rag.index(handbook) == 10, "index 는 추가한 청크 수를 반환해야 합니다"
    assert rag.chunks == chunks and rag.vectors.shape == (10, embed.DIM), "청크와 벡터를 같은 순서로 저장하세요"
    expected = {
        "제주도 배송비는 얼마인가요?": "[배송비]",
        "주말에도 문의할 수 있나요?": "[고객센터 운영 시간]",
        "비밀번호를 잊어버렸어요": "[계정과 비밀번호]",
        "적립금은 언제 사라지나요?": "[적립금]",
        "새벽 배송 되는 지역이 어디예요?": "[새벽 배송]",
    }
    for question, title in expected.items():
        hits = rag.search(question, k=3)
        assert len(hits) == 3, "search 는 k 개를 반환해야 합니다"
        assert rag.chunks[hits[0][0]].startswith(title), f"{question!r} 의 1위는 {title} 청크여야 합니다 (질문은 kind='query' 로 임베딩했나요?)"
        assert hits[0][1] >= hits[1][1] >= hits[2][1], "점수가 높은 순서로 정렬하세요"

    added = rag.index("[선물 포장]\n선물 포장은 상품 하나당 2,000원입니다. 결제 화면에서 선택하면 메시지 카드를 함께 넣어 드립니다.")
    assert added == 1 and len(rag.chunks) == 11 and rag.vectors.shape[0] == 11, "index 를 다시 부르면 기존 색인 뒤에 이어 붙어야 합니다"
    assert rag.search("선물 포장은 얼마인가요?", k=1)[0][0] == 10, "새로 추가한 문서가 바로 검색되어야 합니다"

    calls: list[dict] = []
    real_chat = llm.chat

    def spy(messages, **kw):
        calls.append({"messages": messages, **kw})
        return real_chat(messages, **kw)

    llm.chat = spy
    try:
        q = "제주도 배송비는 얼마인가요?"
        out = rag.ask(q, k=2)
    finally:
        llm.chat = real_chat
    hits = rag.search(q, k=2)
    assert len(calls) == 1 and calls[0].get("system") == SYSTEM, "ask 는 llm.chat 을 system=SYSTEM 으로 한 번 호출해야 합니다"
    want = f"자료:\n[1] {rag.chunks[hits[0][0]]}\n\n[2] {rag.chunks[hits[1][0]]}\n\n질문: {q}"
    assert calls[0]["messages"] == want, f"프롬프트 모양이 다릅니다.\n기대:\n{want}\n\n실제:\n{calls[0]['messages']}"
    assert out["sources"] == [i for i, _ in hits], "sources 에는 검색 순위 순서대로 청크 번호를 담으세요"
    assert isinstance(out["answer"], str) and out["answer"], "answer 에는 모델의 응답 텍스트를 담으세요"

    print("✅ 모든 테스트 통과!")
