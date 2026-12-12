"""예제 1: dict 에서 클래스로 — 배송 건(Shipment)을 도메인 모델로 만들기

같은 '배송 한 건'을 dict, 일반 클래스, dataclass 로 차례로 표현해 보며
클래스가 무엇을 해 주는지 확인합니다.
"""
from dataclasses import asdict, dataclass, field

# ---- 1) dict 로 표현할 때의 문제
print("=== 1) dict 의 한계 ===")
s = {"order_id": "HB-3002", "shipper": "바다수산", "region": "부산", "events": []}
s["evnets"] = ["RECEIVED"]               # 오타! 오류 없이 새 키가 하나 더 생긴다
print("키 목록:", list(s), "← 'evnets' 라는 유령 키")
print("events 는 여전히 비어 있음:", s["events"])


# ---- 2) 일반 클래스
class ShipmentPlain:
    def __init__(self, order_id: str, shipper: str, region: str):
        self.order_id = order_id           # self = 지금 만들어지는 '그 객체'
        self.shipper = shipper
        self.region = region
        self.events: list[str] = []

    def add(self, status: str) -> None:    # 메서드: 객체에 딸린 함수
        self.events.append(status)

    def current(self) -> str | None:
        return self.events[-1] if self.events else None


print("\n=== 2) 일반 클래스 ===")
p = ShipmentPlain("HB-3002", "바다수산", "부산")
p.add("RECEIVED")
p.add("PICKED")
print("현재 상태:", p.current())
print("출력하면 :", p, "← 무엇이 들었는지 안 보인다")
print("같은 값인데 == ?", ShipmentPlain("HB-3002", "바다수산", "부산") == ShipmentPlain("HB-3002", "바다수산", "부산"))


# ---- 3) dataclass: 필드만 적으면 __init__ / __repr__ / __eq__ 를 만들어 준다
@dataclass
class Event:
    status: str
    ts: str                                 # ISO 8601 문자열. 같은 시간대면 문자열 비교 = 시간 비교
    reason: str | None = None               # 기본값이 있는 필드는 뒤에


@dataclass
class Shipment:
    order_id: str
    shipper: str
    region: str
    events: list[Event] = field(default_factory=list)   # 가변 기본값은 default_factory 로!

    @property
    def current_status(self) -> str | None:  # 속성처럼 읽히는 메서드 (괄호 없이 s.current_status)
        if not self.events:
            return None
        return max(self.events, key=lambda e: e.ts).status

    def is_exception(self) -> bool:
        return self.current_status in {"FAILED", "RETURNED"}


print("\n=== 3) dataclass ===")
sh = Shipment("HB-3002", "바다수산", "부산")
sh.events.append(Event("RECEIVED", "2026-04-13T07:02:00+09:00"))
sh.events.append(Event("FAILED", "2026-04-13T08:20:13+09:00", reason="수취거부"))
sh.events.append(Event("OUT_FOR_DELIVERY", "2026-04-13T07:40:00+09:00"))   # 늦게 도착한 이벤트
print(sh)
print("현재 상태  :", sh.current_status, "(도착 순서가 아니라 ts 기준)")
print("예외 건인가:", sh.is_exception())
print("값이 같으면 ==:", Event("PICKED", "t1") == Event("PICKED", "t1"))
try:
    Shipment("HB-3003", "한결가구")   # region 을 빠뜨리면
except TypeError as e:
    print("필수 필드 누락:", e)

# ---- 4) 오타는 이제 '없는 속성'이 된다 (읽을 때)
print("\n=== 4) 오타 ===")
try:
    print(sh.evnets)
except AttributeError as e:
    print("AttributeError:", e)

# ---- 5) frozen: 바뀌면 안 되는 값
@dataclass(frozen=True)
class Warehouse:
    code: str
    city: str


print("\n=== 5) frozen ===")
icn = Warehouse("WH-ICN", "인천")
try:
    icn.city = "부산"                       # type: ignore[misc]
except Exception as e:
    print(type(e).__name__, "-", e)
print("frozen 이라 dict 키·set 원소로 쓸 수 있다:", {icn: 120})

# ---- 6) dict 로 되돌리기 (JSON 저장·API 응답용)
print("\n=== 6) asdict ===")
print(asdict(sh)["events"][1])
