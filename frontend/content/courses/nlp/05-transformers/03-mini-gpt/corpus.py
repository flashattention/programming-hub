"""미니 GPT 실습용 한국어 상담 말뭉치와 문자 토크나이저."""

SUBJECTS = [("고객", "이"), ("김 대리", "가"), ("이 사장", "이"), ("박 팀장", "이"), ("신규 회원", "이")]
TOPICS = ["배송", "환불", "결제", "쿠폰", "주소"]
ACTIONS = ["문의했습니다", "확인했습니다", "요청했습니다", "설명했습니다", "변경했습니다"]

TEXT = " ".join(
    f"{s}{p} {t} 건을 {a}."
    for s, p in SUBJECTS
    for t in TOPICS
    for a in ACTIONS
)


def build_vocab(text=TEXT):
    chars = sorted(set(text))
    stoi = {c: i for i, c in enumerate(chars)}
    itos = {i: c for i, c in enumerate(chars)}
    return chars, stoi, itos


def encode(text, stoi):
    return [stoi[c] for c in text]


def decode(ids, itos):
    return "".join(itos[int(i)] for i in ids)
