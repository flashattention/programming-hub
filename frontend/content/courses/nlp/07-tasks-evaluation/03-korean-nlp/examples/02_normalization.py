"""한국어 텍스트 정규화: 유니코드·공백·보이지 않는 문자.

같아 보이는 글자도 코드 포인트가 다를 수 있습니다.
NFC/NFKC 정규화와 제로폭 문자 제거를 하지 않으면 검색·중복 제거가 실패합니다.
"""

import unicodedata

samples = [
    "배송이 늦어요",          # 완성형
    "배송이 늦어요",  # 자모 분리형
    "ＡＢＣ 배송",             # 전각 영문
    "㈜한국물류",              # 원문자
    "배송\u200b이\u200b늦어요",  # 제로폭 공백
    "배송이    너무   늦어요",   # 연속 공백
]

for text in samples:
    nfc = unicodedata.normalize("NFC", text)
    nfkc = unicodedata.normalize("NFKC", text)
    print(repr(text))
    print("  길이:", len(text), "NFC:", len(nfc), "NFKC:", len(nfkc))
    print("  NFKC 결과:", repr(nfkc))
    print("  코드 포인트:", [f"U+{ord(c):04X}" for c in text[:8]])

print()
print("=== 정제 파이프라인 ===")


def clean(text):
    text = unicodedata.normalize("NFKC", text)
    text = "".join(ch for ch in text if ch not in "\u200b\u200c\u200d\ufeff")
    text = " ".join(text.split())
    return text.strip()


for text in samples:
    print(repr(clean(text)))

print()
print("주의:")
print("- NFC는 완성형/분리형만 통일하고 전각·원문자는 그대로 둡니다.")
print("- NFKC는 호환 문자를 바꾸므로 '㎏'→'kg', '①'→'1'처럼 의미가 달라질 수 있습니다.")
print("- 검색 인덱스와 원문 보존이 모두 필요하면 정규화 결과를 별도 필드에 저장합니다.")
