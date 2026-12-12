"""인용 검증기 — 주장별 지원 여부와 숫자 일치를 검사한다.

토큰 겹침은 값싼 1차 검증이다. 실제 시스템에서는 NLI/LLM judge 를 더한다.
"""

import re

CONTEXTS = {
    1: "반품은 수령 후 7일 이내에 신청할 수 있습니다. 반품 배송비는 왕복 6,000원입니다.",
    2: "환불은 검수 완료 후 영업일 기준 3일 이내에 처리됩니다.",
}
ANSWER = (
    "반품은 수령 후 7일 이내입니다 [1]. "
    "환불은 영업일 기준 3일 이내에 처리됩니다 [2]. "
    "반품 배송비는 6,500원입니다 [1]. "
    "교환은 14일 이내에 가능합니다 [2]."
)

TOKEN = re.compile(r"[0-9a-z가-힣]+")
CITE = re.compile(r"\[(\d+(?:\s*,\s*\d+)*)\]")
NUMBER = re.compile(r"\d[\d,]*")


def tokens(text):
    return TOKEN.findall(text.lower())


def citations(text):
    out = []
    for group in CITE.findall(text):
        out.extend(int(n.strip()) for n in group.split(","))
    return out


def split_claims(answer):
    return [part.strip() for part in re.split(r"(?<=[.!?])\s+", answer) if part.strip()]


def normalize_number(value):
    return value.replace(",", "")


report = []
for claim in split_claims(ANSWER):
    cites = citations(claim)
    unknown = [n for n in cites if n not in CONTEXTS]
    claim_text = CITE.sub("", claim).strip()
    claim_tokens = set(tokens(claim_text))
    cited_text = " ".join(CONTEXTS[n] for n in cites if n in CONTEXTS)
    cited_tokens = set(tokens(cited_text))
    coverage = len(claim_tokens & cited_tokens) / max(len(claim_tokens), 1)

    missing_numbers = [
        value for value in NUMBER.findall(claim_text)
        if normalize_number(value) not in {normalize_number(v) for v in NUMBER.findall(cited_text)}
    ]
    supported = bool(cites) and not unknown and coverage >= 0.5 and not missing_numbers
    report.append({
        "claim": claim_text,
        "cites": cites,
        "unknown": unknown,
        "coverage": round(coverage, 2),
        "missing_numbers": missing_numbers,
        "supported": supported,
    })

print("[1] 주장별 검증")
for row in report:
    status = "지원" if row["supported"] else "문제"
    print(f"  [{status}] {row['claim']}")
    print(f"    인용={row['cites']} 미지원인용={row['unknown']} "
          f"근거겹침={row['coverage']:.2f} 불일치숫자={row['missing_numbers']}")

failed = [row for row in report if not row["supported"]]
print(f"\n[2] 검증 결과: {len(report) - len(failed)}/{len(report)} 통과")
if failed:
    print("  재생성 프롬프트에 넣을 피드백:")
    for row in failed:
        print(f"   - '{row['claim']}'의 인용과 숫자를 근거에 맞게 고치세요.")

print("""
[읽을 것]
 - 첫 두 문장은 인용과 근거가 맞아 통과한다.
 - 6,500원 문장은 인용 [1]이 존재하지만 근거의 6,000원과 달라 숫자 검사에서 걸린다.
 - 교환 문장은 [2]가 존재하지만 근거에 교환 내용이 없어 토큰 겹침이 낮다.
 - 토큰 겹침은 값싼 근사다. 부정·동의어·추론을 완벽히 판단하지 못한다.
 - 실제 시스템은 규칙 검증 + NLI/LLM judge + 재생성/기권을 조합한다.""")
