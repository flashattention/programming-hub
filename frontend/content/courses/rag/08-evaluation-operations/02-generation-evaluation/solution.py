"""실습: 주장 분해와 충실도 계산

1. split_claims(answer) -> list[str]
   마침표·물음표·느낌표 뒤의 공백을 기준으로 문장을 나누고,
   앞뒤 공백을 제거한 뒤 빈 문자열은 버린다.

2. is_supported(claim, context, threshold=0.5) -> bool
   낱말과 문자 2-gram 집합을 만들고,
   |claim 집합 ∩ context 집합| / |claim 집합| 이 threshold 이상이면 True.
   claim 집합이 비어 있으면 False.

3. faithfulness(answer, context, threshold=0.5) -> float
   split_claims 로 나눈 각 주장에 대해 is_supported 를 적용하고,
   지지된 주장 수 / 전체 주장 수를 반환한다.
   주장이 없으면 0.0.

힌트: re.findall(r"[0-9A-Za-z가-힣]+", text.lower()) 로 낱말을 얻고,
      각 낱말의 2-gram을 집합에 넣습니다.
"""

import re


def _grams(text: str) -> set[str]:
    out = set()
    for word in re.findall(r"[0-9A-Za-z가-힣]+", text.lower()):
        if len(word) >= 2:
            out.add(word)
            out |= {word[i : i + 2] for i in range(len(word) - 1)}
    return out


def split_claims(answer: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+", answer.strip())
    return [p.strip() for p in parts if p.strip()]


def is_supported(claim: str, context: str, threshold: float = 0.5) -> bool:
    claim_grams = _grams(claim)
    if not claim_grams:
        return False
    context_grams = _grams(context)
    return len(claim_grams & context_grams) / len(claim_grams) >= threshold


def faithfulness(answer: str, context: str, threshold: float = 0.5) -> float:
    claims = split_claims(answer)
    if not claims:
        return 0.0
    supported = sum(is_supported(claim, context, threshold) for claim in claims)
    return supported / len(claims)


if __name__ == "__main__":
    answer = "대성전자는 BR-7을 공급합니다. 반품은 30일 이내입니다."
    context = "대성전자는 한빛마켓에 부품 BR-7을 공급한다."
    print(split_claims(answer))
    print(is_supported("대성전자는 BR-7을 공급합니다.", context))
    print(faithfulness(answer, context))

    # ------------------------------------------------------------------ 자가 채점
    assert split_claims("A입니다. B입니다! C입니까?") == ["A입니다.", "B입니다!", "C입니까?"], "문장 부호로 나눈다"
    assert split_claims("  하나입니다.  둘입니다.  ") == ["하나입니다.", "둘입니다."], "공백과 빈 문자열을 정리한다"
    assert split_claims("") == [], "빈 답변은 빈 리스트"

    context = "대성전자는 한빛마켓에 부품 BR-7을 공급한다. 부품 BR-7은 충전기 X200에 사용된다."
    assert is_supported("대성전자는 BR-7을 공급합니다.", context) is True, "근거가 있는 주장"
    assert is_supported("반품은 30일 이내입니다.", context) is False, "근거가 없는 주장"
    assert is_supported("BR-7은 충전기 X200에 사용됩니다.", context) is True, "표현이 조금 달라도 지지"
    assert is_supported("", context) is False, "빈 주장은 지지하지 않음"
    assert is_supported("대성전자는 BR-7을 공급합니다.", context, threshold=1.0) is False, "임계값 1.0은 완전 일치만"

    answer = "대성전자는 BR-7을 공급합니다. 반품은 30일 이내입니다."
    assert faithfulness(answer, context) == 0.5, "두 주장 중 하나만 지지"
    assert faithfulness("", context) == 0.0, "주장이 없으면 0"
    assert faithfulness("대성전자는 BR-7을 공급합니다.", context) == 1.0, "하나뿐인 주장이 지지되면 1"

    supported_answer = "대성전자는 BR-7을 공급합니다. BR-7은 충전기 X200에 사용됩니다."
    assert faithfulness(supported_answer, context) == 1.0, "모든 주장이 지지되면 1"

    print("✅ 모든 테스트 통과!")
