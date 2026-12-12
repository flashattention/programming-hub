"""실습: 근거 기반 답변 검증과 기권 판단

1. extract_citations(answer) -> list[int]
   - "[1]", "[2,3]", "[2, 3]" 형태에서 번호를 모두 추출한다.
   - 등장 순서를 유지한다.

2. verify_answer(answer, contexts) -> dict
   - contexts: {번호(int): 근거 텍스트}
   - 답변을 문장 단위로 나눈다(., !, ? 뒤 공백).
   - 각 문장에서 인용 번호를 뽑는다.
   - unknown: contexts 에 없는 번호 목록.
   - unsupported: 인용이 없거나, 인용된 근거와의 토큰 겹침이 0.5 미만인 문장.
   - number_mismatch: 문장의 숫자(쉼표 제거)가 인용된 근거에 없는 경우
     (문장, 숫자) 튜플 목록.
   - ok: unknown·unsupported·number_mismatch 가 모두 비어 있으면 True.

3. should_abstain(score, threshold=0.7, conflict=False) -> bool
   - conflict 이면 True.
   - score < threshold 이면 True.

토큰은 `[0-9a-z가-힣]+` 로 뽑는다. 문장에 인용이 여러 개면 근거를 합쳐 비교한다.
"""

import re

TOKEN = re.compile(r"[0-9a-z가-힣]+")
CITE = re.compile(r"\[(\d+(?:\s*,\s*\d+)*)\]")
NUMBER = re.compile(r"\d[\d,]*")


def tokens(text: str) -> list[str]:
    return TOKEN.findall(text.lower())


def extract_citations(answer: str) -> list[int]:
    # TODO
    return []


def verify_answer(answer: str, contexts: dict[int, str]) -> dict:
    # TODO
    return {"ok": True, "unknown": [], "unsupported": [], "number_mismatch": []}


def should_abstain(score: float, threshold: float = 0.7, conflict: bool = False) -> bool:
    # TODO
    return False


if __name__ == "__main__":
    contexts = {1: "반품은 7일 이내입니다.", 2: "환불은 3일 이내입니다."}
    answer = "반품은 7일 이내입니다 [1]. 환불은 5일 이내입니다 [2]."
    print(extract_citations(answer))
    print(verify_answer(answer, contexts))
    print(should_abstain(0.6))

    # ------------------------------------------------------------------ 자가 채점
    assert extract_citations("A [1]. B [2,3]. C [2, 4].") == [1, 2, 3, 2, 4], f"[1], [2,3], [2, 4]의 번호를 모두 순서대로 추출해야 합니다: {extract_citations('A [1]. B [2,3]. C [2, 4].')}"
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
