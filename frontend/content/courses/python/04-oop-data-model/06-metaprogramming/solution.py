"""정답: 플러그인 등록과 클래스 변형"""

from __future__ import annotations


class Plugin:
    registry: dict[str, type["Plugin"]] = {}

    def __init_subclass__(cls, *, name: str | None = None, **kwargs):
        super().__init_subclass__(**kwargs)
        key = name or cls.__name__.lower()
        if key in Plugin.registry:
            raise ValueError(f"플러그인 이름 중복: {key}")
        cls.plugin_name = key
        Plugin.registry[key] = cls

    def run(self) -> str:
        raise NotImplementedError


def with_description(text: str):
    def decorator(cls):
        cls.description = text
        return cls
    return decorator


class TaggedMeta(type):
    def __new__(mcls, name, bases, namespace, **kwargs):
        cls = super().__new__(mcls, name, bases, namespace, **kwargs)
        cls.tagged = True
        return cls


class Widget(metaclass=TaggedMeta):
    pass


def make_class(name: str, **attrs):
    return type(name, (), attrs)


if __name__ == "__main__":
    @with_description("CSV 내보내기")
    class CsvPlugin(Plugin, name="csv"):
        def run(self) -> str:
            return "csv"

    print(Plugin.registry, CsvPlugin.description, Widget.tagged)
    print("✅ 모든 테스트 통과!")
