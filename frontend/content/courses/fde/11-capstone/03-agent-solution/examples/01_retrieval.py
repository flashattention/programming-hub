"""예제 1: 정책 문서를 임베딩으로 검색하고 근거 구절을 확인합니다.

RAG의 첫 단계는 검색입니다. 질문과 가장 가까운 정책 구절을 찾아 출처(doc_id)와
점수를 함께 봅니다. 점수 자체보다 "어떤 문서가 올라오는지"가 중요합니다.

실행: python examples/01_retrieval.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import solution


def main() -> None:
    queries = [
        "배송 지연 보상 기준이 궁금합니다",
        "파손된 상품 사진은 어떻게 접수하나요?",
        "출고 전인데 주소를 바꿀 수 있나요?",
        "법적 조치를 언급하면 어떻게 하나요?",
    ]
    for query in queries:
        print(f"\n질문: {query}")
        for doc in solution.search_policy(query, k=2):
            text = doc["text"].replace("\n", " ")
            print(f"  [{doc['score']:.3f}] {doc['doc_id']} · {doc['title']}")
            print(f"    {text[:90]}...")
    print("\n검색 결과는 답변의 근거로만 사용합니다. 점수가 낮으면 사람에게 넘깁니다.")


if __name__ == "__main__":
    main()
