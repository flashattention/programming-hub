"""예제 1: MRO와 협력적 super() 체인"""


class Base:
    def __init__(self, **kwargs):
        print("Base.__init__", kwargs)
        super().__init__()

    def describe(self) -> str:
        return "Base"


class LoggingMixin:
    def __init__(self, **kwargs):
        print("LoggingMixin.__init__")
        super().__init__(**kwargs)

    def describe(self) -> str:
        return "Logging(" + super().describe() + ")"


class CacheMixin:
    def __init__(self, **kwargs):
        print("CacheMixin.__init__")
        super().__init__(**kwargs)

    def describe(self) -> str:
        return "Cache(" + super().describe() + ")"


class Service(LoggingMixin, CacheMixin, Base):
    def __init__(self, name: str, **kwargs):
        self.name = name
        super().__init__(**kwargs)


service = Service("orders")
print(service.describe())
print([cls.__name__ for cls in Service.__mro__])
