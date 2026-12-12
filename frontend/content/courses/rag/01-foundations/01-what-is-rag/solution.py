"""실습: 사내 규정 Q&A — 검색 → 증강 → 생성 세 단계를 직접 잇기

한빛마켓 고객센터 핸드북의 단락(PASSAGES)으로 질문에 답하는 가장 작은 RAG 를 완성하세요.
검색은 본문에서 본 '글자 2-gram 겹침' 을 씁니다(bigrams 함수는 이미 있습니다).

1. retrieve(question, passages, k)
   - 각 단락의 점수 = 질문의 2-gram 집합과 단락의 2-gram 집합이 겹치는 개수
   - 점수가 0 인 단락은 버립니다
   - 점수가 높은 순서로, 점수가 같으면 번호가 작은 순서로 최대 k 개의 '단락 번호'를 리스트로 반환
2. build_prompt(question, passages, hits)
   - hits 는 retrieve 가 돌려준 단락 번호 리스트입니다
   - 아래 모양의 문자열을 반환합니다 (자료 번호는 1 부터, hits 순서대로)

         자료:
         [1] 첫 번째로 검색된 단락
         [2] 두 번째로 검색된 단락

         질문: 사용자의 질문

3. answer(question, passages, k)
   - 검색 결과가 없으면 LLM 을 부르지 말고 {"answer": NO_ANSWER, "sources": []} 를 반환
   - 있으면 llm.chat(프롬프트, system=SYSTEM) 을 호출해 {"answer": 응답 텍스트, "sources": hits} 를 반환
"""

import re

from hublab import llm

PASSAGES = [
    "일반 배송은 결제 완료 후 영업일 기준 2~3일 안에 도착합니다. 제주와 도서 산간 지역은 2일이 더 걸립니다.",
    "기본 배송비는 3,000원입니다. 한 번에 50,000원 이상 주문하면 배송비가 무료입니다.",
    "상품을 받은 날부터 7일 이내에 반품을 신청할 수 있습니다. 단순 변심으로 반품하면 왕복 배송비 6,000원을 고객이 부담합니다.",
    "환불 금액은 반품 상품이 물류센터에 도착해 검수를 마친 뒤 영업일 기준 3일 안에 결제 수단으로 돌려드립니다.",
    "전화 상담은 평일 오전 9시부터 오후 6시까지 운영합니다. 채팅 상담은 매일 오전 8시부터 밤 10시까지 가능합니다.",
    "구매 금액의 1%가 적립금으로 쌓입니다. 적립금은 쌓인 날부터 1년이 지나면 사라집니다.",
    "비밀번호를 5번 연속으로 틀리면 계정이 30분 동안 잠깁니다. 비밀번호 재설정 링크는 1시간 동안만 유효합니다.",
    "VIP 회원은 모든 주문이 무료 배송이고 전용 상담 전화를 이용할 수 있습니다.",
]

SYSTEM = "주어진 자료에 근거해서만 답한다. 답 끝에 근거 번호를 [1] 처럼 붙인다. 자료에 답이 없으면 모른다고 말한다."
NO_ANSWER = "자료에서 찾을 수 없습니다."


def bigrams(text: str) -> set[str]:
    """한글·영문·숫자 단어를 글자 2개씩 잘라 모은다. 예: '환불은' → {'환불', '불은'}"""
    out: set[str] = set()
    for word in re.findall(r"[0-9A-Za-z가-힣]+", text.lower()):
        out |= {word[i : i + 2] for i in range(len(word) - 1)} or {word}
    return out


# 1. 검색
def retrieve(question: str, passages: list[str], k: int = 2) -> list[int]:
    q = bigrams(question)
    scored = [(i, len(q & bigrams(p))) for i, p in enumerate(passages)]
    scored = [(i, s) for i, s in scored if s > 0]
    scored.sort(key=lambda pair: (-pair[1], pair[0]))
    return [i for i, _ in scored[:k]]


# 2. 증강
def build_prompt(question: str, passages: list[str], hits: list[int]) -> str:
    lines = [f"[{n}] {passages[i]}" for n, i in enumerate(hits, start=1)]
    return "자료:\n" + "\n".join(lines) + f"\n\n질문: {question}"


# 3. 생성
def answer(question: str, passages: list[str], k: int = 2) -> dict:
    hits = retrieve(question, passages, k)
    if not hits:
        return {"answer": NO_ANSWER, "sources": []}
    response = llm.chat(build_prompt(question, passages, hits), system=SYSTEM)
    return {"answer": response.text, "sources": hits}


if __name__ == "__main__":
    for q in ["적립금은 언제 사라지나요?", "비밀번호를 여러 번 틀리면 어떻게 되나요?", "주차 할인 쿠폰 있어?"]:
        result = answer(q, PASSAGES)
        print(f"Q. {q}\n   근거 단락: {result['sources']}\n   A. {result['answer']}\n")

    # ------------------------------------------------------------------ 자가 채점
    # 1) 검색
    assert retrieve("적립금은 언제 사라지나요?", PASSAGES, k=1) == [5], "적립금 질문의 1위는 5번 단락이어야 합니다"
    assert retrieve("배송비가 무료가 되려면 얼마 이상 주문해야 하나요?", PASSAGES, k=3) == [1, 7, 2], (
        "점수가 높은 순서로, 최대 k 개의 단락 번호를 반환하세요"
    )
    assert retrieve("주차 할인 쿠폰 있어?", PASSAGES, k=3) == [], "겹치는 2-gram 이 없는 단락(점수 0)은 결과에 넣지 않습니다"
    tie = ["환불 안내", "배송 안내", "환불 문의"]
    assert retrieve("환불", tie, k=2) == [0, 2], "점수가 같으면 번호가 작은 단락이 먼저 와야 합니다"
    assert retrieve("환불 배송 안내", tie, k=5) == [0, 1, 2], "k 가 단락 수보다 커도 점수가 있는 단락만 반환합니다"
    assert len(retrieve("배송", PASSAGES, k=1)) == 1, "k 개까지만 반환해야 합니다"

    # 2) 증강
    p = build_prompt("언제 와요?", ["가", "나", "다"], [2, 0])
    assert p == "자료:\n[1] 다\n[2] 가\n\n질문: 언제 와요?", f"프롬프트 모양이 다릅니다:\n{p!r}"

    # 3) 생성: llm.chat 이 언제, 무엇으로 불리는지 기록해서 확인한다
    calls: list[dict] = []
    real_chat = llm.chat

    def spy(messages, **kw):
        calls.append({"messages": messages, **kw})
        return real_chat(messages, **kw)

    llm.chat = spy
    try:
        out = answer("전화 상담은 몇 시까지 하나요?", PASSAGES, k=2)
        assert len(calls) == 1, "검색 결과가 있으면 llm.chat 을 정확히 한 번 호출해야 합니다"
        assert calls[0].get("system") == SYSTEM, "llm.chat 에 system=SYSTEM 을 넘기세요"
        sent = calls[0]["messages"]
        assert isinstance(sent, str) and PASSAGES[4] in sent and "질문: 전화 상담은 몇 시까지 하나요?" in sent, (
            "모델에게 보내는 프롬프트에 검색된 단락과 질문이 들어 있어야 합니다 (build_prompt 를 쓰세요)"
        )
        assert PASSAGES[5] not in sent, "검색되지 않은 단락까지 프롬프트에 넣으면 안 됩니다"
        assert out["sources"] == retrieve("전화 상담은 몇 시까지 하나요?", PASSAGES, k=2), "sources 에는 검색된 단락 번호를 담으세요"
        assert isinstance(out["answer"], str) and out["answer"], "answer 에는 모델의 응답 텍스트를 담으세요"

        calls.clear()
        out = answer("주차 할인 쿠폰 있어?", PASSAGES)
        assert out == {"answer": NO_ANSWER, "sources": []}, "검색 결과가 없으면 NO_ANSWER 와 빈 sources 를 반환하세요"
        assert calls == [], "검색 결과가 없으면 LLM 을 호출하지 않아야 합니다"
    finally:
        llm.chat = real_chat

    print("✅ 모든 테스트 통과!")
