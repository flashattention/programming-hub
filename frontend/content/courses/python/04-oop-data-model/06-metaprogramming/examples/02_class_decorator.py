"""예제 2: 클래스 데코레이터로 표현·등록 추가"""

HANDLERS: dict[str, type] = {}


def with_repr(cls):
    def __repr__(self) -> str:
        fields = ", ".join(f"{k}={v!r}" for k, v in vars(self).items())
        return f"{cls.__name__}({fields})"

    cls.__repr__ = __repr__
    return cls


def register(cls):
    HANDLERS[cls.__name__] = cls
    return cls


@register
@with_repr
class RefundHandler:
    def __init__(self, order_id: str):
        self.order_id = order_id


@register
@with_repr
class CancelHandler:
    def __init__(self, order_id: str):
        self.order_id = order_id


print(RefundHandler("HB-8001"))
print(HANDLERS)

handler = HANDLERS["RefundHandler"]("HB-8002")
print(type(handler).__name__, handler.order_id)

# 데코레이터 순서: 아래에서 위로 적용된다
print("데코레이터 순서:", RefundHandler.__dict__.get("__repr__") is not None)
