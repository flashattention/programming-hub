"""검색이 필요한지 판단하고, 검색 결과의 관련성을 등급 매겨 재검색 여부를 정한다.

self-RAG·CRAG의 아이디어를 규칙 기반으로 단순화한 예제다.
"""

import re

DOCS = [
    {"id": "d1", "text": "반품은 7일 이내에 가능합니다."},
    {"id": "d2", "text": "배송비는 6,000원입니다."},
    {"id": "d3", "text": "충전기 발열 시 전원 어댑터를 확인하세요."},
]

GREETINGS = ("안녕", "고마워", "감사", "반가워")


def tokens(text):
    return {w for w in re.split(r"[^0-9A-Za-z가-힣]+", text.lower()) if len(w) >= 2}


def should_retrieve(question):
    if any(greeting in question for greeting in GREETINGS) or len(tokens(question)) == 0:
        return False, "인사·일반 대화"
    return True, "문서 근거가 필요"


def grade_doc(question, docs):
    q = tokens(question)
    graded = []
    for doc in docs:
        overlap = len(q & tokens(doc["text"]))
        level = "high" if overlap >= 2 else "low" if overlap == 1 else "none"
        graded.append((doc, level, overlap))
    return graded


QUERIES = [
    "안녕하세요",
    "반품은 며칠인가요?",
    "환불 규정 알려줘",
]

for question in QUERIES:
    need, reason = should_retrieve(question)
    print(f"[질문] {question}")
    print(f"  검색 필요: {need} ({reason})")
    if not need:
        print("  → 검색 없이 인사로 응답")
        continue
    q = tokens(question)
    ranked = sorted(DOCS, key=lambda doc: (-len(q & tokens(doc["text"])), doc["id"]))[:2]
    graded = grade_doc(question, ranked)
    for doc, level, overlap in graded:
        print(f"  - {doc['id']} [{level}] overlap={overlap} {doc['text']}")
    if all(g == "none" for _, g, _ in graded):
        print("  → 관련 근거 없음: 질의를 바꿔 재검색하거나 모른다고 답한다")
    elif any(g == "low" for _, g, _ in graded):
        print("  → 근거가 약함: 상위 결과를 넓히거나 질의를 구체화한다")
    else:
        print("  → 근거 충분: 답변 생성")

print("\n[읽을 것]")
print("  - 모든 질문에 검색하지 않는다. 인사·일반 대화는 검색 비용을 아낀다.")
print("  - 검색 결과의 관련성을 등급 매기고, 낮으면 재검색·폴백을 선택한다.")
print("  - 규칙 기반 판정은 빠르지만 표현 변형에 약하다. 애매하면 LLM 판정을 쓴다.")
print("  - 재검색은 시도한 질의를 기록해 같은 검색을 반복하지 않게 한다.")
