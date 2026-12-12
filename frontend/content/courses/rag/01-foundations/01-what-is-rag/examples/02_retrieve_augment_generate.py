"""RAG 의 세 단계 — 검색(Retrieve) → 증강(Augment) → 생성(Generate) 을 한 화면에서 본다.

검색은 일부러 가장 단순한 방법(글자 2-gram 겹침)을 쓴다. 임베딩은 3강에서 다룬다.
이 단순한 검색이 어디까지 되고 어디서 무너지는지도 함께 확인한다.
"""

import re

from hublab import llm

# 지식 베이스: 고객센터 핸드북의 단락들. 실제로는 수천~수백만 개다.
PASSAGES = [
    "일반 배송은 결제 완료 후 영업일 기준 2~3일 안에 도착합니다. 제주와 도서 산간 지역은 2일이 더 걸립니다.",
    "기본 배송비는 3,000원입니다. 한 번에 50,000원 이상 주문하면 배송비가 무료입니다.",
    "상품을 받은 날부터 7일 이내에 반품을 신청할 수 있습니다. 단순 변심으로 반품하면 왕복 배송비 6,000원을 고객이 부담합니다.",
    "환불 금액은 반품 상품이 물류센터에 도착해 검수를 마친 뒤 영업일 기준 3일 안에 결제 수단으로 돌려드립니다.",
    "전화 상담은 평일 오전 9시부터 오후 6시까지 운영합니다. 채팅 상담은 매일 오전 8시부터 밤 10시까지 가능합니다.",
    "구매 금액의 1%가 적립금으로 쌓입니다. 적립금은 쌓인 날부터 1년이 지나면 사라집니다.",
]


def bigrams(text: str) -> set[str]:
    """한글·영문·숫자 단어를 글자 2개씩 잘라 모은다. '환불은' 과 '환불' 이 겹치게 하려는 것이다."""
    out: set[str] = set()
    for word in re.findall(r"[0-9A-Za-z가-힣]+", text.lower()):
        out |= {word[i : i + 2] for i in range(len(word) - 1)} or {word}
    return out


def retrieve(question: str, k: int = 2) -> list[tuple[int, int]]:
    """질문과 2-gram 이 많이 겹치는 단락 k 개를 (단락 번호, 점수) 로 돌려준다. 점수 0 은 버린다."""
    q = bigrams(question)
    scored = [(i, len(q & bigrams(p))) for i, p in enumerate(PASSAGES)]
    scored = [(i, s) for i, s in scored if s > 0]
    return sorted(scored, key=lambda x: (-x[1], x[0]))[:k]


# 모델에게 주는 규칙. "자료 밖의 지식으로 답하지 말라"가 핵심이다.
SYSTEM = "주어진 자료에 근거해서만 답한다. 답 끝에 근거 번호를 [1] 처럼 붙인다. 자료에 답이 없으면 모른다고 말한다."


def augment(question: str, hits: list[tuple[int, int]]) -> str:
    """검색된 단락을 번호와 함께 프롬프트에 끼워 넣는다."""
    context = "\n".join(f"[{n}] {PASSAGES[i]}" for n, (i, _) in enumerate(hits, start=1))
    return f"자료:\n{context}\n\n질문: {question}"


def rag(question: str) -> None:
    print("=" * 70)
    print("질문:", question)
    hits = retrieve(question)  # 1) 검색
    print("  검색 결과:", [(f"단락{i}", f"점수 {s}") for i, s in hits] or "없음")
    if not hits:
        # 근거가 하나도 없으면 모델을 부르지 않는다. 비용도 아끼고 지어낼 기회도 주지 않는다.
        print("  답: 자료에서 찾을 수 없습니다. (LLM 호출 생략)")
        return
    prompt = augment(question, hits)  # 2) 증강
    answer = llm.chat(prompt, system=SYSTEM)  # 3) 생성
    print(f"  프롬프트 길이: {len(prompt)}자 (전체 지식 베이스는 {sum(map(len, PASSAGES))}자)")
    print("  답:", answer.text)


# 질문의 낱말이 문서에 그대로 있을 때: 잘 된다
rag("배송비가 무료가 되려면 얼마 이상 주문해야 하나요?")
rag("적립금은 언제 사라지나요?")

# 지식 베이스에 아예 없는 내용: 겹치는 글자가 없어 검색 결과가 비고, 모른다고 답한다
rag("주차 할인 쿠폰 있어?")

# 답이 지식 베이스에 있는데도 못 찾는 경우: 글자 겹침 검색의 한계
rag("택배는 며칠 만에 와요?")
print()
print("마지막 질문의 답은 단락0(일반 배송은 … 2~3일 안에 도착합니다)에 있다.")
print("'택배'와 '배송', '와요'와 '도착합니다'는 뜻이 통하지만 글자가 달라서 겹침 점수가 0 이다.")
print("낱말이 아니라 뜻이 가까운 글을 찾으려면 임베딩이 필요하다 → 3강에서 직접 만든다.")
