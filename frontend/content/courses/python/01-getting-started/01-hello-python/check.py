"""영수증 출력 채점: 과제 파일이 화면에 출력한 내용을 한 줄씩 비교한다."""

from hublab.check import fail, ok, stdout

EXPECTED = [
    ("=== 주문 영수증 ===", "1번째 줄은 그대로 두세요."),
    ("상품: 무선 키보드 x 2", '값 4개("상품:", "무선 키보드", "x", 2)를 쉼표로 넘기면 공백으로 이어집니다.'),
    ("결제 금액: 118000 원", '59000 * 2 를 따옴표 없이 써야 계산됩니다. 뒤에 "원" 도 넘기세요.'),
    ("배송지: 서울/마포구/월드컵로", '두 번째 print 에 sep="/" 를 지정하세요.'),
    ("상태: 결제 완료 -> 배송 준비", '첫 print 에 end=" -> " 를 지정하면 줄이 바뀌지 않습니다.'),
    ("=" * 20, '"=" * 20 으로 20번 반복하세요.'),
]

# 줄 끝 공백과 맨 끝의 빈 줄은 봐줍니다.
lines = [line.rstrip() for line in stdout().rstrip().splitlines()]

for number, (expected, hint) in enumerate(EXPECTED, start=1):
    if len(lines) < number:
        fail(f"{number}번째 줄이 출력되지 않았습니다. 기대한 줄: {expected!r}")
    if lines[number - 1] != expected:
        fail(f"{number}번째 줄이 다릅니다.\n   기대: {expected!r}\n   실제: {lines[number - 1]!r}\n   힌트: {hint}")

if len(lines) > len(EXPECTED):
    fail(f"출력이 {len(lines)}줄입니다. 영수증은 정확히 {len(EXPECTED)}줄이어야 합니다. 한 줄로 이어져야 할 곳에서 줄이 바뀌지 않았는지 확인하세요.")

ok()
