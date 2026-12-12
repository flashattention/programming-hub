"""개체명 인식(NER)을 시퀀스 라벨링으로 바꾸는 BIO 태깅과, 개체 단위 평가.

고객 문의에서 상품명(PRODUCT), 날짜(DATE), 주문번호(ORDER)를 찾는다고 합시다.
개체는 여러 토큰에 걸치므로 'B-(시작) / I-(안쪽) / O(바깥)' 태그로 바꿔 토큰마다 하나씩 붙입니다.
"""

# ---- 1. 스팬(span) → BIO -----------------------------------------------------
tokens = ["어제", "주문", "한", "에어", "프라이어", "5", "리터", "언제", "와요", "?", "주문번호", "A-1032"]
# (시작 인덱스, 끝 인덱스(미포함), 종류)
spans = [(0, 1, "DATE"), (3, 7, "PRODUCT"), (11, 12, "ORDER")]


def spans_to_bio(n: int, spans: list[tuple[int, int, str]]) -> list[str]:
    tags = ["O"] * n
    for s, e, label in spans:
        tags[s] = f"B-{label}"
        for i in range(s + 1, e):
            tags[i] = f"I-{label}"
    return tags


def bio_to_spans(tags: list[str]) -> list[tuple[int, int, str]]:
    """BIO 태그 열에서 개체 스팬을 복원합니다. 앞뒤가 맞지 않는 I- 는 새 개체의 시작으로 봅니다."""
    out, start, label = [], None, None
    for i, t in enumerate(tags + ["O"]):  # 끝에 O 를 붙여 마지막 개체도 닫히게 한다
        boundary = t == "O" or t.startswith("B-") or (t.startswith("I-") and t[2:] != label)
        if boundary and start is not None:
            out.append((start, i, label))
            start, label = None, None
        if t.startswith("B-") or (t.startswith("I-") and start is None):
            start, label = i, t[2:]
    return out


bio = spans_to_bio(len(tokens), spans)
print("=== 1. 스팬 → BIO ===")
for tok, tag in zip(tokens, bio):
    print(f"  {tok:<8} {tag}")
assert bio_to_spans(bio) == spans
print("  BIO → 스팬 복원:", bio_to_spans(bio), "\n")

# ---- 2. 왜 B 가 필요한가: 같은 종류의 개체가 붙어 있을 때 ------------------------
toks2 = ["양말", "티셔츠", "같이", "보내", "주세요"]
io_tags = ["I-PRODUCT", "I-PRODUCT", "O", "O", "O"]  # B 없이 I/O 만 쓰면
bio_tags = ["B-PRODUCT", "B-PRODUCT", "O", "O", "O"]
print("=== 2. B 태그가 없으면 붙어 있는 두 개체를 구별할 수 없다 ===")
print("  IO  :", io_tags, "→", bio_to_spans(io_tags), "(상품 1개로 합쳐짐)")
print("  BIO :", bio_tags, "→", bio_to_spans(bio_tags), "(상품 2개)\n")

# ---- 3. 문법에 맞지 않는 태그 열 -------------------------------------------------
bad = ["O", "I-DATE", "I-DATE", "O", "B-PRODUCT", "I-ORDER"]
print("=== 3. 모델이 내놓을 수 있는 '불가능한' 태그 열 ===")
print("  ", bad)
print("  O 다음 I-DATE, B-PRODUCT 다음 I-ORDER 는 BIO 규칙상 나올 수 없습니다.")
print("  관대한 복원 결과:", bio_to_spans(bad))
print("  → 토큰마다 따로 분류하는 모델은 이런 열을 자주 만듭니다. HMM·CRF 는 전이 점수로 이를 막습니다.\n")


# ---- 4. 토큰 정확도 vs 개체 단위 F1 ---------------------------------------------
def entity_prf(gold_tags: list[list[str]], pred_tags: list[list[str]]) -> tuple[float, float, float]:
    gold = {(k, *s) for k, g in enumerate(gold_tags) for s in bio_to_spans(g)}
    pred = {(k, *s) for k, p in enumerate(pred_tags) for s in bio_to_spans(p)}
    tp = len(gold & pred)  # 시작·끝·종류가 모두 같아야 정답
    p = tp / len(pred) if pred else 0.0
    r = tp / len(gold) if gold else 0.0
    return p, r, (2 * p * r / (p + r) if p + r else 0.0)


gold = [
    spans_to_bio(12, [(0, 1, "DATE"), (3, 7, "PRODUCT"), (11, 12, "ORDER")]),
    spans_to_bio(6, [(0, 2, "PRODUCT"), (4, 5, "DATE")]),
    spans_to_bio(5, [(0, 1, "PRODUCT"), (1, 2, "PRODUCT")]),
]
model_a = [  # 경계를 한 토큰씩 틀림: '리터' 를 빼먹고, 두 글자 상품을 반만 잡고, 붙은 두 상품을 하나로 합침
    spans_to_bio(12, [(0, 1, "DATE"), (3, 6, "PRODUCT"), (11, 12, "ORDER")]),
    spans_to_bio(6, [(0, 1, "PRODUCT"), (4, 5, "DATE")]),
    spans_to_bio(5, [(0, 2, "PRODUCT")]),
]
model_b = [  # 네 토큰짜리 상품 하나를 통째로 놓쳤지만 나머지 개체는 경계까지 정확
    spans_to_bio(12, [(0, 1, "DATE"), (11, 12, "ORDER")]),
    spans_to_bio(6, [(0, 2, "PRODUCT"), (4, 5, "DATE")]),
    spans_to_bio(5, [(0, 1, "PRODUCT"), (1, 2, "PRODUCT")]),
]
print("=== 4. 토큰 정확도와 개체 단위 F1 은 다른 이야기를 한다 ===")
for name, pred in [("모델 A(경계 오류)", model_a), ("모델 B(개체 누락)", model_b)]:
    flat_g = [t for s in gold for t in s]
    flat_p = [t for s in pred for t in s]
    acc = sum(g == p for g, p in zip(flat_g, flat_p)) / len(flat_g)
    p, r, f = entity_prf(gold, pred)
    print(f"  {name}: 토큰 정확도 {acc:.3f} | 개체 정밀도 {p:.3f} 재현율 {r:.3f} F1 {f:.3f}")
print("  → 토큰 정확도는 대부분이 O 라서 늘 높게 나옵니다. NER 은 '개체를 정확히 잘라 냈는가' 로 평가합니다.")
print("    모델 A 는 토큰을 3개만 틀렸지만(B 는 4개) 개체 3개의 경계가 모두 어긋나 F1 이 절반 아래로 떨어집니다.")
print("    '에어 프라이어 5' 까지만 잡은 것은 개체 단위로는 '놓침 1 + 헛경보 1' 입니다.")
