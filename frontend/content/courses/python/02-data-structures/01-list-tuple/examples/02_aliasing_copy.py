# 별칭과 복사: = 는 복사가 아닙니다
import copy

print("== 1) 별칭: 같은 객체에 이름이 둘 ==")
default_steps = ["포장", "송장 출력"]
gift_steps = default_steps  # 복사가 아니라 이름표를 하나 더 붙였습니다
gift_steps.append("선물 포장")
print("default_steps:", default_steps)  # 기본 절차까지 바뀌었습니다
print("같은 객체인가(is)?", gift_steps is default_steps)

print()
print("== 2) 복사: 독립된 리스트 ==")
default_steps = ["포장", "송장 출력"]
gift_steps = default_steps.copy()  # default_steps[:] 나 list(default_steps) 도 같습니다
gift_steps.append("선물 포장")
print("default_steps:", default_steps)
print("gift_steps   :", gift_steps)
print("같은 객체인가(is)?", gift_steps is default_steps)

print()
print("== 3) == 는 내용, is 는 객체 ==")
a = [1, 2, 3]
b = a.copy()
print("a == b:", a == b, "/ a is b:", a is b)

print()
print("== 4) 얕은 복사: 안쪽 리스트는 공유합니다 ==")
shelves = [["A1", "A2"], ["B1"]]
shallow = shelves.copy()
deep = copy.deepcopy(shelves)
print("바깥은 다른 객체:", shallow is shelves)
print("안쪽은 같은 객체:", shallow[0] is shelves[0])
shelves[0].append("A3")  # 안쪽 리스트 수정
shelves.append(["C1"])  # 바깥 리스트 수정
print("원본   :", shelves)
print("얕은 복사:", shallow)  # 안쪽 변경(A3)은 보이고, 바깥 변경(C1)은 안 보입니다
print("깊은 복사:", deep)  # 완전히 독립

print()
print("== 5) [[0] * 3] * 2 의 함정 ==")
bad_grid = [[0] * 3] * 2
bad_grid[0][1] = 5
print("잘못 만든 격자:", bad_grid)  # 두 행이 같은 리스트
print("두 행이 같은 객체인가?", bad_grid[0] is bad_grid[1])

good_grid = []
for _ in range(2):
    good_grid.append([0] * 3)  # 행마다 새 리스트
good_grid[0][1] = 5
print("제대로 만든 격자:", good_grid)

print()
print("== 6) 반복 중 삭제: 건너뛰어집니다 ==")
statuses = ["paid", "cancelled", "cancelled", "paid"]
for status in statuses:
    if status == "cancelled":
        statuses.remove(status)
print("잘못된 결과:", statuses)  # cancelled 하나가 남았습니다

statuses = ["paid", "cancelled", "cancelled", "paid"]
kept = []
for status in statuses:
    if status != "cancelled":
        kept.append(status)  # 새 리스트에 담기
print("올바른 결과:", kept)

print()
print("== 7) += 는 제자리 수정, = a + […] 는 새 리스트 ==")
x = [1, 2]
alias = x
x += [3]
print("x += [3] 후 alias:", alias)  # 함께 바뀜
x = x + [4]
print("x = x + [4] 후 alias:", alias, "/ x:", x)  # x 만 새 리스트로 옮겨 감
