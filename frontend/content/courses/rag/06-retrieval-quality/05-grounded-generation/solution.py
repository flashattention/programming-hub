"""실습: 근거 기반 답변 검증과 기권 판단 — 정답"""

import re

TOKEN = re.compile(r"[0-9a-z가-힣]+")
CITE = re.compile(r"\[(\d+(?:\s*,\s*\d+)*)\]")
NUMBER = re.compile(r"\d[\d,]*")


def tokens(text: str) -> list[str]:
    return TOKEN.findall(text.lower())


def extract_citations(answer: str) -> list[int]:
    out = []
    for group in CITE.findall(answer):
        out.extend(int(n.strip()) for n in group.split(","))
    return out


def split_claims(answer):
    return [part.strip() for part in re.split(r"(?<=[.!?])\s+", answer) if part.strip()]


def verify_answer(answer: str, contexts: dict[int, str]) -> dict:
    unknown, unsupported, number_mismatch = [], [], []
    for claim in split_claims(answer):
        cites = extract_citations(claim)
        claim_unknown = [n for n in cites if n not in contexts]
        unknown.extend(n for n in claim_unknown if n not in unknown)

        claim_text = CITE.sub("", claim).strip()
        cited_text = " ".join(contexts[n] for n in cites if n in contexts)
        claim_tokens = set(tokens(claim_text))
        cited_tokens = set(tokens(cited_text))
        coverage = len(claim_tokens & cited_tokens) / max(len(claim_tokens), 1)

        normalized_context_numbers = {value.replace(",", "") for value in NUMBER.findall(cited_text)}
        for value in NUMBER.findall(claim_text):
            if value.replace(",", "") not in normalized_context_numbers:
                number_mismatch.append((claim, value))

        if not cites or claim_unknown or coverage < 0.5:
            unsupported.append(claim)

    ok = not unknown and not unsupported and not number_mismatch
    return {
        "ok": ok,
        "unknown": unknown,
        "unsupported": unsupported,
        "number_mismatch": number_mismatch,
    }


def should_abstain(score: float, threshold: float = 0.7, conflict: bool = False) -> bool:
    return conflict or score < threshold


if __name__ == "__main__":
    contexts = {1: "반품은 7일 이내입니다.", 2: "환불은 3일 이내입니다."}
    answer = "반품은 7일 이내입니다 [1]. 환불은 5일 이내입니다 [2]."
    print(extract_citations(answer))
    print(verify_answer(answer, contexts))
    print(should_abstain(0.6))

    # ------------------------------------------------------------------ 자가 채점
    assert extract_citations("A [1]. B [2,3]. C [2, 4].") == [1, 2, 3, 2, 4], extract_citations("A [1]. B [2,3]. C [2, 4].")
    assert extract_citations("인용 없음") == [], "인용이 없으면 빈 목록"

    contexts = {
        1: "반품은 수령 후 7일 이내에 신청할 수 있습니다. 반품 배송비는 6,000원입니다.",
        2: "환불은 검수 완료 후 영업일 기준 3일 이내에 처리됩니다.",
    }
    good = "반품은 7일 이내입니다 [1]. 환불은 3일 이내입니다 [2]."
    report = verify_answer(good, contexts)
    assert report["ok"] is True, report
    assert report["unknown"] == [] and report["unsupported"] == [] and report["number_mismatch"] == [], report

    unknown = "반품은 7일 이내입니다 [1]. 배송은 2일입니다 [9]."
    report = verify_answer(unknown, contexts)
    assert report["ok"] is False and report["unknown"] == [9], report

    wrong_number = "반품 배송비는 6,500원입니다 [1]."
    report = verify_answer(wrong_number, contexts)
    assert report["ok"] is False and (wrong_number, "6,500") in report["number_mismatch"], report

    unsupported = "교환은 14일 이내입니다 [2]."
    report = verify_answer(unsupported, contexts)
    assert report["ok"] is False and unsupported in report["unsupported"], report

    no_cite = "반품은 7일 이내입니다."
    report = verify_answer(no_cite, contexts)
    assert report["ok"] is False and no_cite in report["unsupported"], "인용 없는 주장은 미지원"

    assert should_abstain(0.3) is True, "낮은 점수는 기권"
    assert should_abstain(0.9) is False, "높은 점수는 답변"
    assert should_abstain(0.9, conflict=True) is True, "충돌이면 기권"
    assert should_abstain(0.5, threshold=0.5) is False, "임계값과 같으면 답변"

    print("✅ 모든 테스트 통과!")
