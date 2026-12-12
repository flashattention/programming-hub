"""정답: 배송 건 도메인 모델과 기사 앱 업데이트 검증

한빛물류의 '배송 건(Shipment)' 을 dataclass 로 모델링하고, 기사 앱이 보내는 상태 업데이트를
pydantic 으로 검증한 뒤 모델에 반영합니다. 잘못된 업데이트는 프로그램을 멈추지 않고 오류 목록에 모읍니다.

상태 전이 규칙 (ALLOWED 에 이미 적혀 있습니다)
    (없음) → RECEIVED → PICKED → SHIPPED → OUT_FOR_DELIVERY → DELIVERED 또는 FAILED
    FAILED → OUT_FOR_DELIVERY(재배송) 또는 RETURNED(반송)
    DELIVERED, RETURNED 다음에는 아무 상태도 올 수 없습니다.

TODO 1  ShipmentEvent 를 dataclass 로 만드세요.
        필드: status: str, ts: str, reason: str | None = None   (이 순서로)

TODO 2  Shipment 를 dataclass 로 만드세요.
        필드: order_id: str, shipper: str, region: str, events: list[ShipmentEvent] (기본값: 빈 리스트)
        - current_status : @property. 이벤트가 없으면 None, 있으면 '마지막으로 추가된' 이벤트의 status
        - add_event(event) : ALLOWED[current_status] 에 event.status 가 없으면
                             ValueError(f"{order_id}: {현재} → {새 상태} 전이 불가") 를 일으키고, 있으면 events 에 추가
        - is_exception()   : 현재 상태가 FAILED 또는 RETURNED 이면 True

TODO 3  DriverUpdate 를 pydantic BaseModel 로 만드세요.
        - order_id : "HB-" + 숫자 4자리 이상   (Field(pattern=...))
        - driver_id: "D" + 숫자 2자리
        - status   : Literal["PICKED", "SHIPPED", "OUT_FOR_DELIVERY", "DELIVERED", "FAILED", "RETURNED"]
        - ts       : str
        - reason   : str | None = None
        - status 가 FAILED 인데 reason 이 없거나 빈 문자열이면 검증 실패 (@model_validator(mode="after"))

TODO 4  apply_updates(shipments, payloads) -> list[str]
        payloads(dict 목록)를 하나씩 DriverUpdate.model_validate 로 검증하고, 통과하면 해당 배송 건에
        ShipmentEvent(status, ts, reason) 를 add_event 합니다. 실패는 멈추지 말고 오류 문자열 목록으로 돌려줍니다.
          - 검증 실패(ValidationError)      → f"{i}: 검증 실패"
          - shipments 에 없는 주문           → f"{i}: 알 수 없는 주문 {order_id}"
          - 전이 불가(add_event 의 ValueError) → f"{i}: {예외 메시지}"
        여기서 i 는 payloads 안의 0부터 시작하는 위치입니다.
"""
from dataclasses import dataclass, field  # noqa: F401
from typing import Literal  # noqa: F401

from pydantic import BaseModel, Field, ValidationError, model_validator  # noqa: F401

ALLOWED: dict[str | None, set[str]] = {
    None: {"RECEIVED"},
    "RECEIVED": {"PICKED"},
    "PICKED": {"SHIPPED"},
    "SHIPPED": {"OUT_FOR_DELIVERY"},
    "OUT_FOR_DELIVERY": {"DELIVERED", "FAILED"},
    "FAILED": {"OUT_FOR_DELIVERY", "RETURNED"},
    "DELIVERED": set(),
    "RETURNED": set(),
}


@dataclass
class ShipmentEvent:
    status: str
    ts: str
    reason: str | None = None


@dataclass
class Shipment:
    order_id: str
    shipper: str
    region: str
    events: list[ShipmentEvent] = field(default_factory=list)

    @property
    def current_status(self) -> str | None:
        return self.events[-1].status if self.events else None

    def add_event(self, event: ShipmentEvent) -> None:
        current = self.current_status
        if event.status not in ALLOWED[current]:
            raise ValueError(f"{self.order_id}: {current} → {event.status} 전이 불가")
        self.events.append(event)

    def is_exception(self) -> bool:
        return self.current_status in {"FAILED", "RETURNED"}


class DriverUpdate(BaseModel):
    order_id: str = Field(pattern=r"^HB-\d{4,}$")
    driver_id: str = Field(pattern=r"^D\d{2}$")
    status: Literal["PICKED", "SHIPPED", "OUT_FOR_DELIVERY", "DELIVERED", "FAILED", "RETURNED"]
    ts: str
    reason: str | None = None

    @model_validator(mode="after")
    def failed_needs_reason(self) -> "DriverUpdate":
        if self.status == "FAILED" and not self.reason:
            raise ValueError("FAILED 에는 reason 이 필요합니다")
        return self


def apply_updates(shipments: dict[str, "Shipment"], payloads: list[dict]) -> list[str]:
    errors: list[str] = []
    for i, payload in enumerate(payloads):
        try:
            update = DriverUpdate.model_validate(payload)
        except ValidationError:
            errors.append(f"{i}: 검증 실패")
            continue
        shipment = shipments.get(update.order_id)
        if shipment is None:
            errors.append(f"{i}: 알 수 없는 주문 {update.order_id}")
            continue
        try:
            shipment.add_event(ShipmentEvent(update.status, update.ts, update.reason))
        except ValueError as e:
            errors.append(f"{i}: {e}")
    return errors


# ---- 자가 채점 (고치지 마세요)
import dataclasses  # noqa: E402

assert dataclasses.is_dataclass(ShipmentEvent), "TODO 1: ShipmentEvent 에 @dataclass 를 붙이고 필드를 적으세요"
assert [f.name for f in dataclasses.fields(ShipmentEvent)] == ["status", "ts", "reason"], "TODO 1: 필드는 status, ts, reason 순서입니다"
assert ShipmentEvent("PICKED", "t").reason is None, "TODO 1: reason 의 기본값은 None 입니다"

assert dataclasses.is_dataclass(Shipment), "TODO 2: Shipment 에 @dataclass 를 붙이세요"
a, b = Shipment("HB-3001", "대성상사", "인천"), Shipment("HB-3002", "바다수산", "부산")
assert a.events == [] and a.events is not b.events, "TODO 2: events 기본값은 field(default_factory=list) 로 — 배송 건마다 다른 리스트여야 합니다"
assert isinstance(Shipment.__dict__.get("current_status"), property), "TODO 2: current_status 는 @property 여야 합니다"
assert a.current_status is None, "TODO 2: 이벤트가 없으면 current_status 는 None 입니다"
T = "2026-04-13T0{}:00:00+09:00"
for i, st in enumerate(["RECEIVED", "PICKED", "SHIPPED", "OUT_FOR_DELIVERY"]):
    a.add_event(ShipmentEvent(st, T.format(i)))
assert a.current_status == "OUT_FOR_DELIVERY", f"TODO 2: 마지막 이벤트의 상태여야 합니다 (지금 {a.current_status})"
assert not a.is_exception(), "TODO 2: 배송 중은 예외 건이 아닙니다"
a.add_event(ShipmentEvent("FAILED", T.format(5), "부재"))
assert a.is_exception(), "TODO 2: FAILED 는 예외 건입니다"
a.add_event(ShipmentEvent("RETURNED", T.format(6)))
assert a.is_exception() and len(a.events) == 6, "TODO 2: FAILED → RETURNED 는 허용되고, RETURNED 도 예외 건입니다"
for start, bad in [(None, "PICKED"), ("RECEIVED", "DELIVERED")]:
    s = Shipment("HB-3009", "오름전자", "대구")
    if start:
        s.add_event(ShipmentEvent(start, T.format(1)))
    try:
        s.add_event(ShipmentEvent(bad, T.format(2)))
    except ValueError as e:
        assert "HB-3009" in str(e) and bad in str(e), f"TODO 2: 메시지에 주문 ID 와 새 상태가 있어야 합니다 — 지금 {e}"
    else:
        raise AssertionError(f"TODO 2: {start} → {bad} 는 ValueError 여야 합니다")
    assert len(s.events) == (1 if start else 0), "TODO 2: 전이가 거부되면 events 에 추가하지 않아야 합니다"
try:
    a.add_event(ShipmentEvent("OUT_FOR_DELIVERY", T.format(7)))
except ValueError:
    pass
else:
    raise AssertionError("TODO 2: RETURNED 다음에는 아무 상태도 올 수 없습니다")

assert isinstance(DriverUpdate, type) and issubclass(DriverUpdate, BaseModel), "TODO 3: DriverUpdate 는 BaseModel 을 상속해야 합니다"
good = {"order_id": "HB-3002", "driver_id": "D11", "status": "FAILED", "ts": "t", "reason": "수취거부"}
assert DriverUpdate.model_validate(good).reason == "수취거부", "TODO 3: 정상 입력은 통과해야 합니다"
assert DriverUpdate.model_validate({**good, "order_id": "HB-10002", "status": "DELIVERED", "reason": None}).reason is None, (
    "TODO 3: 다섯 자리 주문번호, reason 없는 DELIVERED 는 정상입니다"
)
for bad, why in [({**good, "order_id": "HB-302"}, "주문번호 숫자 3자리"), ({**good, "order_id": "3002"}, "HB- 없는 주문번호"),
                 ({**good, "driver_id": "D7"}, "기사 ID 1자리"), ({**good, "driver_id": "11"}, "D 없는 기사 ID"),
                 ({**good, "status": "LOST"}, "허용되지 않은 상태"), ({**good, "reason": None}, "reason 없는 FAILED"),
                 ({**good, "reason": ""}, "reason 이 빈 문자열인 FAILED"), ({k: v for k, v in good.items() if k != "ts"}, "ts 누락")]:
    try:
        DriverUpdate.model_validate(bad)
    except ValidationError:
        pass
    else:
        raise AssertionError(f"TODO 3: {why} 은(는) 검증에 실패해야 합니다")

ships = {"HB-3002": Shipment("HB-3002", "바다수산", "부산"), "HB-3003": Shipment("HB-3003", "한결가구", "경기")}
ships["HB-3002"].add_event(ShipmentEvent("RECEIVED", T.format(0)))
payloads = [
    {"order_id": "HB-3002", "driver_id": "D11", "status": "PICKED", "ts": T.format(1)},
    {"order_id": "HB-3002", "driver_id": "D11", "status": "DELIVERED", "ts": T.format(2)},
    {"order_id": "HB-9999", "driver_id": "D11", "status": "PICKED", "ts": T.format(2)},
    {"order_id": "HB-3002", "driver_id": "11", "status": "SHIPPED", "ts": T.format(3)},
    {"order_id": "HB-3002", "driver_id": "D11", "status": "SHIPPED", "ts": T.format(4)},
    {"order_id": "HB-3003", "driver_id": "D07", "status": "PICKED", "ts": T.format(4)},
]
errs = apply_updates(ships, payloads)
assert isinstance(errs, list) and len(errs) == 4, f"TODO 4: 오류는 4개여야 합니다 — 지금 {errs}"
assert errs[0].startswith("1: ") and "전이 불가" in errs[0], f"TODO 4: PICKED → DELIVERED 는 전이 불가 — 지금 {errs[0]!r}"
assert errs[1] == "2: 알 수 없는 주문 HB-9999", f"TODO 4: 지금 {errs[1]!r}"
assert errs[2] == "3: 검증 실패", f"TODO 4: 지금 {errs[2]!r}"
assert errs[3].startswith("5: ") and "HB-3003" in errs[3], f"TODO 4: RECEIVED 없이 PICKED 는 전이 불가 — 지금 {errs[3]!r}"
assert [e.status for e in ships["HB-3002"].events] == ["RECEIVED", "PICKED", "SHIPPED"], "TODO 4: 통과한 업데이트만 반영돼야 합니다"
assert ships["HB-3003"].events == [], "TODO 4: 거부된 업데이트는 반영되면 안 됩니다"
assert apply_updates(ships, []) == [], "TODO 4: 빈 목록이면 오류도 없습니다"
print("✅ 모든 테스트 통과!")
