"""토큰을 세어 보기 — 같은 내용도 언어와 형식에 따라 토큰 수가 달라집니다.

- tiktoken 의 o200k_base 인코딩으로 글자 수와 토큰 수를 비교합니다.
- 토큰 조각을 직접 확인해 "토큰 != 단어"라는 감각을 잡습니다.
- 가정 단가로 요청 1건과 하루 10만 건의 비용을 계산합니다.
  (단가는 예시입니다. 실제 가격은 모델·시점마다 다르므로 공식 가격표를 확인하세요.)
"""

import tiktoken

ENC = tiktoken.get_encoding("o200k_base")


def stats(text: str) -> tuple[int, int]:
    """(글자 수, 토큰 수)를 돌려줍니다."""
    return len(text), len(ENC.encode(text))


samples = [
    ("한국어", "주문번호 HB-8001의 배송 상태를 알려 주세요."),
    ("영어", "Please tell me the delivery status of order HB-8001."),
    ("JSON", '{"order_id": "HB-8001", "status": "SHIPPED", "qty": 3}'),
    ("표", "상품 | 수량 | 금액\n모니터 | 2 | 320000"),
]

print(f"{'종류':8s} {'글자':>5s} {'토큰':>5s} {'토큰/글자':>9s}")
for kind, text in samples:
    chars, tokens = stats(text)
    print(f"{kind:8s} {chars:5d} {tokens:5d} {tokens / chars:9.2f}")

print("\n토큰 조각 보기")
for word in ["배송조회", "HB-8001", "배송 상태"]:
    pieces = [ENC.decode_single_token_bytes(t) for t in ENC.encode(word)]
    print(f"  {word!r:14s} -> {pieces}")

# ---------------------------------------------------------------- 비용 계산
# 가정 단가: 입력 $1 / 100만 토큰, 출력 $5 / 100만 토큰 (예시)
IN_PRICE = 1.0
OUT_PRICE = 5.0


def cost_usd(input_tokens: int, output_tokens: int) -> float:
    return input_tokens / 1_000_000 * IN_PRICE + output_tokens / 1_000_000 * OUT_PRICE


system = "당신은 한빛물류 고객센터 상담원입니다. 답변은 두 문장 이내로 씁니다."
prompt = "다음 문의를 한 문장으로 요약하세요: " + samples[0][1]
answer = "HB-8001 주문의 배송 상태를 문의하는 내용입니다."

in_tok = len(ENC.encode(system + "\n" + prompt))
out_tok = len(ENC.encode(answer))
one = cost_usd(in_tok, out_tok)

print(f"\n요청 1건: 입력 {in_tok}토큰, 출력 {out_tok}토큰, 비용 ${one:.8f}")
print(f"하루 10만 건: ${one * 100_000:,.2f} (가정 단가 기준)")

# 시스템 프롬프트를 200토큰 줄였을 때의 절감액
saved = cost_usd(200, 0) * 100_000
print(f"시스템 프롬프트에서 200토큰을 줄이면 하루 ${saved:,.2f} 절감")
