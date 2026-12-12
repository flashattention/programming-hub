"""과제: 작은 RAG 지식베이스를 완성하세요.

한빛물류 정책 문서를 청킹·임베딩해 검색하고, 근거 번호를 붙여 답하는 모듈입니다.

1. chunk_text(text, size=100, overlap=20) -> list[str]
   - size 글자 단위로 자르되, 다음 청크는 overlap 글자만큼 겹칩니다.
   - 시작 위치는 0, size-overlap, 2*(size-overlap), ... 입니다.
   - 마지막 조각이 남으면 포함하고 종료합니다.
   - 빈 문자열이면 [] 을 반환합니다.
   - size <= 0 이거나 overlap < 0 또는 overlap >= size 이면 ValueError.

2. KnowledgeBase
   - add(doc_id, title, text) -> int
       text 를 chunk_text 로 나누고, 각 청크를 f"{title}\\n{청크}" 로 임베딩해 저장합니다.
       doc_id·title·청크를 같은 순서로 보관하고, 추가한 청크 수를 반환합니다.
   - search(query, k=2) -> list[(doc_id, chunk_index, score)]
       질문을 embed.encode(query, kind="query") 로 임베딩하고 코사인 유사도 순으로 k 개를 반환합니다.
       chunk_index 는 그 문서 안에서 몇 번째 청크인지(0부터)입니다.
       문서가 없으면 [] 을 반환합니다.
   - ask(query, k=2, mock=None) -> dict
       검색 결과가 없으면 llm 을 호출하지 않고
       {"answer": "제공된 자료에서 확인할 수 없습니다.", "sources": [], "prompt": ""} 를 반환합니다.
       있으면 아래 형식의 프롬프트를 만들고 llm.chat(prompt, system=SYSTEM, mock=mock) 을 호출합니다.
           "자료:\\n[1] (제목) 본문\\n\\n[2] (제목) 본문\\n\\n질문: 질문"
       반환: {"answer": 응답 텍스트, "sources": [검색 순위 순서의 doc_id, ...], "prompt": 프롬프트}

SYSTEM 상수는 그대로 사용합니다.

실행: python exercise.py
정답: solution.py
"""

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
    # TODO 1: size·overlap 검증 후 겹치는 창으로 자르세요.
    return [text] if text else []


class KnowledgeBase:
    def __init__(self) -> None:
        self.doc_ids: list[str] = []
        self.titles: list[str] = []
        self.chunks: list[str] = []
        self.vectors = np.zeros((0, embed.DIM), dtype=np.float32)

    def add(self, doc_id: str, title: str, text: str) -> int:
        # TODO 2: 청킹 → 임베딩 → 같은 순서로 저장, 추가한 청크 수 반환
        return 0

    def search(self, query: str, k: int = 2) -> list[tuple[str, int, float]]:
        # TODO 3: 질의 임베딩과 코사인 유사도 top-k
        return []

    def ask(self, query: str, k: int = 2, mock=None) -> dict:
        # TODO 4: 검색 → 프롬프트 조립 → llm.chat → sources
        return {"answer": "", "sources": [], "prompt": ""}


if __name__ == "__main__":
    try:
        # 1) 청킹
        text = "".join(str(i % 10) for i in range(300))
        chunks = chunk_text(text, size=100, overlap=20)
        assert len(chunks) == 4, f"300자를 size=100, overlap=20 으로 자르면 4개여야 합니다 (현재 {len(chunks)}개)"
        assert chunks[0] == text[:100] and chunks[1] == text[80:180], "다음 청크는 80자에서 시작해야 합니다(겹침 20)"
        assert all(len(c) <= 100 for c in chunks), "청크는 size 를 넘지 않아야 합니다"
        assert chunk_text("") == [], "빈 문자열은 빈 리스트"
        try:
            chunk_text("abc", size=10, overlap=10)
        except ValueError:
            pass
        else:
            raise AssertionError("overlap >= size 이면 ValueError 여야 합니다")

        # 2) 색인
        kb = KnowledgeBase()
        assert kb.search("제주") == [], "문서가 없으면 검색 결과는 빈 리스트"
        added = kb.add(*DOCS[0]) + kb.add(*DOCS[1]) + kb.add(*DOCS[2]) + kb.add(*DOCS[3])
        assert added == len(kb.chunks) and added >= 4, "add 는 추가한 청크 수를 반환해야 합니다"
        assert kb.vectors.shape == (len(kb.chunks), embed.DIM)

        # 3) 검색
        hit = kb.search("제주도 배송비는 얼마인가요?", k=2)
        assert len(hit) == 2, "k 개를 반환해야 합니다"
        assert hit[0][0] == "jeju", f"제주 질문의 1위는 jeju 문서여야 합니다 (현재 {hit[0][0]})"
        assert hit[0][2] >= hit[1][2], "점수는 높은 순서여야 합니다"
        assert kb.search("환불은 언제 되나요?", k=1)[0][0] == "refund", "환불 질문의 1위는 refund 문서여야 합니다"
        assert kb.search("반품은 며칠 안에 해야 하나요?", k=1)[0][0] == "return"

        # 4) 근거 있는 답변
        result = kb.ask("제주도 배송비 얼마인가요?", k=2, mock="제주는 추가 배송비 3,000원입니다. [1]")
        assert result["sources"][0] == "jeju", "sources 는 검색 순위 순서여야 합니다"
        assert result["prompt"].startswith("자료:\n[1] (제주 배송비) "), "프롬프트 형식이 다릅니다"
        assert "\n\n[2] (" in result["prompt"] and result["prompt"].endswith("질문: 제주도 배송비 얼마인가요?"), "프롬프트에 2위 근거와 질문이 있어야 합니다"
        assert "[1]" in result["answer"] and "3,000" in result["prompt"]

        # 5) 근거가 없을 때
        empty = KnowledgeBase()
        refusal = empty.ask("오늘 날씨 어때요?", mock="호출되면 안 됩니다")
        assert refusal["answer"] == "제공된 자료에서 확인할 수 없습니다.", "검색 결과가 없으면 거절해야 합니다"
        assert refusal["sources"] == [] and refusal["prompt"] == ""

        # 6) 청크 인덱스
        doc_id, chunk_index, _ = kb.search("제주도 배송비", k=1)[0]
        assert doc_id == "jeju" and chunk_index == 0, "chunk_index 는 문서 안에서 0부터 시작합니다"

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
