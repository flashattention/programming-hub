"""Kiwi 형태소 분석으로 한국어 문장을 분해한다.

한국어는 교착어라 '배송이', '배송을', '배송은'이 하나의 어절이지만
형태소로 나누면 '배송' + 조사가 됩니다. 어절 토큰과 형태소 토큰의 차이를 봅니다.
"""

from collections import Counter

from kiwipiepy import Kiwi

kiwi = Kiwi()

sentences = [
    "배송이 너무 늦어서 환불하고 싶어요.",
    "주문번호는 ORD-2026-00123입니다.",
    "아버지가 방에 들어가신다.",
    "상품이 파손되어 교환을 요청했습니다.",
]

for sentence in sentences:
    tokens = kiwi.tokenize(sentence)
    print("문장:", sentence)
    print("  어절:", sentence.split())
    print("  형태소:", [(t.form, t.tag) for t in tokens])
    nouns = [t.form for t in tokens if t.tag in ("NNG", "NNP")]
    predicates = [t.form for t in tokens if t.tag in ("VV", "VA")]
    print("  명사:", nouns)
    print("  용언 어간:", predicates)
    print()

all_tokens = [t for s in sentences for t in kiwi.tokenize(s)]
tag_counts = Counter(t.tag for t in all_tokens)
print("품사 태그 상위:", tag_counts.most_common(8))
print("어절 수:", sum(len(s.split()) for s in sentences))
print("형태소 수:", len(all_tokens))
print()
print("관찰:")
print("- 조사(JK*)와 어미(EP/EF)가 분리되어 어절 수보다 형태소 수가 많습니다.")
print("- '늦어서'는 '늦'(VA) + '어서'(EC)로 나뉩니다. 어간을 기준으로 정규화할 수 있습니다.")
print("- 숫자·영문은 SL, W_SERIAL 같은 태그로 나옵니다. 도메인 토큰은 별도 처리가 필요합니다.")
