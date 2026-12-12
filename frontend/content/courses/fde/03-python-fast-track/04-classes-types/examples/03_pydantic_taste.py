"""예제 3: pydantic 맛보기 — 외부에서 들어오는 데이터를 경계에서 검증하기

배송 기사 앱이 보내는 상태 업데이트(JSON)를 pydantic 모델로 받습니다.
dataclass 는 '우리 코드 안'의 모델, pydantic 은 '바깥에서 들어오는' 데이터의 검문소입니다.
"""
import json
from typing import Literal

from pydantic import BaseModel, Field, ValidationError, model_validator

Status = Literal["PICKED", "SHIPPED", "OUT_FOR_DELIVERY", "DELIVERED", "FAILED", "RETURNED"]


class DriverUpdate(BaseModel):
    order_id: str = Field(pattern=r"^HB-\d{4,}$")
    driver_id: str = Field(pattern=r"^D\d{2}$")
    status: Status
    ts: str
    reason: str | None = None
    weight_kg: float | None = Field(default=None, gt=0, le=1000)

    @model_validator(mode="after")
    def failed_needs_reason(self) -> "DriverUpdate":
        if self.status == "FAILED" and not self.reason:
            raise ValueError("FAILED 에는 reason 이 필요합니다")
        return self


# ---- 1) 정상 입력
print("=== 1) 정상 입력 ===")
ok = DriverUpdate.model_validate_json(
    '{"order_id": "HB-3002", "driver_id": "D11", "status": "FAILED", "ts": "2026-04-13T08:20:13+09:00", "reason": "수취거부"}'
)
print(repr(ok))
print("속성으로 접근:", ok.order_id, ok.status, ok.reason)

# ---- 2) 문자열 숫자는 알아서 바꿔 준다(lax 모드)
print("\n=== 2) 타입 변환 ===")
u = DriverUpdate.model_validate({"order_id": "HB-3003", "driver_id": "D07", "status": "DELIVERED",
                                 "ts": "2026-04-13T08:26:29+09:00", "weight_kg": "12.5"})
print("weight_kg:", repr(u.weight_kg), type(u.weight_kg).__name__)

# ---- 3) 나쁜 입력: 무엇이 왜 틀렸는지 한 번에 알려 준다
print("\n=== 3) 검증 실패 ===")
bad_payloads = [
    {"order_id": "3002", "driver_id": "D11", "status": "DELIVERED", "ts": "t"},
    {"order_id": "HB-3002", "driver_id": "D7", "status": "DELIVERD", "ts": "t", "weight_kg": -3},
    {"order_id": "HB-3002", "driver_id": "D11", "status": "FAILED", "ts": "t"},
    {"order_id": "HB-3002", "status": "DELIVERED"},
]
for payload in bad_payloads:
    try:
        DriverUpdate.model_validate(payload)
    except ValidationError as e:
        print(f"- 입력 {json.dumps(payload, ensure_ascii=False)}")
        for err in e.errors():
            where = ".".join(str(x) for x in err["loc"]) or "(모델 전체)"
            print(f"    {where:10} {err['msg']}")

# ---- 4) 다시 JSON 으로
print("\n=== 4) 직렬화 ===")
print(ok.model_dump())
print(ok.model_dump_json(exclude_none=True))
