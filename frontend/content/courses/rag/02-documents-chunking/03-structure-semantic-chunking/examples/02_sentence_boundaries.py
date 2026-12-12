"""문장 경계 — '마침표 + 공백' 은 문장 끝이 아닐 때가 많다.

청크를 문장 단위로 다시 나누거나, 문장 단위로 임베딩하려면(의미적 청킹, 문장 윈도)
먼저 문장을 정확히 잘라야 한다. 정규식 / 형태소 분석기(Kiwi) 를 비교한다.
"""

import re
import time

from kiwipiepy import Kiwi

# 상담 채팅 기록 — 실제 고객 문의는 마침표를 잘 찍지 않는다
chat = (
    "안녕하세요 지난주에 주문한 전기포트가 아직 안 왔어요 송장번호는 HB-2207.5 로 나오는데 조회가 안 되네요 "
    "무게가 3.5kg 이상이면 따로 배송된다고 들었는데 맞나요? 상담원: 네 맞습니다. 대형 상품은 No. 7 물류센터에서 "
    "따로 출고됩니다. 자세한 내용은 help.hanbit.example 에서 확인하실 수 있어요 감사합니다!"
)


def by_period(text: str) -> list[str]:
    return [s for s in text.split(". ") if s]  # 재귀 분할의 '. ' 구분자와 같은 기준


def by_regex(text: str) -> list[str]:
    return [s for s in re.split(r"(?<=[.?!])\s+", text) if s]  # . ? ! 뒤의 공백에서 자른다


t = time.perf_counter()
kiwi = Kiwi()
load = time.perf_counter() - t


def by_kiwi(text: str) -> list[str]:
    return [s.text for s in kiwi.split_into_sents(text)]


for name, fn in [("'. ' 로 자르기", by_period), ("정규식 [.?!] + 공백", by_regex), ("Kiwi 문장 분리기", by_kiwi)]:
    sents = fn(chat)
    print(f"[{name}] {len(sents)}문장")
    for s in sents:
        print("    ·", s)
    print()

print("""관찰
  · '. ' 기준은 'No. 7' 에서 자르고, 마침표 없는 구어체('안 왔어요', '안 되네요')는 하나로 뭉친다.
  · 정규식은 '?' '!' 를 잡지만 여전히 'No. 7' 에 속고, 마침표 없는 문장은 못 나눈다.
  · Kiwi 는 형태소 분석으로 어미('-어요', '-네요')를 보고 문장 끝을 찾는다. 3.5kg, HB-2207.5 같은 숫자도 지킨다.""")

# ------------------------------------------------------------ 정책 문서처럼 잘 쓰인 글이라면?
policy = (
    "상품을 받은 날부터 7일 이내에 반품을 신청할 수 있습니다. 제주와 도서 산간 지역은 왕복 배송비가 12,000원입니다. "
    "신용카드는 승인 취소가 반영되기까지 3~7일이 더 걸릴 수 있습니다."
)
print("\n잘 다듬어진 문서(모든 문장이 '~니다.' 로 끝남):")
print("    정규식:", len(by_regex(policy)), "문장 / Kiwi:", len(by_kiwi(policy)), "문장 → 결과가 같다")
print(f"\nKiwi 모델 적재 {load:.1f}초 (프로세스당 한 번). 문서가 잘 다듬어져 있으면 정규식으로 충분하고,")
print("채팅·메일·회의록·OCR 결과처럼 문장부호가 들쭉날쭉하면 형태소 분석 기반 분리기가 낫다.")
