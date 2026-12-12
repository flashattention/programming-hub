"""답변을 주장으로 나누고, 컨텍스트가 각 주장을 지지하는지 판정해 충실도를 계산한다.

여기서는 어휘 겹침으로 간단히 판정한다. 실제 시스템에서는 NLI 모델이나 LLM 판정을 쓴다.
"""

import re

ANSWER = (
    "대성전자는 BR-7을 공급합니다. "
    "BR-7은 충전기 X200에 사용됩니다. "
    "충전기 X200은 3일 안에 배송됩니다. "
    "반품은 30일 이내입니다."
)

CONTEXT = (
    "대성전자는 한빛마켓에 부품 BR-7을 공급한다. "
    "부품 BR-7은 충전기 X200에 사용된다. "
    "충전기 X200은 전원 카테고리에 속한다."
)

STOP = {"은", "는", "이", "가", "을", "를", "에", "의", "와", "과", "도", "한", "한다", "합니다", "입니다"}


def tokens(text):
    """어휘 겹침을 조금 더 안정적으로 보기 위해 낱말과 문자 2-gram을 함께 쓴다."""
    out = set()
    for word in re.findall(r"[0-9A-Za-z가-힣]+", text.lower()):
        if len(word) >= 2:
            out.add(word)
            out |= {word[i : i + 2] for i in range(len(word) - 1)}
    return out


def split_claims(answer):
    parts = re.split(r"(?<=[.!?])\s+", answer.strip())
    return [p for p in parts if p]


claims = split_claims(ANSWER)
context_tokens = tokens(CONTEXT)

print("[1] 주장 분해")
for i, claim in enumerate(claims, 1):
    print(f"  C{i}: {claim}")

print("\n[2] 근거 지지 판정 — 어휘 겹침 0.6 이상이면 지지")
supported = []
for i, claim in enumerate(claims, 1):
    ct = tokens(claim)
    overlap = ct & context_tokens
    ratio = len(overlap) / len(ct) if ct else 0.0
    ok = ratio >= 0.6
    supported.append(ok)
    print(f"  C{i}: {ratio:.2f} {'지지' if ok else '근거 부족'}  공통={sorted(overlap)}")

score = sum(supported) / len(supported)
print(f"\n[3] 충실도 = {sum(supported)}/{len(supported)} = {score:.2f}")

print("\n[4] 실패한 주장")
for claim, ok in zip(claims, supported):
    if not ok:
        print(f"  - {claim}")

print("\n[5] 읽을 것")
print("  - 문장 전체가 아니라 주장 단위로 판정해야 부분 환각을 잡을 수 있다.")
print("  - 어휘 겹침은 동의어·부정을 놓친다. 실제로는 NLI·LLM 판정을 쓴다.")
print("  - 충실도는 '사실인가'가 아니라 '근거에 충실한가'를 측정한다.")
