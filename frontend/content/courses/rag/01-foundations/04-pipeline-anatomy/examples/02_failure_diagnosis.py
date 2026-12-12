"""어느 단계가 틀렸는가 — 틀린 답을 '위에서부터' 따져 실패 단계를 가려낸다.

골든셋(질문 + 답에 꼭 들어가야 할 사실)을 두 가지 설정의 파이프라인에 돌리고,
각 질문이 어느 단계에서 무너졌는지 분류한다. 그런 다음 설정 하나를 바꿔 숫자가 어떻게 달라지는지 본다.

  사실이 문서에 없다          → 문서 누락   (지식 베이스에 넣을 문서가 없다)
  문서엔 있는데 청크엔 없다    → 청킹       (자르다가 사실이 두 조각으로 갈라졌다)
  청크엔 있는데 top-k 에 없다  → 검색       (있는데 못 찾았다)
  top-k 에 있는데 답에 없다    → 생성       (찾아 줬는데 답을 못 썼다)
"""

from pathlib import Path

import numpy as np

from hublab import embed, llm

SYSTEM = "주어진 자료에 근거해서만 답한다. 자료에 답이 없으면 모른다고 말한다."
TEXT = Path("data/handbook.txt").read_text(encoding="utf-8")

# 골든셋: (질문, 답에 꼭 들어가야 할 사실)
GOLDEN = [
    ("제주도 배송비는 얼마인가요?", "추가 배송비 3,000원"),
    ("적립금은 언제 사라지나요?", "1년이 지나면"),
    ("새벽 배송은 몇 시 이전에 주문해야 하나요?", "밤 11시 이전"),
    ("반품하면 배송비는 누가 부담하나요?", "6,000원을 고객이 부담"),
    ("신선식품은 언제 접수해야 교환할 수 있나요?", "받은 당일"),
    ("포인트는 언제 없어지나요?", "1년이 지나면"),
    ("섬에 살면 돈을 더 내나요?", "추가 배송비 3,000원"),
    ("마일리지 유효기간", "1년이 지나면"),
    ("아이디가 잠겼는데 어떻게 풀어요?", "30분"),
    ("선물 포장은 얼마인가요?", "2,000원"),
]
STAGES = ["문서 누락", "청킹", "검색", "생성", "정상"]


def fixed_chunks(text: str, size: int) -> list[str]:
    """글자 수로 뚝뚝 자른다. 문장이 어디서 끊기든 상관하지 않는다."""
    return [text[i : i + size] for i in range(0, len(text), size)]


def paragraph_chunks(text: str) -> list[str]:
    return [c.strip() for c in text.split("\n\n") if len(c.strip()) >= 40]


def squash(s: str) -> str:
    return "".join(s.split())  # 줄바꿈·공백 차이는 무시하고 비교한다


def has(text: str, fact: str) -> bool:
    return squash(fact) in squash(text)


def run(chunks: list[str], k: int) -> dict[str, list[str]]:
    vectors = embed.encode(chunks)
    result: dict[str, list[str]] = {s: [] for s in STAGES}
    for question, fact in GOLDEN:
        scores = vectors @ embed.encode(question, kind="query")[0]
        top = [int(i) for i in np.argsort(-scores)[:k]]
        context = "\n\n".join(f"[{n}] {chunks[i]}" for n, i in enumerate(top, start=1))
        answer = llm.chat(f"자료:\n{context}\n\n질문: {question}", system=SYSTEM).text

        # 위쪽 단계부터 차례로 따진다. 위가 틀리면 아래는 볼 것도 없다.
        if not has(TEXT, fact):
            stage = "문서 누락"
        elif not any(has(c, fact) for c in chunks):
            stage = "청킹"
        elif not any(has(chunks[i], fact) for i in top):
            stage = "검색"
        elif not has(answer, fact):
            stage = "생성"
        else:
            stage = "정상"
        result[stage].append(question)
    return result


def report(title: str, result: dict[str, list[str]]) -> None:
    print(f"\n■ {title}")
    for s in STAGES:
        qs = result[s]
        print(f"  {s:<6} {len(qs)}건  {' / '.join(qs)}")


a = run(fixed_chunks(TEXT, 80), k=2)
report("설정 A: 80자 고정 청킹, top-2", a)

b = run(paragraph_chunks(TEXT), k=2)
report("설정 B: 단락 청킹으로 교체, top-2  (청킹 지렛대)", b)

c = run(paragraph_chunks(TEXT), k=3)
report("설정 C: 단락 청킹, top-3  (검색 지렛대: k 늘리기)", c)

n = len(GOLDEN)
print(f"""
읽는 법
 - 정답률만 보면 A {len(a['정상'])}/{n} → B {len(b['정상'])}/{n} → C {len(c['정상'])}/{n} 이다. 이 숫자만으로는 무엇을 고칠지 알 수 없다.
 - A → B (청킹 교체): '청킹' 실패 2건이 사라졌다. 80자로 자르면 "6,000원을 / 고객이 부담"처럼 사실이 두 조각으로 갈라진다.
     동시에 두 가지 부작용이 보인다.
     · '섬에 살면' 질문은 검색 → 생성으로 옮겨 갔다. 위 단계를 고치자 가려져 있던 아래 단계의 실패가 드러난 것이다.
     · '포인트' 질문은 정상 → 검색으로 나빠졌다. 한 곳을 고치면 다른 질문이 흔들릴 수 있어서, 고칠 때마다 전체를 다시 돌린다.
 - B → C (k 2 → 3): '포인트' 질문이 풀렸다. 정답 청크가 3위에 있었기 때문이다.
     '마일리지 유효기간'은 그대로다. 문서와 낱말이 전혀 다른 짧은 질문은 k 를 조금 늘려서는 안 풀린다.
     다른 지렛대(더 나은 임베딩 모델, 하이브리드 검색, 질문 재작성)가 필요하다.
 - '문서 누락'은 어떤 설정으로도 풀리지 않는다. 파이프라인이 아니라 지식 베이스에 문서를 넣어야 한다.
 - '생성' 실패는 정답 청크가 프롬프트에 들어갔는데도 답에 사실이 없는 경우다.
     {'지금은 Mock 이라 질문과 글자가 겹치는 문장이 없으면 답을 만들지 못한다. ' if llm.is_mock() else ''}실제 모델에서도 자료를 받고도 놓치는 일이 있다.
     이때 고칠 곳은 검색이 아니라 프롬프트, 컨텍스트 구성, 모델이다.""")
