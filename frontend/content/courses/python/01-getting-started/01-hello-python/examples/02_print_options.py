# print 의 sep 과 end
# sep: 값과 값 '사이'에 넣을 문자열 (기본값: 공백 한 칸)
# end: 다 출력한 '뒤'에 붙일 문자열 (기본값: 줄바꿈 "\n")

print("1) 기본 동작")
print("서울", "마포구", "월드컵로")

print()  # 인자가 없으면 빈 줄 하나
print("2) sep 바꾸기")
print("서울", "마포구", "월드컵로", sep="/")
print("2026", "12", "01", sep="-")
print("주문번호", 417, sep="#")
print("A", "B", "C", sep="")  # 빈 문자열이면 붙여 씁니다

print()
print("3) end 바꾸기")
print("결제 확인 중", end="")  # 줄을 바꾸지 않습니다
print("...", end="")
print("완료")  # 여기서 비로소 줄이 바뀝니다

print("접수", end=" -> ")
print("포장", end=" -> ")
print("배송")

print()
print("4) sep 과 end 함께 쓰기")
print("키보드", "마우스", "모니터", sep=", ", end=" (총 3종)\n")

print()
print("5) 문자열 안의 \\n 은 줄바꿈입니다")
print("첫째 줄\n둘째 줄")

# 직접 해 보기: 아래 줄의 sep 을 " | " 로 바꾸면 어떻게 출력될까요?
print("상품명", "수량", "금액", sep=" ")
