"""형태소 분석기 Kiwi 사용법: 품사 태그, 활용형 복원, 띄어쓰기, 사용자 사전."""

from kiwipiepy import Kiwi

kiwi = Kiwi()


def show(tokens) -> str:
    return " ".join(f"{t.form}/{t.tag}" for t in tokens)


# 1) 토큰 하나에 들어 있는 정보
print("=== 1. Token 객체 ===")
sent = "주문하신 상품이 오늘 출고되었습니다."
print("  문장:", sent)
print(f"  {'형태':<6}{'품사':<6}{'시작':>4}{'길이':>4}  원형(lemma)")
for t in kiwi.tokenize(sent):
    print(f"  {t.form:<6}{t.tag:<6}{t.start:>5}{t.len:>5}  {t.lemma}")
print("  → '주문하신'의 'ᆫ'(관형사형 어미)처럼, 한 음절 안에 숨어 있는 형태소도 분리됩니다.")

# 2) 교착어: 어간 하나에 어미가 줄줄이 붙는다
print("\n=== 2. 한 어절 안의 여러 형태소 ===")
for word in ["먹었겠더라고요", "잡히시었겠습니다", "예뻐졌다니까요"]:
    print(f"  {word:<10} → {show(kiwi.tokenize(word))}")

# 3) 불규칙 활용: 글자가 달라져도 원형은 같다
print("\n=== 3. 불규칙 활용과 원형 복원 ===")
for s in ["날씨가 추워서", "날씨가 춥고", "음악을 들으며", "음악을 듣고", "감기가 나았어요", "감기가 낫지 않아요"]:
    stems = [t.lemma for t in kiwi.tokenize(s) if t.tag[:2] in ("VV", "VA")]
    print(f"  {s:<12} → {show(kiwi.tokenize(s)):<40} 용언 원형: {stems}")
print("  → '추워/춥', '들으/듣', '나았/낫'이 같은 원형으로 모입니다. 검색·통계에서 같은 단어로 셀 수 있습니다.")

# 4) 띄어쓰기가 틀린 입력
print("\n=== 4. 띄어쓰기 ===")
bad = "배송이너무늦어서환불하고싶어요"
print("  입력       :", bad)
print("  공백 분리  :", bad.split())
print("  형태소 분석:", show(kiwi.tokenize(bad)))
print("  띄어쓰기 교정(kiwi.space):", kiwi.space(bad))

# 5) 품사로 걸러 내기: 명사만, 내용어만
print("\n=== 5. 품사 필터 ===")
review = "어제 주문한 무선 이어폰이 벌써 도착했는데 소리가 정말 깨끗해요"
toks = kiwi.tokenize(review)
print("  문장  :", review)
print("  명사  :", [t.form for t in toks if t.tag in ("NNG", "NNP")])
print("  내용어:", [t.lemma if t.tag[:2] in ("VV", "VA") else t.form for t in toks if t.tag[:2] in ("NN", "VV", "VA", "MA")])

# 6) 사전에 없는 말: 신조어·상품명
print("\n=== 6. 사용자 사전 ===")
s = "새벽배송으로 꿀조합세트 시켰어요"
print("  등록 전:", show(kiwi.tokenize(s)))
kiwi2 = Kiwi()
kiwi2.add_user_word("새벽배송", "NNP")
kiwi2.add_user_word("꿀조합세트", "NNP")
print("  등록 후:", show(kiwi2.tokenize(s)))
print("  → 서비스의 상품명·브랜드·은어는 사전에 직접 넣어야 원하는 단위로 나옵니다.")

# 7) 주요 품사 태그(세종 품사 체계 기반)
print("\n=== 7. 자주 보는 태그 ===")
TAGS = {
    "NNG": "일반 명사", "NNP": "고유 명사", "NNB": "의존 명사", "NP": "대명사",
    "VV": "동사", "VA": "형용사", "VX": "보조 용언", "MAG": "일반 부사", "MM": "관형사",
    "JKS": "주격 조사", "JKO": "목적격 조사", "JKB": "부사격 조사", "JX": "보조사",
    "EP": "선어말 어미", "EF": "종결 어미", "EC": "연결 어미", "ETM": "관형사형 어미",
    "XSV": "동사 파생 접미사", "SF": "마침표류", "SN": "숫자", "SL": "알파벳",
}
print("  " + " | ".join(f"{k} {v}" for k, v in list(TAGS.items())[:7]))
print("  " + " | ".join(f"{k} {v}" for k, v in list(TAGS.items())[7:14]))
print("  " + " | ".join(f"{k} {v}" for k, v in list(TAGS.items())[14:]))
