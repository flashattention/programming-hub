"""BIO 태깅, 서브워드 정렬, 개체 단위 F1을 확인합니다.

단어: 김 대리 가 배송 지연 을 문의 했 습니다
서브워드: [CLS] 김 대 ##리 가 배송 지연 을 문의 했 습니다 [SEP]
"""

WORDS = ["김", "대리", "가", "배송", "지연", "을", "문의", "했", "습니다"]
TAGS = ["B-PER", "I-PER", "O", "B-TASK", "I-TASK", "O", "O", "O", "O"]

# tokenizer.word_ids() 를 흉내 낸 값 (None = 특수 토큰)
WORD_IDS = [None, 0, 1, 1, 2, 3, 4, 5, 6, 7, 8, None]
SUBTokens = ["[CLS]", "김", "대", "##리", "가", "배송", "지연", "을", "문의", "했", "습니다", "[SEP]"]


def align_labels(word_ids, word_labels, ignore_index=-100):
    labels = []
    prev = None
    for wid in word_ids:
        if wid is None:
            labels.append(ignore_index)
        elif wid != prev:
            labels.append(word_labels[wid])
        else:
            labels.append(ignore_index)
        prev = wid
    return labels


def bio_to_spans(tags, ignore_index=-100):
    spans, start, cur = [], None, None
    for i, tag in enumerate(tags):
        if tag == ignore_index or tag == "O":
            if cur is not None:
                spans.append((start, i - 1, cur))
                start, cur = None, None
            continue
        if tag.startswith("B-"):
            if cur is not None:
                spans.append((start, i - 1, cur))
            start, cur = i, tag[2:]
        elif tag.startswith("I-") and cur == tag[2:]:
            continue
        else:
            if cur is not None:
                spans.append((start, i - 1, cur))
            start, cur = i, tag[2:] if "-" in tag else tag
    if cur is not None:
        spans.append((start, len(tags) - 1, cur))
    return spans


def entity_f1(gold, pred):
    tp = len(set(gold) & set(pred))
    p = tp / len(pred) if pred else 0.0
    r = tp / len(gold) if gold else 0.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    return p, r, f


labels = align_labels(WORD_IDS, TAGS)
print("서브워드:", SUBTokens)
print("단어 라벨:", TAGS)
print("정렬 라벨:", labels)
print("특수 토큰과 연속 서브워드가 -100인가:",
      labels[0] == -100 and labels[3] == -100 and labels[-1] == -100)

spans = bio_to_spans(labels)
print("\n복원된 스팬 (서브워드 인덱스):", spans)
print("사람 개체:", ["".join(SUBTokens[s:e + 1]) for s, e, t in spans if t == "PER" and s != -100])

gold = [(0, 1, "PER"), (3, 4, "TASK")]
pred1 = [(0, 1, "PER"), (3, 4, "TASK")]
pred2 = [(0, 1, "PER"), (3, 3, "TASK")]   # 경계 오류
pred3 = [(0, 1, "PER")]
for name, pred in [("완전 일치", pred1), ("경계 오류", pred2), ("미탐", pred3)]:
    p, r, f = entity_f1(gold, pred)
    print(f"  {name}: P={p:.2f} R={r:.2f} F1={f:.2f}")

print("\n토큰 정확도만 보면 O 가 많은 데이터에서 과대평가됩니다.")
print("개체 단위 F1은 시작·끝·타입이 모두 맞아야 정답으로 셉니다.")
