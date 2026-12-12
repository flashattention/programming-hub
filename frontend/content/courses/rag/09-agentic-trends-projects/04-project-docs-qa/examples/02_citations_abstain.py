"""답변의 인용을 검증하고, 근거가 부족하면 기권한다."""

import re

CONTEXT = {
    "policy-return#c1": "반품은 수령 후 7일 이내에 가능합니다.",
    "policy-shipping#c1": "배송비는 6,000원이며 3만 원 이상 구매 시 무료입니다.",
    "faq-warranty#c1": "충전기 보증 기간은 구매일로부터 12개월입니다.",
}

ANSWERS = [
    "반품은 수령 후 7일 이내에 가능합니다 [policy-return#c1].",
    "반품은 30일 이내입니다 [policy-return#c1].",
    "보증은 12개월입니다 [faq-warranty#c1].",
    "재고는 100개입니다 [policy-return#c1].",
    "관련 내용을 찾지 못했습니다.",
]


def tokens(text):
    return {w for w in re.findall(r"[0-9A-Za-z가-힣]+", text.lower()) if len(w) >= 2}


def split_sentences(answer):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", answer) if s.strip()]


def numbers(text):
    return {n.replace(",", "") for n in re.findall(r"\d[\d,]*", text)}


def verify(answer):
    issues = []
    for sentence in split_sentences(answer):
        ids = re.findall(r"\[([A-Za-z0-9_:#-]+)\]", sentence)
        if not ids:
            issues.append(f"인용 없음: {sentence}")
            continue
        claim = re.sub(r"\[[^\]]+\]", "", sentence)
        claim_numbers = numbers(claim)
        for cid in ids:
            if cid not in CONTEXT:
                issues.append(f"없는 인용 ID: {cid}")
                continue
            context_numbers = numbers(CONTEXT[cid])
            if claim_numbers and not claim_numbers <= context_numbers:
                issues.append(f"숫자 불일치: {sorted(claim_numbers)} vs {sorted(context_numbers)}")
                continue
            overlap = len(tokens(claim) & tokens(CONTEXT[cid]))
            if overlap == 0:
                issues.append(f"인용이 주장을 지지하지 않음: {cid}")
    return issues


def answer_or_abstain(answer, query_in_scope=True):
    if not query_in_scope:
        return "모르겠습니다. 질문이 문서 범위를 벗어났습니다."
    issues = verify(answer)
    if issues:
        return "모르겠습니다. 근거를 확인하지 못했습니다."
    return answer


print("[1] 인용 검증")
for answer in ANSWERS:
    issues = verify(answer)
    print(f"  답변: {answer}")
    print(f"    {'통과' if not issues else issues}")

print("\n[2] 기권 적용")
for answer, in_scope in zip(ANSWERS, [True, True, True, True, False]):
    final = answer_or_abstain(answer, in_scope)
    print(f"  입력: {answer[:35]:<35} → {final}")

print("\n[3] 읽을 것")
print("  - 인용 ID가 컨텍스트에 없으면 즉시 실패다.")
print("  - ID가 있어도 주장과 무관하면 검증 실패다.")
print("  - 인용이 하나라도 실패하면 전체 답변을 기권하거나 실패 문장을 제거한다.")
print("  - 범위 밖 질문은 검색·생성 전에 기권하는 것이 비용을 아낀다.")
