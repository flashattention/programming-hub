# f-string 서식과 str / bytes
import unicodedata

print("== f-string: 중괄호 안의 식이 계산되어 들어갑니다 ==")
name = "김민지"
total = 1234500
rate = 0.153
print(f"{name} 님, 결제 금액은 {total}원입니다.")
print(f"부가세 포함: {total + total // 10}원")
print(f"{total=}, {rate=}")  # 디버깅용: 식과 값을 함께

print()
print("== 서식 지정 ==")
print(f"천 단위 쉼표   : {total:,}")
print(f"소수 둘째 자리 : {3.14159:.2f}")
print(f"백분율         : {rate:.1%}")
print(f"0 채우기       : ORD-{417:06}")
print(f"오른쪽 정렬    : [{total:>12,}]")
print(f"왼쪽 정렬      : [{'키보드':<8}]")
print(f"가운데 정렬    : [{'키보드':^8}]")

print()
print("== 정산표 한 줄씩 ==")
print(f"{'상품':<8}{'수량':>4}{'금액':>12}")
print(f"{'키보드':<8}{2:>4}{118000:>12,}")
print(f"{'마우스':<8}{10:>4}{250000:>12,}")

print()
print("== str 은 문자(코드 포인트)의 시퀀스 ==")
print("ord('A') =", ord("A"), "/ ord('가') =", ord("가"), "/ chr(44032) =", chr(44032))

print()
print("== encode: str → bytes ==")
text = "한글 OK"
data = text.encode("utf-8")
print("bytes:", data)
print("문자 수:", len(text), "/ 바이트 수:", len(data))  # 한글 3바이트 × 2 + 공백 1 + 영문 2
print("decode:", data.decode("utf-8"))

print()
print("== 인코딩이 어긋나면 깨집니다 ==")
cp949_data = "한글".encode("cp949")  # 예전 Windows 프로그램이 저장한 파일이라고 생각하세요
print("CP949 바이트:", cp949_data, "→", len(cp949_data), "바이트")
print("UTF-8 로 잘못 읽으면:", cp949_data.decode("utf-8", errors="replace"))
print("올바르게 읽으면:", cp949_data.decode("cp949"))
print("반대로 UTF-8 을 CP949 로 읽으면:", "한글".encode("utf-8").decode("cp949", errors="replace"))

print()
print("== 눈에는 같아도 다른 문자열 (정규화) ==")
nfc = "한"
nfd = unicodedata.normalize("NFD", nfc)  # macOS 파일 이름에서 흔한, 자모가 분리된 형태
print("len:", len(nfc), "vs", len(nfd), "/ 같은가?", nfc == nfd)
print("NFC 로 통일하면 같은가?", unicodedata.normalize("NFC", nfd) == nfc)
print("국기 이모지의 len:", len("🇰🇷"))
