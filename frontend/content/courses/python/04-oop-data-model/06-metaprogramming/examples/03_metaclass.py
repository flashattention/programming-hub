"""예제 3: 메타클래스, __prepare__, type() 동적 생성"""

from collections import OrderedDict


class OrderedMeta(type):
    @classmethod
    def __prepare__(mcls, name, bases, **kwargs):
        return OrderedDict()

    def __new__(mcls, name, bases, namespace, **kwargs):
        cls = super().__new__(mcls, name, bases, dict(namespace), **kwargs)
        cls.field_order = [k for k in namespace if not k.startswith("_")]
        cls.created_by = "OrderedMeta"
        return cls


class Model(metaclass=OrderedMeta):
    pass


class User(Model):
    name = ""
    email = ""
    age = 0


print(User.field_order)
print(User.created_by)

Dynamic = type(
    "Dynamic",
    (),
    {
        "kind": "generated",
        "describe": lambda self: f"kind={self.kind}",
    },
)
print(Dynamic, Dynamic().describe())
print("type of Dynamic:", type(Dynamic).__name__)
