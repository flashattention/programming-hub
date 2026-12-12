"""문장 분리: 마침표에서 자르면 될 것 같지만 그렇지 않습니다.

세 가지 방법을 같은 글에 적용해 비교합니다.
  A. 마침표·물음표·느낌표에서 무조건 자르기
  B. 규칙 보강(뒤에 공백이 올 때만, 약어 예외)
  C. 형태소 분석기(Kiwi)의 문장 분리 — 종결 어미를 본다
"""

import re

from kiwipiepy import Kiwi

text = (
    "배송에 3.5일이 걸렸어요. 박스는 약 1.2kg였습니다. Dr. Kim이 추천한 제품이라 샀는데요 "
    "솔직히 실망했어요 다음엔 안 살 것 같아요 ㅠㅠ 환불 되나요? 고객센터(help@shop.co.kr)로 물어볼게요!"
)
print("입력:", text, "\n")


def split_naive(t: str) -> list[str]:
    return [s.strip() for s in re.split(r"[.!?]", t) if s.strip()]


ABBREV = ("Dr.", "Mr.", "Ms.", "No.", "vs.", "etc.")


def split_rule(t: str) -> list[str]:
    # 문장 부호 뒤에 공백이 올 때만 자른다 → 3.5, shop.co.kr 는 안전
    parts = re.split(r"(?<=[.!?])\s+", t)
    out: list[str] = []
    for p in parts:
        # 바로 앞 조각이 약어로 끝났으면 이어 붙인다
        if out and out[-1].endswith(ABBREV):
            out[-1] += " " + p
        else:
            out.append(p)
    return out


kiwi = Kiwi()
results = {
    "A. 무조건 자르기": split_naive(text),
    "B. 규칙 보강": split_rule(text),
    "C. Kiwi": [s.text for s in kiwi.split_into_sents(text)],
}
for name, sents in results.items():
    print(f"[{name}] {len(sents)}문장")
    for s in sents:
        print("   |", s)
    print()

print("관찰")
print("- A 는 소수점(3.5), 약어(Dr.), 이메일 도메인에서 문장을 조각냅니다.")
print("- B 는 그 문제를 고치지만, 마침표 없이 이어 쓴 구어체('샀는데요 솔직히 실망했어요 다음엔 …')는 한 문장으로 남습니다.")
print("- C 는 종결 어미(-어요, -습니다)를 근거로 마침표가 없어도 문장을 나눕니다. 대신 느리고, 틀릴 때 이유를 알기 어렵습니다.")
