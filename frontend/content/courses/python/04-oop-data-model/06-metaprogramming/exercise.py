"""과제: 플러그인 등록과 클래스 변형을 메타프로그래밍으로 구현하세요.

1) Plugin
   - registry: dict[str, type[Plugin]]
   - __init_subclass__(cls, *, name=None, **kwargs)
     · super().__init_subclass__(**kwargs) 호출
     · key = name 또는 cls.__name__.lower()
     · 중복이면 ValueError
     · cls.plugin_name = key, registry[key] = cls
   - run(self) -> str: NotImplementedError

2) with_description(text) 클래스 데코레이터
   - cls.description = text 를 설정하고 cls를 그대로 반환

3) TaggedMeta(type)
   - 클래스 생성 시 cls.tagged = True 설정

4) make_class(name, **attrs)
   - type()으로 새 클래스를 만들어 반환

실행: python exercise.py
정답: solution.py
"""

from __future__ import annotations


class Plugin:
    registry: dict[str, type["Plugin"]] = {}

    def __init_subclass__(cls, *, name: str | None = None, **kwargs):
        # TODO
        super().__init_subclass__(**kwargs)

    def run(self) -> str:
        raise NotImplementedError


def with_description(text: str):
    def decorator(cls):
        # TODO
        return cls
    return decorator


class TaggedMeta(type):
    def __new__(mcls, name, bases, namespace, **kwargs):
        # TODO
        return super().__new__(mcls, name, bases, namespace, **kwargs)


class Widget(metaclass=TaggedMeta):
    pass


def make_class(name: str, **attrs):
    # TODO
    return type(name, (), attrs)


if __name__ == "__main__":
    try:
        @with_description("CSV 내보내기")
        class CsvPlugin(Plugin, name="csv"):
            def run(self) -> str:
                return "csv"

        class JsonPlugin(Plugin):
            def run(self) -> str:
                return "json"

        assert Plugin.registry["csv"] is CsvPlugin
        assert Plugin.registry["jsonplugin"] is JsonPlugin
        assert CsvPlugin.plugin_name == "csv"
        assert CsvPlugin.description == "CSV 내보내기"
        assert CsvPlugin().run() == "csv"

        try:
            class Dup(Plugin, name="csv"):
                pass
        except ValueError:
            pass
        else:
            raise AssertionError("중복 이름은 ValueError여야 합니다")

        assert Widget.tagged is True
        assert TaggedMeta.__name__ == "TaggedMeta"

        Dynamic = make_class("Dynamic", kind="generated")
        assert Dynamic.__name__ == "Dynamic"
        assert Dynamic.kind == "generated"
        assert type(Dynamic) is type

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
