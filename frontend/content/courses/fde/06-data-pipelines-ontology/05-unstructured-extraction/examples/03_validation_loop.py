"""예제 3: 검증 실패를 피드백해 재시도하는 추출 루프"""

from pydantic import BaseModel, Field, ValidationError


class OrderExtract(BaseModel):
    order_id: str = Field(pattern=r"^HB-\d{4}$")
    amount_cents: int = Field(ge=0)


def bad_extract() -> dict:
    return {"order_id": "bad", "amount_cents": -1}


def good_extract() -> dict:
    return {"order_id": "HB-6201", "amount_cents": 4_200_000}


for attempt in range(2):
    data = bad_extract() if attempt == 0 else good_extract()
    try:
        order = OrderExtract.model_validate(data)
        print("성공:", order)
        break
    except ValidationError as e:
        print(f"시도 {attempt + 1} 실패:", e.errors()[0]["msg"])
else:
    print("사람 검토로 보냅니다")
