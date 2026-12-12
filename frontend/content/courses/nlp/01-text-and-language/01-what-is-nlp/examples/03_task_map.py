"""한 건의 고객 문의로 보는 NLP 과제 지도.

같은 글을 놓고 '무엇을 출력으로 원하는가'에 따라 과제가 달라집니다.
여기서는 형태소 분석기와 간단한 규칙만으로 각 과제의 입출력 모양을 흉내 냅니다.
(정확도가 목적이 아니라, 과제의 '입력 → 출력' 형태를 눈으로 보는 것이 목적입니다.)
"""

import re

from kiwipiepy import Kiwi

kiwi = Kiwi()
text = "지난주 금요일에 서울 강남점에서 갤럭시 버즈를 샀는데 왼쪽 이어폰이 안 들려요. 교환 가능한가요? 주문번호는 A-20261127 입니다."

print("입력:", text, "\n")

# 1) 문장 분리: 글 → 문장 목록
sents = [s.text for s in kiwi.split_into_sents(text)]
print("[문장 분리]      글 → 문장들")
for s in sents:
    print("   -", s)

# 2) 토큰화·품사 태깅: 문장 → (형태소, 품사) 목록  … 시퀀스 라벨링의 한 종류
print("\n[품사 태깅]      토큰마다 라벨 하나")
print("   ", " ".join(f"{t.form}/{t.tag}" for t in kiwi.tokenize(sents[1])))

# 3) 개체명 인식(NER): 글 → (구간, 종류) 목록  … 여기서는 고유명사 태그 + 사전 + 정규식으로 흉내
PLACES = {"서울", "강남", "부산", "판교"}  # 지명 사전(gazetteer). 실제 NER 모델은 문맥으로 종류를 맞힌다
entities = [(t.form, "지명" if t.form in PLACES else "상품") for t in kiwi.tokenize(text) if t.tag == "NNP"]
entities += [(m.group(), "주문번호") for m in re.finditer(r"[A-Z]-\d{8}", text)]
print("\n[개체명 인식]    글 → (구간, 종류)")
for span, kind in entities:
    print(f"   - {span} : {kind}")

# 4) 텍스트 분류: 글 → 라벨 하나
INTENT_KEYWORDS = {"교환/환불": ["교환", "환불", "반품"], "배송": ["배송", "택배", "도착"], "결제": ["결제", "카드", "입금"]}
nouns = {t.form for t in kiwi.tokenize(text) if t.tag.startswith("NN")}
intent = next((label for label, kws in INTENT_KEYWORDS.items() if nouns & set(kws)), "기타")
print("\n[텍스트 분류]    글 → 라벨 하나")
print("   - 문의 의도:", intent)

# 5) 정보 추출: 글 → 구조화된 레코드
record = {
    "의도": intent,
    "상품": " ".join(e for e, k in entities if k == "상품"),
    "주문번호": next((e for e, k in entities if k == "주문번호"), None),
    "증상": next((s for s in sents if "안 " in s), None),
}
print("\n[정보 추출]      글 → 표의 한 행")
for k, v in record.items():
    print(f"   - {k}: {v}")

# 6) 생성 과제: 글 → 글 (요약·번역·답변). 규칙으로는 틀에 끼워 넣는 것이 한계
print("\n[생성(답변)]     글 → 글")
print(f"   - 안녕하세요. 주문번호 {record['주문번호']} 건의 {record['의도']} 문의 접수되었습니다. 담당자가 확인 후 안내드리겠습니다.")
print("\n→ 분류·라벨링·추출은 '정해진 틀의 출력', 생성은 '열린 출력'입니다. LLM 은 이 모든 과제를 '글 → 글'로 통일해 버렸습니다.")
