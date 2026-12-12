"""유니코드와 정규화: 눈에는 같은데 컴퓨터에게는 다른 문자열.

- 코드 포인트와 UTF-8 바이트
- NFC / NFD: 한글 완성형 ↔ 자모 조합형
- NFKC: 전각 문자·호환 문자·원문자를 '보통 글자'로
- 보이지 않는 문자(제로 폭 공백, NBSP)
"""

import re
import unicodedata


def codepoints(s: str) -> str:
    return " ".join(f"U+{ord(c):04X}" for c in s)


# 1) 글자 = 코드 포인트, 저장 = 바이트
print("=== 1. 코드 포인트와 UTF-8 ===")
for ch in ["A", "é", "한", "😀"]:
    b = ch.encode("utf-8")
    print(f"  {ch!r:<5} 코드 포인트 U+{ord(ch):04X}   UTF-8 {len(b)}바이트  {b.hex(' ')}")
print("  → len('한글') =", len("한글"), "(코드 포인트 수),  len('한글'.encode()) =", len("한글".encode()), "(바이트 수)")

# 2) NFC vs NFD: macOS 에서 온 파일 이름이 검색되지 않는 이유
print("\n=== 2. NFC 와 NFD ===")
nfc = "한글"
nfd = unicodedata.normalize("NFD", nfc)
print(f"  NFC: {nfc}  길이 {len(nfc)}  {codepoints(nfc)}")
print(f"  NFD: {nfd}  길이 {len(nfd)}  {codepoints(nfd)}")
print("  화면에는 똑같이 보이지만  nfc == nfd →", nfc == nfd)
print("  '한' in nfd →", "한" in nfd, " (검색·사전 조회·중복 제거가 조용히 실패합니다)")
print("  정규화 후 비교 →", unicodedata.normalize("NFC", nfd) == nfc)

# 한글 완성형은 수식으로 분해된다: (초성*21 + 중성)*28 + 종성 + 0xAC00
code = ord("한") - 0xAC00
cho, jung, jong = code // 588, (code % 588) // 28, code % 28
print(f"  '한' = 0xAC00 + ({cho}*21 + {jung})*28 + {jong}  → 초성 {chr(0x1100 + cho)} 중성 {chr(0x1161 + jung)} 종성 {chr(0x11A7 + jong)}")

# 3) NFKC: '호환' 문자를 대표 문자로 접는다
print("\n=== 3. NFC 와 NFKC 의 차이 ===")
samples = ["ＡＢＣ１２３", "ｶﾞｲﾄﾞ", "㈜한빛", "①②③", "㎏", "ﬁle", "x²", "Ⅳ", "１，０００원"]
print(f"  {'원문':<12}{'NFC':<12}{'NFKC':<12}")
for s in samples:
    print(f"  {s:<12}{unicodedata.normalize('NFC', s):<12}{unicodedata.normalize('NFKC', s):<12}")
print("  → NFKC 는 검색·분류 전처리에 유용하지만 정보를 잃습니다(x² → x2). 원문은 따로 보관합니다.")

# 3-1) 한국어에서의 함정: NFKC 는 낱자 'ㅋ'(호환 자모)을 조합용 초성 'ᄏ'으로 바꿔 버린다
k = "ㅋㅋ"
k2 = unicodedata.normalize("NFKC", k)
print(f"\n  'ㅋㅋ'  원문 {codepoints(k)}  →  NFKC {codepoints(k2)}   같은가? {k == k2}")
print("  → 정규식 [ㄱ-ㅎ] 나 감정 사전의 'ㅋㅋ', 'ㅠㅠ' 가 더는 매칭되지 않습니다.")


def nfkc_keep_jamo(text: str) -> str:
    """호환 자모(U+3130~U+318F: ㄱ, ㅏ, ㅋ, ㅠ …)는 건드리지 않고 나머지만 NFKC 로 정규화한다."""
    return re.sub(r"[^\u3130-\u318f]+", lambda m: unicodedata.normalize("NFKC", m.group()), text)


mixed = "ＯＫ입니다ㅋㅋ ①번"
print(f"  nfkc_keep_jamo({mixed!r}) → {nfkc_keep_jamo(mixed)!r}  /  'ㅋㅋ' 보존: {'ㅋㅋ' in nfkc_keep_jamo(mixed)}")

# 4) 보이지 않는 문자
print("\n=== 4. 보이지 않는 문자 ===")
a, b = "환불 요청", "환불 요청"  # 보통 공백 vs 줄바꿈 없는 공백(NBSP)
print(f"  {a!r} == {b!r} → {a == b}")
print("  b.split(' ') →", b.split(" "), "  /  b.split() →", b.split())
z = "배​송"  # 제로 폭 공백이 끼어 있다
print(f"  print 하면 {z} 로 보이지만 길이는 {len(z)}, '배송' in z → {'배송' in z}")
for ch in " ​﻿　":
    print(f"  U+{ord(ch):04X}  {unicodedata.name(ch):<28} 범주 {unicodedata.category(ch)}")
print("  → 범주 Cf(서식 문자)는 지우고, Zs(공백류)는 보통 공백으로 바꾸는 것이 일반적인 정제입니다.")

# 5) 대소문자: lower() 보다 casefold()
print("\n=== 5. 대소문자 접기 ===")
print("  'Straße'.lower()    →", "Straße".lower())
print("  'Straße'.casefold() →", "Straße".casefold(), " (비교용으로는 casefold 가 더 공격적입니다)")
