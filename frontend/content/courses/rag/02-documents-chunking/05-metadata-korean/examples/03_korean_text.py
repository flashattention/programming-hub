"""한국어 텍스트 처리 — 정규화, 형태소 토큰, 문장 분리.

 1. 같은 글자인데 유니코드 형태(NFD/NFC)가 다르면 바이트가 달라진다.
 2. 조사가 붙은 한국어는 공백 토큰화로는 '배송비를'과 '배송비가'가 별개가 된다.
 3. 마침표 규칙은 숫자·약어·인용에서 문장을 잘못 자른다.
"""

import re
import unicodedata

from kiwipiepy import Kiwi


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", unicodedata.normalize("NFC", text))
    text = text.replace("\u200b", "").replace("\ufeff", "")
    return re.sub(r"\s+", " ", text).strip().lower()


print("[1] 유니코드 정규화")
nfd = unicodedata.normalize("NFD", "한글 배송비")
print("    NFD 코드 포인트:", [hex(ord(c)) for c in nfd[:4]])
print("    NFD → NFC       :", normalize(nfd))
print("    전각·특수문자   :", normalize("ＡＢＣ ① ㈜한빛"))
print("    제로 폭·공백    :", normalize("  배송비\u200b  는   무료  "))
print("    → 검색용 정규화와 표시용 원문은 분리한다. ①을 1로 바꾸면 뜻이 달라질 수 있다.")

print("\n[2] 공백 토큰 vs 형태소 토큰")
sentence = "한빛마켓에서 반품 배송비를 환불받았습니다."
print("    공백 토큰:", sentence.split())
kiwi = Kiwi()
tokens = kiwi.tokenize(sentence)
print("    형태소   :", [(t.form, t.tag) for t in tokens])
nouns = [t.form for t in tokens if t.tag.startswith("N") or t.tag in ("VV", "VA")]
print("    명사·동사:", nouns)
print("    → BM25 색인에는 조사를 뺀 형태소를 쓰고, 임베딩에는 원문 문장을 쓴다.")

print("\n[3] 문장 분리: 정규식 vs 형태소 분석기")
text = '가격은 3.5kg입니다. No. 7 주문은 환불 대상입니다. 그는 "배송비는 무료입니다."라고 말했습니다.'
naive = [s.strip() for s in re.split(r"(?<=[.?!])\s+", text) if s.strip()]
print("    정규식:")
for s in naive:
    print("      -", s)
print("    Kiwi:")
for s in kiwi.split_into_sents(text):
    print(f"      - {s.text}  (위치 {s.start}~{s.end})")

print("""
[4] 읽을 것
 - 정규화는 NFC/NFKC·제로 폭 제거·공백 정리·소문자화를 한 함수로 고정하고 버전을 남긴다.
 - 한국어 조사·어미는 어휘 검색에서 다른 토큰을 만든다. 형태소 분석기나 동의어 사전이 필요하다.
 - 문장 분리는 숫자·약어·인용에서 깨진다. 형태소 분석기 문장 분리를 쓰고 결과를 표본 검수한다.
 - 표 행은 헤더와 함께, 각주는 본문과 연결해 청크로 만든다. 본문만 자르면 뜻이 사라진다.""")
