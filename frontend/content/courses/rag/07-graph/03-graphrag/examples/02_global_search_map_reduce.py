"""커뮤니티 요약을 골라 map-reduce로 전역 질문에 답한다.

실제 시스템에서는 요약을 인덱싱 시점에 만들어 저장한다. 여기서는 흐름을 보기 위해
작은 커뮤니티와 고정 요약을 사용한다.
"""

import re

from hublab import llm

SUMMARY = {
    "C1": "대성전자는 BR-7을 공급하고 BR-7은 충전기 X200에 쓰인다. 대성물산과 계열 관계다.",
    "C2": "한빛물류가 서울창고를 운영하며, 서울창고의 재고 문제가 배송 지연을 일으켰다.",
    "C3": "전원 카테고리는 충전기와 어댑터를 포함한다. 계절 수요 변동이 크다.",
}

QUERY = "공급망 리스크의 주요 원인은?"


def tokens(text: str) -> set[str]:
    return {w for w in re.split(r"[^0-9A-Za-z가-힣]+", text.lower()) if w}


def select(summaries: dict[str, str], query: str, top_k: int = 2) -> list[str]:
    q = tokens(query)
    scored = []
    for cid, text in summaries.items():
        score = len(q & tokens(text))
        scored.append((score, cid))
    scored.sort(key=lambda pair: (-pair[0], pair[1]))
    return [cid for score, cid in scored[:top_k] if score > 0]


chosen = select(SUMMARY, QUERY)
print("[1] 선택된 커뮤니티", chosen)

partials = []
for cid in chosen:
    answer = llm.chat(
        f"질문: {QUERY}\n커뮤니티 요약: {SUMMARY[cid]}",
        system="요약에 근거해서만 부분 답을 만든다.",
        mock=f"[{cid}] " + SUMMARY[cid].split(".")[0] + ".",
    ).text
    partials.append((cid, answer))

print("\n[2] map — 커뮤니티별 부분 답")
for cid, answer in partials:
    print(f"  {cid}: {answer}")

joined = "\n".join(f"[{cid}] {answer}" for cid, answer in partials)
final = llm.chat(
    f"질문: {QUERY}\n부분 답:\n{joined}",
    system="부분 답을 종합하고, 근거 커뮤니티를 표시한다.",
    mock="공급망 리스크의 주요 원인은 재고 관리 문제로 인한 배송 지연과 특정 부품 의존입니다. [C1][C2]",
).text

print("\n[3] reduce — 최종 답")
print(" ", final)

print("\n[4] 읽을 것")
print("  - 모든 커뮤니티를 map에 넣으면 비용이 선형으로 늘어난다. 선택 단계가 먼저다.")
print("  - 부분 답에는 근거 커뮤니티 ID를 붙여야 reduce와 인용이 쉬워진다.")
print("  - 요약에 없는 내용은 답에 넣지 않도록 시스템 지시를 둔다.")
print("  - 위 선택은 어휘 겹침만 본다. 실제로는 임베딩·엔티티 매칭을 함께 쓴다.")
