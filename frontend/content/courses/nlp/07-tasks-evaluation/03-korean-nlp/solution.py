"""실습: 한국어 정규화와 형태소 기반 토큰화

1. normalize_text(text) -> str
2. content_tokens(text) -> list[str]
3. fertility(text, pieces) -> float
"""

import unicodedata

from kiwipiepy import Kiwi

_kiwi = Kiwi()
_KEEP = {"NNG", "NNP", "VV", "VA"}


def normalize_text(text):
    text = unicodedata.normalize("NFKC", text)
    text = "".join(ch for ch in text if ch not in "\u200b\u200c\u200d\ufeff")
    return " ".join(text.split()).strip()


def content_tokens(text):
    return [t.form for t in _kiwi.tokenize(text) if t.tag in _KEEP]


def fertility(text, pieces):
    words = text.split()
    if not words:
        return 0.0
    return len(pieces) / len(words)


if __name__ == "__main__":
    sample = "  ㈜배송\u200b이   늦어요 "
    print(repr(normalize_text(sample)))
    print(content_tokens("배송이 너무 늦어서 환불하고 싶어요."))

# ------------------------------------------------------------------ 자가 채점
assert normalize_text("  ㈜배송\u200b이   늦어요 ") == "(주)배송이 늦어요", "normalize_text: NFKC·제로폭·공백을 모두 처리하세요"
assert normalize_text("ＡＢＣ  배송") == "ABC 배송", "normalize_text: 전각 영문을 반각으로 바꾸세요"
assert normalize_text("") == "", "normalize_text: 빈 문자열은 빈 문자열"
_decomposed = "\u1107\u1162\u1109\u1169\u11bc\u110b\u1175 \u1102\u1173\u11bd\u110b\u1165\u110b\u116d"
assert normalize_text(_decomposed) == "배송이 늦어요", "normalize_text: 자모 분리형을 완성형으로 합치세요"

_tokens = content_tokens("배송이 너무 늦어서 환불하고 싶어요.")
assert _tokens == ["배송", "늦", "환불"], f"content_tokens: 내용 형태소만 순서대로 (현재 {_tokens})"
assert content_tokens("주문번호를 확인해 주세요.") == ["주문", "번호", "확인"], "content_tokens: 조사·보조용언은 제외"
assert content_tokens("ORD-2026-00123") == [], "content_tokens: 숫자·기호만 있으면 빈 리스트"

assert abs(fertility("배송이 늦어요", ["배송", "이", "늦", "어요"]) - 2.0) < 1e-9, "fertility: 어절 2개, 토큰 4개 → 2.0"
assert fertility("", []) == 0.0, "fertility: 빈 문장은 0.0"

print("✅ 모든 테스트 통과!")
