# 가변 기본값 함정: 기본값은 def 가 실행될 때 한 번만 만들어집니다
print("== 버그 버전: tags=[] ==")


def tag_order_buggy(order_id, tags=[]):
    tags.append("new")
    return {"id": order_id, "tags": tags}


first = tag_order_buggy("A1")
print("  A1 직후     :", first)
second = tag_order_buggy("A2")
print("  A2          :", second)
third = tag_order_buggy("A3")
print("  A3          :", third)
print("  다시 본 A1  :", first, "← 첫 주문의 태그도 바뀌었습니다")
print("  모두 같은 리스트인가:", first["tags"] is second["tags"] is third["tags"])
print("  함수에 붙어 있는 기본값:", tag_order_buggy.__defaults__)

print()
print("== 넘겨받은 리스트를 고치는 부작용 ==")
vip_tags = ["vip"]
tag_order_buggy("A4", vip_tags)
print("  호출한 쪽의 vip_tags:", vip_tags, "← 함수가 몰래 바꿔 놓았습니다")

print()
print("== 고친 버전: tags=None + 복사 ==")


def tag_order(order_id, tags=None):
    tags = [] if tags is None else list(tags)  # 매 호출마다 새 리스트
    tags.append("new")
    return {"id": order_id, "tags": tags}


a1 = tag_order("A1")
a2 = tag_order("A2")
print("  A1:", a1)
print("  A2:", a2)
vip_tags = ["vip"]
print("  A3:", tag_order("A3", vip_tags), "/ 호출한 쪽의 vip_tags:", vip_tags)
print("  기본값:", tag_order.__defaults__)

print()
print("== '지금 시각' 기본값도 같은 함정 ==")
counter = {"n": 0}


def next_number():
    counter["n"] += 1
    return counter["n"]


def stamp_buggy(message, seq=next_number()):  # def 실행 때 딱 한 번 호출됩니다
    return f"#{seq} {message}"


def stamp(message, seq=None):
    if seq is None:
        seq = next_number()  # 호출할 때마다 실행됩니다
    return f"#{seq} {message}"


print("  버그 버전:", stamp_buggy("결제"), "/", stamp_buggy("배송"), "/", stamp_buggy("환불"))
print("  고친 버전:", stamp("결제"), "/", stamp("배송"), "/", stamp("환불"))
