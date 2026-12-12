"""규정이 바뀐 날 — 세 가지 방식이 '지식 갱신'을 어떻게 처리하는지 비교한다.

상황: 11월 1일에 반품 기한이 7일에서 14일로 바뀌었다.
 - 파인튜닝: 10월에 학습을 끝낸 모델. 지식이 가중치에 굳어 있다.
 - 긴 컨텍스트: 질문마다 핸드북 전체를 프롬프트에 넣는다.
 - RAG: 질문마다 관련 단락만 검색해 넣는다.

파인튜닝한 모델은 실제로 학습시킬 수 없으므로 '학습 시점의 답을 기억하는 객체'로 흉내 냈다.
핵심은 동작 방식의 차이다: 지식이 어디에 저장되어 있고, 바꾸려면 무엇을 해야 하는가.
"""

import re

from hublab import llm

HANDBOOK = {
    "배송": "일반 배송은 결제 완료 후 영업일 기준 2~3일 안에 도착합니다.",
    "반품": "상품을 받은 날부터 7일 이내에 반품을 신청할 수 있습니다.",
    "적립금": "구매 금액의 1%가 적립금으로 쌓입니다. 적립금은 쌓인 날부터 1년이 지나면 사라집니다.",
    "상담": "전화 상담은 평일 오전 9시부터 오후 6시까지 운영합니다.",
}
SYSTEM = "주어진 자료에 근거해서만 답한다."
QUESTION = "반품은 받은 날부터 며칠 이내에 신청할 수 있나요?"


def bigrams(text: str) -> set[str]:
    out: set[str] = set()
    for w in re.findall(r"[0-9A-Za-z가-힣]+", text):
        out |= {w[i : i + 2] for i in range(len(w) - 1)} or {w}
    return out


class FineTunedModel:
    """학습 시점의 문서 내용을 '가중치'에 담은 모델을 흉내 낸다. 학습 뒤에 문서가 바뀌어도 모른다."""

    def __init__(self, training_docs: dict[str, str]):
        self.weights = dict(training_docs)  # 학습 = 그 시점의 스냅숏을 굳힌다
        self.trained_on = sum(len(v) for v in training_docs.values())

    def ask(self, question: str) -> tuple[str, int]:
        q = bigrams(question)
        best = max(self.weights.values(), key=lambda p: len(q & bigrams(p)))
        return best, len(question)  # 프롬프트에는 질문만 들어간다


def long_context(question: str, docs: dict[str, str]) -> tuple[str, int]:
    prompt = "자료:\n" + "\n".join(docs.values()) + f"\n\n질문: {question}"
    return llm.chat(prompt, system=SYSTEM).text, len(prompt)


def rag(question: str, docs: dict[str, str]) -> tuple[str, int]:
    q = bigrams(question)
    best = max(docs.values(), key=lambda p: len(q & bigrams(p)))  # 가장 관련 깊은 단락 1개
    prompt = f"자료:\n[1] {best}\n\n질문: {question}"
    return llm.chat(prompt, system=SYSTEM).text, len(prompt)


def ask_all(label: str, tuned: FineTunedModel) -> None:
    print(f"\n── {label}")
    for name, (text, size) in {
        "파인튜닝": tuned.ask(QUESTION),
        "긴 컨텍스트": long_context(QUESTION, HANDBOOK),
        "RAG": rag(QUESTION, HANDBOOK),
    }.items():
        days = re.search(r"(\d+)일 이내", text)
        print(f"  {name:<7} 프롬프트 {size:>4}자 → 반품 기한: {days.group(1) if days else '?'}일")


print("질문:", QUESTION)
tuned = FineTunedModel(HANDBOOK)  # 10월: 당시 핸드북으로 학습
ask_all("10월 (규정: 7일)", tuned)

# 11월 1일: 규정 변경. 담당자가 문서 한 줄을 고쳤다.
HANDBOOK["반품"] = "상품을 받은 날부터 14일 이내에 반품을 신청할 수 있습니다."
ask_all("11월 (규정: 14일로 변경) — 문서만 고친 직후", tuned)

# 파인튜닝 모델을 맞추려면 데이터를 다시 만들고, 학습하고, 평가하고, 배포해야 한다.
tuned = FineTunedModel(HANDBOOK)
ask_all("11월 — 파인튜닝 모델을 재학습·재배포한 뒤", tuned)

print("""
정리
 - 파인튜닝: 프롬프트가 가장 짧다. 하지만 문서가 바뀌면 재학습할 때까지 옛 답을 한다.
             실제 모델은 옛 지식과 새 지식을 섞어 답하기도 하고, 근거 문서를 가리키지도 못한다.
 - 긴 컨텍스트: 문서를 고치면 바로 반영된다. 대신 질문마다 문서 전체 길이만큼 읽힌다.
 - RAG: 문서를 고치면 바로 반영되고, 프롬프트는 관련 단락만큼만 길다.
        대신 '맞는 단락을 골라 오는' 검색 시스템을 만들고 관리해야 한다.""")
